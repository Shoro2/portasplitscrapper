from portasplit_monitor.models import AvailabilityState, CheckResult


def test_should_alert_only_when_available() -> None:
    assert CheckResult(AvailabilityState.AVAILABLE, "https://example.com", "ok").should_alert
    assert not CheckResult(AvailabilityState.UNAVAILABLE, "https://example.com", "no").should_alert
    assert not CheckResult(AvailabilityState.UNKNOWN, "https://example.com", "?").should_alert
