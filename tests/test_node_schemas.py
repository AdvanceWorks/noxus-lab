"""Tests for `noxuslab.testing.read_node_schemas`."""

from __future__ import annotations

import textwrap

import pytest

from noxuslab.testing import read_node_schemas


def _t(body: str) -> str:
    return textwrap.dedent(body)


def test_extracts_well_formed_schemas() -> None:
    tpl = _t(
        """
        INPUT_SCHEMA = ("a", "b")
        OUTPUT_SCHEMA = ("out",)
        def main(inputs):
            return {"out": inputs["a"] + inputs["b"]}
        """
    )
    inp, out = read_node_schemas(tpl)
    assert inp == ("a", "b")
    assert out == ("out",)


def test_missing_input_schema() -> None:
    tpl = _t("OUTPUT_SCHEMA = ('x',)\n\ndef main(inputs):\n    return {}\n")
    with pytest.raises(ValueError, match="INPUT_SCHEMA"):
        read_node_schemas(tpl)


def test_missing_output_schema() -> None:
    tpl = _t("INPUT_SCHEMA = ('x',)\n\ndef main(inputs):\n    return {}\n")
    with pytest.raises(ValueError, match="OUTPUT_SCHEMA"):
        read_node_schemas(tpl)


def test_wrong_type_raises() -> None:
    tpl = _t("INPUT_SCHEMA = ['x']\nOUTPUT_SCHEMA = ('y',)\ndef main(inputs):\n    return {}\n")
    with pytest.raises(TypeError, match="tuple of non-empty strings"):
        read_node_schemas(tpl)


def test_empty_string_key_raises() -> None:
    tpl = _t("INPUT_SCHEMA = ('',)\nOUTPUT_SCHEMA = ('y',)\ndef main(inputs):\n    return {}\n")
    with pytest.raises(TypeError, match="non-empty strings"):
        read_node_schemas(tpl)


def test_duplicate_keys_raise() -> None:
    tpl = _t(
        "INPUT_SCHEMA = ('a', 'a')\nOUTPUT_SCHEMA = ('y',)\ndef main(inputs):\n    return {}\n"
    )
    with pytest.raises(ValueError, match="duplicate"):
        read_node_schemas(tpl)
