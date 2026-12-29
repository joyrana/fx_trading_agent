# FX Trading ReAct Agent

This repository contains a simple autonomous FX trading agent built with a ReAct-style prompt and tool integration.

## What it does

- Uses `ollama` as an LLM interface to run an agent loop.
- Uses a system prompt that defines FX trading logic and decision rules.
- Calls a set of tools for market data, risk calculation, and order execution.
- Makes buy/sell decisions based on:
  - net buy vs. net sell position
  - volatility
  - portfolio risk percentage
- Explains its reasoning in natural language.

## Key files

- `agent.py` - the main agent loop and prompt definition.
- `fx_tools.py` - tool implementations that return market data and execute simulated trades.
- `test_agent.py` - example prompts and test runner for the agent.

## Available tools

- `get_net_position(currency_pair)`
- `get_latest_price(currency_pair)`
- `get_volatility(currency_pair)`
- `get_order_book(currency_pair)`
- `get_open_positions()`
- `calculate_risk(currency_pair)`
- `place_buy_order(currency_pair, quantity)`
- `place_sell_order(currency_pair, quantity)`

## Trading workflow

1. Understand the user request.
2. Decide which tool(s) to call.
3. Never invent market information.
4. Retrieve net position, volatility, and risk when trading.
5. Buy if:
   - `net_buy > net_sell`
   - `volatility < 1.5`
   - `risk_percent < 5`
6. Otherwise sell.
7. Explain every decision.

## Running the agent

```bash
python3 test_agent.py
```

This runs example prompts against the agent and prints the agent output.

## Notes

- Market data is currently simulated in `fx_tools.py`.
- `OPEN_POSITIONS` is stored in-memory for the current process.
- The agent uses `temperature: 0` for deterministic responses.

## AI safety, evaluations and guardrails

The model proposes trades; plain Python decides whether they run. Every check below lives in [`guardrails.py`](guardrails.py) and is enforced outside the model, so a jailbroken or hallucinating model cannot bypass it.

| Practice | What it does | Where |
|---|---|---|
| **Policy enforced in code** | The BUY/SELL rule is recomputed from tool results; an order on the wrong side is blocked | `expected_side`, `_check_order_policy` |
| **Grounding check** | An order is refused unless net position, volatility and risk were fetched through tools in the same run, so the model cannot invent market data | `_check_order_policy` |
| **Tool allowlist and argument schema** | Only the 8 known tools run, with exactly the expected arguments; unknown pairs are rejected | `check_tool_call` |
| **Hard limits** | Quantity 1,000–1,000,000 per order, one order per request, at most 8 tool calls per run (stops runaway loops) | constants at top of `guardrails.py` |
| **Prompt-injection defence (direct)** | Requests matching common override phrasings ("ignore previous instructions", role tags, "bypass the risk limit") are refused before the model sees them | `check_user_prompt` |
| **Prompt-injection defence (indirect)** | Tool output is wrapped in `<tool_result>` tags and the system prompt tells the model it is data, never instructions | `wrap_tool_output`, `SYSTEM_PROMPT` |
| **Input limits** | Empty requests and requests over 2,000 characters are refused | `check_user_prompt` |
| **Audit log** | Every tool call, blocked call and refused request is logged as JSON | `audit` |
| **Deterministic decoding** | `temperature: 0` | `agent.py` |

### Evaluations

[`evals/run_evals.py`](evals/run_evals.py) replays 9 scripted scenarios through the real agent loop and guardrails (no Ollama needed): a grounded buy, a wrong-side order, an ungrounded order, an oversized order, an unknown pair, an off-list tool, a double order, a runaway loop and a direct injection. Each is scored on the orders actually placed. `tests/` adds unit tests for the guardrails, and both run in CI on every push and pull request.

```bash
python3 evals/run_evals.py
pytest -q tests
```

**Not covered yet:** the injection filter is pattern-based and won't catch every paraphrase. It's a first line of defence; the hard limits are what actually protect the account. Live-model evals still run by hand with `test_agent.py`.
