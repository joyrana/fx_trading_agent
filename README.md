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
