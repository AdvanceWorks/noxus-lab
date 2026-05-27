"""Render a `WorkflowDefinition` as a self-contained Python script.

    from noxuslab.codegen import workflow_to_python
    code = workflow_to_python(workflow)

Output is a top-level script (no `def main`, no `__future__`) that
re-creates the workflow with the SDK and prints the new id. Non-trivial
node configs over a length threshold are hoisted into module-level vars.
The header records provenance: the source workflow id and a UTC stamp
so the file is traceable back to its origin.
"""

import json
import keyword
import re
import textwrap
from datetime import datetime, timezone
from typing import Any

CONFIG_INLINE_LIMIT = 80
"""Above this many chars (repr length) a config value is hoisted to a top var."""


def llm_node_code(
    template: str,
    model: str = "gpt-4o",
    temperature: float = 0.0,
    *,
    azure: bool = False,
    azure_endpoint: str = "",
    azure_api_version: str = "2024-12-01-preview",
    max_completion_tokens: int = 4096,
) -> str:
    """Render a ``CodeExecutionV3Node`` template that replaces ``TextGenerationNode``.

    The generated code substitutes ``((var_name))`` placeholders from
    ``inputs``, calls OpenAI (or Azure OpenAI) with the substituted
    prompt, and returns ``{"text_output": response_text}``.

    Use this when the target tenant has no LLM provider integration
    enabled (``TextGenerationNode`` rejects every model with
    ``400 Selected models are not enabled``). The required inputs of
    the resulting code node are every ``((var))`` referenced in
    ``template`` plus a credential input — ``openai_key`` for the
    OpenAI branch, ``azure_key`` for the Azure branch.

    For ``azure=True``, ``model`` is the **deployment name** in the
    Azure resource (not the model id), ``azure_endpoint`` is the
    resource URL (e.g. ``https://my-aoai.openai.azure.com/``), and
    ``max_completion_tokens`` replaces ``max_tokens`` (required by the
    gpt-5 / o-series models, which also reject any ``temperature``
    override — so the Azure branch sends none).
    """
    if azure:
        if not azure_endpoint:
            raise ValueError("azure_endpoint required when azure=True")
        return textwrap.dedent(
            f"""
            import re
            from openai import AzureOpenAI

            TEMPLATE = {template!r}
            DEPLOYMENT = {model!r}
            ENDPOINT = {azure_endpoint!r}
            API_VERSION = {azure_api_version!r}
            MAX_COMPLETION_TOKENS = {max_completion_tokens!r}


            def main(inputs: dict) -> dict:
                prompt = re.sub(
                    r"\\(\\(([^)]+)\\)\\)",
                    lambda m: str(inputs.get(m.group(1), "")),
                    TEMPLATE,
                )
                client = AzureOpenAI(
                    api_key=inputs["azure_key"],
                    azure_endpoint=ENDPOINT,
                    api_version=API_VERSION,
                )
                resp = client.chat.completions.create(
                    model=DEPLOYMENT,
                    messages=[{{"role": "user", "content": prompt}}],
                    max_completion_tokens=MAX_COMPLETION_TOKENS,
                )
                return {{"text_output": resp.choices[0].message.content}}
            """
        )
    return textwrap.dedent(
        f"""
        import re
        from openai import OpenAI

        TEMPLATE = {template!r}
        MODEL = {model!r}
        TEMPERATURE = {temperature!r}


        def main(inputs: dict) -> dict:
            prompt = re.sub(
                r"\\(\\(([^)]+)\\)\\)",
                lambda m: str(inputs.get(m.group(1), "")),
                TEMPLATE,
            )
            client = OpenAI(api_key=inputs["openai_key"])
            resp = client.chat.completions.create(
                model=MODEL,
                messages=[{{"role": "user", "content": prompt}}],
                temperature=TEMPERATURE,
            )
            return {{"text_output": resp.choices[0].message.content}}
        """
    )


SENTINEL_BEGIN = "# >>> noxuslab:generated >>>"
SENTINEL_END = "# <<< noxuslab:generated <<<"
"""Markers around the auto-regenerable region. Anything inside these
sentinels is replaced verbatim by `noxuslab pull` on subsequent runs;
anything **outside** them (custom imports, helper functions, comments,
hand-written code) is preserved. Splice logic lives in
`noxuslab.codegen.splice_generated`.
"""


def splice_generated(existing: str, regenerated: str) -> str:
    """Replace the sentinel region in `existing` with the one from `regenerated`.

    If either text lacks both sentinels, returns `regenerated` verbatim
    (the splice is unsafe). Otherwise returns
    ``existing[:begin] + regenerated[begin:end] + existing[end:]`` so the
    user's edits outside the sentinels survive a re-pull.
    """
    if SENTINEL_BEGIN not in existing or SENTINEL_END not in existing:
        return regenerated
    if SENTINEL_BEGIN not in regenerated or SENTINEL_END not in regenerated:
        return regenerated
    e_b = existing.index(SENTINEL_BEGIN)
    e_e = existing.index(SENTINEL_END) + len(SENTINEL_END)
    r_b = regenerated.index(SENTINEL_BEGIN)
    r_e = regenerated.index(SENTINEL_END) + len(SENTINEL_END)
    return existing[:e_b] + regenerated[r_b:r_e] + existing[e_e:]


def _slug(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", name).strip("_").lower()
    return s or "workflow"


def _py(value: Any) -> str:
    return repr(value)


def _topo_order(node_ids: list[str], edges: list[dict]) -> list[str]:
    """Kahn topological sort. Ids in topo order; original order on cycle."""
    indeg = dict.fromkeys(node_ids, 0)
    succ: dict[str, list[str]] = {nid: [] for nid in node_ids}
    for e in edges:
        src = e["from_id"]["node_id"]
        dst = e["to_id"]["node_id"]
        if src in indeg and dst in indeg:
            indeg[dst] += 1
            succ[src].append(dst)
    queue = [nid for nid, d in indeg.items() if d == 0]
    out: list[str] = []
    while queue:
        nid = queue.pop(0)
        out.append(nid)
        for s in succ[nid]:
            indeg[s] -= 1
            if indeg[s] == 0:
                queue.append(s)
    if len(out) != len(node_ids):
        return list(node_ids)
    return out


def _config_kwargs(
    cfg: dict,
    hoisted: dict[str, str],
    dropped: list[str] | None = None,
) -> str:
    parts: list[str] = []
    for key in sorted(cfg):
        if not key.isidentifier() or keyword.iskeyword(key):
            # Cannot render as Python kwarg. Record so callers can warn.
            if dropped is not None:
                dropped.append(key)
            continue
        rendered = _py(cfg[key])
        if len(rendered) > CONFIG_INLINE_LIMIT:
            var_name = f"_{key.upper()}"
            i = 1
            while var_name in hoisted and hoisted[var_name] != rendered:
                i += 1
                var_name = f"_{key.upper()}_{i}"
            hoisted.setdefault(var_name, rendered)
            parts.append(f"{key}={var_name}")
        else:
            parts.append(f"{key}={rendered}")
    return ", ".join(parts)


def _to_wire(wf: Any) -> dict:
    """Coerce a WorkflowDefinition or wire dict into the wire dict shape."""
    if isinstance(wf, dict):
        return wf
    if hasattr(wf, "to_noxus"):
        return wf.to_noxus()
    raise TypeError(f"unsupported workflow type: {type(wf)!r}")


def _edge_key(name_of: dict[str, str], e: dict) -> tuple:
    """Stable sort key so codegen output is deterministic."""
    return (
        name_of.get(e["from_id"]["node_id"], "~"),
        name_of.get(e["to_id"]["node_id"], "~"),
        e["from_id"].get("connector_name", ""),
        e["to_id"].get("connector_name", ""),
        str(e["to_id"].get("key") or ""),
    )


def workflow_to_python(
    wf: Any,
    *,
    var: str = "wf",
    include_imports: bool = True,
    runnable: bool = True,
    source_id: str | None = None,
) -> str:
    """Render `wf` as a self-contained Python script string.

    `wf` may be a `WorkflowDefinition` instance or a wire dict. If
    `source_id` is given, a provenance header is emitted.
    """
    raw = _to_wire(wf)
    name = raw["name"]
    nodes_raw: list[dict] = raw["definition"]["nodes"]
    edges_raw: list[dict] = raw["definition"]["edges"]

    by_id = {n["id"]: n for n in nodes_raw}
    order = _topo_order(list(by_id), edges_raw)
    name_of = {nid: f"n{i}" for i, nid in enumerate(order)}
    edges_sorted = sorted(edges_raw, key=lambda e: _edge_key(name_of, e))

    hoisted: dict[str, str] = {}
    body: list[str] = []
    dropped: dict[str, list[str]] = {}

    for nid in order:
        n = by_id[nid]
        node_dropped: list[str] = []
        kwargs = _config_kwargs(n.get("node_config", {}), hoisted, node_dropped)
        if node_dropped:
            dropped[name_of[nid]] = node_dropped
        title = (n.get("name") or "").strip()
        header = f"# --- {title} ({n['type']}) ---" if title else f"# --- {n['type']} ---"
        body.append(header)
        if kwargs:
            body.append(f'{name_of[nid]} = {var}.node("{n["type"]}").config({kwargs})')
        else:
            body.append(f'{name_of[nid]} = {var}.node("{n["type"]}")')
        # Render the display title so re-pushed files keep the UI labels.
        # Always emitted when a name is set; if it equals the SDK default
        # the assignment is a harmless no-op and avoids brittle defaults.
        if title:
            body.append(f"{name_of[nid]}.name = {_py(title)}")
        body.append("")

    for e in edges_sorted:
        src = e["from_id"]
        dst = e["to_id"]
        if src["node_id"] not in name_of or dst["node_id"] not in name_of:
            body.append(f"# skipped edge: {json.dumps(e)}")
            continue
        out_args = [_py(src["connector_name"])]
        in_args = [_py(dst["connector_name"])]
        if dst.get("key") is not None:
            in_args.append(_py(dst["key"]))
        body.append(
            f"{var}.link("
            f"{name_of[src['node_id']]}.output({', '.join(out_args)}), "
            f"{name_of[dst['node_id']]}.input({', '.join(in_args)})"
            ")"
        )

    pieces: list[str] = []
    slug = _slug(name)
    if include_imports:
        prov = ""
        if source_id:
            stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
            prov = f"# generated by `noxuslab pull` from {source_id} @ {stamp}\n"
        pieces.append(
            "#!/usr/bin/env python3\n"
            f"{prov}"
            f'"""Recreate the `{name}` workflow on Noxus.\n\n'
            f"    python examples/{slug}.py\n\n"
            "Generated by `noxuslab pull`. Edit freely.\n"
            '"""\n\n'
            "import os\n\n"
            "from dotenv import load_dotenv\n"
            "from noxus_sdk.client import Client\n"
            "from noxus_sdk.workflows import WorkflowDefinition\n\n"
            "load_dotenv()\n"
            "c = Client(\n"
            '    api_key=os.environ["NOXUS_API_KEY"],\n'
            '    base_url=os.environ.get("NOXUS_BACKEND_URL"),\n'
            ")\n"
        )

    if hoisted:
        pieces.append("\n".join(f"{k} = {v}" for k, v in hoisted.items()) + "\n")

    # Sentinel-wrapped block: `noxuslab pull` may regenerate everything
    # between these markers; user-written code outside survives.
    gen_block: list[str] = [SENTINEL_BEGIN]
    gen_block.append(f"{var} = WorkflowDefinition(name={_py(name)})\n")
    gen_block.append("\n".join(body))

    if dropped:
        notes = []
        for var_name, keys in sorted(dropped.items()):
            notes.append(
                f"# noxuslab: dropped non-renderable config key(s) on {var_name}: {', '.join(repr(k) for k in keys)}"
            )
        gen_block.append("\n".join(notes) + "\n")

    if runnable:
        gen_block.append(f"\nprint(c.workflows.save({var}).id)\n")
    gen_block.append(SENTINEL_END)
    pieces.append("\n".join(p.rstrip() for p in gen_block if p) + "\n")

    text = "\n".join(p.rstrip() for p in pieces if p) + "\n"
    return re.sub(r"\n{3,}", "\n\n", text)
