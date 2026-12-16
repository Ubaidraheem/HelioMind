"""Pure tariff lookup using each interval's actual local calendar day."""

from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

import numpy as np
from numpy.typing import NDArray

from app.domain.models import Tariff, TariffKind
from app.domain.weather import FloatArray, readonly_array
from app.engine.environment.timebase import build_timebase, validate_timebase


@dataclass(frozen=True)
class TariffSeries:
    timestamps: tuple[datetime, ...]
    prices_per_kwh: FloatArray
    period_names: NDArray[np.str_]
    period_kinds: tuple[TariffKind, ...]


def resolve_tariff(
    tariff: Tariff,
    start_date: date,
    timezone: str = "Asia/Karachi",
    *,
    days: int = 1,
) -> TariffSeries:
    return resolve_tariff_at(tariff, build_timebase(start_date, timezone, days=days), timezone)


def resolve_tariff_at(
    tariff: Tariff, timestamps: tuple[datetime, ...], timezone: str
) -> TariffSeries:
    validate_timebase(timestamps)
    zone = ZoneInfo(timezone)
    prices: list[float] = []
    names: list[str] = []
    kinds: list[TariffKind] = []
    for stamp in timestamps:
        local = stamp.astimezone(zone)
        minute = local.hour * 60 + local.minute
        periods = tariff.weekend if local.weekday() >= 5 else tariff.weekday
        matches = [
            period
            for period in periods
            if any(start <= minute < end for start, end in period.window.segments())
        ]
        if len(matches) != 1:
            raise ValueError("every interval must have exactly one applicable tariff")
        period = matches[0]
        prices.append(period.price_per_kwh)
        names.append(period.name)
        kinds.append(period.kind)
    name_array = np.asarray(names, dtype=np.str_)
    name_array.setflags(write=False)
    return TariffSeries(timestamps, readonly_array(tuple(prices)), name_array, tuple(kinds))
