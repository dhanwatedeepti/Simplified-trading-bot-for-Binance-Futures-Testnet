#!/usr/bin/env python3
"""
Generates SIMULATED example log entries for one MARKET and one LIMIT order by
mocking the HTTP layer, so reviewers can see the exact log format without
needing live testnet credentials.

This does NOT hit the real Binance Testnet API. To produce real log entries,
set your credentials in .env and run cli.py directly instead.
"""

import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.logging_config import setup_logging, get_logger
from bot.client import BinanceFuturesClient
from bot.orders import OrderManager
from bot.validators import validate_order_request

logger = get_logger("example")


def fake_response(payload, status=200):
    resp = MagicMock()
    resp.ok = status < 400
    resp.status_code = status
    resp.json.return_value = payload
    resp.text = str(payload)
    return resp


def run_simulated_order(order_type, side, price=None):
    order_request = validate_order_request(
        symbol="BTCUSDT", side=side, order_type=order_type, quantity="0.01", price=price
    )
    client = BinanceFuturesClient(api_key="TESTNET_SIMULATED_KEY", api_secret="TESTNET_SIMULATED_SECRET")

    fake_payload = {
        "orderId": 123456789 if order_type == "MARKET" else 123456790,
        "symbol": "BTCUSDT",
        "status": "FILLED" if order_type == "MARKET" else "NEW",
        "side": side,
        "type": order_type,
        "origQty": "0.01",
        "executedQty": "0.01" if order_type == "MARKET" else "0.00",
        "avgPrice": "65123.40" if order_type == "MARKET" else "0.00",
        "price": price or "0",
    }

    with patch.object(client.session, "request", return_value=fake_response(fake_payload)):
        manager = OrderManager(client)
        result = manager.place_order(order_request)
    return result


if __name__ == "__main__":
    setup_logging(log_file=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs", "trading_bot.log"))
    logger.info("=== SIMULATED RUN: generating example log entries (no live network calls) ===")
    run_simulated_order("MARKET", "BUY")
    run_simulated_order("LIMIT", "SELL", price="65500")
    logger.info("=== SIMULATED RUN complete ===")
    print("Done. See logs/trading_bot.log")
