from datetime import datetime
import random

MARKET_DATA = {
    "EUR/USD": {
        "price": 1.1742,
        "net_buy": 12_500_000,
        "net_sell": 8_100_000,
        "volatility": 1.1
    },
    "USD/JPY": {
        "price": 149.82,
        "net_buy": 6_500_000,
        "net_sell": 10_200_000,
        "volatility": 1.4
    }
}

OPEN_POSITIONS = []


def get_net_position(currency_pair: str):
    data = MARKET_DATA[currency_pair]
    return {
        "currency_pair": currency_pair,
        "net_buy": data["net_buy"],
        "net_sell": data["net_sell"]
    }


def get_latest_price(currency_pair: str):
    return {
        "currency_pair": currency_pair,
        "price": MARKET_DATA[currency_pair]["price"]
    }


def get_volatility(currency_pair: str):
    return {
        "currency_pair": currency_pair,
        "volatility": MARKET_DATA[currency_pair]["volatility"]
    }


def get_order_book(currency_pair: str):
    price = MARKET_DATA[currency_pair]["price"]

    return {
        "best_bid": round(price - 0.0001, 5),
        "best_ask": round(price + 0.0001, 5),
        "bid_volume": random.randint(500000, 2000000),
        "ask_volume": random.randint(500000, 2000000)
    }


def get_open_positions():
    return OPEN_POSITIONS


def calculate_risk(currency_pair: str):
    exposure = sum(position["quantity"] for position in OPEN_POSITIONS)

    return {
        "currency_pair": currency_pair,
        "portfolio_exposure": exposure,
        "risk_percent": round(exposure / 10_000_000 * 100, 2)
    }


def place_buy_order(currency_pair: str, quantity: int):
    OPEN_POSITIONS.append({
        "pair": currency_pair,
        "side": "BUY",
        "quantity": quantity
    })

    return {
        "status": "SUCCESS",
        "side": "BUY",
        "pair": currency_pair,
        "quantity": quantity,
        "timestamp": datetime.utcnow().isoformat()
    }


def place_sell_order(currency_pair: str, quantity: int):
    OPEN_POSITIONS.append({
        "pair": currency_pair,
        "side": "SELL",
        "quantity": quantity
    })

    return {
        "status": "SUCCESS",
        "side": "SELL",
        "pair": currency_pair,
        "quantity": quantity,
        "timestamp": datetime.utcnow().isoformat()
    }