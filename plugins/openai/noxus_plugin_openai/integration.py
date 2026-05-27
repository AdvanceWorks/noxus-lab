"""OpenAI integration — stores the API key as a workspace credential."""

from typing import ClassVar

from noxus_sdk.integrations import BaseCredentials, BaseIntegration
from noxus_sdk.ncl import ConfigText, Parameter


class OpenAICredentials(BaseCredentials):
    """Credentials for the OpenAI integration."""

    type: ClassVar[str] = "noxus_plugin_openai"

    api_key: str = Parameter(
        default="",
        display=ConfigText(
            label="OpenAI API Key",
            placeholder="sk-...",
        ),
    )


class OpenAIIntegration(BaseIntegration[OpenAICredentials]):
    """OpenAI integration. Instances of this integration hold an API key
    that the OpenAIChat node uses at runtime."""

    display_name: str = "OpenAI"
    image: str = "https://storage.googleapis.com/image-storage-spot-manual/app/noxus-o.svg"
    key: str = "noxus_plugin_openai"
    authorized: bool = False
