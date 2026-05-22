# {project_name}

A multi-workspace automation repository scaffolded by
`noxuslab init --multi-process` (template version `{version}`).

Each subfolder of [`ws/`](ws/) is **one workspace on the Noxus
platform = one end-to-end process**. Inside each workspace folder live
the labels, classifier, workflows, agents, knowledge sources,
fixtures, and tests for that one process. Workspaces are independent;
they never import from each other. The single source of truth for
which workspaces exist and which workflows they ship is
[`ws/__init__.py`](ws/__init__.py).

The repo carries **no infrastructure code of its own** — the Azure
OpenAI client wrapper, the classification primitive, the test fixture
factory, and every CLI command live in
[`noxuslab`](https://github.com/AdvanceWorks/noxus-lab) and are
imported from there. New repos stay tiny by design.

## install

    python -m venv .venv && .venv\Scripts\activate     # Windows
    pip install -e ".[dev]"
    cp .env.example .env                                # then fill it in
    pytest

`.env` holds these secrets:

| Variable                  | Why                                  |
| ------------------------- | ------------------------------------ |
| `NOXUS_API_KEY`           | Talks to the Noxus platform          |
| `AZURE_OPENAI_API_KEY`    | Calls Azure OpenAI (GPT-4o)          |
| `AZURE_OPENAI_ENDPOINT`   | Your Azure OpenAI resource URL       |

## workspaces (one per process)

{workspaces_table}

## adding a workspace

See [docs/adding_a_workspace.md](docs/adding_a_workspace.md). The short version:

1. `noxuslab init --multi-process --workspace <new_name> .` (or `cp -r ws/<existing> ws/<new_name>`)
2. Replace the labels in `ws/<new_name>/labels.py` and the prompt
3. Replace the fixtures under `ws/<new_name>/test_fixtures/`
4. Add the workspace to [`ws/__init__.py`](ws/__init__.py) (`REGISTRY` + `PREFIX`)
5. `make test` — green before commit
6. Add a row in this README

## verify

    make check       # ruff + ruff format
    make test        # pytest with coverage gate

CI mirrors the same on every push.
