from agent import run_agent


def run_test(prompt):

    print("=" * 70)
    print("USER:")
    print(prompt)
    print()

    result = run_agent(prompt)

    print("AGENT:")
    print(result)
    print()


tests = [

    # Market Data
    "What is the latest EUR/USD price?",

    "Show EUR/USD volatility.",

    "Show EUR/USD order book.",

    "List my open positions.",

    # Risk
    "Calculate portfolio risk.",

    # Trading
    "Trade EUR/USD with quantity 100000.",

    "Trade USD/JPY with quantity 75000.",

    # Multi-step reasoning
    """
    Check the EUR/USD net position,
    portfolio risk,
    volatility,
    then decide whether to BUY or SELL.
    """,

    """
    Execute a EUR/USD trade only if
    volatility is below 1.5 and
    net buying exceeds net selling.
    """,

    """
    Analyze USD/JPY,
    decide whether to trade,
    execute the trade,
    and explain your reasoning.
    """
]


if __name__ == "__main__":

    for test in tests:
        run_test(test)