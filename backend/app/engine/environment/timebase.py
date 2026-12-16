"""Fixed elapsed-time horizons with explicit local dates and timezone conversion."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

STEP_SECONDS = 900
STEPS_PER_DAY = 96
STEP_HOURS = 0.25


def build_timebase(
    start_date: date, timezone: str = "Asia/Karachi", *, days: int = 1
) -> tuple[datetime, ...]:
    if type(days) is not int or days not in (1, 2, 7):
        raise ValueError("weather horizons must be 1, 2 or 7 days")
    zone = ZoneInfo(timezone)
    start = datetime.combine(start_date, time.min, zone)
    utc_start = start.astimezone(UTC)
    if utc_start.astimezone(zone).replace(tzinfo=None) != start.replace(tzinfo=None):
        raise ValueError("the requested date has no valid local midnight")
    return tuple(
        (utc_start + timedelta(seconds=index * STEP_SECONDS)).astimezone(zone)
        for index in range(days * STEPS_PER_DAY)
    )


def validate_timebase(timestamps: tuple[datetime, ...]) -> None:
    if len(timestamps) not in (96, 192, 672):
        raise ValueError("timebase must contain 96, 192 or 672 intervals")
    if any(stamp.utcoffset() is None for stamp in timestamps):
        raise ValueError("timestamps must be timezone-aware")
    if any(stamp.second or stamp.microsecond or stamp.minute % 15 for stamp in timestamps):
        raise ValueError("timestamps must align to the local 15-minute grid")
    if any(
        right.timestamp() - left.timestamp() != STEP_SECONDS
        for left, right in zip(timestamps, timestamps[1:], strict=False)
    ):
        raise ValueError("timestamps must be consecutive elapsed 15-minute intervals")
