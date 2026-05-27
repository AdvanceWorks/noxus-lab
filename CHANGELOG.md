# Changelog

All notable changes to this project follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.17.0] - 2026-05-27

### Added
- **`llm_node_code(..., azure=True)` — Azure OpenAI variant of the
  code-node template.** Generates a `CodeExecutionV3Node` that calls
  `openai.AzureOpenAI` instead of `openai.OpenAI`, reading the key
  from an `azure_key` workflow input and baking the endpoint,
  deployment name, and API version at codegen time. Sends
  `max_completion_tokens` (default 4096) instead of `max_tokens`, and
  omits the `temperature` knob entirely — both are requirements of
  the gpt-5 / o-series models that Azure OpenAI's recent deployments
  default to. The OpenAI branch (`azure=False`, the default) is
  unchanged. Raises `ValueError` if `azure=True` is passed without an
  `azure_endpoint`. Four new offline tests in
  `tests/test_llm_node_code.py` (exec the generated module against a
  hand-rolled fake `AzureOpenAI` class — no network, no `openai`
  monkey-patching).

### Removed
- **`plugins/openai/` and `.github/workflows/plugin-openai-ci.yml`.**
  The plugin was scaffolded in 0.16.3 as a multi-tenant alternative to
  the `llm_node_code` code-node template, but no downstream tenant
  ended up using it: `noxus-ctt` ships 7 GBE workflows that all
  resolved OpenAI calls via `llm_node_code` and the platform's
  `TextGenerationNode` is still the planned long-term home once the
  tenant LLM provider integration lands. Keeping the plugin around
  meant two parallel ways to call OpenAI with zero consumers for the
  plugin path. Removed to cut surface area; can be re-introduced from
  git history if a real multi-tenant case appears.

## [0.16.3] - 2026-05-27

### Added
- **`plugins/openai/` — first Noxus platform plugin
  (`noxus_plugin_openai`).** Standalone, hatchling-built distribution
  living under `plugins/openai/` with its own `pyproject.toml`,
  CHANGELOG, and CI workflow
  (`.github/workflows/plugin-openai-ci.yml`, path-filtered to
  `plugins/openai/**`). Ships an `OpenAIIntegration` plus
  `OpenAIChat` and `OpenAIClassify` nodes; the classifier snaps the
  model's reply to the closest declared label (exact case-insensitive
  → substring → optional fallback) so noisy completions still route
  correctly. Built as the proof-of-concept that CTT-QUA accepts custom
  plugin uploads — unblocks packaging GoContact, IOS, and the generic
  LLM router as proper plugins instead of code-node templates. 13
  offline tests, ruff-clean, sdist 8 KB.
- **`noxuslab.canvas` — reusable canvas layout helpers.** Promotes the
  `place`, `add_sticky`, palette colours (`BLUE`, `GREY`, `AMBER`) and
  grid constants (`COL_W`, `ROW_H`, `STICKY_Y`) first written in
  `noxus-ctt`. The palette is now an explicit argument so any workspace
  can ship its own stage taxonomy while sharing one set of layout
  primitives.
- **`noxuslab.mk` — deep-copy `connector_config` quirk helper.**
  Promoted from `noxus-ctt`. Defends against the SDK's shared
  `NODE_TYPES` dict so two nodes of the same type never collide on
  variable keys (the platform otherwise rejects the workflow with
  `value return missing`). Re-exported from the top-level package.
- **`noxuslab.llm_node_code` — codegen for an OpenAI-backed code node.**
  Promoted from `noxus-ctt`. Renders a `CodeExecutionV3Node` template
  that substitutes `((var))` placeholders and calls OpenAI, intended
  as a drop-in replacement for `TextGenerationNode` in tenants that
  have no LLM provider enabled. Re-exported from the top-level
  package.

## [0.16.2] - 2026-05-25

### Added
- **`noxuslab.scrub` — runtime PII scrubber for PT-PT identifiers.**
  Promotes noxus-ctt's `ws.gbe.pii` (item 3.e). Exports
  `PATTERN_SOURCES` (ordered `(label, regex_source)` tuple ready
  for sandbox-side embedding) and `scrub_pii(text, *,
  placeholders=None)` which replaces IBAN PT50, NISS, email,
  Portuguese mobile, beneficiary, and NIF matches with short
  opaque tags (`[IBAN]`, `[NIF]`, …). Order is intentional: NISS
  (11 digits) runs before NIF (9 digits) so an NISS isn't
  truncated. `example.invalid` emails are skipped so previously
  scrubbed fixtures are a fixed point. Re-exported from the
  top-level package for ergonomic use.

## [0.16.1] - 2026-05-25

### Added
- **PEP 561 `py.typed` marker.** `noxuslab` now ships
  `noxuslab/py.typed`, so downstream type checkers (`mypy`,
  `pyright`) consume the inline type hints in the package instead
  of treating it as untyped. Verified the marker lands in the
  built wheel.
- **`noxuslab.few_shot` — deterministic few-shot picker.** Promotes
  the FNV-1a-seeded picker first written in noxus-ctt
  (`ws/gbe/few_shot.py`). `FewShotExample(text, label)` is the
  frozen pair; `pick_examples(pool, *, seed, k)` deterministically
  selects and reorders up to ``k`` items. Pure stdlib, runs
  unchanged in the Noxus sandbox. Re-exported from the top-level
  package for ergonomic use from workflow build files.
- **`noxuslab.testing.read_node_schemas`.** New helper that exec's
  a code-node template and returns ``(INPUT_SCHEMA, OUTPUT_SCHEMA)``
  with full validation (both present, tuple of non-empty strings,
  no duplicates). Promoted from noxus-ctt's local
  ``read_node_schemas`` so every downstream repo can run the same
  boundary check without copy-pasting the exec dance.

### Fixed
- **Pin `starlette>=1.0.1` to dodge PYSEC-2026-161.** The vulnerable
  1.0.0 line was pulled in transitively through `fastapi` (via
  `noxus-sdk`) and `mcp`. The pin lives in `[project] dependencies`
  so downstream `pip install noxuslab` benefits directly; the pin
  can come out once the upstream chain stops resolving back to
  1.0.0.

## [0.16.0] - 2026-05-22

### Changed
- **`noxuslab init --multi-process` emits a new scaffold shape.**
  Workspaces are materialised under `ws/<name>/` (not at the repo
  root); scripts live under `bin/`; the dev runner, deployer and
  `Makefile` all read from a generated `ws/__init__.py` registry
  (`REGISTRY` of workflow names per workspace, `PREFIX` for the
  platform-side workflow-name prefix). `pyproject.toml` and
  `pyrightconfig.json` are no longer parameterised per workspace —
  they hardcode `["ws"]` because the registry is the single source
  of truth. This is a breaking change to downstream scaffold output:
  existing repos scaffolded with 0.15.x keep working but new
  `init --multi-process` runs produce a different tree. Repos can
  bump their pin to `noxuslab>=0.16,<0.17` after migrating.
- **`conftest.py` is now a template** (`conftest.py.tpl`) that pins
  the supported `noxuslab` range to the current minor at scaffold
  time, so a fresh repo fails fast if the installed `noxuslab` is
  outside that range.

### Added
- **Repo-wide `.editorconfig` and `.gitattributes`** in the
  multi-process template — LF + UTF-8 no-BOM everywhere, with
  Python at 4 spaces, YAML / JSON / TOML / Markdown at 2, and a
  literal tab for `Makefile`.
- **`Makefile`** with `make help`, `make test`, `make check`,
  `make fix`, `make run WF=…`, `make push WF=…`, and
  `make deploy[-staging|-prod]`.

## [0.15.1] - 2026-05-21

### Fixed
- **Wheel no longer carries duplicate `templates/` entries.** The
  previous build doubled every file under `noxuslab/templates/`
  (`packages = [...]` plus `force-include`), which made PyPI reject
  the upload with `400 Duplicate filename in local headers`. The
  wheel target now relies on `packages` for the regular tree and
  declares the template dotfiles (`.env.example`, `.gitignore`,
  `.pre-commit-config.yaml`, `.github/**`) via `artifacts`.

### Added
- **PyPI distribution via Trusted Publishing.** The `release`
  workflow now publishes `noxuslab` to PyPI on every `v*.*.*` tag
  using GitHub OIDC (no long-lived API token in the repo) and writes
  PEP 740 Sigstore attestations alongside each artifact. See
  [`RELEASING.md`](RELEASING.md) for the one-time pypi.org setup and
  the per-release runbook. Until the first publish lands, downstream
  repos continue to pin via `git+https://.../noxus-lab.git@vX.Y.Z`.
- **`RELEASING.md`** — one-time PyPI Trusted Publisher setup, the
  per-release flow (bump → CHANGELOG → tag → verify), rollback
  notes, and the post-publish downstream swap to a SemVer range.
- **`ci.yml` `package` job.** Every PR and push builds the sdist +
  wheel, runs `twine check`, installs the wheel into a clean
  throwaway venv, then runs an `import noxuslab` smoke test plus
  `noxuslab --help`. Catches packaging-time bugs (missing
  `__init__.py`, bad `MANIFEST.in`, broken console_scripts) that a
  `pip install -e .` would never surface.

## [0.14.0] - 2026-05-13

### Added
- **`noxuslab.testing.exec_code_node(template, inputs)`** — shared
  helper that exec's a `CodeExecutionV3Node` template string into an
  isolated namespace and calls its `main(inputs)`. Downstream repos
  (e.g. `noxus-ctt`) were re-implementing this dance manually in
  every test file. Promoting it here means the same string the Noxus
  platform runs is what the offline test exercises, with one import.
- **`templates/multi_process/AGENTS.md.tpl`** — scaffolded repos now
  ship with an `AGENTS.md` recording the rules every contributor
  (human or LLM) follows. Renders the workspaces table and project
  name like the other top-level `*.tpl` files. Points at the lab's
  own AGENTS.md for the broader philosophy; records only the
  scaffolded-repo specifics.

### Fixed
- **`noxuslab push <file>` no longer duplicates a workflow on every
  call.** Before, the command always called `client.workflows.save(wf)`
  (which is unconditionally `POST /v1/workflows`), so re-pushing the
  same file created a fresh workflow each time and the UI filled up
  with copies. `cmd_push` now looks the workflow up by name first; if
  one already exists with that name it calls
  `client.workflows.update(id, wf, force=True)`, otherwise it falls
  back to `save()`. Idempotent re-push is now the default.
- **`templates/multi_process/.env.example`** — the placeholder
  `NOXUS_BACKEND_URL` was `https://backend.noxus.ai`, which now
  returns 401 on `/v1/nodes` (the live API host is
  `https://api.app.noxus.ai`). Replaced with the working URL.

### Added
- **`OPENAI_API_KEY` placeholder in the multi_process `.env.example`.**
  Anyone implementing a logprob-based classifier inside a Noxus
  workflow has to reach an LLM that exposes token logprobs (the
  built-in `CategorizerNode` does not). The `.env.example` now
  documents the same key as a workspace secret in the Noxus UI, with
  a short comment so it is not just dead config.

### Removed
- **`NOXUSLAB_TOKEN` plumbing in the bundled `multi_process` CI
  template.** `noxus-lab` is now a public repository, so consumers can
  resolve `noxuslab @ git+https://...` anonymously. The gated git
  `insteadOf` step and the matching "CI note" paragraph were dropped
  from the template's `.github/workflows/ci.yml` and `README.md.tpl`.
  Repos already scaffolded keep working; the step was already a no-op
  without the secret.

## [0.12.0] - 2026-05-11

### Changed
- **BREAKING — `multi_process` template restructured: workspace = process.**
  The previous two-level `<workspace>/<process>/...` layout is replaced
  by a flat `<workspace>/...`. Each top-level folder is now one
  workspace on the Noxus platform AND one end-to-end automated
  process, owning its own labels, classifier, workflows, agents,
  knowledge sources, fixtures, and tests. This matches the platform's
  governance model (KBs, agents, secrets and audit trails are scoped
  per workspace) and lets each process have its own `CODEOWNERS`.
- **BREAKING — `noxuslab init --multi-process --workspace NAME`** no
  longer accepts the `NAME:PROCESS` syntax. Each `--workspace` flag
  creates one top-level package; the workspace name *is* the process
  name. Default value when `--workspace` is omitted is now
  `example_workspace` (was `agents:example_process`).
- **BREAKING — bundled template skeleton.** The two skeletons
  `_workspace_template/` and `_process_template/` were collapsed into
  one `_workspace_template/`. The `__process__` placeholder is gone;
  only `__workspace__` remains.
- **BREAKING — module import paths in scaffolded repos.** Imports
  changed from `<workspace>.<process>.classifier` to
  `<workspace>.classifier`. Workflow names changed from
  `<workspace>-<process>-classify` to `<workspace>-classify`.

### Added
- **`agents/` and `knowledge/` placeholder folders per workspace** in
  the multi-process template, each with a README explaining the
  intended usage. No code is generated there — the directories are
  reserved for the workspace's Noxus agents and KB source documents.
- **`docs/adding_a_workspace.md`** in the template (replaces
  `docs/adding_a_process.md`) with the new recipe and the build
  wiring checklist (`pyproject.toml`, `pyrightconfig.json`).
- **CLI validation**: `noxuslab init --multi-process --workspace`
  rejects names that are not valid Python identifiers and rejects
  duplicates with a clear error message.

## [0.11.1] - 2026-05-11

### Changed
- **Bundled `multi_process` CI template** rewritten to mirror this
  repo's `ci.yml`: triggers on `push` to `main` and on every
  `pull_request`, runs only `ruff check + ruff format --check + pytest`
  on a 3-job matrix (Linux 3.10, Linux 3.12, Windows 3.12). `pyright`
  is dropped from CI — it stays a local + pre-commit check, matching
  the noxus-lab repo itself.
- The CI template now configures git's `insteadOf` with an optional
  `NOXUSLAB_TOKEN` repo secret so `pip install -e ".[dev]"` can resolve
  the `noxuslab @ git+https://github.com/AdvanceWorks/noxus-lab.git@v...`
  pin while noxus-lab is a private repository. The step is a no-op
  when the secret is absent, so CI keeps working unchanged the day
  noxus-lab goes public.
- `noxus-lab`'s own `ci.yml` switched from `on: [push, pull_request]`
  (any branch) to `push: branches: [main] + pull_request:` for clean
  branch semantics.

## [0.11.0] - 2026-05-11

### Added
- **`noxuslab.classify`** — promoted the Azure OpenAI client wrapper
  and the classification primitive (`TokenScore`, `build_client`,
  `classify`, `ClassificationResult`, `decide`) out of the
  `multi_process` template and into the `noxuslab` package itself.
  Repos scaffolded by `noxuslab init` now `from noxuslab.classify
  import ...` instead of carrying their own `shared/` copy.
- **`noxuslab.testing.make_fake_azure_client`** — the test fixture
  factory (an `openai.AzureOpenAI` stand-in) is now also part of the
  package; the template's `conftest.py` is a one-liner that re-exports
  it as a pytest fixture.
- **`noxuslab init --multi-process --workspace NAME[:PROCESS]`** —
  repeatable flag that materialises one workspace folder per value
  (each workspace = one workspace on the Noxus platform). The default
  is `agents:example_process` to keep the zero-flag path working.
- **`noxuslab init` accepts a target dir that already contains
  `.git/` or `.env`** so an existing repo can be initialised in place
  without re-cloning.
- `openai>=1.40.0` is now a runtime dependency of `noxuslab`.

### Changed
- **`noxuslab init --multi-process` template** rewritten end-to-end:
  no `shared/`, no `processes/`. Instead, one folder per workspace
  (`<workspace>/<process>/`), each process imports its primitives
  from `noxuslab.classify`. Repos scaffolded with this command now
  carry **no infrastructure code of their own** — labels, prompts,
  fixtures and Noxus workflow definitions are the only user-written
  files. Generated `pyproject.toml` depends only on `noxuslab` (which
  pulls `noxus-sdk` and `openai` transitively).
- Generated `conftest.py`, `ruff.toml` and `pyrightconfig.json` are
  rewritten to match the new `<workspace>/<process>/` shape and the
  `test_fixtures/` (was `sample_data/`) convention.

### Changed
- **Examples** drop the redundant `base_url=os.environ.get("NOXUS_BACKEND_URL")`
  argument: the SDK `Client` already reads `NOXUS_BACKEND_URL` from the
  environment, so passing it explicitly was both a duplication and a
  type-checker error (`str | None` vs `str`). All eight scripts now
  construct the client with a single line.
- **`examples/04_agent.py`** updated to the current `WorkflowTool` SDK
  signature (`workflow_id=...`); the legacy `workflow={...}, name=...,
  description=...` arguments were removed in a recent SDK release.
- **`examples/08_chat.py`** renders `ChatMessage.parts` (the actual SDK
  shape) instead of a non-existent `.content` attribute.
- **`noxuslab --help`** description shortened and an epilog added so the
  top-level help reads cleanly when run without a subcommand.
- **`_load_agent_file`** now returns `Any` for the settings field instead
  of `object`; the call sites (`agents.update` / `agents.create`) accept
  the live `ConversationSettings` instance produced by the file without
  an explicit cast. Removes two pyright errors.

### Fixed
- **`pyright`**: 22 type errors → 0. The drift between the SDK type
  signatures and the example/CLI surface is fully resolved.
- **`tests/test_fmt_portal.py`** uses `# type: ignore[assignment]` on the
  fake handler's `headers` attribute (the real `BaseHTTPRequestHandler`
  declares it as `Message[str, str]`, which we deliberately bypass).

## [0.10.0] — 2026-05-08

### Added
- **`noxuslab/_workflow.py` — the `LocalWorkflow` primitive.** One
  module owns reading a workflow `.py` file, extracting its provenance
  id, and executing it in a sandboxed namespace with the SDK `Client`
  stubbed. Replaces five hand-rolled copies of the same logic in
  `cli.cmd_push`, `cli.cmd_diff --visual`, `cli._load_agent_file`,
  `fmt.py`, and `runner.py`. New callers (replay, eval, future
  features) are now one line each.
- **`noxuslab replay <run-id>`** — re-runs a workflow using the
  inputs captured in a previous trace. Foundation for upcoming eval /
  regression commands; produces a fresh trace that can be diffed
  against the original. Optional `--target` swaps the workflow but
  keeps the inputs (useful for running a refactored local file against
  the same data the server saw).
- **AGENTS.md “Platform Primitives” rule.** Codifies that new features
  must extract or reuse a primitive in `noxuslab/_*.py` rather than
  ship as a one-off helper.

### Changed
- **`noxuslab fmt`** uses `LocalWorkflow` for parsing + provenance
  extraction — net loss of ~50 lines and the duplicated
  `_StubClient`. Behaviour identical.
- **`noxuslab run` / `runner._load_or_push`** uses `LocalWorkflow` and
  `_workflow.is_uuid`. The error message for a missing target file
  changed from `not a UUID and not a file: <x>` to `not found: <x>`
  (still raises `BadFile`).
- **`noxuslab.cli`** drops its private `_UUID` regex and inline
  `_extract_source_id` in favour of `_workflow.check_uuid` /
  `extract_source_id`. Public CLI surface unchanged.

## [0.9.1] — 2026-05-08

### Added
- **`noxuslab check <file>`** — pre-commit / pre-PR review gate.
  Bundles three local checks (dry-run push, diff vs server, last
  local trace summary) into one command. Exit 0 means safe to
  commit/push. The workflow id is auto-extracted from the file's
  provenance header — no UUID needed at the command line.
- **README "review loop"** section documenting the recommended
  pull → run → trace → check → commit → PR → push workflow.

### Changed
- **`noxuslab diff`** now accepts the file alone when it has a
  provenance header (`# generated by noxuslab pull from <id> @ ...`).
  Explicit `noxuslab diff <id> <file>` continues to work.

## [0.9.0] — 2026-05-08

### Removed
- **`Makefile` and `bin/` wrappers** at the repo root. The `noxuslab`
  CLI is now the single, canonical interface — every former `make`
  target maps directly to a `noxuslab` subcommand. See the cheat
  sheet in [README](README.md).
- **`noxuslab init --with-makefile`** flag (and its `Makefile`/`bin/`
  copies). New scaffolds are CLI-only, matching the published
  philosophy.
- **`docs/quickstart.md`, `docs/for-users.md`, `docs/for-builders.md`,
  `docs/philosophy.md`, `docs/publish.md`, `docs/security.md`** —
  collapsed into [README.md](README.md), [docs/cli.md](docs/cli.md),
  [docs/contributing.md](docs/contributing.md), and root
  [SECURITY.md](SECURITY.md). One page per concept, no overlap.

### Changed
- **README** is now ~80 lines and tells one story: install, init, one
  cheat-sheet table, links to deeper docs.
- **`docs/cli.md`** is the canonical command reference (init, doctor,
  pull/push/diff, run/trace/env, list/show, agents, chat/ask, gen,
  watch, fmt, portal, mcp, version) — each command in one place,
  no duplication with the README.
- **`docs/contributing.md`** describes the inner loop in three plain
  commands (`pip install -e ".[dev]"`, `ruff check .`,
  `pytest`) and includes the lock-file regeneration recipe inline.
- **`AGENTS.md`** updated: hard rule is now "`ruff check .` and
  `pytest` must pass"; the workflow snippet uses the CLI directly
  instead of `make`. New rule: "No Docker, no Make."
- **`.pre-commit-config.yaml`** drops the pre-push pytest hook (it
  relied on `sh bin/test`); contributors run `pytest` before pushing
  and CI is the source of truth.
- **`.editorconfig`** drops the `[Makefile]` indent override.

## [0.8.1] — 2026-05-08

### Changed
- **`noxuslab init` is now the canonical new-project path** in the docs.
  The GitHub repo is framed as the source for the CLI/examples rather
  than the default app scaffold for end users.

### Fixed
- **Scaffold README now matches the scaffold mode** — plain `noxuslab
  init` no longer tells users to run `make setup`/`make help` when
  those files were not copied. `--with-makefile` keeps the Make-based
  instructions. The generated README also documents how to upgrade the
  installed CLI later with `pip install --upgrade ...`.

## [0.8.0] — 2026-05-08

### Added
- **`noxuslab run <target> --input k=v`** — execute a workflow and
  stream live events. `<target>` is either a server-side workflow UUID
  or a local Python file (auto-saved before run). Inputs are
  JSON-decoded when possible; prefix a value with `@` to load JSON
  from a file. `--detach` triggers and exits.
- **JSONL trace recorder** (`noxuslab._trace`) — every `run` writes
  one JSONL file under `.noxuslab/traces/<utc>_<run_id>.jsonl`.
  Header + per-event lines + footer; flushed per line so it is
  tail-able from another terminal. Secret-shaped keys (`api_key`,
  `token`, `password`, ...) are redacted before being written.
- **`noxuslab trace [list|show]`** — inspect recorded runs. `list`
  shows newest first with status + elapsed. `show <id>` renders a
  timeline (relative timestamps, node names, status footer). `--json`
  emits the raw JSONL entries.
- **`noxuslab env [list|use]`** — switch between `.env.dev`,
  `.env.staging`, `.env.prod`, etc. The chosen file is copied to
  `.env` (works on Windows without admin); active name recorded in
  `.noxuslab/active-env`.
- **`noxuslab doctor`** — green/red checks for Python version,
  `noxuslab`/`noxus_sdk` install, `NOXUS_API_KEY` resolution, backend
  reachability, trace dir writability, and active env. Exit code 0
  on full pass, 1 on any hard failure.
- New modules: `noxuslab.runner`, `noxuslab._trace`,
  `noxuslab.trace_view`, `noxuslab.envs`, `noxuslab.doctor`.
- Tests: `tests/test_run_trace_env_doctor.py` covers trace I/O and
  redaction, input parsing (`k=v`, JSON, `@file`), env switching,
  doctor pass/fail, runner UUID dispatch, and CLI handler wiring.

## [0.7.1] — 2026-05-08

### Fixed
- **Python 3.10 CI** — `agent_codegen` used `from datetime import UTC`,
  which is 3.11+. Switched to `timezone.utc` to match the rest of the
  codebase.

### Changed
- **CI matrix trimmed** from 9 jobs to 4: ubuntu × {3.10, 3.12},
  macos × 3.12, windows × 3.12. Covers every supported OS plus the
  min/max Python boundary; mid-version (3.11) is dropped because the
  syntax/semantics range is bracketed by 3.10 and 3.12. Add it back if
  a 3.11-only bug appears.
- **Subagents split into dedicated files** under
  [.github/agents/](.github/agents/): `Explore.agent.md` (read-only
  research), `Refactor.agent.md` (mechanical changes), and
  `Release.agent.md` (version bump + tag + push). AGENTS.md now points
  to them with one-line summaries instead of inlining the full
  procedure.

## [0.7.0] — 2026-05-08

### Added
- **`noxuslab agents pull|push|diff|delete`** — full CRUD for Noxus
  agents, mirroring the workflow toolkit:
  - `agents pull <id>` writes a self-contained Python file under
    `agents/NN_<slug>.py` (override with `-o`, `-` for stdout). The
    file carries a provenance header and serialises
    `ConversationSettings` as JSON for diff-friendly round-tripping.
  - `agents push <file>` runs the file with the SDK `Client` stubbed
    (no network), reads `agent_name` / `agent_settings` /
    optional `agent_id`, and calls update or create accordingly.
    `--dry-run` validates without saving.
  - `agents diff <id> <file>` exit 0 if identical, 1 otherwise.
  - `agents delete <id> --yes` (refuses without `--yes` — destructive).
- New module `noxuslab.agent_codegen` with `agent_to_python(agent,
  source_id=...)`.
- Tests: `tests/test_agents.py` covers codegen, round-trip load,
  guard rails (missing `agent_name`/`agent_settings`/path),
  default-path pull, and delete confirmation.

### Changed
- Bare `noxuslab agents` keeps its original meaning (list agents) but
  is now a parser group exposing `list`, `pull`, `push`, `diff`,
  `delete`.

## [0.6.0] — 2026-05-08

### Added
- **`noxuslab fmt <file>...`** — format-in-place for workflow files.
  Same renderer as `pull`, but loads each file with the SDK `Client`
  stubbed (no network), regenerates the canonical Python, and rewrites
  the file. Flags: `--check` (exit 1 if any file would change) and
  `--diff` (preview without writing). The workflow analogue of
  `ruff format`.
- **`noxuslab portal`** — read-only HTML dashboard at
  `http://127.0.0.1:7890`. Lists workflows and agents with one-click
  copy-to-clipboard for ids. Built on the stdlib `http.server`, no
  extra dependency. Refuses to bind on non-loopback hosts. Auto-opens
  the default browser unless `--no-open`.
- Tests: `tests/test_fmt_portal.py` covers fmt idempotence/check/diff
  and portal HTML rendering, handler routing, and loopback rejection.

### Changed
- **AGENTS.md rewritten** as an operating contract for both humans and
  AI assistants. New sections: hard rules, neutral-tone clause in
  style, AI assistants operating procedure (plan → subagents →
  edit → verify → commit → memory hygiene → when stuck).
- Documentation, tests, and changelog scrubbed of motivational
  language and name-dropping. The legacy showcase test module was
  renamed to `tests/test_features.py`.

## [0.5.0] — 2026-05-08

### Added
- **`noxuslab watch <file>`** — hot-push on every save. Polls the
  file's mtime in a stdlib loop (no `watchdog` dep). First push happens
  immediately; subsequent saves push in <1s with a timestamp +
  elapsed-ms confirmation. Ctrl+C to stop.
- **`noxuslab gen "<prompt>"`** — generate a workflow Python file from
  a natural-language description. Wraps a Noxus conversation with a
  strict system prompt, strips markdown fences, writes to
  `examples/NN_<slug>.py` (or `--out`). Output is ready for
  `noxuslab push <file>`.
- **`noxuslab init --interactive`** — first-run wizard. Auto-detects
  TTY; prompts for API key (hidden via `getpass`) and optional backend
  URL; writes `.env` with `chmod 600`. Use `--no-interactive` for
  unattended scaffolding.
- **`noxuslab diff --visual`** — side-by-side Mermaid graphs for
  server vs local workflow. Paste into any Mermaid renderer (GitHub,
  mermaid.live, VS Code) for a visual review. New module
  `noxuslab.graph` with `to_mermaid()` helper.
- **HTTPS audit sinks** — `NOXUSLAB_AUDIT_LOG` now accepts `https://`
  URLs. Slack-style hooks (`hooks.slack.com`) get a `{"text": ...}`
  wrapper; other URLs receive the raw JSON record. Best-effort, 1s
  timeout, silent on failure. File sinks unchanged.
- `noxuslab gen` is added to the audit redaction set (free-form prompts
  never logged).
- Tests: `tests/test_features.py` covers `gen`, `graph`, audit sinks,
  and `watch` boundary conditions. Coverage 71%.

## [0.4.0] — 2026-05-08

### Added
- **`noxuslab mcp serve`** — run noxuslab as an MCP server. Plug into
  Claude Desktop, Cursor, or VS Code Copilot and ask the LLM
  *"list my noxus workflows"*, *"pull workflow abc-123 to a file"*,
  *"diff this file against the server"*, *"ask my agent about X"*.
  Five high-level tools: `list_workflows`, `list_agents`,
  `pull_workflow`, `diff_workflow`, `ask_agent`. All go through the
  same retry / audit / secrets layers as the CLI.
- `noxuslab/mcp.py` module + `tests/test_mcp.py` (4 offline tests).
- `docs/mcp.md` rewritten to compare `noxuslab mcp serve` (5 high-level
  tools, day-to-day) vs `noxus mcp serve` (~39 raw SDK tools, power
  users), with Claude / Cursor / VS Code config snippets.
- `mcp>=1.0` added to `[dev]` extras so tests can import it.

## [0.3.2] — 2026-05-08

### Added
- `SECURITY.md` and `.github/CONTRIBUTING.md` so GitHub auto-surfaces
  the security policy and contributing guide.
- Python 3.11 in the CI matrix (now ubuntu/macos/windows × 3.10/3.11/3.12 = 9 jobs).
- Optional production env vars documented in `.env.example`:
  `NOXUSLAB_SECRETS_CMD`, `NOXUSLAB_AUDIT_LOG`, `NOXUSLAB_AUDIT`,
  `NOXUSLAB_MAX_RETRIES`, `NOXUSLAB_BASE_DELAY`, `NOXUSLAB_MAX_DELAY`.
- Tests for `cmd_diff`, `cmd_show`, `cmd_push --dry-run`,
  `cmd_init --with-makefile`, audit-to-stderr, `time_ms`, and
  version consistency between `pyproject.toml` and `__init__.py`.
  Coverage 73% → **81%**.
- `docs/cli.md` complete reference for `chat`, `ask`, `agents`,
  `diff`, and the `init --with-makefile` flag.

### Changed
- `.env.example` now seeds `NOXUS_API_KEY=your_key_here` (was empty)
  to match the quickstart guide.
- `examples/03_kb.py` sample text replaced with a generic fictional
  company (was internal CTT operational content).
- `docs/security.md`: corrected statement about `noxuslab push` —
  uses `runpy.run_path`, not `exec`.
- `docs/philosophy.md` and `noxuslab/__init__.py` docstring updated
  to list all current CLI commands (was stale "four-command CLI").
- README builder quickstart row now shows `make push FILE=...`.
- `_audit.py` log file open uses `errors="replace"` so encoding edge
  cases degrade gracefully instead of raising.

### Removed
- `NoxusLabError.NotFound` — was defined but never raised anywhere.
- `noxuslab._term.yellow` — was defined but never used outside its
  own test.

### Fixed
- Unknown subcommand no longer prints two error messages — the
  "did you mean" hint exits with code 2 directly, suppressing
  argparse's generic "invalid choice" follow-up.
- Removed duplicate `import difflib` in `cmd_diff`.

## [0.3.1] — 2026-05-08

### Added
- `docs/quickstart.md` — zero-assumption setup guide for non-technical
  users (Windows + Mac). Covers tool install, template setup, API key,
  and when to use `make` vs the `noxuslab` CLI directly.

### Changed
- README: dropped broken PyPI badge; install instructions now use
  `pip install git+https://...@v0.3.1` until the project is registered
  on PyPI.
- `release.yml`: GitHub-release-only (no PyPI step). Removed the
  duplicate `publish.yml` workflow.

## [0.3.0] — 2026-05-08

### Added
- Structured audit log — set `NOXUSLAB_AUDIT_LOG=/path/to/audit.log`
  (or `NOXUSLAB_AUDIT=stderr`) and every CLI invocation emits a JSON
  line with ts, user, host, cmd, rc, duration_ms. Free-form arguments
  to `chat` and `ask` are redacted (count only, never content). Ready
  for SIEM ingestion (Splunk / Datadog / ELK).
- `NOXUSLAB_SECRETS_CMD` — pluggable secret resolver. Set it to a
  shell command (e.g. `aws secretsmanager get-secret-value --query
  SecretString --output text --secret-id ...`) and `noxuslab` will
  fetch the API key on demand. Production deployments need not write
  the key to disk.
- `noxuslab._secrets.resolve_api_key()` — env > .env > command, with
  typed errors. Used by both `cli.py` and `chat.py`.
- `noxuslab diff <workflow_id> <file>` — unified diff between the
  server's current canonical Python and a local file. Exit 0 on
  identical, exit 1 on differences. `make diff ID=... FILE=...` wraps
  it. Useful before `push` to see exactly what would change.
- `requirements.lock` and `requirements-dev.lock` — fully pinned with
  hashes, generated by `pip-compile --generate-hashes`. Use
  `LOCKED=1 sh bin/setup` (or in CI) to install hash-verified versions
  for reproducible builds.
- `bin/lock` and `make lock` — regenerate locks after editing
  dependencies in `pyproject.toml`.
- `noxuslab._net.call()` wrapper around all Noxus API calls: retries
  transient failures (5xx, 429, timeouts) with exponential backoff +
  jitter. Tunable via `NOXUSLAB_MAX_RETRIES`, `NOXUSLAB_BASE_DELAY`,
  `NOXUSLAB_MAX_DELAY` env vars.
- `NetworkError` and `RateLimited` typed exceptions.
- `noxuslab chat [--agent <id>] [--model <name>]` — interactive
  conversation REPL with SSE-streamed responses. `/exit`, `/clear`
  built-ins.
- `noxuslab ask <question> [--agent <id>]` — one-shot, pipe-friendly.
- `noxuslab agents` — list agents in the workspace.
- `noxuslab init --with-makefile` — full project scaffold including
  Makefile, `bin/`, and a `.noxuslab-template-version` marker.
- `make chat`, `make ask`, `make list`, `make agents`, `make new`,
  `make template-update` targets. `make help` is now grouped by
  audience (use / browse / sync / dev).
- `examples/08_chat.py` — programmatic conversation creation.
- `docs/for-users.md` and `docs/for-builders.md` — dual-audience guides.
- `.github/workflows/dependabot-automerge.yml` — auto-approve + squash
  grouped dependabot PRs after CI passes.
- `tests/test_chat.py` — 6 tests covering chat REPL behaviour (mocked).

### Changed
- CI matrix: install from pyproject.toml (not lockfile) so all Python
  versions resolve their own backport deps. Lock stays for local dev
  reproducibility. Fixes 3.10 CI failures.
- CI matrix expanded from 2 jobs (Ubuntu × Py 3.10/3.12) to 6
  (Ubuntu + macOS + Windows × Py 3.10/3.12).
- README: dual-audience quickstart table + chat/ask in the run section.
- AGENTS.md: hard rule that every behaviour change updates CHANGELOG;
  Docker explicitly out of scope.
- Codegen now emits a `# noxuslab: dropped <N> non-renderable config
  key(s): ...` comment instead of silently skipping invalid kwargs.

### Fixed
- Codegen: Python keywords (`if`, `for`, etc.) used as config keys are
  no longer rendered as invalid kwargs (`SyntaxError`). They are
  reported in the dropped-keys comment.

## [0.2.0] — 2026-05-07

### Added
- `noxuslab init <dir>` scaffolds a new project from this template.
- `noxuslab list` and `noxuslab show <id>` for workspace introspection.
- `noxuslab pull -o -` writes generated code to stdout (pipe-friendly).
- `noxuslab pull --force` overwrites existing files.
- `noxuslab push --dry-run` validates without saving.
- Global `--version` / `-V` flag.
- `python -m noxuslab` works as an alternative to the console script.
- "Did you mean" suggestion on unknown subcommand.
- `noxuslab._term` ANSI helper (NO_COLOR-aware, stdlib only).
- `noxuslab.errors` module with typed exceptions.
- Codegen emits provenance header (source id + UTC stamp).
- Codegen output is now deterministic (sorted edges).
- Hypothesis property tests for codegen.
- pytest coverage gate (≥ 70%).

### Changed
- `cmd_push` uses `runpy.run_path` instead of `exec(compile(...))`.
- CI trimmed from 11 jobs to 2 (Ubuntu × Py 3.10/3.12).
- Single source of dependencies in `pyproject.toml`
  (`requirements.txt` and `requirements-dev.txt` removed).
- `SECURITY.md` and `CONTRIBUTING.md` moved under `docs/`.

### Fixed
- Codegen no longer emits invalid Python for non-identifier config keys.

## [0.1.0] — 2026-05-06

### Added
- Initial `noxuslab` package: `codegen` and `cli` (pull / push / version).
- Examples 01–07 covering build, run, KB, agent, async, introspect, pull demo.
- CI, pre-commit, ruff strict, pyright config.

[Unreleased]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.16.3...HEAD
[0.17.0]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.16.3...v0.17.0
[0.16.3]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.16.2...v0.16.3
[0.16.2]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.16.1...v0.16.2
[0.16.1]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.16.0...v0.16.1
[0.16.0]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.15.1...v0.16.0
[0.15.1]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.15.0...v0.15.1
[0.8.1]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.3.2...v0.4.0
[0.3.2]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/AdvanceWorks/noxus-lab/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/AdvanceWorks/noxus-lab/releases/tag/v0.1.0
