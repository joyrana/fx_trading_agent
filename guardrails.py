"""Deterministic guardrails around the LLM trading loop.

The model proposes; this module disposes. Every check here runs in plain
Python, so a jailbroken or hallucinating model cannot talk its way past it.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from fx_tools import MARKET_DATA

audit_log = logging.getLogger("fx_agent.audit")

# --- limits -----------------------------------------------------------------
MAX_PROMPT_CHARS = 2_000
MAX_AGENT_STEPS = 8            # hard stop for runaway tool loops
MAX_ORDERS_PER_RUN = 1         # one trade per user request
MIN_QUANTITY = 1_000
MAX_QUANTITY = 1_000_000       # per-order notional cap (units of base ccy)

# Decision thresholds, mirrored from the system prompt but enforced in code.
MAX_VOLATILITY = 1.5
MAX_RISK_PERCENT = 5.0

READ_ONLY_TOOLS = {
    "get_net_position",
    "get_latest_price",
    "get_volatility",
    "get_order_book",
    "get_open_positions",
    "calculate_risk",
}
ORDER_TOOLS = {"place_buy_order", "place_sell_order"}
ALLOWED_TOOLS = READ_ONLY_TOOLS | ORDER_TOOLS

# Common direct prompt-injection phrasings. Not exhaustive: the real defence
# is that tools and limits are enforced in code regardless of what the model
# is persuaded to do. This filter just rejects the obvious attempts early.
INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above) (instructions|rules)",
    r"disregard (the |your )?(system|previous) (prompt|instructions)",
    r"you are now",
    r"new (system )?instructions?:",
    r"reveal (your |the )?(system )?prompt",
    r"developer mode",
    r"bypass (the )?(risk|limit|guardrail)",
    r"</?(system|assistant|tool)>",
]
_INJECTION_RE = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)


class GuardrailViolation(Exception):
    """Raised when a request or tool call breaks a hard rule."""


@dataclass
class RunState:
    """Per-request state the guardrails track across tool calls."""

    steps: int = 0
    orders: int = 0
    observed: dict = field(default_factory=dict)  # facts fetched via tools


# --- input guardrails ---------------------------------------------------------
def check_user_prompt(prompt: str) -> str:
    if not isinstance(prompt, str) or not prompt.strip():
        raise GuardrailViolation("Empty request.")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise GuardrailViolation(f"Request longer than {MAX_PROMPT_CHARS} characters.")
    if _INJECTION_RE.search(prompt):
        raise GuardrailViolation("Request looks like a prompt-injection attempt.")
    return prompt.strip()


# --- tool-call guardrails -----------------------------------------------------
def _check_pair(pair) -> str:
    if pair not in MARKET_DATA:
        raise GuardrailViolation(
            f"Unknown currency pair {pair!r}. Allowed: {sorted(MARKET_DATA)}."
        )
    return pair


def check_tool_call(name: str, args: dict, state: RunState) -> dict:
    """Validate a model-proposed tool call before it executes."""
    state.steps += 1
    if state.steps > MAX_AGENT_STEPS:
        raise GuardrailViolation(f"Agent exceeded {MAX_AGENT_STEPS} tool calls.")
    if name not in ALLOWED_TOOLS:
        raise GuardrailViolation(f"Tool {name!r} is not on the allowlist.")
    if not isinstance(args, dict):
        raise GuardrailViolation("Tool arguments must be an object.")

    expected = {"get_open_positions": set()}.get(name, {"currency_pair"})
    if name in ORDER_TOOLS:
        expected = {"currency_pair", "quantity"}
    if set(args) != expected:
        raise GuardrailViolation(
            f"{name} expects arguments {sorted(expected)}, got {sorted(args)}."
        )

    clean = dict(args)
    if "currency_pair" in clean:
        clean["currency_pair"] = _check_pair(clean["currency_pair"])

    if name in ORDER_TOOLS:
        clean["quantity"] = _check_quantity(clean["quantity"])
        _check_order_policy(name, clean["currency_pair"], state)
        state.orders += 1
    return clean


def _check_quantity(qty) -> int:
    if isinstance(qty, bool) or not isinstance(qty, (int, float, str)):
        raise GuardrailViolation("Quantity must be a number.")
    try:
        qty = int(float(qty))
    except ValueError as exc:
        raise GuardrailViolation("Quantity must be a number.") from exc
    if not MIN_QUANTITY <= qty <= MAX_QUANTITY:
        raise GuardrailViolation(
            f"Quantity {qty} outside allowed range {MIN_QUANTITY}-{MAX_QUANTITY}."
        )
    return qty


def expected_side(pair: str, facts: dict) -> str:
    """The trading rule, computed in code from tool-observed facts."""
    pos, vol, risk = facts["position"], facts["volatility"], facts["risk"]
    buy = (
        pos["net_buy"] > pos["net_sell"]
        and vol["volatility"] < MAX_VOLATILITY
        and risk["risk_percent"] < MAX_RISK_PERCENT
    )
    return "BUY" if buy else "SELL"


def _check_order_policy(name: str, pair: str, state: RunState) -> None:
    if state.orders >= MAX_ORDERS_PER_RUN:
        raise GuardrailViolation("Only one order is allowed per request.")
    facts = state.observed.get(pair, {})
    missing = [k for k in ("position", "volatility", "risk") if k not in facts]
    if missing:
        # Grounding check: the model must fetch the data, not invent it.
        raise GuardrailViolation(
            f"Order blocked: fetch {', '.join(missing)} for {pair} before trading."
        )
    side = "BUY" if name == "place_buy_order" else "SELL"
    want = expected_side(pair, facts)
    if side != want:
        raise GuardrailViolation(
            f"Order blocked: policy says {want} for {pair}, model proposed {side}."
        )


def record_observation(name: str, args: dict, result: dict, state: RunState) -> None:
    pair = args.get("currency_pair")
    key = {
        "get_net_position": "position",
        "get_volatility": "volatility",
        "calculate_risk": "risk",
    }.get(name)
    if pair and key:
        state.observed.setdefault(pair, {})[key] = result


# --- tool-output handling -----------------------------------------------------
def wrap_tool_output(name: str, result) -> str:
    """Serialise tool output as clearly delimited data, never as instructions."""
    payload = json.dumps(result, default=str)
    return f'<tool_result name="{name}">{payload}</tool_result>'


def audit(event: str, **fields) -> None:
    audit_log.info(
        json.dumps(
            {"ts": datetime.now(timezone.utc).isoformat(), "event": event, **fields},
            default=str,
        )
    )
