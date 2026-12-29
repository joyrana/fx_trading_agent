import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cli  # noqa: E402
import fx_tools  # noqa: E402
from agent import run_agent  # noqa: E402
from config import ConfigError, Settings  # noqa: E402
from llm import ModelUnavailable, health, make_chat  # noqa: E402


def settings(**kw):
    base = dict(model="m", ollama_host="http://x", request_timeout_s=5, max_retries=2, log_level="INFO")
    return Settings(**{**base, **kw})


@pytest.mark.parametrize(
    "env",
    [
        {"FX_AGENT_TIMEOUT_SECONDS": "abc"},
        {"FX_AGENT_TIMEOUT_SECONDS": "0"},
        {"FX_AGENT_MAX_RETRIES": "50"},
        {"OLLAMA_HOST": "localhost:11434"},
        {"FX_AGENT_LOG_LEVEL": "LOUD"},
    ],
)
def test_invalid_config_fails_fast(monkeypatch, env):
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    with pytest.raises(ConfigError):
        Settings.from_env()


def test_defaults(monkeypatch):
    for k in ["FX_AGENT_MODEL", "OLLAMA_HOST", "FX_AGENT_TIMEOUT_SECONDS", "FX_AGENT_MAX_RETRIES"]:
        monkeypatch.delenv(k, raising=False)
    s = Settings.from_env()
    assert (s.model, s.ollama_host, s.max_retries) == ("gpt-oss:latest", "http://127.0.0.1:11434", 2)


class FlakyClient:
    def __init__(self, fail_times, **_):
        self.fail_times, self.calls = fail_times, []

    def chat(self, **kw):
        self.calls.append(kw)
        if len(self.calls) <= self.fail_times:
            raise ConnectionError("down")
        return "ok"


def test_retries_with_backoff_then_succeeds():
    client, sleeps = FlakyClient(2), []
    chat = make_chat(settings(), sleep=sleeps.append, client_factory=lambda **_: client)
    assert chat(messages=[]) == "ok"
    assert sleeps == [0.5, 1.0] and client.calls[0]["model"] == "m"


def test_gives_up_after_max_retries():
    client = FlakyClient(10)
    chat = make_chat(settings(max_retries=1), sleep=lambda _: None, client_factory=lambda **_: client)
    with pytest.raises(ModelUnavailable):
        chat(messages=[])
    assert len(client.calls) == 2


def test_model_outage_places_no_order_and_does_not_crash():
    fx_tools.OPEN_POSITIONS.clear()

    def down(**_):
        raise ModelUnavailable("down")

    assert "unavailable" in run_agent("Trade EUR/USD with quantity 100000.", chat=down)
    assert fx_tools.OPEN_POSITIONS == []


def test_failing_tool_is_reported_not_raised(monkeypatch):
    import agent

    def boom(**_):
        raise RuntimeError("feed down")

    monkeypatch.setitem(agent.tools_map, "get_latest_price", boom)
    turns = iter(
        [
            NS(
                message=NS(
                    content="",
                    tool_calls=[NS(function=NS(name="get_latest_price", arguments={"currency_pair": "EUR/USD"}))],
                )
            ),
            NS(message=NS(content="Price feed is down.", tool_calls=None)),
        ]
    )
    assert run_agent("EUR/USD price?", chat=lambda **_: next(turns)) == "Price feed is down."


def test_health_reports_missing_model():
    listing = {"models": [{"model": "other"}]}
    s = settings()
    assert health(s, client_factory=lambda **_: NS(list=lambda: listing))["model_installed"] is False
    listing["models"].append({"model": "m"})
    assert health(s, client_factory=lambda **_: NS(list=lambda: listing))["ok"] is True


def test_cli_rejects_bad_config(monkeypatch, capsys):
    monkeypatch.setenv("FX_AGENT_TIMEOUT_SECONDS", "nope")
    assert cli.main(["hello"]) == 2
    assert "configuration error" in capsys.readouterr().err


def test_cli_check(monkeypatch, capsys):
    import llm

    monkeypatch.delenv("FX_AGENT_TIMEOUT_SECONDS", raising=False)
    monkeypatch.setattr(llm, "health", lambda s: {"ok": True})
    assert cli.main(["--check"]) == 0
    assert json.loads(capsys.readouterr().out) == {"ok": True}
