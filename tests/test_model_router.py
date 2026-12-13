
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

import json


def valid_plan_response():
    return json.dumps({
        "objective": "Research AI agent frameworks",
        "reasoning_summary": "Compare available frameworks",
        "actions": [
            {
                "title": "Research frameworks",
                "description": "Collect and compare framework features",
                "agent": "research_agent",
                "risk": "low",
                "requires_approval": False,
            }
        ],
        "completion_criteria": [
            "Comparison is complete"
        ],
    })


@pytest.mark.asyncio
async def test_openai_retries_rate_limit_error(monkeypatch):
    from openai import RateLimitError

    settings = Settings(
        model_provider="openai",
        openai_api_key="test-api-key",
        model_max_retries=1,
        _env_file=None,
    )

    request = httpx.Request(
        "POST",
        "https://api.openai.com/v1/chat/completions",
    )

    rate_limit_error = RateLimitError(
        "Rate limit exceeded",
        response=httpx.Response(
            429,
            request=request,
        ),
        body=None,
    )

    mock_client = MagicMock()

    mock_client.chat.completions.create = AsyncMock(
        side_effect=[
            rate_limit_error,
            MagicMock(
                choices=[
                    MagicMock(
                        message=MagicMock(
                            content=valid_plan_response()
                        )
                    )
                ]
            ),
        ]
    )

    monkeypatch.setattr(
        "openai.AsyncOpenAI",
        lambda **kwargs: mock_client,
    )

    monkeypatch.setattr(
        "nova.infrastructure.model_router.asyncio.sleep",
        AsyncMock(),
    )

    router = HybridModelRouter(settings)

    result = await router.create_plan(
        "Research AI agent frameworks",
        {},
    )

    assert result.objective == "Research AI agent frameworks"
    assert mock_client.chat.completions.create.await_count == 2


@pytest.mark.asyncio
async def test_ollama_retries_server_error(monkeypatch):
    settings = Settings(
        model_provider="ollama",
        model_max_retries=1,
        _env_file=None,
    )

    request = httpx.Request(
        "POST",
        "http://localhost:11434/api/chat",
    )

    failure_response = httpx.Response(
        503,
        request=request,
    )

    success_response = httpx.Response(
        200,
        request=request,
        json={
            "message": {
                "content": valid_plan_response()
            }
        },
    )

    mock_client = MagicMock()

    mock_client.post = AsyncMock(
        side_effect=[
            failure_response,
            success_response,
        ]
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

    monkeypatch.setattr(
        "nova.infrastructure.model_router.asyncio.sleep",
        AsyncMock(),
    )

    router = HybridModelRouter(settings)

    result = await router.create_plan(
        "Research AI agent frameworks",
        {},
    )

    assert result.objective == "Research AI agent frameworks"
    assert mock_client.post.await_count == 2
