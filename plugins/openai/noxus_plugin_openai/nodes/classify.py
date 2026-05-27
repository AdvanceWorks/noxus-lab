"""OpenAIClassify node — single-label text classification.

This is the workhorse node for the CTT-QUA workflows: the front-door
classifier that maps incoming tickets to a workflow topic, plus every
sub-classifier (area, sub-area, route, etc.). Same shape used in
``ws/gbe/workflows/_common.py:llm_node_code`` but exposed as a real
plugin node so other tenants can wire it directly on the canvas.

Implementation strategy: send the text + an enumerated list of labels
as a chat completion, instruct the model to reply with exactly one
label, then snap the reply to the closest declared label.
"""

from __future__ import annotations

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

_DEFAULT_SYSTEM = (
    "You are a deterministic single-label text classifier. The user "
    "will provide the text to classify and the list of valid labels. "
    "Reply with exactly one of the provided labels and nothing else."
)


class OpenAIClassifyConfiguration(NodeConfiguration):
    """Configuration for OpenAIClassify."""

    model: str = Parameter(
        default="gpt-4o",
        display=ConfigText(label="Model", placeholder="gpt-4o"),
    )
    system_prompt: str = Parameter(
        default=_DEFAULT_SYSTEM,
        display=ConfigText(
            label="System prompt",
            placeholder="You are a single-label classifier...",
        ),
    )
    fallback_label: str = Parameter(
        default="",
        display=ConfigText(
            label="Fallback label",
            placeholder="Label returned when the model output does not match any provided label.",
        ),
    )


class OpenAIClassify(BaseNode[OpenAIClassifyConfiguration]):
    """Single-label classification via OpenAI chat completions."""

    inputs = [
        Connector(
            name="text",
            label="Text to classify",
            definition=TypeDefinition(data_type=DataType.str),
        ),
        Connector(
            name="labels",
            label="Labels (one per line)",
            definition=TypeDefinition(data_type=DataType.str),
        ),
    ]
    outputs = [
        Connector(
            name="label",
            label="Chosen label",
            definition=TypeDefinition(data_type=DataType.str),
        ),
        Connector(
            name="raw",
            label="Raw model reply",
            definition=TypeDefinition(data_type=DataType.str),
        ),
    ]
    integrations = {"noxus_plugin_openai": ["all"]}
    node_name = "OpenAIClassify"
    title = "OpenAI classify"
    description = (
        "Pick one label from a list for a piece of text, via OpenAI. "
        "API key from OpenAIIntegration; labels passed as a newline-"
        "separated string on the labels input."
    )
    category = NodeCategory.AI_TEXT

    def _snap(self, reply: str, labels: list[str]) -> str:
        """Snap the model's reply to the closest declared label.

        1. Exact match (case-insensitive).
        2. Reply substring of a label or vice-versa.
        3. Fallback label from config.
        4. Empty string.
        """
        norm = reply.strip().lower()
        for label in labels:
            if label.strip().lower() == norm:
                return label
        for label in labels:
            label_norm = label.strip().lower()
            if norm and (norm in label_norm or label_norm in norm):
                return label
        return self.config.fallback_label

    async def call(
        self,
        ctx: RemoteExecutionContext,
        text: str,
        labels: str,
    ) -> dict:
        """Classify ``text`` into one of ``labels``."""
        from openai import OpenAI

        creds = ctx.get_integration_credentials("noxus_plugin_openai")
        api_key = creds.get("api_key", "")
        label_list = [line.strip() for line in (labels or "").splitlines() if line.strip()]

        if not api_key:
            return {"label": "", "raw": "", "error": "missing api_key in OpenAIIntegration"}
        if not label_list:
            return {"label": "", "raw": "", "error": "empty labels input"}

        user_msg = (
            "Valid labels:\n"
            + "\n".join(f"- {label}" for label in label_list)
            + f"\n\nText:\n{text}\n\nReply with exactly one label."
        )

        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=self.config.model,
            temperature=0.0,
            messages=[
                {"role": "system", "content": self.config.system_prompt},
                {"role": "user", "content": user_msg},
            ],
        )
        raw = (response.choices[0].message.content or "").strip()
        return {"label": self._snap(raw, label_list), "raw": raw}
