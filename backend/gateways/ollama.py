import asyncio
import logging
from typing import Any

import requests

from backend.config import get_settings

logger = logging.getLogger(__name__)


class OllamaGateway:
    """Gateway to a local Ollama server for LLM chat completions."""

    async def is_available(self) -> bool:
        return await asyncio.to_thread(_check_ollama_available)

    async def chat(self, messages: list[dict[str, str]]) -> str:
        return await asyncio.to_thread(_chat_sync, messages)


def _check_ollama_available() -> bool:
    settings = get_settings()
    try:
        response = requests.get(f"{settings.ollama_base_url.rstrip('/')}/api/tags", timeout=3)
        if response.status_code != 200:
            return False
        body = response.json()
        models = body.get("models", []) if isinstance(body, dict) else []
        is_configured_model_available = any(
            isinstance(model, dict) and model.get("name") == settings.ollama_model
            for model in models
        )
        return is_configured_model_available
    except requests.RequestException:
        return False
    except ValueError:
        return False


def _chat_sync(messages: list[dict[str, str]]) -> str:
    settings = get_settings()
    payload: dict[str, Any] = {
        "model": settings.ollama_model,
        "messages": messages,
        "stream": False,
    }
    response = requests.post(
        f"{settings.ollama_base_url.rstrip('/')}/api/chat",
        json=payload,
        timeout=settings.ollama_timeout_seconds,
    )
    response.raise_for_status()
    body = response.json()
    message = body.get("message")
    if isinstance(message, dict) and isinstance(message.get("content"), str):
        return message["content"].strip()
    raise requests.RequestException("Ollama response did not include assistant content")
