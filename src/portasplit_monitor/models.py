from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class AvailabilityState(str, Enum):
    """Normalized result of a monitored cart-add attempt."""

    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class CheckResult:
    """Result emitted by a monitor check."""

    state: AvailabilityState
    url: str
    message: str
    screenshot_path: str | None = None

    @property
    def should_alert(self) -> bool:
        return self.state is AvailabilityState.AVAILABLE
