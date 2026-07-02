"""
Order placement orchestration: ties validated input to the API client,
logs the request/response cycle, and formats output for the CLI layer.
"""

from dataclasses import dataclass
from typing import Any, Dict, Optional

from bot.client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError
from bot.logging_config import get_logger
from bot.validators import OrderRequest

logger = get_logger("orders")


@dataclass
class OrderResult:
    success: bool
    request: OrderRequest
    raw_response: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None

    @property
    def order_id(self):
        return self.raw_response.get("orderId") if self.raw_response else None

    @property
    def status(self):
        return self.raw_response.get("status") if self.raw_response else None

    @property
    def executed_qty(self):
        return self.raw_response.get("executedQty") if self.raw_response else None

    @property
    def avg_price(self):
        if not self.raw_response:
            return None
        # Binance futures returns avgPrice as string; "0" means unfilled/market-still-pending.
        return self.raw_response.get("avgPrice")


class OrderManager:
    """High-level order operations used by the CLI (or any future caller)."""

    def __init__(self, client: BinanceFuturesClient):
        self.client = client

    def place_order(self, order_request: OrderRequest) -> OrderResult:
        logger.info(
            "Placing order: symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
            order_request.symbol,
            order_request.side,
            order_request.order_type,
            order_request.quantity,
            order_request.price,
            order_request.stop_price,
        )
        try:
            response = self.client.place_order(
                symbol=order_request.symbol,
                side=order_request.side,
                order_type=order_request.order_type,
                quantity=order_request.quantity,
                price=order_request.price,
                stop_price=order_request.stop_price,
            )
            logger.info(
                "Order placed successfully: orderId=%s status=%s",
                response.get("orderId"),
                response.get("status"),
            )
            return OrderResult(success=True, request=order_request, raw_response=response)

        except BinanceAPIError as exc:
            logger.error("Order rejected by Binance: %s", exc)
            return OrderResult(success=False, request=order_request, error_message=str(exc))

        except BinanceNetworkError as exc:
            logger.error("Order failed due to network error: %s", exc)
            return OrderResult(success=False, request=order_request, error_message=str(exc))

        except Exception as exc:  # noqa: BLE001 - last-resort safety net, always logged
            logger.exception("Unexpected error while placing order")
            return OrderResult(
                success=False, request=order_request, error_message=f"Unexpected error: {exc}"
            )
