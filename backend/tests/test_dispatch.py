"""Single hybrid topology, terminal restoration and seeded flow conservation."""

from random import Random

import pytest

from app.domain.models import Battery
from app.domain.presets import get_preset
from app.engine.battery import initial_energy
from app.engine.dispatch import route_baseline_energy


def test_shared_ac_output_limit_and_internal_pv_charging() -> None:
    site = get_preset("household").with_updates(inverter_ac_limit_kw=1.0)
    f = route_baseline_energy(site, 5.0, 4.0, 10.0, grid_available=True, future_grid_slots=95)
    assert f.solar_to_load_kw == 1
    assert f.solar_to_battery_kw == 3  # DC-side storage does not use the AC output port.
    assert f.grid_to_load_kw == 3
    assert f.solar_curtailed_kw == 6
    f = route_baseline_energy(site, 5.0, 4.0, 0.5, grid_available=False, future_grid_slots=0)
    assert f.solar_to_load_kw + f.battery_discharge_kw == 1
    assert f.served_load_kw == 1
    assert f.grid_to_load_kw == 0


def test_terminal_restoration_is_real_capped_grid_charging() -> None:
    site = get_preset("household")
    f = route_baseline_energy(site, 4.9, 2.0, 0.0, grid_available=True, future_grid_slots=0)
    assert f.terminal_restoration
    assert f.grid_to_battery_kw == pytest.approx(
        (0.1 + 1e-8) / (0.25 * site.battery.charge_efficiency)
    )
    assert f.battery_energy_end_kwh >= initial_energy(site.battery)
    assert f.grid_to_load_kw == 2
    assert f.battery_discharge_kw == 0


def test_terminal_pv_diversion_uses_one_ac_port_and_retains_total_import() -> None:
    site = get_preset("household")
    f = route_baseline_energy(site, 4.9, 2.0, 1.0, grid_available=True, future_grid_slots=0)
    assert f.terminal_restoration
    assert f.solar_to_battery_kw > 0
    assert f.grid_to_battery_kw == 0
    assert f.grid_to_load_kw > 1
    assert f.battery_energy_end_kwh >= 5


def test_export_requires_grid_net_metering_and_remaining_ac_capacity() -> None:
    original = get_preset("household")
    site = original.with_updates(
        battery=Battery(),
        inverter_ac_limit_kw=2.0,
        solar=original.solar.with_updates(net_metering_enabled=True),
    )
    f = route_baseline_energy(site, 0.0, 1.0, 5.0, grid_available=True, future_grid_slots=0)
    assert f.solar_export_kw == 1
    assert f.solar_curtailed_kw == 3
    f = route_baseline_energy(site, 0.0, 1.0, 5.0, grid_available=False, future_grid_slots=0)
    assert f.solar_export_kw == 0
    assert f.solar_curtailed_kw == 4


def test_seeded_router_conserves_energy_without_opposing_flows() -> None:
    rng = Random(341)
    original = get_preset("household")
    site = original.with_updates(solar=original.solar.with_updates(net_metering_enabled=True))
    energy = 5.0
    for step in range(500):
        on = rng.choice((True, False))
        solar = rng.uniform(0, 12)
        f = route_baseline_energy(
            site, energy, rng.uniform(0, 12), solar, grid_available=on, future_grid_slots=500 - step
        )
        charge = f.solar_to_battery_kw + f.grid_to_battery_kw
        output = f.solar_to_load_kw + f.solar_export_kw + f.battery_discharge_kw
        assert (
            solar + f.grid_to_load_kw + f.grid_to_battery_kw + f.battery_discharge_kw
            == pytest.approx(
                f.served_load_kw + charge + f.solar_export_kw + f.solar_curtailed_kw, abs=1e-12
            )
        )
        assert output <= site.inverter_ac_limit_kw + 1e-12
        assert not (charge > 1e-12 and f.battery_discharge_kw > 1e-12)
        assert not (f.grid_to_battery_kw > 1e-12 and output > 1e-12)
        assert not (f.grid_to_load_kw + f.grid_to_battery_kw > 1e-12 and f.solar_export_kw > 1e-12)
        assert 0 <= f.battery_energy_end_kwh <= site.battery.capacity_kwh
        energy = f.battery_energy_end_kwh
