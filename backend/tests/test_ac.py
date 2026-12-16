"""Cooling/output/COP/duty invariants, with no invented technology efficiency benefit."""

import pytest

from app.domain.models import ACParameters
from app.engine.thermal.ac import dispatch_ac


def unit(*, inverter: bool = True, cop: float = 4.0) -> ACParameters:
    return ACParameters(
        cooling_capacity_kw=4.0,
        cop=cop,
        inverter=inverter,
        minimum_modulation_fraction=0.25 if inverter else 1.0,
    )


@pytest.mark.parametrize("requested", [0.0, 0.2, 1.0, 2.0, 4.0, 8.0])
@pytest.mark.parametrize("inverter", [True, False])
def test_delivered_cooling_and_electricity_obey_limits(requested: float, inverter: bool) -> None:
    result = dispatch_ac(unit(inverter=inverter), requested)
    assert result.cooling_kw == min(requested, 4)
    assert result.electrical_kw == result.cooling_kw / 4
    assert result.on_cooling_kw * result.duty_fraction == pytest.approx(result.cooling_kw)
    assert 0 <= result.duty_fraction <= 1
    assert 0 <= result.on_cooling_kw <= 4
    assert result.unmet_cooling_kw == max(0, requested - 4)
    assert result.reason_code and result.explanation


def test_inverter_modulates_and_cycles_below_its_minimum() -> None:
    modulated = dispatch_ac(unit(), 2.0)
    assert modulated.on_cooling_kw == 2
    assert modulated.duty_fraction == 1
    assert modulated.reason_code == "AC_INVERTER_MODULATION"
    minimum = dispatch_ac(unit(), 1.0)
    assert minimum.reason_code == "AC_INVERTER_MODULATION"
    cycling = dispatch_ac(unit(), 0.2)
    assert cycling.on_cooling_kw == 1
    assert cycling.duty_fraction == 0.2
    assert cycling.reason_code == "AC_MINIMUM_CYCLING"


def test_fixed_speed_uses_full_on_power_and_same_cop_means_same_average_energy() -> None:
    fixed = dispatch_ac(unit(inverter=False), 2.0)
    inverter = dispatch_ac(unit(), 2.0)
    assert fixed.on_cooling_kw == 4
    assert fixed.duty_fraction == 0.5
    assert fixed.reason_code == "AC_FIXED_SPEED_CYCLING"
    assert fixed.electrical_kw == inverter.electrical_kw
    assert dispatch_ac(unit(inverter=False), 4.0).reason_code == "AC_FIXED_SPEED_FULL"
    assert dispatch_ac(unit(cop=2.0), 2.0).electrical_kw == 1


def test_availability_and_equipment_count_are_physical_constraints() -> None:
    limited = dispatch_ac(unit(), 4.0, count=2, available_fraction=0.25)
    assert limited.cooling_kw == 2
    assert limited.duty_fraction <= 0.25
    assert limited.reason_code == "AC_CAPACITY_LIMIT"
    assert dispatch_ac(unit(), 1.0, count=0).cooling_kw == 0
    assert dispatch_ac(unit(), 1.0, available_fraction=0.0).cooling_kw == 0


@pytest.mark.parametrize("availability", [-0.1, 1.1, float("nan")])
def test_invalid_availability(availability: float) -> None:
    with pytest.raises(ValueError):
        dispatch_ac(unit(), 1.0, available_fraction=availability)


@pytest.mark.parametrize("count", [-1, True])
def test_invalid_counts(count: int) -> None:
    with pytest.raises(ValueError):
        dispatch_ac(unit(), 1.0, count=count)
