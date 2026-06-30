from __future__ import annotations

import argparse
import sys
import urllib.error

from .models import AvailabilityState
from .notifier import build_notifier
from .braucheklima import available_cool_dealers, fetch_braucheklima_html
from .toom import DEFAULT_TOOM_URL, check_toom_cart_add


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Monitor Midea PortaSplit orderability.")
    parser.add_argument("--url", default=DEFAULT_TOOM_URL, help="Product URL to check.")
    parser.add_argument("--headed", action="store_true", help="Run browser visibly for debugging.")
    parser.add_argument("--screenshot", help="Optional path to write a diagnostic screenshot.")
    parser.add_argument("--timeout-ms", type=int, default=30_000, help="Playwright action timeout.")
    parser.add_argument(
        "--list-braucheklima-cool",
        action="store_true",
        help="List dealers that braucheklima.de currently reports as PortaSplit Cool available.",
    )
    parser.add_argument(
        "--alert-on-available",
        action="store_true",
        help="Send an alert via PORTASPLIT_WEBHOOK_URL or stdout when orderable.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.list_braucheklima_cool:
        try:
            rows = available_cool_dealers(fetch_braucheklima_html())
        except urllib.error.URLError as exc:
            print(f"Could not fetch braucheklima.de: {exc}", file=sys.stderr)
            return 1
        if not rows:
            print("No braucheklima.de PortaSplit Cool availability rows found.")
            return 0
        for row in rows:
            price = f" price={row.price}" if row.price else ""
            print(f"dealer={row.dealer} status={row.status}{price}")
        return 0

    result = check_toom_cart_add(
        args.url,
        headless=not args.headed,
        screenshot_path=args.screenshot,
        timeout_ms=args.timeout_ms,
    )
    print(f"state={result.state.value} url={result.url} message={result.message}")
    if result.screenshot_path:
        print(f"screenshot={result.screenshot_path}")

    if args.alert_on_available and result.should_alert:
        build_notifier().notify(result)

    if result.state is AvailabilityState.AVAILABLE:
        return 2
    if result.state is AvailabilityState.UNKNOWN:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
