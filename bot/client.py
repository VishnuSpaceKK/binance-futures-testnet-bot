"""
Thin wrapper around python-binance's Client, scoped to USDT-M Futures
Testnet. Keeping this as its own layer means orders.py and cli.py never
touch the binance library directly — if we ever swap to raw REST calls
or a different SDK, only this file changes.
"""

import logging

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com/fapi"

logger = logging.getLogger("trading_bot.client")


class BinanceClientError(Exception):
    """Raised when the Binance API call fails (auth, network, or API error)."""


class FuturesTestnetClient:
    """Wraps a python-binance Client configured for the Futures Testnet."""

    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise BinanceClientError(
                "API key/secret not provided. Set BINANCE_TESTNET_API_KEY and "
                "BINANCE_TESTNET_API_SECRET environment variables."
            )
        self._client = Client(api_key, api_secret, testnet=True)
        self._client.FUTURES_URL = FUTURES_TESTNET_BASE_URL

    def ping(self) -> dict:
        """Check connectivity to the public futures endpoint."""
        logger.debug("REQUEST ping -> futures_time()")
        try:
            result = self._client.futures_time()
            logger.debug("RESPONSE ping -> %s", result)
            return result
        except (BinanceAPIException, BinanceRequestException) as exc:
            logger.error("ping failed: %s", exc)
            raise BinanceClientError(f"Failed to reach testnet API: {exc}") from exc

    def place_order(self, **params) -> dict:
        """Submit an order to the futures testnet.

        params follows the Binance futures_create_order() signature, e.g.:
            symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.01
            symbol="BTCUSDT", side="BUY", type="LIMIT", quantity=0.01,
                price="30000", timeInForce="GTC"
        """
        logger.debug("REQUEST place_order -> %s", params)
        try:
            result = self._client.futures_create_order(**params)
            logger.debug("RESPONSE place_order -> %s", result)
            return result
        except (BinanceAPIException, BinanceRequestException) as exc:
            logger.error("place_order failed for params=%s: %s", params, exc)
            raise BinanceClientError(f"Order placement failed: {exc}") from exc

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Fetch the latest status of a previously placed order."""
        logger.debug("REQUEST get_order -> symbol=%s order_id=%s", symbol, order_id)
        try:
            result = self._client.futures_get_order(symbol=symbol, orderId=order_id)
            logger.debug("RESPONSE get_order -> %s", result)
            return result
        except (BinanceAPIException, BinanceRequestException) as exc:
            logger.error("get_order failed for order_id=%s: %s", order_id, exc)
            raise BinanceClientError(f"Failed to fetch order status: {exc}") from exc
