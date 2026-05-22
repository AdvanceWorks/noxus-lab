"""Dev helper: push + run a workflow with a JSON fixture.

Usage (via Makefile)::

    make run WF=my_workflow            # defaults to first WS in REGISTRY
    make run WS=main WF=my_workflow

Direct::

    python bin/dev.py my_workflow
    python bin/dev.py --ws main my_workflow
    python bin/dev.py --ws main my_workflow --detach
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
import time
from pathlib import Path

# Make the repo root importable when invoked as `python bin/dev.py`.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv  # noqa: E402
from noxuslab import make_client  # noqa: E402
from ws import REGISTRY  # noqa: E402


def _select_api_key(ws: str) -> None:
    specific = os.environ.get(f"NOXUS_API_KEY_{ws.upper()}")
    if specific:
        os.environ["NOXUS_API_KEY"] = specific


def main() -> int:
    default_ws = next(iter(REGISTRY))
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--ws",
        default=default_ws,
        choices=sorted(REGISTRY),
        help=f"workspace to run the workflow from (default: {default_ws})",
    )
    parser.add_argument("wf", help="workflow short name")
    parser.add_argument("--detach", action="store_true")
    args = parser.parse_args()

    valid_wfs = REGISTRY[args.ws]
    if not valid_wfs:
        sys.exit(f"workspace '{args.ws}' has no workflows yet")
    if args.wf not in valid_wfs:
        sys.exit(
            f"unknown workflow '{args.wf}' for ws '{args.ws}'. "
            f"available: {', '.join(valid_wfs)}"
        )

    load_dotenv()
    _select_api_key(args.ws)
    api_key = os.environ.get("NOXUS_API_KEY")
    if not api_key:
        sys.exit(f"NOXUS_API_KEY (or NOXUS_API_KEY_{args.ws.upper()}) not set")

    fixture = Path("ws") / args.ws / "test_fixtures" / f"run_{args.wf}.json"
    if not fixture.exists():
        sys.exit(f"fixture not found: {fixture}")
    ticket_json_str = fixture.read_text(encoding="utf-8")

    client = make_client()
    mod = importlib.import_module(f"ws.{args.ws}.workflows.{args.wf}")
    wf_def = mod.build()
    push_workflow = importlib.import_module(f"ws.{args.ws}.workflows._common").push_workflow
    push_workflow(client, wf_def)

    try:
        run = wf_def.run({"ticket_json": ticket_json_str})
    except Exception as exc:
        resp = getattr(getattr(exc, "response", None), "text", None)
        if resp:
            import textwrap

            print("API 400 body:", file=sys.stderr)
            print(textwrap.fill(resp, width=120), file=sys.stderr)
        sys.exit(str(exc))
    print(f"run: {run.id}  status={run.status}")

    if args.detach:
        return 0

    while run.status not in ("completed", "failed", "cancelled"):
        time.sleep(3)
        run.refresh()
        print(f"  {run.status}  {run.progress}%")

    print(f"\nfinal: {run.status}")
    if run.output:
        print(json.dumps(run.output, indent=2, ensure_ascii=False))
    return 0 if run.status == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
