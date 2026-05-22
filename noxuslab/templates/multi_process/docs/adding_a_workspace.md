# Adding a new workspace (= a new process)

Each workspace is one folder under [ws/](../ws/). Folder names must be
plain Python identifiers (`hr_requests`, not `01_hr_requests`) so that
`ws.<workspace>.classifier` is a valid import path.

## the recipe

1. **Scaffold or copy:**

       # via the CLI (recommended)
       noxuslab init --multi-process --workspace <new_name> .

       # or copy an existing workspace as a starting point
       cp -r ws/<existing_workspace> ws/<new_name>

2. **Edit `ws/<new_name>/README.md`:** record the process context, the
   label set, the open questions, and how a new contributor runs it
   locally. This is the entry point for anyone new to the process.

3. **Edit `ws/<new_name>/labels.py`:** replace `LABELS`,
   `REVIEW_LABELS`, and `SYSTEM_PROMPT`. Pick labels whose first
   token is unique so the model's first-token logprob is a clean
   confidence signal.

4. **Replace `ws/<new_name>/test_fixtures/`:** one `.txt` file per
   actionable label, filename = expected label. The test
   `test_test_fixtures_cover_every_actionable_label` will fail if you
   forget any.

5. **Edit `ws/<new_name>/classifier.py`:** update the imports to
   `ws.<new_name>.labels` and the default `deployment` / `threshold`.
   The actual call to Azure OpenAI lives in `noxuslab.classify` —
   never duplicate it.

6. **Edit `ws/<new_name>/workflows/*.py`:** name the workflow on the
   Noxus side with this workspace's `PREFIX` (set in step 9). Adjust
   the prompt for any in-platform `TextGenerationNode`. Add more
   workflow files as the process grows; one file = one workflow.

7. **Add agents under `ws/<new_name>/agents/`** as needed. One file
   per agent. Naming convention: `<prefix>-<role>` on the platform.

8. **Drop policy / spec documents under `ws/<new_name>/knowledge/`**
   so the knowledge bases are version-controlled.

9. **Wire the workspace into the registry:** add it to
   [ws/__init__.py](../ws/__init__.py):

       REGISTRY["<new_name>"] = ("workflow_a", "workflow_b", ...)
       PREFIX["<new_name>"]   = "<your-prefix>"

   Everything else (the Makefile, `bin/dev.py`, `bin/deploy.py`)
   reads from there.

10. **Add the per-workspace API key** in
    [.env.example](../.env.example):

        NOXUS_API_KEY_<NEW_NAME>=...

    Plus the same key (with the real value) in `.env.staging` and
    `.env.prod`.

11. **Add a row** for the new workspace in
    [README.md](../README.md) and [AGENTS.md](../AGENTS.md).

12. **Run the test suite:**

        make test

    New modules ship with at least one offline test. Coverage gate
    is 70%.

## what NOT to do

- Do not import one workspace from another. Workspaces are
  independent. If they share logic, promote it to `noxuslab`
  upstream and bump the dependency in [pyproject.toml](../pyproject.toml).
- Do not put live Azure / Noxus credentials in tests. The
  `fake_azure_client` fixture from the top-level
  [conftest.py](../conftest.py) is the convention.
- Do not skip the local `README.md` — it is the only place a
  workspace's context, label set, and open questions are recorded.
- Do not rename the workflow's `name=...` on the platform once it
  is live: `noxuslab.push_workflow` matches by name, so a rename
  creates a duplicate. Folder names and platform names are decoupled
  on purpose — see `PREFIX` in [ws/__init__.py](../ws/__init__.py).
