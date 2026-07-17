#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet trading bot.

Examples:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

    python cli.py --symbol BTCUSDT --side SELL --type LIMIT \\
        --quantity 0.01 --price 30000

    python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT \\
        --quantity 0.01 --price 29000 --stop-price 29500
"""

import argparse
import os
import sys

from bot.client import BinanceClientError, FuturesTestnetClient
from bot.interactive import run_interactive_flow
from bot.logging_config import setup_logging
from bot.orders import OrderRequest, place_order
from bot.validators import ValidationError, validate_order_params


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place MARKET, LIMIT, or STOP_LIMIT orders on Binance "
        "Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", required=False, help="e.g. BTCUSDT")
    parser.add_argument(
        "--side", required=False, choices=["BUY", "SELL", "buy", "sell"]
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        required=False,
        choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
    )
    parser.add_argument("--quantity", required=False, help="Order quantity, e.g. 0.01")
    parser.add_argument(
        "--price", required=False, help="Required for LIMIT and STOP_LIMIT orders"
    )
    parser.add_argument(
        "--stop-price",
        dest="stop_price",
        required=False,
        help="Required for STOP_LIMIT orders (trigger price)",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Walk through building the order with prompts instead of flags",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (file log always captures DEBUG)",
    )
    return parser


def _fail(logger, prefix: str, exc: Exception) -> int:
    """Log + print a user-facing failure and return the exit code for it.

    Every failure branch in main() did the same three things (log it,
    print it, return 1) with only the message prefix differing — that's
    consolidated here instead of repeated at each call site.
    """
    logger.error("%s: %s", prefix, exc)
    print(f"\n {prefix}: {exc}\n")
    return 1


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    logger = setup_logging(args.log_level)

    # Running with zero arguments (just `python cli.py`) is treated as an
    # implicit request for the guided flow — same as passing --interactive.
    ran_with_no_args = argv is None and len(sys.argv) == 1
    use_interactive = args.interactive or ran_with_no_args

    # --- 1. Gather + validate input -----------------------------------------
    if use_interactive:
        try:
            validated = run_interactive_flow()
        except KeyboardInterrupt:
            print()
            return 1
    else:
        missing = [
            name
            for name, value in (
                ("--symbol", args.symbol),
                ("--side", args.side),
                ("--type", args.order_type),
                ("--quantity", args.quantity),
            )
            if value is None
        ]
        if missing:
            return _fail(
                logger,
                "Input error",
                f"Missing required argument(s): {', '.join(missing)}. "
                "Run with --interactive for a guided prompt instead.",
            )
        try:
            validated = validate_order_params(
                symbol=args.symbol,
                side=args.side,
                order_type=args.order_type,
                quantity=args.quantity,
                price=args.price,
                stop_price=args.stop_price,
            )
        except ValidationError as exc:
            return _fail(logger, "Input error", exc)

    request = OrderRequest(
        symbol=validated["symbol"],
        side=validated["side"],
        order_type=validated["order_type"],
        quantity=validated["quantity"],
        price=validated["price"],
        stop_price=validated["stop_price"],
    )

    print("\n--- Order Request ---")
    print(request.summary())

    # --- 2. Build client -----------------------------------------------------
    api_key = os.getenv("BINANCE_TESTNET_API_KEY")
    api_secret = os.getenv("BINANCE_TESTNET_API_SECRET")

    try:
        client = FuturesTestnetClient(api_key, api_secret)
    except BinanceClientError as exc:
        return _fail(logger, "Setup error", exc)

    # --- 3. Place order --------------------------------------------------
    try:
        result = place_order(client, request)
    except BinanceClientError as exc:
        return _fail(logger, "Order failed", exc)
    except Exception as exc:  # noqa: BLE001 - final safety net for network/etc.
        logger.exception("Unexpected error while placing order")
        return _fail(logger, "Unexpected error", exc)

    print("\n--- Order Response ---")
    print(result.summary())
    print("\n Order placed successfully.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
