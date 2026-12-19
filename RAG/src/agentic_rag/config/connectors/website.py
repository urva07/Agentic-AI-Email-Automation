"""Website connector configuration schema."""

from typing import Literal

from pydantic import AnyHttpUrl, BaseModel

from .base import BaseConnectorConfig


class WebsiteSettings(BaseModel):
    urls: list[AnyHttpUrl]


class WebsiteConfig(BaseConnectorConfig):
    type: Literal["website"]
    config: WebsiteSettings
