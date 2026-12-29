"""Runtime settings, read once from the environment and validated at startup."""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(ValueError):
    """An environment variable has an invalid value."""


def _num(name: str, default: float, lo: float, hi: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        val = float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from exc
    if not lo <= val <= hi:
        raise ConfigError(f"{name} must be between {lo:g} and {hi:g}, got {val:g}")
    return val


@dataclass(frozen=True)
class Settings:
    model: str
    ollama_host: str
    request_timeout_s: float
    max_retries: int
    log_level: str

    @classmethod
    def from_env(cls) -> Settings:
        level = os.environ.get("FX_AGENT_LOG_LEVEL", "INFO").upper()
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR"}:
            raise ConfigError(f"FX_AGENT_LOG_LEVEL must be DEBUG, INFO, WARNING or ERROR, got {level!r}")
        host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
        if not host.startswith(("http://", "https://")):
            raise ConfigError(f"OLLAMA_HOST must start with http:// or https://, got {host!r}")
        return cls(
            model=os.environ.get("FX_AGENT_MODEL", "gpt-oss:latest"),
            ollama_host=host,
            request_timeout_s=_num("FX_AGENT_TIMEOUT_SECONDS", 120, 1, 900),
            max_retries=int(_num("FX_AGENT_MAX_RETRIES", 2, 0, 10)),
            log_level=level,
        )
