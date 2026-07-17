"""
Order placement logic. Translates validated CLI input into a Binance
futures order request, submits it via the client layer, and formats
the response for display / logging.
"""

import logging
import time
from dataclasses import dataclass
from typing import Optional

from bot.client import BinanceClientError, FuturesTestnetClient

logger = logging.getLogger("trading_bot.orders")

# MARKET orders normally fill within milliseconds, but Binance's create-order
# response is a snapshot taken at accept time — it can still show status=NEW
# with no fill data if the matching engine hasn't caught up yet. A short
# poll after submission is the standard way to get the settled result.
MARKET_ORDER_POLL_ATTEMPTS = 3
MARKET_ORDER_POLL_DELAY_SECONDS = 0.5


@dataclass
class OrderRequest:
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None

    def to_binance_params(self) -> dict:
        """Map internal order type names to the Binance futures API schema."""
        params = {
            "symbol": self.symbol,
            "side": self.side,
            "quantity": self.quantity,
        }

        if self.order_type == "MARKET":
            params["type"] = "MARKET"
        elif self.order_type == "LIMIT":
            params["type"] = "LIMIT"
            params["price"] = self.price
            params["timeInForce"] = "GTC"
        elif self.order_type == "STOP_LIMIT":
            # Binance futures calls a stop-limit order type "STOP"
            # (as opposed to "STOP_MARKET", which has no limit price).
            params["type"] = "STOP"
            params["price"] = self.price
            params["stopPrice"] = self.stop_price
            params["timeInForce"] = "GTC"
        else:
            raise ValueError(f"Unsupported order type: {self.order_type}")

        return params

    def summary(self) -> str:
        parts = [
            f"symbol={self.symbol}",
            f"side={self.side}",
            f"type={self.order_type}",
            f"quantity={self.quantity}",
        ]
        if self.price is not None:
            parts.append(f"price={self.price}")
        if self.stop_price is not None:
            parts.append(f"stop_price={self.stop_price}")
        return ", ".join(parts)


class OrderResult:
    """Normalizes a Binance order response for display, regardless of
    which fields happen to be populated (executedQty/avgPrice are often
    zero/absent for LIMIT orders that haven't filled yet)."""

    def __init__(self, raw: dict):
        self.raw = raw
        self.order_id = raw.get("orderId")
        self.status = raw.get("status")
        self.executed_qty = raw.get("executedQty")
        self.avg_price = raw.get("avgPrice")

    def summary(self) -> str:
        return (
            f"orderId={self.order_id}, status={self.status}, "
            f"executedQty={self.executed_qty}, avgPrice={self.avg_price}"
        )


def place_order(client: FuturesTestnetClient, request: OrderRequest) -> OrderResult:
    """Submit an order request and return a normalized result.

    Raises BinanceClientError on API/network failure — callers decide
    how to present that to the user.
    """
    logger.info("Placing order: %s", request.summary())
    params = request.to_binance_params()

    try:
        raw_response = client.place_order(**params)
    except BinanceClientError:
        logger.exception("Order failed: %s", request.summary())
        raise

    result = OrderResult(raw_response)

    # For MARKET orders specifically, chase down the settled fill if the
    # initial response caught the order before it matched.
    if request.order_type == "MARKET" and result.status not in ("FILLED", "PARTIALLY_FILLED"):
        result = _poll_for_fill(client, request.symbol, result)

    logger.info("Order placed successfully: %s", result.summary())
    return result


def _poll_for_fill(
    client: FuturesTestnetClient, symbol: str, initial_result: "OrderResult"
) -> "OrderResult":
    """Re-query a just-placed order a few times to catch its settled fill
    status. Only used for MARKET orders, which should fill almost
    immediately — LIMIT/STOP orders legitimately sit at NEW until the
    market reaches their price, so polling them here would be pointless.
    """
    if initial_result.order_id is None:
        return initial_result

    last_result = initial_result
    for attempt in range(1, MARKET_ORDER_POLL_ATTEMPTS + 1):
        time.sleep(MARKET_ORDER_POLL_DELAY_SECONDS)
        try:
            raw = client.get_order(symbol, initial_result.order_id)
        except BinanceClientError as exc:
            logger.warning("Status poll attempt %d failed: %s", attempt, exc)
            continue

        last_result = OrderResult(raw)
        if last_result.status in ("FILLED", "PARTIALLY_FILLED"):
            logger.debug("Order settled after %d poll attempt(s)", attempt)
            return last_result

    logger.warning(
        "Order %s still not FILLED after %d poll attempts — returning last "
        "known status (%s). This can happen on the testnet if there's no "
        "matching liquidity at the current price.",
        initial_result.order_id,
        MARKET_ORDER_POLL_ATTEMPTS,
        last_result.status,
    )
    return last_result
