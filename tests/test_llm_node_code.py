"""Tests for `noxuslab.codegen.llm_node_code` (offline)."""

import pytest

from noxuslab.codegen import llm_node_code


def test_default_openai_branch_compiles():
    code = llm_node_code("Hello ((name))", model="gpt-4o", temperature=0.2)
    compile(code, "<gen>", "exec")
    assert "from openai import OpenAI" in code
    assert "from openai import AzureOpenAI" not in code
    assert 'MODEL = "gpt-4o"' in code or "MODEL = 'gpt-4o'" in code
    assert "TEMPERATURE = 0.2" in code
    assert 'inputs["openai_key"]' in code
    # OpenAI branch keeps the legacy `temperature=` send.
    assert "temperature=TEMPERATURE" in code
    # OpenAI branch must not leak the Azure-only knobs.
    assert "max_completion_tokens" not in code
    assert "AzureOpenAI" not in code


def test_azure_branch_compiles():
    code = llm_node_code(
        "Reply ((q))",
        model="gpt-5.4-mini",
        azure=True,
        azure_endpoint="https://example.openai.azure.com/",
        azure_api_version="2024-12-01-preview",
        max_completion_tokens=128,
    )
    compile(code, "<gen>", "exec")
    assert "from openai import AzureOpenAI" in code
    assert "from openai import OpenAI" not in code
    assert "DEPLOYMENT = 'gpt-5.4-mini'" in code
    assert "ENDPOINT = 'https://example.openai.azure.com/'" in code
    assert "API_VERSION = '2024-12-01-preview'" in code
    assert "MAX_COMPLETION_TOKENS = 128" in code
    assert 'inputs["azure_key"]' in code
    # gpt-5/o-series reject `temperature=` overrides — must not be sent.
    assert "temperature" not in code.lower()
    # gpt-5/o-series require `max_completion_tokens`, not `max_tokens`.
    assert "max_completion_tokens=MAX_COMPLETION_TOKENS" in code
    assert "max_tokens=" not in code


def test_azure_requires_endpoint():
    with pytest.raises(ValueError, match="azure_endpoint required"):
        llm_node_code("x", azure=True)


def test_azure_branch_substitutes_placeholders():
    """Exec the generated module and call `main` with a fake AzureOpenAI."""
    code = llm_node_code(
        "Hello ((name))",
        model="gpt-5.4-mini",
        azure=True,
        azure_endpoint="https://example.openai.azure.com/",
    )
    ns: dict = {}
    exec(code, ns)

    captured: dict = {}

    class _Msg:
        content = "ok"

    class _Choice:
        message = _Msg()

    class _Resp:
        choices = [_Choice()]

    class _Completions:
        def create(self, **kw):
            captured.update(kw)
            return _Resp()

    class _Chat:
        completions = _Completions()

    class _FakeAzure:
        def __init__(self, **kw):
            captured["client_init"] = kw

        chat = _Chat()

    ns["AzureOpenAI"] = _FakeAzure
    out = ns["main"]({"name": "world", "azure_key": "k-1"})

    assert out == {"text_output": "ok"}
    assert "Hello world" in captured["messages"][0]["content"]
    assert captured["model"] == "gpt-5.4-mini"
    assert captured["max_completion_tokens"] == 4096
    assert "temperature" not in captured
    assert captured["client_init"]["api_key"] == "k-1"
    assert captured["client_init"]["azure_endpoint"] == "https://example.openai.azure.com/"
