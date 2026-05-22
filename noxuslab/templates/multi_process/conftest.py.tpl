"""Top-level pytest fixtures shared by every test in this repo.

The single fixture exposed here is `fake_azure_client` — a factory that
returns an object shaped like `openai.AzureOpenAI` and always replies
with one fixed (label, probability) pair. The real implementation
lives in `noxuslab.testing` so the same helper backs every repo
scaffolded by `noxuslab init --multi-process`.

Per-workspace and per-process tests pick this up automatically because
pytest walks up from the test file looking for `conftest.py`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import noxuslab
import pytest
from noxuslab.testing import make_fake_azure_client

# Fail fast when the installed `noxuslab` is outside the supported
# minor range. Catches the case where someone forgot to `pip install
# -e .[dev]` after a dependency bump, or pulled a newer preview.
# Edit on every noxuslab bump in this repo.
_MIN, _MAX_EXCLUSIVE = ({noxuslab_min_tuple}), ({noxuslab_max_tuple})


def _parse(v: str) -> tuple[int, int, int]:
    parts = v.split("+", 1)[0].split(".")[:3]
    return tuple(int(p) for p in parts) + (0,) * (3 - len(parts))  # type: ignore[return-value]


_have = _parse(noxuslab.__version__)
if not (_MIN <= _have < _MAX_EXCLUSIVE):
    raise RuntimeError(
        f"noxuslab {{noxuslab.__version__}} is outside the supported range "
        f">={{'.'.join(map(str, _MIN))}},<{{'.'.join(map(str, _MAX_EXCLUSIVE))}}. "
        f"Run `pip install -e .[dev]` to resync."
    )


@pytest.fixture
def fake_azure_client() -> Callable[[str, float], Any]:
    """Factory fixture: `fake_azure_client("vacation", 0.95)` -> fake Azure client."""
    return make_fake_azure_client
