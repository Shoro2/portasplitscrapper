from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from .models import AvailabilityState, CheckResult

DEFAULT_TOOM_URL = "https://toom.de/p/split-klimaanlage-portasplit-cool-8000btuh/10515238"
UNAVAILABLE_TEXT = "Guter Geschmack spricht sich rum"
CART_TEXT_PATTERNS = [
    "Warenkorb",
    "Zum Warenkorb",
    "Artikel wurde deinem Warenkorb hinzugefügt",
]


if TYPE_CHECKING:
    from playwright.sync_api import Page
else:
    Page = Any


def _playwright_imports():
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright

    return PlaywrightTimeoutError, sync_playwright


def _dismiss_cookie_banner(page: Page, timeout_error: type[Exception]) -> None:
    """Best-effort dismissal for consent overlays without hiding real failures."""

    for label in ("Alle akzeptieren", "Akzeptieren", "Auswahl bestätigen"):
        try:
            page.get_by_role("button", name=label).click(timeout=2_000)
            return
        except timeout_error:
            continue


def check_toom_cart_add(
    url: str = DEFAULT_TOOM_URL,
    *,
    headless: bool = True,
    screenshot_path: str | Path | None = None,
    timeout_ms: int = 30_000,
) -> CheckResult:
    """Open the toom product page, click the order button, and classify the result.

    The current negative signal is toom's toast/message containing
    ``Guter Geschmack spricht sich rum``. The positive signal is a successful
    cart transition or cart confirmation after clicking ``In den Warenkorb``.
    """

    screenshot = Path(screenshot_path) if screenshot_path else None

    PlaywrightTimeoutError, sync_playwright = _playwright_imports()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=headless)
        page = browser.new_page(locale="de-DE", viewport={"width": 1280, "height": 900})
        page.set_default_timeout(timeout_ms)

        try:
            page.goto(url, wait_until="domcontentloaded")
            _dismiss_cookie_banner(page, PlaywrightTimeoutError)
            button = page.get_by_role("button", name="In den Warenkorb")
            button.wait_for(state="visible")
            button.click()

            try:
                page.wait_for_load_state("networkidle", timeout=5_000)
            except PlaywrightTimeoutError:
                pass

            body_text = page.locator("body").inner_text(timeout=5_000)
            current_url = page.url

            if UNAVAILABLE_TEXT in body_text:
                state = AvailabilityState.UNAVAILABLE
                message = "toom meldet nach dem Klick, dass der Artikel nicht mehr verfügbar ist."
            elif any(pattern in body_text for pattern in CART_TEXT_PATTERNS) and "warenkorb" in current_url.lower():
                state = AvailabilityState.AVAILABLE
                message = "Nach dem Klick wurde eine Warenkorb-Seite erreicht."
            elif "warenkorb" in current_url.lower():
                state = AvailabilityState.AVAILABLE
                message = "Die URL deutet auf einen erfolgreichen Warenkorb-Übergang hin."
            elif any(pattern in body_text for pattern in CART_TEXT_PATTERNS) and UNAVAILABLE_TEXT not in body_text:
                state = AvailabilityState.AVAILABLE
                message = "Die Seite zeigt eine Warenkorb-Bestätigung ohne Nicht-verfügbar-Fehler."
            else:
                state = AvailabilityState.UNKNOWN
                message = "Weder Nicht-verfügbar-Fehler noch Warenkorb-Erfolg wurden eindeutig erkannt."

            if screenshot:
                screenshot.parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(screenshot), full_page=True)

            return CheckResult(state=state, url=url, message=message, screenshot_path=str(screenshot) if screenshot else None)
        finally:
            browser.close()
