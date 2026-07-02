#!/usr/bin/env python3
"""
CLI entry point for the simplified Binance Futures Testnet trading bot.

Examples
--------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000

Stop-limit order (bonus order type):
    python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \\
        --quantity 0.01 --price 60000 --stop-price 60500
"""

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient
from bot.logging_config import setup_logging
from bot.orders import OrderManager
from bot.validators import ValidationError, validate_order_request

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place MARKET / LIMIT / STOP_LIMIT orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"])
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
    )
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.01")
    parser.add_argument("--price", help="Limit price. Required for LIMIT and STOP_LIMIT orders.")
    parser.add_argument(
        "--stop-price", dest="stop_price", help="Stop trigger price. Required for STOP_LIMIT orders."
    )
    parser.add_argument(
        "--base-url",
        default=os.environ.get("BINANCE_BASE_URL", DEFAULT_BASE_URL),
        help=f"API base URL (default: {DEFAULT_BASE_URL})",
    )
    return parser


def print_summary(title: str, rows: dict) -> None:
    print(f"\n{title}")
    print("-" * len(title))
    width = max(len(k) for k in rows) + 2
    for key, value in rows.items():
        print(f"{key.ljust(width)}: {value}")


def main(argv=None) -> int:
    load_dotenv()  # picks up BINANCE_API_KEY / BINANCE_API_SECRET from .env if present
    logger = setup_logging()
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    # --- Validate input --------------------------------------------------
    try:
        order_request = validate_order_request(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"\n[FAILED] Invalid input: {exc}")
        return 1

    print_summary(
        "Order Request Summary",
        {
            "Symbol": order_request.symbol,
            "Side": order_request.side,
            "Type": order_request.order_type,
            "Quantity": order_request.quantity,
            "Price": order_request.price if order_request.price is not None else "-",
            "Stop Price": order_request.stop_price if order_request.stop_price is not None else "-",
        },
    )

    # --- Load credentials --------------------------------------------------
    api_key = os.environ.get("BINANCE_API_KEY")
    api_secret = os.environ.get("BINANCE_API_SECRET")

    try:
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, base_url=args.base_url)
    except ValueError as exc:
        logger.error("Client initialization failed: %s", exc)
        print(f"\n[FAILED] {exc}")
        return 1

    # --- Place order --------------------------------------------------
    manager = OrderManager(client)
    result = manager.place_order(order_request)

    if result.success:
        print_summary(
            "Order Response",
            {
                "Order ID": result.order_id,
                "Status": result.status,
                "Executed Qty": result.executed_qty,
                "Avg Price": result.avg_price if result.avg_price not in (None, "0") else "N/A (pending fill)",
            },
        )
        print("\n[SUCCESS] Order placed successfully.\n")
        return 0
    else:
        print(f"\n[FAILED] Order was not placed: {result.error_message}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
