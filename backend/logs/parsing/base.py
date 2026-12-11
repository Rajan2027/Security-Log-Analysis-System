"""Shared parser types: outcomes and the per-file parsing context."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

MONTHS = {
    name: number
    for number, name in enumerate(
        ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1
    )
}


@dataclass(slots=True)
class ParsedEvent:
    event_time: datetime  # timezone-aware, UTC
    hostname: str
    process: str
    pid: int | None
    username: str
    source_ip: str | None
    protocol: str
    category: str
    event_type: str
    severity: str
    message: str
    attributes: dict = field(default_factory=dict)


@dataclass(slots=True)
class ParseFailureInfo:
    reason: str


class ParseContext:
    """State for parsing ONE file: timezone, assumed year and year-rollover tracking.

    Traditional syslog timestamps ("Dec  4 05:12:01") carry neither year nor timezone, so both
    come from the upload form. Lines are expected in chronological order: when the month jumps
    BACK by six or more months the year is advanced (a Dec -> Jan rollover). Small out-of-order
    movements never advance the year.
    """

    ROLLOVER_MONTH_DROP = 6

    def __init__(self, timezone_name: str = "UTC", assumed_year: int | None = None):
        self.tz = ZoneInfo(timezone_name)  # raises for an unknown zone
        self.year = assumed_year
        self.rollovers = 0
        self._previous_month: int | None = None

    def note_month(self, month: int) -> None:
        if self.year is None:
            return
        if (
            self._previous_month is not None
            and self._previous_month - month >= self.ROLLOVER_MONTH_DROP
        ):
            self.year += 1
            self.rollovers += 1
        self._previous_month = month

    def localize(self, naive: datetime) -> tuple[datetime, dict]:
        """Attach the configured zone; report DST edge cases instead of hiding them."""
        local = naive.replace(tzinfo=self.tz)
        flags: dict = {}
        first = local.replace(fold=0).utcoffset()
        second = local.replace(fold=1).utcoffset()
        if first != second:
            # Either the clock was repeated (ambiguous) or skipped (non-existent).
            roundtrip = local.astimezone(UTC).astimezone(self.tz).replace(tzinfo=None)
            flags["timestamp_dst_issue"] = "nonexistent" if roundtrip != naive else "ambiguous"
        return local.astimezone(UTC), flags
