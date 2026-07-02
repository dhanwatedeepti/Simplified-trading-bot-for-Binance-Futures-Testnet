#!/usr/bin/env python3
"""
Quick sanity check: confirms the testnet API is reachable and that the
configured API key/secret can hit an authenticated (signed) endpoint.

Run before placing your first order:
    python scripts/check_connectivity.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

from bot.client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError
from bot.logging_config import setup_logging


def main() -> int:
    load_dotenv()
    setup_logging()

    api_key = os.environ.get("BINANCE_API_KEY")
    api_secret = os.environ.get("BINANCE_API_SECRET")
    base_url = os.environ.get("BINANCE_BASE_URL", "https://testnet.binancefuture.com")

    try:
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, base_url=base_url)
    except ValueError as exc:
        print(f"[FAILED] {exc}")
        return 1

    print(f"Checking connectivity to {base_url} ...")
    try:
        client.ping()
        print("[OK] Public endpoint reachable (ping).")

        server_time = client.server_time()
        print(f"[OK] Server time: {server_time.get('serverTime')}")

        balances = client.account_balance()
        print("[OK] Authenticated request succeeded. Futures wallet balances:")
        for asset in balances:
            if float(asset.get("balance", 0)) > 0:
                print(f"    {asset['asset']}: {asset['balance']}")
        print("\nSetup looks good — you're ready to place orders.")
        return 0

    except BinanceAPIError as exc:
        print(f"[FAILED] API rejected the request: {exc}")
        print("Double-check your API key/secret and that they're enabled for Futures.")
        return 1
    except BinanceNetworkError as exc:
        print(f"[FAILED] Network error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
