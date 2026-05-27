"""OpenAIChat node — wraps openai.chat.completions.create."""

from noxus_sdk.ncl import ConfigText, Parameter
from noxus_sdk.nodes import (
    BaseNode,
    Connector,
    DataType,
    NodeCategory,
    NodeConfiguration,
    TypeDefinition,
)
from noxus_sdk.plugins import RemoteExecutionContext


class OpenAIChatConfiguration(NodeConfiguration):
    """Per-node configuration for OpenAIChat."""

    model: str = Parameter(
        default="gpt-4o",
        display=ConfigText(label="Model", placeholder="gpt-4o"),
    )
    temperature: str = Parameter(
        default="0.0",
        display=ConfigText(label="Temperature", placeholder="0.0"),
    )


class OpenAIChat(BaseNode[OpenAIChatConfiguration]):
    """Call OpenAI chat completions with a single prompt and optional
    system message. Returns the assistant's text reply."""

    inputs = [
        Connector(
            name="prompt",
            label="Prompt",
            definition=TypeDefinition(data_type=DataType.str),
        ),
        Connector(
            name="system",
            label="System message",
            definition=TypeDefinition(data_type=DataType.str),
            optional=True,
        ),
    ]
    outputs = [
        Connector(
            name="text",
            label="Response text",
            definition=TypeDefinition(data_type=DataType.str),
        ),
    ]
    integrations = {"noxus_plugin_openai": ["all"]}
    node_name = "OpenAIChat"
    title = "OpenAI chat"
    description = (
        "Call OpenAI chat completions. The API key comes from the "
        "OpenAIIntegration; the model and temperature are set on this node."
    )
    category = NodeCategory.AI_TEXT

    async def call(
        self,
        ctx: RemoteExecutionContext,
        prompt: str,
        system: str = "",
    ) -> dict:
        """Run one chat completion and return the assistant's text."""
        # Lazy import — keep top-level cheap and friendly to manifest
        # generation in environments without the openai wheel.
        from openai import OpenAI

        creds = ctx.get_integration_credentials("noxus_plugin_openai")
        api_key = creds.get("api_key", "")
        if not api_key:
            return {"text": "", "error": "missing api_key in OpenAIIntegration"}

        try:
            temperature = float(self.config.temperature)
        except (TypeError, ValueError):
            temperature = 0.0

        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=self.config.model,
            temperature=temperature,
            messages=messages,
        )
        text = response.choices[0].message.content or ""
        return {"text": text}
