"""Tests for the canvas layout helpers and the small workflow utilities."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from noxuslab import llm_node_code, mk
from noxuslab.canvas import (
    AMBER,
    BLUE,
    COL_W,
    GREY,
    ROW_H,
    STICKY_Y,
    add_sticky,
    place,
)


# ---------------------------------------------------------------------------
# canvas.place
# ---------------------------------------------------------------------------
def test_place_sets_display_from_palette() -> None:
    palette = {"input": (0, BLUE), "code": (1, GREY), "llm": (2, AMBER)}
    node: Any = SimpleNamespace()

    place(node, palette, "llm", row=3)

    assert node.display == {
        "position": {"x": 2 * COL_W, "y": 3 * ROW_H},
        "color": AMBER,
        "stage": "llm",
    }


def test_place_returns_node() -> None:
    palette = {"input": (0, BLUE)}
    node: Any = SimpleNamespace()
    assert place(node, palette, "input") is node


def test_place_unknown_stage_raises() -> None:
    palette = {"input": (0, BLUE)}
    with pytest.raises(KeyError):
        place(SimpleNamespace(), palette, "nope")


def test_place_overrides_dimensions() -> None:
    palette = {"x": (4, GREY)}
    node: Any = SimpleNamespace()
    place(node, palette, "x", row=2, col_w=100, row_h=50)
    assert node.display["position"] == {"x": 400, "y": 100}


# ---------------------------------------------------------------------------
# canvas.add_sticky
# ---------------------------------------------------------------------------
class _FakeNode:
    """Stand-in for ``WorkflowDefinition.node(...)``'s return value."""

    def __init__(self, type_name: str) -> None:
        self.type_name = type_name
        self.node_config: dict = {}
        self.name = "Sticky Note"
        self.display: dict = {}

    def config(self, **kwargs: Any) -> _FakeNode:
        self.node_config.update(kwargs)
        return self


class _FakeWorkflow:
    def __init__(self) -> None:
        self.created: list[_FakeNode] = []

    def node(self, type_name: str) -> _FakeNode:
        n = _FakeNode(type_name)
        self.created.append(n)
        return n


def test_add_sticky_creates_stickynotenode() -> None:
    wf = _FakeWorkflow()
    palette = {"classify": (3, AMBER)}

    note = add_sticky(wf, palette, "classify", "Classify", "LLM call body")

    assert note.type_name == "StickyNoteNode"
    assert note.node_config["color"] == AMBER
    assert "CLASSIFY" in note.node_config["text"]
    assert "LLM call body" in note.node_config["text"]
    assert note.name == "Classify"
    assert note.display["position"] == {"x": 3 * COL_W, "y": STICKY_Y}
    assert note.display["size"] == {"width": 380, "height": 260}
    assert note.display["stage"] == "legend:classify"


# ---------------------------------------------------------------------------
# helpers.workflow.mk
# ---------------------------------------------------------------------------
def test_mk_deep_copies_connector_config() -> None:
    shared = {
        "inputs": [
            {
                "name": "x",
                "type": "variable_connector",
                "keys": ["a"],
                "type_definitions": {"a": 1},
            },
        ],
        "outputs": [
            {"name": "y", "type": "value_connector"},
        ],
    }
    node: Any = SimpleNamespace(connector_config=shared)

    out = mk(node)

    # Returned and mutated in place
    assert out is node
    # Deep-copied: mutating the new config must not touch the original
    assert node.connector_config is not shared
    # Variable connector reset
    assert node.connector_config["inputs"][0]["keys"] == []
    assert node.connector_config["inputs"][0]["type_definitions"] == {}
    # Non-variable connector untouched
    assert node.connector_config["outputs"][0] == {"name": "y", "type": "value_connector"}
    # Original is intact
    assert shared["inputs"][0]["keys"] == ["a"]


def test_mk_handles_variable_type_size_connector() -> None:
    node: Any = SimpleNamespace(
        connector_config={
            "inputs": [
                {
                    "name": "x",
                    "type": "variable_type_size_connector",
                    "keys": ["a"],
                    "type_definitions": {"a": 1},
                },
            ],
        },
    )
    mk(node)
    assert node.connector_config["inputs"][0]["keys"] == []


# ---------------------------------------------------------------------------
# codegen.llm_node_code
# ---------------------------------------------------------------------------
def test_llm_node_code_substitutes_and_calls_openai(monkeypatch: pytest.MonkeyPatch) -> None:
    src = llm_node_code("Hello ((name))", model="gpt-4o-mini", temperature=0.2)

    # The generated source must compile and expose ``main``.
    ns: dict[str, Any] = {}
    captured: dict[str, Any] = {}

    class _FakeCompletions:
        def create(self, **kwargs: Any) -> Any:
            captured.update(kwargs)
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="hi LUIS"))],
            )

    class _FakeChat:
        completions = _FakeCompletions()

    class _FakeOpenAI:
        def __init__(self, *, api_key: str) -> None:
            captured["api_key"] = api_key
            self.chat = _FakeChat()

    # Patch the import inside the exec'd snippet.
    import sys

    fake_module = SimpleNamespace(OpenAI=_FakeOpenAI)
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    exec(compile(src, "<llm_node_code>", "exec"), ns)
    out = ns["main"]({"name": "LUIS", "openai_key": "sk-test"})

    assert out == {"text_output": "hi LUIS"}
    assert captured["api_key"] == "sk-test"
    assert captured["model"] == "gpt-4o-mini"
    assert captured["temperature"] == 0.2
    assert captured["messages"] == [{"role": "user", "content": "Hello LUIS"}]


def test_llm_node_code_missing_placeholder_renders_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    src = llm_node_code("Hi ((missing))")
    ns: dict[str, Any] = {}
    captured: dict[str, Any] = {}

    class _Stub:
        def __init__(self, *, api_key: str) -> None:
            self.chat = SimpleNamespace(
                completions=SimpleNamespace(
                    create=lambda **kw: (
                        captured.update(kw)
                        or SimpleNamespace(
                            choices=[SimpleNamespace(message=SimpleNamespace(content=""))]
                        )
                    ),
                ),
            )

    import sys

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=_Stub))
    exec(compile(src, "<llm_node_code>", "exec"), ns)
    ns["main"]({"openai_key": "sk-x"})

    # ``((missing))`` is substituted with the empty string.
    assert captured["messages"][0]["content"] == "Hi "
