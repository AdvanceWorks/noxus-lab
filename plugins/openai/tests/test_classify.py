"""Offline tests for OpenAIClassify."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from noxus_plugin_openai import OpenAIClassify, OpenAIPlugin
from noxus_plugin_openai.nodes.classify import OpenAIClassifyConfiguration


def _fake_openai_module(reply: str) -> SimpleNamespace:
    def make_client(api_key: str) -> SimpleNamespace:
        def create(**_kwargs) -> SimpleNamespace:
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=reply))]
            )

        return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))

    return SimpleNamespace(OpenAI=make_client)


class FakeContext:
    def __init__(self, credentials: dict[str, str]) -> None:
        self._credentials = credentials

    def get_integration_credentials(self, key: str) -> dict[str, str]:
        assert key == "noxus_plugin_openai"
        return self._credentials


def _make_node(fallback: str = "") -> OpenAIClassify:
    return OpenAIClassify(OpenAIClassifyConfiguration(model="gpt-4o", fallback_label=fallback))


def test_plugin_exposes_classify_node() -> None:
    plugin = OpenAIPlugin()
    assert OpenAIClassify in plugin.nodes()


def test_node_metadata() -> None:
    assert OpenAIClassify.node_name == "OpenAIClassify"
    assert OpenAIClassify.integrations == {"noxus_plugin_openai": ["all"]}
    input_names = {c.name for c in OpenAIClassify.inputs}
    output_names = {c.name for c in OpenAIClassify.outputs}
    assert input_names == {"text", "labels"}
    assert output_names == {"label", "raw"}


@pytest.mark.asyncio
async def test_exact_label_match(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "openai", _fake_openai_module("Falecimento"))
    node = _make_node()
    ctx = FakeContext({"api_key": "sk-test"})

    out = await node.call(
        ctx,
        text="O cliente faleceu na semana passada.",
        labels="Falecimento\nMorada\nPagamentos",
    )

    assert out["label"] == "Falecimento"
    assert out["raw"] == "Falecimento"


@pytest.mark.asyncio
async def test_case_insensitive_snap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "openai", _fake_openai_module("falecimento\n"))
    node = _make_node()
    ctx = FakeContext({"api_key": "sk-test"})

    out = await node.call(ctx, text="x", labels="Falecimento\nMorada")

    assert out["label"] == "Falecimento"


@pytest.mark.asyncio
async def test_substring_snap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "openai", _fake_openai_module("pagamento"))
    node = _make_node()
    ctx = FakeContext({"api_key": "sk-test"})

    out = await node.call(ctx, text="x", labels="Pagamentos\nFalecimento")

    assert out["label"] == "Pagamentos"


@pytest.mark.asyncio
async def test_unknown_reply_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "openai", _fake_openai_module("xyz"))
    node = _make_node(fallback="Outros")
    ctx = FakeContext({"api_key": "sk-test"})

    out = await node.call(ctx, text="x", labels="Falecimento\nMorada")

    assert out["label"] == "Outros"
    assert out["raw"] == "xyz"


@pytest.mark.asyncio
async def test_empty_labels_returns_error() -> None:
    node = _make_node()
    ctx = FakeContext({"api_key": "sk-test"})

    out = await node.call(ctx, text="x", labels="")

    assert out["label"] == ""
    assert "empty labels" in out["error"]


@pytest.mark.asyncio
async def test_missing_api_key_returns_error() -> None:
    node = _make_node()
    ctx = FakeContext({})

    out = await node.call(ctx, text="x", labels="A\nB")

    assert out["label"] == ""
    assert "missing api_key" in out["error"]
