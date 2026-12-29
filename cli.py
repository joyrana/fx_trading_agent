"""Command-line entry point.

fx-agent "Trade EUR/USD with quantity 100000"
fx-agent --check          # exits 0 when Ollama and the model are ready
"""

from __future__ import annotations

import argparse
import json
import sys

import logging_setup
from config import ConfigError, Settings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fx-agent", description="FX trading ReAct agent with code-enforced guardrails"
    )
    parser.add_argument("prompt", nargs="?", help="trading request in plain language")
    parser.add_argument("--check", action="store_true", help="check that Ollama and the model are ready, then exit")
    args = parser.parse_args(argv)

    try:
        settings = Settings.from_env()
    except ConfigError as exc:
        print(f"configuration error: {exc}", file=sys.stderr)
        return 2
    logging_setup.configure(settings.log_level)

    if args.check:
        from llm import health

        status = health(settings)
        print(json.dumps(status))
        return 0 if status["ok"] else 1
    if not args.prompt:
        parser.error("a prompt is required (or use --check)")

    from agent import MODEL_UNAVAILABLE, run_agent
    from llm import make_chat

    reply = run_agent(args.prompt, chat=make_chat(settings))
    print(reply)
    return 3 if reply == MODEL_UNAVAILABLE else 0


if __name__ == "__main__":
    raise SystemExit(main())
