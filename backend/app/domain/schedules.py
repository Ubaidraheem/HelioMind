"""Local clock input schedules, without weather or dispatch resolution."""

from typing import Annotated, Self

from pydantic import Field, model_validator

from app.domain.base import DomainModel, Fraction

Minute = Annotated[int, Field(ge=0, le=1440, strict=True)]


class TimeWindow(DomainModel):
    """Start-inclusive/end-exclusive; 0..1440 is an explicit full day."""

    start_minute: Minute
    end_minute: Minute

    @model_validator(mode="after")
    def validate_window(self) -> Self:
        if self.start_minute == 1440 or self.start_minute == self.end_minute:
            raise ValueError("start must be before 24:00 and window must have positive duration")
        if self.start_minute % 15 or self.end_minute % 15:
            raise ValueError("schedule boundaries must align to 15-minute intervals")
        return self

    @property
    def duration_minutes(self) -> int:
        return (self.end_minute - self.start_minute) % 1440 or 1440

    def segments(self) -> tuple[tuple[int, int], ...]:
        if self.end_minute > self.start_minute:
            return ((self.start_minute, self.end_minute),)
        tail = ((self.start_minute, 1440),)
        return tail + (((0, self.end_minute),) if self.end_minute else ())


def validate_windows(windows: tuple[TimeWindow, ...], *, cover_day: bool = False) -> None:
    segments = sorted(segment for window in windows for segment in window.segments())
    previous_end = 0
    for index, (start, end) in enumerate(segments):
        if index > 0 and start < previous_end:
            raise ValueError("schedule windows overlap, including across midnight")
        if cover_day and start != previous_end:
            raise ValueError("tariff must cover every minute without gaps")
        previous_end = end
    if cover_day and (not segments or previous_end != 1440):
        raise ValueError("tariff must cover every minute without gaps")


class OccupancySchedule(DomainModel):
    weekday: tuple[TimeWindow, ...]
    weekend: tuple[TimeWindow, ...]

    @model_validator(mode="after")
    def validate_schedule(self) -> Self:
        validate_windows(self.weekday)
        validate_windows(self.weekend)
        return self


class DutyPeriod(DomainModel):
    window: TimeWindow
    fraction: Fraction


class DutyProfile(DomainModel):
    """Fraction of rated electrical power; AC profiles instead describe availability."""

    weekday: tuple[DutyPeriod, ...]
    weekend: tuple[DutyPeriod, ...]
    idle_fraction: Fraction = 0.0

    @model_validator(mode="after")
    def validate_profile(self) -> Self:
        validate_windows(tuple(period.window for period in self.weekday))
        validate_windows(tuple(period.window for period in self.weekend))
        return self
