"""Deterministic few-shot example picker for classifier code-nodes.

Two pieces:

- ``FewShotExample(text, label)`` — one labelled exemplar shown to a
  classifier as a prior turn. Frozen so it composes safely into the
  embedded tuple-of-pairs that classifier code-node templates inline.

- ``pick_examples(pool, *, seed, k)`` — deterministically picks up to
  ``k`` items from ``pool`` using an FNV-1a-derived score per index.
  Same ``(pool, seed, k)`` always returns the same subset in the same
  order. Pure stdlib so it runs unchanged in the Noxus sandbox.

Why FNV-1a and not ``hash()`` / ``random.Random(seed)``:

- Python's builtin ``hash()`` is salted per interpreter — replays
  across processes would draw different examples.
- ``random.Random`` is fine but the sandbox already pays for stdlib
  imports; FNV-1a in ~10 lines keeps the embedded template smaller.

Pool curation lives in the consumer repo — this module is the
mechanism only. See ``ws/gbe/few_shot.py`` in noxus-ctt for an
example of a registry keyed by ``LabelSet.name``.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["FewShotExample", "pick_examples"]


@dataclass(frozen=True)
class FewShotExample:
    """One labelled exemplar shown to the classifier as a prior turn."""

    text: str
    label: str


# FNV-1a 64-bit constants. Public, well-known, fast in pure Python.
_FNV_OFFSET = 0xCBF29CE484222325
_FNV_PRIME = 0x100000001B3
_MASK_64 = 0xFFFFFFFFFFFFFFFF


def _fnv1a_64(s: str) -> int:
    """Deterministic 64-bit FNV-1a over the UTF-8 bytes of ``s``."""
    h = _FNV_OFFSET
    for byte in s.encode("utf-8"):
        h ^= byte
        h = (h * _FNV_PRIME) & _MASK_64
    return h


def pick_examples(
    pool: tuple[FewShotExample, ...],
    *,
    seed: str,
    k: int = 3,
) -> tuple[FewShotExample, ...]:
    """Deterministically pick up to ``k`` examples from ``pool``.

    The pick is stable: the same ``(pool, seed, k)`` triple always
    returns the same subset in the same order. The score per index
    is ``seed_hash XOR index_hash``, so the order rotates with the
    seed too (we are not just sub-sampling — we also shuffle).

    When ``k >= len(pool)`` the full pool is returned (still ordered
    by the same hash so the prompt order rotates).

    Args:
        pool: candidates. Empty pool returns ``()``.
        seed: per-call entropy. Use a stable ticket-derived string
            so replays draw the same examples.
        k: max examples to return. ``k <= 0`` returns ``()``.

    Returns:
        A tuple of selected examples, length ``min(k, len(pool))``.
    """
    if not pool or k <= 0:
        return ()
    seed_h = _fnv1a_64(seed)
    scored = sorted(
        range(len(pool)),
        key=lambda i: (seed_h ^ _fnv1a_64(str(i))) & _MASK_64,
    )
    chosen = scored[: min(k, len(pool))]
    return tuple(pool[i] for i in chosen)
