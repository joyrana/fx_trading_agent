"""Ollama client with a timeout and bounded retries with exponential backoff."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any

from config import Settings

log = logging.getLogger("fx_agent.llm")


class ModelUnavailable(RuntimeError):
    """The model could not be reached after all retries."""


def make_chat(
    settings: Settings, sleep: Callable[[float], None] = time.sleep, client_factory: Callable[..., Any] | None = None
) -> Callable[..., Any]:
    """Return a `chat(**kwargs)` callable bound to the configured host, model and limits."""
    if client_factory is None:
        import ollama

        client_factory = ollama.Client
    client = client_factory(host=settings.ollama_host, timeout=settings.request_timeout_s)

    def chat(**kwargs: Any) -> Any:
        kwargs.setdefault("model", settings.model)
        attempt = 0
        while True:
            try:
                return client.chat(**kwargs)
            except Exception as exc:  # connection errors, timeouts, 5xx from the server
                if attempt >= settings.max_retries:
                    raise ModelUnavailable(f"model call failed after {attempt + 1} attempt(s): {exc}") from exc
                delay = min(8.0, 0.5 * 2**attempt)
                log.warning("model call failed (%s); retrying in %.1fs", type(exc).__name__, delay)
                sleep(delay)
                attempt += 1

    return chat


def health(settings: Settings, client_factory: Callable[..., Any] | None = None) -> dict[str, Any]:
    """Check that Ollama answers and the configured model is installed."""
    if client_factory is None:
        import ollama

        client_factory = ollama.Client
    try:
        listing = client_factory(host=settings.ollama_host, timeout=5).list()
    except Exception as exc:
        return {"ok": False, "ollama": "unreachable", "detail": str(exc)}
    models = [
        getattr(m, "model", None) or (m.get("model") if isinstance(m, dict) else None)
        for m in (getattr(listing, "models", None) or listing.get("models", []))
    ]
    ok = settings.model in models
    return {"ok": ok, "ollama": "reachable", "model": settings.model, "model_installed": ok}
