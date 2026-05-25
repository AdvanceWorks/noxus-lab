"""PII scrubber for LLM-bound text in PT-PT workflows.

Promoted from noxus-ctt's ``ws.gbe.pii`` so any downstream
workspace can scrub before letting a ticket leave the sandbox in
a prompt. Two pieces:

- :data:`PATTERN_SOURCES` — ordered tuple of ``(label, regex_source)``
  pairs. ``regex_source`` is the raw Python ``re`` string so a
  sandboxed code-node can embed and ``re.compile`` it without
  importing anything from the SDK at runtime.
- :func:`scrub_pii` — replace each match with ``f"[{label}]"`` (or a
  per-label override).

The patterns target PT-PT identifiers (IBAN PT50, NISS, NIF,
``+351`` mobile numbers, ``ddddddd/dd`` beneficiary numbers) plus a
generic email regex that skips ``example.invalid`` so previously-
scrubbed fixtures are a fixed point.

This is the **runtime / LLM-bound** scrubber: the replacement is a
short opaque tag (``[EMAIL]``, ``[IBAN]`` …) because the LLM does
not need to tell two real identifiers apart, it only needs the
identifiers gone. A separate dev-time scrubber that produces
deterministic hashed fakes for the committed test corpus lives in
the consumer repo (see noxus-ctt's ``bin/scrub-fixtures.py``).

Pattern order matters: NISS (11 digits) is matched before NIF
(9 digits) so an 11-digit NISS isn't truncated into a NIF.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

__all__ = ["PATTERN_SOURCES", "scrub_pii"]


PATTERN_SOURCES: tuple[tuple[str, str], ...] = (
    ("IBAN", r"\bPT50\d{21}\b"),
    ("NISS", r"(?<!\d)[12]\d{10}(?!\d)"),
    (
        "EMAIL",
        r"[\w.+-]+@(?!example\.invalid)[\w][\w.-]*\.[A-Za-z]{2,}",
    ),
    ("PHONE", r"(?<!\d)(?:\+351\s?)?9\d{8}(?!\d)"),
    ("BENEFICIARIO", r"(?<!\d)\d{7}/\d{2}(?!\d)"),
    ("NIF", r"(?<!\d)[1-9]\d{8}(?!\d)"),
)


_COMPILED: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (label, re.compile(src)) for label, src in PATTERN_SOURCES
)


def scrub_pii(text: str, *, placeholders: Mapping[str, str] | None = None) -> str:
    """Return ``text`` with every recognised PII pattern replaced.

    Replacement is ``f"[{label}]"`` by default; pass ``placeholders``
    to override per label (used by tests and by consumers who want
    different tag styles).
    """
    out = text
    for label, rx in _COMPILED:
        repl = (placeholders or {}).get(label, f"[{label}]")
        out = rx.sub(repl, out)
    return out
