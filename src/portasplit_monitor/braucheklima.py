from __future__ import annotations

import html
import re
import urllib.request
from dataclasses import dataclass

BRAUCHEKLIMA_URL = "https://braucheklima.de/"
PRODUCT_COOL = "Portasplit Cool"
DEALER_HEADING_RE = re.compile(r"^(Amazon|Bauhaus|Hornbach|Toom|OBI|Hagebau|Globus Baumarkt)(?:\s|$).*")
AVAILABLE_RE = re.compile(r"(?P<qty>\d+)x\s+verfügbar|\bVerfügbar\b", re.IGNORECASE)
PRICE_RE = re.compile(r"\d{1,4},\d{2}\s*€")


@dataclass(frozen=True)
class DealerAvailability:
    """Normalized availability row from braucheklima.de."""

    dealer: str
    product: str
    status: str
    price: str | None = None
    url: str | None = None

    @property
    def is_available(self) -> bool:
        return bool(AVAILABLE_RE.search(self.status)) and "nicht verfügbar" not in self.status.lower()


def fetch_braucheklima_html(url: str = BRAUCHEKLIMA_URL, timeout_seconds: int = 20) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "portasplit-monitor/0.1 (+https://braucheklima.de/)",
            "Accept-Language": "de-DE,de;q=0.9,en;q=0.7",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
        return response.read().decode("utf-8", errors="replace")


def html_to_lines(markup: str) -> list[str]:
    """Convert enough HTML/markdown-ish text to lines for the public page table."""

    text = re.sub(r"<\s*br\s*/?>", "\n", markup, flags=re.IGNORECASE)
    text = re.sub(r"</(p|div|li|tr|td|th|h[1-6]|section|article)>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return [line.strip() for line in text.splitlines() if line.strip()]


def parse_cool_availabilities(markup_or_text: str) -> list[DealerAvailability]:
    """Parse public braucheklima.de output for PortaSplit Cool dealer rows.

    The site currently exposes availability in the rendered public page. This
    parser deliberately consumes text/HTML instead of depending on private
    frontend internals, so we can later swap in a JSON API fetcher without
    changing the downstream monitor pipeline.
    """

    lines = html_to_lines(markup_or_text)
    rows: list[DealerAvailability] = []
    current_dealer: str | None = None

    for index, line in enumerate(lines):
        dealer_match = DEALER_HEADING_RE.match(line)
        if dealer_match:
            current_dealer = line
            continue

        if line != PRODUCT_COOL or current_dealer is None:
            continue

        status = _next_status_line(lines, index + 1)
        if status is None:
            continue
        price_match = PRICE_RE.search(status)
        rows.append(
            DealerAvailability(
                dealer=current_dealer,
                product=PRODUCT_COOL,
                status=status,
                price=price_match.group(0) if price_match else None,
            )
        )

    return rows


def available_cool_dealers(markup_or_text: str) -> list[DealerAvailability]:
    return [row for row in parse_cool_availabilities(markup_or_text) if row.is_available]


def _next_status_line(lines: list[str], start_index: int) -> str | None:
    for line in lines[start_index : start_index + 5]:
        if line in {"Portasplit", PRODUCT_COOL, "Universalhalterung", "* * *"}:
            continue
        if line.startswith("Direkte Online-Verfügbarkeit"):
            continue
        return line
    return None
