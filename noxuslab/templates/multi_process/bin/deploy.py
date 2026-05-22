"""Deploy workflows to the currently-selected Noxus tenant(s).

Idempotent: each workflow is updated in place if it already exists
on its platform workspace (matched by name), otherwise created. The
tenant is selected by env vars - locally via
`noxuslab env use staging|prod`, in CI via the GitHub Environment.

Each workspace can run on its own Noxus tenant with its own API key,
read from `NOXUS_API_KEY_<WS>` (e.g. `NOXUS_API_KEY_MAIN`). Plain
`NOXUS_API_KEY` still works as a single-tenant fallback.

The workspace registry lives in `ws/__init__.py`.

Usage::

    python bin/deploy.py             # deploy every workspace
    python bin/deploy.py main        # deploy one workspace
"""

from __future__ import annotations

import importlib
import os
import sys
import traceback
from pathlib import Path

# Make the repo root importable when invoked as `python bin/deploy.py`.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from noxuslab import make_client, push_workflow  # noqa: E402
from ws import REGISTRY  # noqa: E402


def _select_api_key(ws: str) -> str | None:
    """Copy `NOXUS_API_KEY_<WS>` onto `NOXUS_API_KEY`; return the key in use."""
    specific = os.environ.get(f"NOXUS_API_KEY_{ws.upper()}")
    if specific:
        os.environ["NOXUS_API_KEY"] = specific
        return specific
    return os.environ.get("NOXUS_API_KEY")


def main(argv: list[str]) -> int:
    targets = argv[1:] or list(REGISTRY)
    unknown = [t for t in targets if t not in REGISTRY]
    if unknown:
        print(f"unknown workspace(s): {', '.join(unknown)}", file=sys.stderr)
        print(f"available: {', '.join(REGISTRY)}", file=sys.stderr)
        return 2

    failures: list[str] = []
    for ws in targets:
        workflows = REGISTRY[ws]
        if not workflows:
            print(f"\n=== {ws} === (no workflows yet, skipping)")
            continue

        key = _select_api_key(ws)
        if not key:
            print(
                f"\n=== {ws} === skipped: set NOXUS_API_KEY_{ws.upper()} "
                f"(or NOXUS_API_KEY) in the active .env",
                file=sys.stderr,
            )
            failures.append(f"{ws}: missing API key")
            continue

        print(f"\n=== {ws} ===")
        # Rebuild the client per workspace because each may run on a
        # different Noxus tenant.
        client = make_client()
        for wf_name in workflows:
            mod_name = f"ws.{ws}.workflows.{wf_name}"
            try:
                module = importlib.import_module(mod_name)
                wf = module.build()
                push_workflow(client, wf)
            except Exception as exc:  # noqa: BLE001
                failures.append(f"{mod_name}: {exc}")
                traceback.print_exc()
    if failures:
        print(f"\n{len(failures)} workflow(s)/workspace(s) failed:", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1
    print("\nall workflows deployed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
