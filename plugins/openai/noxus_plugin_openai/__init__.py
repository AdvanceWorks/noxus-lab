"""OpenAI chat completion node for the Noxus platform."""

from noxus_sdk.integrations import BaseIntegration
from noxus_sdk.nodes import BaseNode
from noxus_sdk.plugins import BasePlugin, PluginConfiguration

from noxus_plugin_openai.integration import OpenAIIntegration
from noxus_plugin_openai.nodes import OpenAIChat, OpenAIClassify

__version__ = "0.1.0"


class OpenAIPluginConfiguration(PluginConfiguration):
    """Plugin-level configuration. Currently empty — all knobs live on
    the integration (api_key) and the node (model, temperature)."""


class OpenAIPlugin(BasePlugin[OpenAIPluginConfiguration]):
    """Expose OpenAI chat completions as a first-class Noxus node."""

    name = "noxus_plugin_openai"
    display_name = "OpenAI"
    version = __version__
    description = (
        "Call OpenAI chat completions from any workflow. The API key "
        "lives in the OpenAIIntegration; the model and temperature "
        "are configured per node."
    )
    author = "Falnoa"

    def nodes(self) -> list[type[BaseNode]]:
        return [OpenAIChat, OpenAIClassify]

    def integrations(self) -> list[type[BaseIntegration]]:
        return [OpenAIIntegration]


__all__ = [
    "OpenAIPlugin",
    "OpenAIPluginConfiguration",
    "OpenAIChat",
    "OpenAIClassify",
    "OpenAIIntegration",
]
