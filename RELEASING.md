# Releasing `noxuslab`

This document is the contract for shipping a new version of `noxuslab`
to PyPI. It has two halves: a one-time setup that a maintainer with
PyPI admin rights performs once, and a per-release runbook that any
maintainer can follow afterwards.

`noxuslab` releases use **PyPI Trusted Publishing**: GitHub Actions
exchanges a short-lived OIDC token for a one-shot PyPI credential at
publish time, so there is no long-lived API token stored in this
repository or in GitHub Secrets. Each artifact ships with PEP 740
[Sigstore](https://docs.sigstore.dev/) attestations, which PyPI binds
to the exact workflow run and commit that produced it.

## One-time setup (do this once, ever)

These three steps are linked. Do them in order.

### 1. Register the project name on PyPI

The very first release has to come from a manual upload, because PyPI
will not let a Trusted Publisher create a project from nothing. The
simplest path:

1. Tag and push a release candidate locally:

       git tag v0.15.0
       git push --tags

2. Build the artifacts:

       pip install build twine
       python -m build
       twine check dist/*

3. Upload **once** via an account with project-create rights:

       twine upload dist/*

   Use a temporary PyPI API token; revoke it immediately after.

PyPI now has a project at <https://pypi.org/project/noxuslab/>.

### 2. Configure the Trusted Publisher on PyPI

Go to <https://pypi.org/manage/project/noxuslab/settings/publishing/>
and add a **Trusted Publisher** with:

| Field              | Value                          |
| ------------------ | ------------------------------ |
| Publisher          | GitHub                         |
| Organization       | `AdvanceWorks`                 |
| Repository         | `noxus-lab`                    |
| Workflow filename  | `release.yml`                  |
| Environment        | `pypi`                         |

Save. From this point on, the publish job in `release.yml` is
authorized to push new versions; no API token is required, no
secrets in the repo.

### 3. Create the `pypi` GitHub Environment

In the GitHub repo: **Settings → Environments → New environment →
`pypi`**. Recommended protections:

- **Required reviewers**: at least one maintainer.
- **Deployment branches**: limit to tags matching `v*.*.*`.

This gives a human gate before each PyPI publish and a clear audit
trail in the Environments timeline.

## Per-release runbook

For every subsequent release:

1. Decide the new version (SemVer). Bump it in **two** places:

       pyproject.toml          # project.version
       noxuslab/__init__.py    # __version__

   The DX test `tests/test_dx.py::test_version_consistent_across_sources`
   enforces parity.

2. Move the changes from `## [Unreleased]` in `CHANGELOG.md` into a
   new dated section:

       ## [0.16.0] - YYYY-MM-DD

3. Commit (Conventional Commits) on `main`:

       git commit -am "chore(release): 0.16.0"

4. Tag and push:

       git tag v0.16.0
       git push origin main --tags

5. Watch the `release` workflow in GitHub Actions. It will:

   1. Build sdist + wheel and run `twine check`.
   2. Create a GitHub Release with the artifacts attached.
   3. Wait for `pypi` environment approval.
   4. Upload to PyPI via Trusted Publishing, with Sigstore
      attestations.

6. Verify:

       pip install --upgrade noxuslab
       noxuslab version            # should print 0.16.0

   The PyPI page should show the new version and an attestations
   badge.

## Rollback

PyPI versions are **immutable**: a published version can be yanked
but never re-uploaded with different contents. If a release ships a
bug, do not try to patch the same number; bump the patch component
(`0.16.0` → `0.16.1`) and release again.

To yank a broken release (it will keep installing only via exact
pin, never as a free dependency resolution):

    pypi.org → project → Manage → Releases → Yank

## After the first PyPI publish: downstream swap

Downstream repos (e.g. `noxus-ctt`) currently pin via:

    noxuslab @ git+https://github.com/AdvanceWorks/noxus-lab.git@v0.15.0

Once the first PyPI release is live, swap each downstream pin to a
SemVer range in a single commit:

    noxuslab>=0.15,<0.16

Do not mix the two forms (range + git+https) in the same
`dependencies` table — pip will resolve one and silently shadow the
other.
