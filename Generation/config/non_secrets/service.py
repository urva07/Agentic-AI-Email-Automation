"""Non-secret HTTP service settings."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ServiceSettings:
    host: str
    port: int
