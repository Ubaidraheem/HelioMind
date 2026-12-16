"""Schedule input integrity, including daily coverage and midnight wrap."""

import pytest
from pydantic import ValidationError

from app.domain.presets import example_tariff
from app.domain.schedules import DutyPeriod, DutyProfile, OccupancySchedule, TimeWindow


@pytest.mark.parametrize(
    "start,end", [(0, 0), (1440, 0), (-15, 60), (0, 1441), (10, 60), (0, 16), (True, 60)]
)
def test_time_window_rejects_ambiguous_or_unaligned_bounds(start: int, end: int) -> None:
    with pytest.raises(ValidationError):
        TimeWindow(start_minute=start, end_minute=end)


def test_midnight_and_full_day_have_unambiguous_segments() -> None:
    wrapped = TimeWindow(start_minute=1320, end_minute=480)
    assert wrapped.duration_minutes == 600
    assert wrapped.segments() == ((1320, 1440), (0, 480))
    assert TimeWindow(start_minute=0, end_minute=1440).duration_minutes == 1440
    assert TimeWindow(start_minute=1320, end_minute=0).segments() == ((1320, 1440),)


def test_occupancy_rejects_overlap_across_midnight() -> None:
    wrapped = TimeWindow(start_minute=1320, end_minute=480)
    morning = TimeWindow(start_minute=420, end_minute=540)
    with pytest.raises(ValidationError, match="overlap"):
        OccupancySchedule(weekday=(wrapped, morning), weekend=())
    assert OccupancySchedule(weekday=(), weekend=()).weekday == ()


def test_adjacent_periods_are_allowed_but_tariff_gaps_are_not() -> None:
    tariff = example_tariff()
    assert tariff.weekday[0].window.duration_minutes == 480
    assert tariff.weekday[2].price_per_kwh != tariff.weekend[2].price_per_kwh
    with pytest.raises(ValidationError, match="gaps"):
        tariff.with_updates(weekday=tariff.weekday[1:])
    with pytest.raises(ValidationError, match="overlap"):
        tariff.with_updates(weekend=(*tariff.weekend, tariff.weekend[0]))
    with pytest.raises(ValidationError, match="gaps"):
        tariff.with_updates(weekend=())
    duplicate_name = tariff.weekday[1].with_updates(name=tariff.weekday[0].name)
    with pytest.raises(ValidationError, match="names"):
        tariff.with_updates(weekday=(tariff.weekday[0], duplicate_name, tariff.weekday[2]))


@pytest.mark.parametrize("fraction", [-0.01, 1.01, float("nan"), True])
def test_duty_fractions_must_be_finite_fractions(fraction: float) -> None:
    with pytest.raises(ValidationError):
        DutyPeriod(window=TimeWindow(start_minute=0, end_minute=1440), fraction=fraction)


def test_duty_profile_rejects_overlap() -> None:
    period = DutyPeriod(window=TimeWindow(start_minute=0, end_minute=1440), fraction=0.35)
    with pytest.raises(ValidationError, match="overlap"):
        DutyProfile(weekday=(period, period), weekend=())
