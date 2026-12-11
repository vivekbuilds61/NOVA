
import asyncio

import pytest

from nova.infrastructure.model_router import ModelProviderTimeoutError
from nova.interfaces import cli


@pytest.mark.parametrize(
    "timeout_error",
    [
        ModelProviderTimeoutError("Internal provider details"),
        TimeoutError("Internal timeout details"),
    ],
)
def test_cli_handles_provider_timeout(
    monkeypatch,
    capsys,
    timeout_error,
):
    async def fake_run(command, autonomy):
        raise timeout_error

    monkeypatch.setattr(cli, "run", fake_run)
    monkeypatch.setattr(
        "sys.argv",
        ["nova", "Research AI agent frameworks"],
    )

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    captured = capsys.readouterr()

    assert exc_info.value.code == 1
    assert (
        captured.err
        == "Error: Model provider timed out. Please retry later.\n"
    )
    assert "Internal provider details" not in captured.err
    assert "Internal timeout details" not in captured.err
    assert captured.out == ""
