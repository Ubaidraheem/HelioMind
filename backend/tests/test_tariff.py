"""Tariff period boundaries and local-calendar variants."""

from datetime import UTC, date

import numpy as np
import pytest

from app.domain.models import TariffKind
from app.domain.presets import example_tariff
from app.engine.environment.tariff import resolve_tariff, resolve_tariff_at
from app.engine.environment.timebase import build_timebase


def test_tariff_midnight_and_exact_exclusive_boundaries() -> None:
    resolved = resolve_tariff(example_tariff(), date(2026, 6, 15))
    assert resolved.prices_per_kwh.shape == (96,)
    assert resolved.period_names.shape == (96,)
    for index, price, kind in (
        (0, 35, TariffKind.OFF_PEAK),
        (23, 35, TariffKind.OFF_PEAK),
        (24, 45, TariffKind.SHOULDER),
        (71, 45, TariffKind.SHOULDER),
        (72, 65, TariffKind.PEAK),
        (87, 65, TariffKind.PEAK),
        (88, 35, TariffKind.OFF_PEAK),
        (95, 35, TariffKind.OFF_PEAK),
    ):
        assert resolved.prices_per_kwh[index] == price
        assert resolved.period_kinds[index] == kind
    np.testing.assert_array_equal(resolved.period_names[72:88], ["Peak"] * 16)
    assert not resolved.prices_per_kwh.flags.writeable


def test_friday_to_saturday_selects_each_local_days_variant() -> None:
    resolved = resolve_tariff(example_tariff(), date(2026, 6, 19), days=2)
    assert len(resolved.timestamps) == 192
    assert resolved.prices_per_kwh[72] == 65
    assert resolved.prices_per_kwh[96 + 24] == 40
    assert resolved.prices_per_kwh[96 + 72] == 60


def test_tariff_lookup_converts_incoming_utc_stamps_to_site_timezone() -> None:
    local = build_timebase(date(2026, 6, 15))
    utc = tuple(stamp.astimezone(UTC) for stamp in local)
    reference = resolve_tariff(example_tariff(), date(2026, 6, 15))
    converted = resolve_tariff_at(example_tariff(), utc, "Asia/Karachi")
    np.testing.assert_array_equal(converted.prices_per_kwh, reference.prices_per_kwh)
    with pytest.raises(ValueError):
        resolve_tariff_at(example_tariff(), utc[:-1], "Asia/Karachi")
