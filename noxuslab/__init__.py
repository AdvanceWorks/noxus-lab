"""noxuslab: a terse sandbox and CLI for the Noxus AI SDK.

The package itself is intentionally tiny. Public surface:

- `noxuslab.codegen.workflow_to_python(wf, var="wf")` — render a
  `WorkflowDefinition` as a self-contained Python script.
- `noxuslab.cli.main()` — the `noxuslab` CLI (`pull`, `push`, `diff`,
  `chat`, `ask`, `list`, `agents`, `show`, `init`, `version`).
- `noxuslab.helpers.push_workflow(wf)` — push a workflow to the Noxus AI
  server.
- `noxuslab.helpers.find_workflow_id_by_name(name)` — find a workflow
  by name.

Everything pedagogical lives under `examples/` at the repo root and is
deliberately kept terse and free of `noxuslab` imports.
"""

# Keep the literal in lockstep with `pyproject.toml::project.version`.
# `tests/test_dx.py::test_version_consistent_across_sources` enforces
# parity. The pattern is intentional: reading from
# `importlib.metadata` would break `pip install -e .` after every
# bump (the installed .dist-info is created once at install time and
# does not refresh when pyproject changes).
__version__ = "0.16.2"

from .codegen import llm_node_code
from .few_shot import FewShotExample, pick_examples
from .helpers.client import make_client
from .helpers.workflow import find_workflow_id_by_name, mk, push_workflow
from .scrub import PATTERN_SOURCES, scrub_pii

__all__ = [
    "PATTERN_SOURCES",
    "FewShotExample",
    "find_workflow_id_by_name",
    "llm_node_code",
    "make_client",
    "mk",
    "pick_examples",
    "push_workflow",
    "scrub_pii",
]
