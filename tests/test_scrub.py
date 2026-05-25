"""Tests for ``noxuslab.scrub`` — the runtime PII scrubber."""

from __future__ import annotations

from noxuslab.scrub import PATTERN_SOURCES, scrub_pii


def test_pattern_sources_shape() -> None:
    """Each entry is (label, regex_source); labels are unique uppercase tags."""
    labels = [label for label, _ in PATTERN_SOURCES]
    assert len(labels) == len(set(labels)), "duplicate label"
    for label, src in PATTERN_SOURCES:
        assert label and label.isupper(), label
        assert isinstance(src, str) and src, label


def test_scrub_pii_replaces_each_pattern() -> None:
    text = (
        "iban PT50123456789012345678901 "
        "niss 12345678901 "
        "email a.b+c@gmail.com "
        "tel +351 912345678 "
        "ben 1234567/89 "
        "nif 234567890"
    )
    out = scrub_pii(text)
    for label, _ in PATTERN_SOURCES:
        assert f"[{label}]" in out, f"missing placeholder for {label}: {out!r}"
    assert "PT50" not in out
    assert "gmail.com" not in out
    assert "234567890" not in out


def test_scrub_pii_is_idempotent() -> None:
    text = "PT50123456789012345678901 a.b@gmail.com 234567890"
    once = scrub_pii(text)
    twice = scrub_pii(once)
    assert once == twice
    # Once scrubbed, no PT50 / @ / 9-digit-NIF survives.
    assert "PT50" not in once
    assert "@gmail" not in once
    assert "234567890" not in once


def test_scrub_pii_skips_example_invalid() -> None:
    """The dev-time scrubber writes ``user-<hash>@example.invalid``;
    those must not be re-scrubbed (it would change every CI run)."""
    text = "user-abc123@example.invalid wrote in"
    assert scrub_pii(text) == text


def test_scrub_pii_placeholder_override() -> None:
    out = scrub_pii("nif 234567890", placeholders={"NIF": "<redacted>"})
    assert out == "nif <redacted>"


def test_niss_does_not_collide_with_nif() -> None:
    """11-digit NISS must take precedence over the 9-digit NIF regex
    or we'd silently truncate a NISS to its first 9 digits."""
    out = scrub_pii("niss 12345678901")
    assert out == "niss [NISS]"
    assert "[NIF]" not in out


def test_scrub_pii_returns_string_unchanged_when_clean() -> None:
    text = "Boa tarde, gostaria de saber mais informacao."
    assert scrub_pii(text) == text
