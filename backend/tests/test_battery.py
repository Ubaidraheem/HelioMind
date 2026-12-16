"""Independent storage efficiency, reserve and physical-bound checks."""

from math import sqrt
from random import Random

import pytest

from app.domain.models import Battery
from app.engine.battery import battery_limits, battery_transition, energy_bounds, initial_energy


def storage() -> Battery:
    return Battery(capacity_kwh=10.0, max_charge_kw=4.0, max_discharge_kw=4.0)


def test_efficiencies_are_split_and_energy_is_not_free() -> None:
    b = storage()
    assert initial_energy(b) == 5
    assert b.charge_efficiency == b.discharge_efficiency == sqrt(0.9)
    charged = battery_transition(b, 5.0, 4.0, 0.0, grid_available=True)
    assert charged == pytest.approx(5 + sqrt(0.9))
    # Return to original stored energy: delivered AC energy is exactly 90% of charging energy.
    discharged = battery_transition(b, charged, 0.0, 3.6, grid_available=True)
    assert discharged == pytest.approx(5)


def test_reserve_is_released_only_for_outages_and_physical_minimum_still_holds() -> None:
    b = storage().with_updates(minimum_soc_percent=10.0)
    assert battery_limits(b, 2.0, grid_available=True).discharge_kw == 0
    assert battery_limits(b, 2.0, grid_available=False).discharge_kw == pytest.approx(4 * sqrt(0.9))
    assert battery_transition(b, 2.0, 0.0, 4 * sqrt(0.9), grid_available=False) == pytest.approx(1)
    with pytest.raises(ValueError, match="limits"):
        battery_transition(b, 2.0, 0.0, 0.1, grid_available=True)


def test_absent_full_empty_and_custom_terminal_floor() -> None:
    assert battery_transition(Battery(), 0.0, 0.0, 0.0, grid_available=True) == 0
    b = storage()
    assert battery_limits(b, 10.0, grid_available=True).charge_kw == 0
    assert battery_limits(b, 0.0, grid_available=False).discharge_kw == 0
    assert battery_limits(b, 5.0, grid_available=True, discharge_floor_kwh=5.0).discharge_kw == 0
    assert battery_limits(b, 9.9, grid_available=True).charge_kw == pytest.approx(0.4 / sqrt(0.9))


@pytest.mark.parametrize(
    "energy,charge,discharge",
    [
        (-1.0, 0.0, 0.0),
        (11.0, 0.0, 0.0),
        (5.0, -1.0, 0.0),
        (5.0, 0.0, float("nan")),
        (5.0, 1.0, 1.0),
        (5.0, 5.0, 0.0),
        (5.0, 0.0, 5.0),
        (9.99, 1.0, 0.0),
        (0.01, 0.0, 1.0),
    ],
)
def test_invalid_commands_are_rejected(energy: float, charge: float, discharge: float) -> None:
    with pytest.raises(ValueError):
        battery_transition(storage(), energy, charge, discharge, grid_available=False)


def test_seeded_sequence_conserves_energy_and_stays_within_bounds() -> None:
    rng = Random(739)
    b = storage()
    energy = initial_energy(b)
    minimum, maximum = energy_bounds(b)
    for _ in range(500):
        on = rng.choice((True, False))
        limits = battery_limits(b, energy, grid_available=on)
        charge, discharge = (
            (rng.random() * limits.charge_kw, 0.0)
            if rng.random() < 0.5
            else (0.0, rng.random() * limits.discharge_kw)
        )
        next_energy = battery_transition(b, energy, charge, discharge, grid_available=on)
        assert minimum <= next_energy <= maximum
        assert next_energy - energy == pytest.approx(
            (sqrt(0.9) * charge - discharge / sqrt(0.9)) / 4, abs=1e-12
        )
        energy = next_energy
