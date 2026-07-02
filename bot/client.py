"""
Thin wrapper around the Binance Futures (USDT-M) REST API.

Deliberately implemented with plain `requests` calls rather than the
`python-binance` SDK so the request/response cycle (signing, headers, error
shapes) is fully visible and easy to log/debug. Swapping this out for
`python-binance` later would only require changing this one file.

Docs: https://binance-docs.github.io/apidocs/testnet/en/
"""

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import get_logger

logger = get_logger("client")

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_RECV_WINDOW = 5000
DEFAULT_TIMEOUT = 10  # seconds


class BinanceAPIError(Exception):
    """Raised when Binance returns a well-formed error response (4xx/5xx with JSON body)."""

    def __init__(self, status_code: int, code: Optional[int], message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {status_code} (code={code}): {message}")


class BinanceNetworkError(Exception):
    """Raised on connection errors, timeouts, or other transport-level failures."""


class BinanceFuturesClient:
    """
    Minimal authenticated REST client for Binance USDT-M Futures.

    Handles:
      - HMAC-SHA256 request signing
      - timestamp / recvWindow parameters
      - consistent error translation (network vs. API errors)
      - structured logging of every outbound request and inbound response
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = DEFAULT_BASE_URL,
        recv_window: int = DEFAULT_RECV_WINDOW,
        timeout: int = DEFAULT_TIMEOUT,
    ):
        if not api_key or not api_secret:
            raise ValueError(
                "API key/secret are required. Set BINANCE_API_KEY and "
                "BINANCE_API_SECRET (see .env.example)."
            )
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.recv_window = recv_window
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # -- internals -----------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params = dict(params)
        params["timestamp"] = int(time.time() * 1000)
        params.setdefault("recvWindow", self.recv_window)
        query_string = urlencode(params, doseq=True)
        signature = hmac.new(
            self.api_secret.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        params = params or {}
        if signed:
            params = self._sign(params)

        # Redact secrets before logging.
        safe_params = {k: v for k, v in params.items() if k != "signature"}
        logger.debug("REQUEST %s %s params=%s", method, url, safe_params)

        try:
            response = self.session.request(method, url, params=params, timeout=self.timeout)
        except requests.exceptions.Timeout as exc:
            logger.error("Network timeout calling %s %s: %s", method, url, exc)
            raise BinanceNetworkError(f"Request to {path} timed out after {self.timeout}s") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error calling %s %s: %s", method, url, exc)
            raise BinanceNetworkError(f"Could not connect to {self.base_url}: {exc}") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected network error calling %s %s: %s", method, url, exc)
            raise BinanceNetworkError(str(exc)) from exc

        logger.debug("RESPONSE %s %s status=%s body=%s", method, url, response.status_code, response.text)

        try:
            body = response.json()
        except ValueError:
            body = {}

        if not response.ok:
            code = body.get("code") if isinstance(body, dict) else None
            message = body.get("msg", response.text) if isinstance(body, dict) else response.text
            logger.error(
                "API error on %s %s -> status=%s code=%s msg=%s",
                method, url, response.status_code, code, message,
            )
            raise BinanceAPIError(response.status_code, code, message)

        return body

    # -- public endpoints -----------------------------------------------

    def ping(self) -> Dict[str, Any]:
        """Test connectivity to the REST API."""
        return self._request("GET", "/fapi/v1/ping")

    def server_time(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v1/time")

    def exchange_info(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v1/exchangeInfo")

    # -- signed / account endpoints --------------------------------------

    def account_balance(self) -> Any:
        return self._request("GET", "/fapi/v2/balance", signed=True)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """
        Place an order on /fapi/v1/order.

        order_type: MARKET | LIMIT | STOP (stop-limit, Binance API name "STOP")
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "STOP" if order_type == "STOP_LIMIT" else order_type,
            "quantity": quantity,
        }
        if order_type in ("LIMIT", "STOP_LIMIT"):
            params["price"] = price
            params["timeInForce"] = time_in_force
        if order_type == "STOP_LIMIT":
            params["stopPrice"] = stop_price

        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        return self._request(
            "GET", "/fapi/v1/order", params={"symbol": symbol, "orderId": order_id}, signed=True
        )
