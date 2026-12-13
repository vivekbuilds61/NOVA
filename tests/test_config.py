
import pytest
from pydantic import ValidationError

from nova.config import Settings


def test_development_environment_is_valid():
    settings = Settings(env="development", _env_file=None)
    assert settings.env == "development"


def test_testing_environment_is_valid():
    settings = Settings(env="testing", _env_file=None)
    assert settings.env == "testing"


def test_production_environment_is_valid():
    settings = Settings(
        env="production",
        api_key="a7f3c9d2e8b1f6a4c7d0e3b9f2a5c8d1",
        _env_file=None,
    )
    assert settings.env == "production"


def test_invalid_environment_is_rejected():
    with pytest.raises(ValidationError):
        Settings(env="staging", _env_file=None)


def test_production_requires_api_key():
    with pytest.raises(ValidationError):
        Settings(env="production", api_key="", _env_file=None)


def test_production_rejects_short_api_key():
    with pytest.raises(ValidationError):
        Settings(env="production", api_key="short-key", _env_file=None)


def test_tool_execution_is_disabled():
    with pytest.raises(ValidationError):
        Settings(enable_tool_execution=True, _env_file=None)


@pytest.mark.parametrize(
    "timeout",
    [
        0,
        -1,
        -0.5,
        float("inf"),
        float("-inf"),
        float("nan"),
    ],
)
def test_model_timeout_rejects_invalid_values(timeout):
    with pytest.raises(ValidationError):
        Settings(
            model_timeout_seconds=timeout,
            _env_file=None,
        )


@pytest.mark.parametrize(
    "timeout",
    [0.1, 10, 45.0, 120.0],
)
def test_model_timeout_accepts_valid_values(timeout):
    settings = Settings(
        model_timeout_seconds=timeout,
        _env_file=None,
    )

    assert settings.model_timeout_seconds == timeout


def test_model_max_retries_default():
    settings = Settings(_env_file=None)

    assert settings.model_max_retries == 2


@pytest.mark.parametrize(
    "retries",
    [-1, 3, 10],
)
def test_model_max_retries_rejects_invalid_values(retries):
    with pytest.raises(ValidationError):
        Settings(
            model_max_retries=retries,
            _env_file=None,
        )


@pytest.mark.parametrize(
    "retries",
    [0, 1, 2],
)
def test_model_max_retries_accepts_valid_values(retries):
    settings = Settings(
        model_max_retries=retries,
        _env_file=None,
    )

    assert settings.model_max_retries == retries
