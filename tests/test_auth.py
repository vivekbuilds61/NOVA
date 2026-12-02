
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import nova.interfaces.api.dependencies as auth


@pytest.fixture
def configure_settings(monkeypatch):
    def configure(
        env="development",
        api_key="test-api-key-123456789012345678901234",
        allow_unauthenticated_development=False,
    ):
        settings = SimpleNamespace(
            env=env,
            api_key=api_key,
            allow_unauthenticated_development=(
                allow_unauthenticated_development
            ),
        )

        monkeypatch.setattr(
            auth,
            "get_settings",
            lambda: settings,
        )

        return settings

    return configure


@pytest.mark.asyncio
async def test_valid_api_key_is_accepted(configure_settings):
    configure_settings()

    result = await auth.verify_api_key(
        x_nova_api_key="test-api-key-123456789012345678901234"
    )

    assert result is True


@pytest.mark.asyncio
async def test_invalid_api_key_returns_401(configure_settings):
    configure_settings()

    with pytest.raises(HTTPException) as exc:
        await auth.verify_api_key(
            x_nova_api_key="incorrect-api-key"
        )

    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_missing_api_key_returns_401(configure_settings):
    configure_settings()

    with pytest.raises(HTTPException) as exc:
        await auth.verify_api_key(
            x_nova_api_key=None
        )

    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_development_without_key_returns_503_by_default(
    configure_settings,
):
    configure_settings(
        env="development",
        api_key="",
        allow_unauthenticated_development=False,
    )

    with pytest.raises(HTTPException) as exc:
        await auth.verify_api_key(
            x_nova_api_key=None
        )

    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_explicit_development_bypass_is_allowed(
    configure_settings,
):
    configure_settings(
        env="development",
        api_key="",
        allow_unauthenticated_development=True,
    )

    result = await auth.verify_api_key(
        x_nova_api_key=None
    )

    assert result is True


@pytest.mark.asyncio
async def test_production_without_key_returns_503(
    configure_settings,
):
    configure_settings(
        env="production",
        api_key="",
        allow_unauthenticated_development=True,
    )

    with pytest.raises(HTTPException) as exc:
        await auth.verify_api_key(
            x_nova_api_key=None
        )

    assert exc.value.status_code == 503
