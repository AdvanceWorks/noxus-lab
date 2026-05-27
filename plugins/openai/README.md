# noxus-plugin-openai

A Noxus platform plugin that exposes `OpenAIChat` and `OpenAIClassify`
nodes backed by the user's own OpenAI API key (stored in a Noxus
integration).

Lives inside the [noxus-lab](https://github.com/AdvanceWorks/noxus-lab)
repo as a sibling subdirectory under [plugins/openai/](.). Built as
the first proof-of-concept that the CTT-QUA tenant accepts custom
plugin uploads; once it installs and runs, the path is unblocked to
ship GoContact, IOS, and a generic LLM router as proper plugins
instead of code-node templates.

## Why this exists

Some tenants — including CTT-QUA at the time of writing — have **no
LLM provider configured** in the workspace, so the built-in
`TextGenerationNode` rejects every model with
`400 Selected models are not enabled`. The workaround used in
[noxus-ctt](https://github.com/falnoa/noxus-ctt) is a
`CodeExecutionV3Node` that imports `openai` from the sandbox and
calls `chat.completions.create` directly, with the API key flowing in
as a workflow `InputNode`.

That works but is invisible to other tenants. A plugin makes the same
capability **agnostic**: install the plugin once, configure the
integration with an API key once, and `OpenAIChat` shows up as a
real node in the canvas for every workflow.

## Provided surface

- One integration: `OpenAIIntegration` (key `noxus_plugin_openai`,
  one credential `api_key`).
- Two nodes:
  - `OpenAIChat` — inputs `prompt: str` and `system: str` (optional);
    outputs `text: str`; config `model` (default `gpt-4o`) and
    `temperature` (default `0.0`).
  - `OpenAIClassify` — inputs `text: str` and `labels: str`
    (newline-separated); outputs `label: str` and `raw: str`. The
    reply is snapped to the closest declared label (exact case-
    insensitive match, then substring, then optional fallback) so a
    model returning `Falecimento.` still routes to `Falecimento`.

## Install

The plugin is distributed as a source archive uploaded via the Noxus
admin UI. From this directory:

    python -m build --sdist
    # upload dist/noxus_plugin_openai-0.1.0.tar.gz via Settings → Plugins

Once installed, create an `OpenAIIntegration` instance, paste the API
key, and both nodes become available in every workflow.

## Upstream blocker

`noxus-sdk==0.5.0` (current PyPI release) ships a wheel that
imports `noxus_sdk.ncl.details_display` but **omits the module**,
breaking `from noxus_sdk.nodes import BaseNode` and therefore every
plugin manifest generation. A one-line stub at
`<sitepackages>/noxus_sdk/ncl/details_display.py` containing
`AnyDetailsDisplay = typing.Any` unblocks local development. Remove
the stub as soon as upstream ships a fixed wheel.

## Development

From the noxus-lab repo root:

    cd plugins/openai
    python -m venv .venv
    .venv/Scripts/pip install -e ".[test,dev]"   # Windows
    # .venv/bin/pip install -e ".[test,dev]"     # Linux/macOS
    ruff check .
    pytest

The tests are fully offline — they generate the plugin manifest and
exercise both nodes' `call()` against a fake `RemoteExecutionContext`
and a stubbed `openai` client.

CI lives at [.github/workflows/plugin-openai-ci.yml](../../.github/workflows/plugin-openai-ci.yml)
and runs ruff + pytest on every change under `plugins/openai/`.

## License

MIT — see [LICENSE](LICENSE).
