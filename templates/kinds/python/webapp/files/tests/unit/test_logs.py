"""The log settings decide what is written, and how."""

import json
import logging
from collections.abc import Generator

import pytest

from {{package}} import main
from {{package}}.logs import configure_logging
from {{package}}.settings import Settings

LOGGER_NAMES = (None, "{{package}}", "uvicorn", "uvicorn.error", "uvicorn.access")


@pytest.fixture(autouse=True)
def restore_logging() -> Generator[None]:
    """Logging is global: put every logger back as it was."""
    loggers = [logging.getLogger(name) for name in LOGGER_NAMES]
    before = [(item, item.level, item.propagate, item.handlers[:]) for item in loggers]
    yield
    for item, level, propagate, handlers in before:
        item.setLevel(level)
        item.propagate = propagate
        item.handlers[:] = handlers


def make_settings(**values: str) -> Settings:
    values = {"database_url": "sqlite://", "api_key": "test", **values}
    return Settings(**values, _env_file=None)  # pyright: ignore[reportCallIssue, reportArgumentType]


def test_the_level_decides_which_lines_appear(capsys: pytest.CaptureFixture[str]) -> None:
    logger = logging.getLogger("{{package}}.services.items")
    configure_logging(make_settings(log_level="info", log_format="console"))
    logger.info("shown")
    logger.debug("too detailed")
    configure_logging(make_settings(log_level="warning", log_format="console"))
    logger.info("too quiet")
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1  # and configuring twice does not write a line twice
    assert "INFO" in lines[0]
    assert "shown" in lines[0]


def test_debug_does_not_turn_on_the_debug_lines_of_libraries(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging(make_settings(log_level="debug", log_format="console"))
    logging.getLogger("some_library").debug("request headers")
    logging.getLogger("{{package}}").debug("ours")
    out = capsys.readouterr().out
    assert "ours" in out
    assert "request headers" not in out


def test_json_writes_one_object_per_line(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(make_settings(log_format="json"))
    logger = logging.getLogger("{{package}}")
    logger.info("order %s\nforged line", 7, extra={"order_id": 7})
    try:
        raise ValueError("bad")
    except ValueError:
        logger.exception("failed")
    first, second = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert first["message"] == "order 7\nforged line"
    assert first["level"] == "info"
    assert first["logger"] == "{{package}}"
    assert first["order_id"] == 7
    assert first["time"].endswith("+00:00")
    assert "ValueError: bad" in second["exception"]


def test_the_lines_of_the_server_use_the_same_format(capsys: pytest.CaptureFixture[str]) -> None:
    server, access = logging.getLogger("uvicorn"), logging.getLogger("uvicorn.access")
    server.handlers[:] = [logging.StreamHandler()]
    server.propagate = False
    access.handlers[:] = []  # as with --no-access-log
    access.propagate = False
    configure_logging(make_settings(log_format="json"))
    server.info("started")
    access.info("GET /healthz")
    captured = capsys.readouterr()
    assert [json.loads(line)["message"] for line in captured.out.splitlines()] == ["started"]
    assert captured.err == ""


def test_the_level_also_limits_the_server(capsys: pytest.CaptureFixture[str]) -> None:
    server = logging.getLogger("uvicorn.error")
    server.setLevel(logging.INFO)  # as uvicorn does at start-up
    configure_logging(make_settings(log_level="warning"))
    server.info("Started server process")
    server.warning("Invalid HTTP request received.")
    lines = capsys.readouterr().out.splitlines()
    assert [json.loads(line)["level"] for line in lines] == ["warning"]


def test_the_running_app_sets_logging_up_and_a_test_app_does_not(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    settings = make_settings(log_level="info")
    main.create_app(settings)
    logging.getLogger("{{package}}").info("before")
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    main.create_app()
    logging.getLogger("{{package}}").info("after")
    lines = capsys.readouterr().out.splitlines()
    assert [json.loads(line)["message"] for line in lines] == ["after"]
