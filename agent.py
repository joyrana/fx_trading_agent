import json
import ollama

from fx_tools import *

tools_map = {
    "get_net_position": get_net_position,
    "get_latest_price": get_latest_price,
    "get_volatility": get_volatility,
    "get_order_book": get_order_book,
    "get_open_positions": get_open_positions,
    "calculate_risk": calculate_risk,
    "place_buy_order": place_buy_order,
    "place_sell_order": place_sell_order,
}


SYSTEM_PROMPT = """
You are an autonomous FX Trading Agent.

Workflow:

1. Understand the user's request.
2. Decide which tool(s) to call.
3. Never invent market information.
4. Use tools whenever information is required.
5. When trading:
    - Retrieve net position.
    - Retrieve volatility.
    - Retrieve portfolio risk.
    - If
        net_buy > net_sell
        AND volatility < 1.5
        AND risk_percent < 5
      then BUY.
    - Otherwise SELL.
6. Explain every decision.
"""


TOOLS = list(tools_map.values())


def run_agent(user_prompt: str):

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": user_prompt
        }
    ]

    while True:

        response = ollama.chat(
            model="gpt-oss:latest",
            messages=messages,
            tools=TOOLS,
            options={
                "temperature": 0
            }
        )

        assistant = response.message
        messages.append(assistant)

        if not assistant.tool_calls:
            return assistant.content

        for tool_call in assistant.tool_calls:

            name = tool_call.function.name
            args = tool_call.function.arguments

            result = tools_map[name](**args)

            messages.append(
                {
                    "role": "tool",
                    "name": name,
                    "content": json.dumps(result)
                }
            )
