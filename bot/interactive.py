"""
Interactive prompt-driven flow, used when the CLI is run without
arguments. Reuses the exact same field validators as the argparse path
(bot.validators) so both entry points enforce identical rules — this
file only handles the asking/re-asking loop around them.
"""

from bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

SIDE_MENU = {"1": "BUY", "2": "SELL"}
TYPE_MENU = {"1": "MARKET", "2": "LIMIT", "3": "STOP_LIMIT"}


def _prompt_menu(title: str, options: dict) -> str:
    """Numbered menu — used for fields with a small fixed set of valid
    values (side, order type), where free-text entry only invites typos.
    """
    print(f"\n{title}")
    for key, value in options.items():
        print(f"  {key}) {value}")
    while True:
        choice = input("Enter choice: ").strip()
        if choice in options:
            return options[choice]
        print(f" Invalid choice '{choice}'. Pick one of: {', '.join(options)}")


def _prompt_field(label: str, validator_fn, **validator_kwargs):
    """Ask for a free-text field, validate it immediately, and re-ask on
    failure — showing the specific validation error each time, rather
    than a generic 'try again', so the user knows exactly what to fix.
    """
    while True:
        raw = input(f"{label}: ").strip()
        try:
            return validator_fn(raw, **validator_kwargs)
        except ValidationError as exc:
            print(f" {exc}")


def run_interactive_flow() -> dict:
    """Walk the user through building one order, field by field, with
    validation on each entry rather than all at the end.

    Returns the same validated dict shape as validate_order_params(),
    so cli.py can hand it straight to OrderRequest either way.
    """
    print("=" * 50)
    print(" Binance Futures Testnet — Interactive Order Entry")
    print("=" * 50)

    symbol = _prompt_field("Symbol (e.g. BTCUSDT)", validate_symbol)
    side = validate_side(_prompt_menu("Side:", SIDE_MENU))
    order_type = validate_order_type(_prompt_menu("Order type:", TYPE_MENU))
    quantity = _prompt_field("Quantity (e.g. 0.01)", validate_quantity)

    price = None
    if order_type in ("LIMIT", "STOP_LIMIT"):
        price = _prompt_field(
            f"Price (required for {order_type})", validate_price, required=True
        )

    stop_price = None
    if order_type == "STOP_LIMIT":
        stop_price = _prompt_field(
            "Stop price (trigger price)", validate_stop_price, required=True
        )

    validated = {
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": price,
        "stop_price": stop_price,
    }

    print("\n--- Confirm Order ---")
    print(f"  Symbol:     {validated['symbol']}")
    print(f"  Side:       {validated['side']}")
    print(f"  Type:       {validated['order_type']}")
    print(f"  Quantity:   {validated['quantity']}")
    if validated["price"] is not None:
        print(f"  Price:      {validated['price']}")
    if validated["stop_price"] is not None:
        print(f"  Stop price: {validated['stop_price']}")

    while True:
        confirm = input("\nSubmit this order? [y/N]: ").strip().lower()
        if confirm in ("y", "yes"):
            return validated
        if confirm in ("", "n", "no"):
            print("Cancelled.")
            raise KeyboardInterrupt
        print(" Please answer y or n.")
