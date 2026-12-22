"""Map connector types to their Pydantic configuration schemas."""

from .base import BaseConnectorConfig
from .google_drive import GoogleDriveConfig
from .local import LocalConfig
from .postgres import PostgreSQLConfig
from .s3 import S3Config
from .website import WebsiteConfig

CONNECTOR_CONFIG_REGISTRY = {
    "google_drive": GoogleDriveConfig,
    "local": LocalConfig,
    "website": WebsiteConfig,
    "postgres": PostgreSQLConfig,
    "s3": S3Config,
}


def validate_connector(raw_config: dict) -> BaseConnectorConfig:
    connector_type = raw_config.get("type")
    schema = CONNECTOR_CONFIG_REGISTRY.get(connector_type)
    if schema is None:
        raise ValueError(f"Unsupported connector: {connector_type}")
    return schema.model_validate(raw_config)
