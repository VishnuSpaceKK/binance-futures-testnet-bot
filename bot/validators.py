"""
Input validation for order parameters.

Kept separate from CLI parsing and from the API client so validation
rules can be unit tested in isolation and reused if a second entry
point (e.g. a future UI) is added.
"""

import re

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}

# Loose symbol check: uppercase letters/numbers, e.g. BTCUSDT, ETHUSDT.
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{5,20}$")


class ValidationError(ValueError):
    """Raised when user-supplied order parameters are invalid."""


def validate_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if not _SYMBOL_RE.match(symbol):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Expected format like 'BTCUSDT'."
        )
    return symbol


def validate_side(side: str) -> str:
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Invalid side '{side}'. Must be one of {VALID_SIDES}.")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. Must be one of {VALID_ORDER_TYPES}."
        )
    return order_type


def validate_quantity(quantity) -> float:
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be a number, got '{quantity}'.")
    if quantity <= 0:
        raise ValidationError("Quantity must be greater than 0.")
    return quantity


def _validate_positive_number(value, field_label: str, required: bool):
    """Shared logic behind validate_price / validate_stop_price — both are
    "required for certain order types, must be a positive number" fields
    that only differed by name and error text, so that's parameterized here.
    """
    if value is None:
        if required:
            raise ValidationError(f"{field_label} is required for this order type.")
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field_label} must be a number, got '{value}'.")
    if value <= 0:
        raise ValidationError(f"{field_label} must be greater than 0.")
    return value


def validate_price(price, required: bool):
    return _validate_positive_number(price, "Price", required)


def validate_stop_price(stop_price, required: bool):
    return _validate_positive_number(stop_price, "Stop price", required)


def validate_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price=None,
    stop_price=None,
) -> dict:
    """Validate a full set of order parameters and return them normalized.

    Raises ValidationError on the first problem found.
    """
    order_type = validate_order_type(order_type)

    validated = {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": order_type,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, required=(order_type in ("LIMIT", "STOP_LIMIT"))),
        "stop_price": validate_stop_price(stop_price, required=(order_type == "STOP_LIMIT")),
    }
    return validated
