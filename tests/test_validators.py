"""
Unit tests for bot.validators. Run with:
    python -m unittest discover -s tests
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.validators import ValidationError, validate_order_request


class TestValidateOrderRequest(unittest.TestCase):
    def test_valid_market_order(self):
        req = validate_order_request("btcusdt", "buy", "market", "0.01")
        self.assertEqual(req.symbol, "BTCUSDT")
        self.assertEqual(req.side, "BUY")
        self.assertEqual(req.order_type, "MARKET")
        self.assertEqual(req.quantity, 0.01)
        self.assertIsNone(req.price)

    def test_valid_limit_order(self):
        req = validate_order_request("ETHUSDT", "SELL", "LIMIT", "1.5", price="3000")
        self.assertEqual(req.price, 3000.0)

    def test_limit_order_missing_price(self):
        with self.assertRaises(ValidationError):
            validate_order_request("ETHUSDT", "SELL", "LIMIT", "1.5")

    def test_invalid_side(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "HOLD", "MARKET", "1")

    def test_invalid_order_type(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "ICEBERG", "1")

    def test_negative_quantity(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "MARKET", "-1")

    def test_non_numeric_quantity(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "MARKET", "abc")

    def test_invalid_symbol_shape(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BT", "BUY", "MARKET", "1")

    def test_stop_limit_requires_stop_price(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "STOP_LIMIT", "1", price="100")

    def test_valid_stop_limit_order(self):
        req = validate_order_request(
            "BTCUSDT", "SELL", "STOP_LIMIT", "1", price="60000", stop_price="60500"
        )
        self.assertEqual(req.stop_price, 60500.0)


if __name__ == "__main__":
    unittest.main()
