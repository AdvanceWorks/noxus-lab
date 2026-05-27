"""Offline tests for noxus-plugin-openai.

These tests never call the real OpenAI API. The OpenAIChat node's
``call`` method is awaited against a fake ``RemoteExecutionContext``
and a stubbed ``openai.OpenAI`` client.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from noxus_plugin_openai import OpenAIChat, OpenAIIntegration, OpenAIPlugin
from noxus_plugin_openai.nodes.chat import OpenAIChatConfiguration


def _fake_openai_module(reply: str) -> SimpleNamespace:
    """Build a SimpleNamespace shaped like ``openai`` with a stubbed
    ``OpenAI`` constructor that records the call and returns ``reply``."""

    def make_client(api_key: str) -> SimpleNamespace:
        def create(*, model: str, temperature: float, messages: list[dict]) -> SimpleNamespace:
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(message=SimpleNamespace(content=reply)),
                ]
            )

        return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))

    return SimpleNamespace(OpenAI=make_client)


class FakeContext:
    """Minimal stand-in for ``RemoteExecutionContext``."""

    def __init__(self, credentials: dict[str, str]) -> None:
        self._credentials = credentials

    def get_integration_credentials(self, key: str) -> dict[str, str]:
        assert key == "noxus_plugin_openai"
        return self._credentials


def test_plugin_metadata() -> None:
    plugin = OpenAIPlugin()
    assert plugin.name == "noxus_plugin_openai"
    assert plugin.version == "0.1.0"
    assert OpenAIChat in plugin.nodes()
    assert OpenAIIntegration in plugin.integrations()


def test_integration_key_matches_plugin_name() -> None:
    assert OpenAIIntegration.key == "noxus_plugin_openai"


def test_node_declares_integration_binding() -> None:
    assert OpenAIChat.integrations == {"noxus_plugin_openai": ["all"]}
    assert OpenAIChat.node_name == "OpenAIChat"


def _make_node() -> OpenAIChat:
    """Instantiate OpenAIChat with default configuration values."""
    config = OpenAIChatConfiguration(model="gpt-4o", temperature="0.0")
    return OpenAIChat(config)


@pytest.mark.asyncio
async def test_call_returns_text(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "openai", _fake_openai_module("hello world"))
    node = _make_node()
    ctx = FakeContext({"api_key": "sk-test"})

    out = await node.call(ctx, prompt="hi", system="")  # type: ignore[arg-type]

    assert out == {"text": "hello world"}


@pytest.mark.asyncio
async def test_call_missing_api_key_returns_error() -> None:
    node = _make_node()
    ctx = FakeContext({})  # no api_key

    out = await node.call(ctx, prompt="hi")  # type: ignore[arg-type]

    assert out["text"] == ""
    assert "missing api_key" in out["error"]
