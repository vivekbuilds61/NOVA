
import httpx
import pytest
from unittest.mock import AsyncMock, MagicMock

from openai import APITimeoutError

from nova.config import Settings
from nova.infrastructure.model_router import (
    HybridModelRouter,
    ModelProviderTimeoutError,
)


@pytest.mark.asyncio
async def test_openai_timeout_is_converted_to_safe_error(monkeypatch):
    settings = Settings(
        model_provider="openai",
        openai_api_key="test-api-key",
        _env_file=None,
    )

    request = httpx.Request(
        "POST",
        "https://api.openai.com/v1/chat/completions",
    )

    timeout_error = APITimeoutError(request=request)

    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(
        side_effect=timeout_error
    )

    monkeypatch.setattr(
        "openai.AsyncOpenAI",
        lambda **kwargs: mock_client,
    )

    router = HybridModelRouter(settings)

    with pytest.raises(ModelProviderTimeoutError):
        await router.create_plan(
            "Research AI agent frameworks",
            {},
        )


@pytest.mark.asyncio
async def test_ollama_timeout_is_converted_to_safe_error(monkeypatch):
    settings = Settings(
        model_provider="ollama",
        _env_file=None,
    )

    request = httpx.Request(
        "POST",
        "http://localhost:11434/api/chat",
    )

    timeout_error = httpx.TimeoutException(
        "Simulated Ollama timeout",
        request=request,
    )

    mock_client = MagicMock()
    mock_client.post = AsyncMock(
        side_effect=timeout_error
    )
    mock_client.__aenter__ = AsyncMock(
        return_value=mock_client
    )
    mock_client.__aexit__ = AsyncMock(
        return_value=False
    )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: mock_client,
    )

    router = HybridModelRouter(settings)

    with pytest.raises(ModelProviderTimeoutError):
        await router.create_plan(
            "Research AI agent frameworks",
            {},
        )
