"""Elapsed-day alignment including DST and invalid timestamps."""

from datetime import UTC, date, datetime, timedelta

import pytest

from app.engine.environment.timebase import build_timebase, validate_timebase


@pytest.mark.parametrize("days,length", [(1, 96), (2, 192), (7, 672)])
def test_timebase_lengths_and_midnight(days: int, length: int) -> None:
    stamps = build_timebase(date(2026, 6, 15), days=days)
    assert len(stamps) == length
    assert stamps[0].isoformat() == "2026-06-15T00:00:00+05:00"
    assert stamps[-1].hour == 23 and stamps[-1].minute == 45
    validate_timebase(stamps)


@pytest.mark.parametrize("start", [date(2026, 3, 8), date(2026, 11, 1)])
def test_dst_uses_96_distinct_elapsed_intervals(start: date) -> None:
    stamps = build_timebase(start, "America/New_York")
    epochs = [stamp.timestamp() for stamp in stamps]
    assert len(set(epochs)) == 96
    assert epochs[-1] - epochs[0] == 95 * 900
    validate_timebase(stamps)


@pytest.mark.parametrize("days", [0, 3, 8, True])
def test_invalid_horizon(days: int) -> None:
    with pytest.raises(ValueError):
        build_timebase(date(2026, 6, 15), days=days)


def test_timebase_rejects_missing_duplicate_naive_and_unaligned_steps() -> None:
    stamps = build_timebase(date(2026, 6, 15))
    for invalid in (
        stamps[:-1],
        (stamps[0], stamps[0], *stamps[2:]),
        tuple(stamp.replace(tzinfo=None) for stamp in stamps),
        tuple(stamp + timedelta(minutes=1) for stamp in stamps),
    ):
        with pytest.raises(ValueError):
            validate_timebase(invalid)
    with pytest.raises(ValueError, match="midnight"):
        build_timebase(date(2011, 12, 30), "Pacific/Apia")


def test_default_timezone_matches_the_requested_local_date() -> None:
    stamps = build_timebase(date(2026, 1, 1))
    assert stamps[0].astimezone(UTC) == datetime(2025, 12, 31, 19, tzinfo=UTC)
