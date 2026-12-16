"""Approved occupied end-of-interval comfort metrics; no hidden temperature tolerance."""

from collections.abc import Sequence
from math import fsum
from typing import Annotated, Literal

import numpy as np
from numpy.typing import NDArray
from pydantic import Field

from app.domain.base import DomainModel, Fraction, NonNegative, Percentage
from app.domain.models import ComfortBand
from app.domain.weather import FloatArray
from app.engine.environment.timebase import STEP_HOURS


class ComfortReport(DomainModel):
    status: Literal["measured", "not_applicable"]
    occupied_intervals: Annotated[int, Field(ge=0, strict=True)]
    violating_intervals: Annotated[int, Field(ge=0, strict=True)]
    occupied_hours: NonNegative
    lower_degree_hours: NonNegative
    upper_degree_hours: NonNegative
    unmet_degree_hours: NonNegative
    violation_percent: Percentage | None
    comfort_fraction: Fraction | None
    comfort_percent: Percentage | None
    temperature_sample: Literal["interval_end"] = "interval_end"


def _report(occupied: int, violating: int, lower: float, upper: float) -> ComfortReport:
    fraction = 1 - violating / occupied if occupied else None
    return ComfortReport(
        status="measured" if occupied else "not_applicable",
        occupied_intervals=occupied,
        violating_intervals=violating,
        occupied_hours=occupied * STEP_HOURS,
        lower_degree_hours=lower,
        upper_degree_hours=upper,
        unmet_degree_hours=fsum((lower, upper)),
        violation_percent=100 * violating / occupied if occupied else None,
        comfort_fraction=fraction,
        comfort_percent=100 * fraction if fraction is not None else None,
    )


def score_comfort(
    indoor_temperature_c: Sequence[float] | FloatArray,
    occupied: Sequence[bool] | NDArray[np.bool_],
    band: ComfortBand,
) -> ComfortReport:
    raw = np.asarray(indoor_temperature_c)
    occupancy = np.asarray(occupied)
    if (
        raw.ndim != 1
        or occupancy.shape != raw.shape
        or raw.dtype.kind == "b"
        or (occupancy.size and occupancy.dtype.kind != "b")
    ):
        raise ValueError(
            "temperatures and boolean occupancy must be aligned one-dimensional arrays"
        )
    values = np.asarray(raw, dtype=np.float64)
    if not np.all(np.isfinite(values)) or np.any(values <= -273.15):
        raise ValueError("indoor temperatures must be finite and above absolute zero")
    mask = np.asarray(occupancy, dtype=np.bool_)
    lower = np.maximum(band.minimum_c - values[mask], 0.0)
    upper = np.maximum(values[mask] - band.maximum_c, 0.0)
    violations = int(np.count_nonzero((lower > 0) | (upper > 0)))
    with np.errstate(over="raise", invalid="raise"):
        try:
            lower_hours = float(np.sum(lower)) * STEP_HOURS
            upper_hours = float(np.sum(upper)) * STEP_HOURS
        except FloatingPointError as error:
            raise ValueError("comfort totals exceed the supported numeric range") from error
    return _report(int(np.count_nonzero(mask)), violations, lower_hours, upper_hours)


def aggregate_comfort(reports: Sequence[ComfortReport]) -> ComfortReport:
    return _report(
        sum(report.occupied_intervals for report in reports),
        sum(report.violating_intervals for report in reports),
        fsum(report.lower_degree_hours for report in reports),
        fsum(report.upper_degree_hours for report in reports),
    )
