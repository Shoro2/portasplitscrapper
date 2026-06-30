from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass
from typing import Protocol

from .models import CheckResult


class Notifier(Protocol):
    def notify(self, result: CheckResult) -> None: ...


@dataclass(frozen=True)
class ConsoleNotifier:
    """Simple notifier for the PoC; suitable for cron/systemd logs."""

    def notify(self, result: CheckResult) -> None:
        print(f"ALARM: PortaSplit likely orderable: {result.url}\n{result.message}")


@dataclass(frozen=True)
class WebhookNotifier:
    """POST an alert payload to a user-provided webhook URL via curl."""

    webhook_url: str

    def notify(self, result: CheckResult) -> None:
        payload = json.dumps(
            {"state": result.state.value, "url": result.url, "message": result.message},
            ensure_ascii=False,
        )
        subprocess.run(
            [
                "curl",
                "--fail",
                "--silent",
                "--show-error",
                "-X",
                "POST",
                "-H",
                "Content-Type: application/json",
                "--data",
                payload,
                self.webhook_url,
            ],
            check=True,
        )


def build_notifier() -> Notifier:
    webhook_url = os.getenv("PORTASPLIT_WEBHOOK_URL")
    if webhook_url:
        return WebhookNotifier(webhook_url=webhook_url)
    return ConsoleNotifier()
