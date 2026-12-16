"""Boundary, physical-consistency and reference validation for editable input models."""

from datetime import date
from math import sqrt

import pytest
from pydantic import ValidationError

from app.domain.catalog import get_catalog_entry, make_appliance_group
from app.domain.models import (
    ACParameters,
    ApplianceKind,
    Battery,
    ComfortBand,
    Location,
    Scenario,
    ShiftableRun,
    Site,
    SolarArray,
    Tariff,
    ThermalParameters,
)
from app.domain.presets import example_tariff, get_preset
from app.domain.schedules import TimeWindow


@pytest.mark.parametrize(
    "updates",
    [
        {"capacity_kwh": -1.0},
        {"initial_soc_percent": 101.0},
        {"reserve_soc_percent": -1.0},
        {"minimum_soc_percent": 60.0},
        {"maximum_soc_percent": 40.0},
        {"minimum_soc_percent": 100.0},
        {"round_trip_efficiency": 0.0},
        {"round_trip_efficiency": 1.1},
        {"round_trip_efficiency": float("nan")},
        {"capacity_kwh": float("inf")},
        {"max_charge_kw": -0.1},
        {"max_charge_kw": 1.0},
        {"max_discharge_kw": 1.0},
        {"wear_cost_per_kwh": -1.0},
        {"initial_soc_percent": True},
        {"unknown": 1},
    ],
)
def test_battery_rejects_invalid_input(updates: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        Battery().with_updates(**updates)


def test_battery_bounds_and_split_efficiency_are_explicit() -> None:
    battery = Battery(capacity_kwh=10.0, max_charge_kw=3.0, max_discharge_kw=3.0)
    assert battery.initial_soc_percent == 50
    assert battery.reserve_soc_percent == 20
    assert battery.charge_efficiency == sqrt(0.9)
    assert battery.charge_efficiency * battery.discharge_efficiency == pytest.approx(0.9)
    # Starting below the operating reserve is valid; it does not grant free energy.
    assert battery.with_updates(initial_soc_percent=10.0).initial_soc_percent == 10


@pytest.mark.parametrize(
    "updates",
    [
        {"capacity_kw": -1.0},
        {"capacity_kw": float("nan")},
        {"derate_fraction": 0.0},
        {"derate_fraction": 1.01},
        {"net_metering_enabled": "yes"},
    ],
)
def test_solar_rejects_invalid_input(updates: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        SolarArray().with_updates(**updates)


@pytest.mark.parametrize(
    "values",
    [(26.0, 25.0, 27.0), (23.0, 28.0, 27.0), (float("nan"), 25.0, 27.0), (-300.0, 25.0, 27.0)],
)
def test_comfort_requires_finite_ordered_temperatures(values: tuple[float, float, float]) -> None:
    with pytest.raises(ValidationError):
        ComfortBand(minimum_c=values[0], preferred_c=values[1], maximum_c=values[2])


@pytest.mark.parametrize(
    "field,value",
    [
        ("resistance_c_per_kw", 0.0),
        ("capacitance_kwh_per_c", -1.0),
        ("background_gain_kw", -0.1),
        ("occupied_gain_kw", float("inf")),
        ("effective_solar_area_m2", -1.0),
    ],
)
def test_thermal_parameters_enforce_physical_ranges(field: str, value: float) -> None:
    thermal = get_preset("household").zones[0].thermal
    with pytest.raises(ValidationError):
        ThermalParameters.model_validate({**thermal.model_dump(), field: value})


@pytest.mark.parametrize(
    "updates",
    [
        {"latitude": 91.0},
        {"longitude": -181.0},
        {"latitude": float("nan")},
        {"timezone": "Mars/Olympus"},
        {"timezone": "/etc/passwd"},
        {"city": "  "},
    ],
)
def test_location_validation(updates: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        Location(city="Karachi", latitude=24.86, longitude=67.01).with_updates(**updates)


@pytest.mark.parametrize(
    "updates",
    [
        {"duration_minutes": 20},
        {"duration_minutes": 0},
        {"earliest_start_minute": 541},
        {"deadline_minute": 570},
        {"deadline_minute": 1500},
        {"energy_per_run_kwh": -1.0},
        {"power_profile_kw": (0.5, 0.5)},
        {"power_profile_kw": (1.0, 1.0, 1.0, 1.0)},
        {"power_profile_kw": (-0.5, 0.5, 0.5, 0.5)},
    ],
)
def test_shiftable_runs_must_fit_and_integrate(updates: dict[str, object]) -> None:
    run = ShiftableRun(
        id="wash",
        energy_per_run_kwh=0.5,
        duration_minutes=60,
        earliest_start_minute=540,
        deadline_minute=1020,
    )
    with pytest.raises(ValidationError):
        run.with_updates(**updates)


def test_shiftable_run_accepts_a_complete_explicit_profile() -> None:
    run = ShiftableRun(
        id="wash",
        energy_per_run_kwh=0.5,
        duration_minutes=60,
        earliest_start_minute=540,
        deadline_minute=1020,
        power_profile_kw=(0.25, 0.75, 0.75, 0.25),
    )
    assert run.maximum_power_kw == 0.75


@pytest.mark.parametrize("count", [-1, 1.5, True])
def test_counts_require_nonnegative_integers(count: object) -> None:
    group = make_appliance_group("computer", group_id="pc", zone_id="living", count=1)
    with pytest.raises(ValidationError):
        group.with_updates(count=count)


@pytest.mark.parametrize("kind", ["refrigerator", "led_light", "water_pump"])
def test_essential_kinds_cannot_be_downgraded(kind: str) -> None:
    group = make_appliance_group(kind, group_id="essential", zone_id="living", count=1)
    with pytest.raises(ValidationError):
        group.with_updates(critical=False, flexibility="normal")


def test_group_rejects_run_power_beyond_installed_capacity() -> None:
    group = make_appliance_group("washing_machine", group_id="washer", zone_id=None, count=1)
    too_large = group.runs[0].with_updates(energy_per_run_kwh=1.0)
    with pytest.raises(ValidationError, match="installed group capacity"):
        group.with_updates(runs=(too_large,))
    with pytest.raises(ValidationError, match="unique"):
        group.with_updates(runs=(group.runs[0], group.runs[0]))
    with pytest.raises(ValidationError, match="must specify"):
        group.with_updates(runs=())
    with pytest.raises(ValidationError, match="gated by occupancy"):
        group.with_updates(follows_occupancy=True)
    with pytest.raises(ValidationError, match="additional duty profile"):
        group.with_updates(duty_profile=get_catalog_entry("computer").duty_profile)


def test_finite_inputs_cannot_overflow_into_nonfinite_derived_power() -> None:
    with pytest.raises(ValidationError, match="finite electrical watts"):
        ACParameters(
            cooling_capacity_kw=1e308, cop=0.01, inverter=True, minimum_modulation_fraction=0.25
        )
    with pytest.raises(ValidationError, match="finite power"):
        ShiftableRun(
            id="overflow",
            energy_per_run_kwh=1e308,
            duration_minutes=15,
            earliest_start_minute=0,
            deadline_minute=15,
        )
    group = make_appliance_group("computer", group_id="pcs", zone_id="living", count=1)
    with pytest.raises(ValidationError, match="finite"):
        group.with_updates(count=10**400)


def test_currency_timezone_and_custom_battery_bounds_are_editable() -> None:
    assert example_tariff().with_updates(currency="USD").currency == "USD"
    assert get_preset("household").location.with_updates(timezone="UTC").timezone == "UTC"
    battery = Battery(
        capacity_kwh=5.0,
        max_charge_kw=1.0,
        max_discharge_kw=1.0,
        minimum_soc_percent=10.0,
        maximum_soc_percent=90.0,
    )
    assert battery.minimum_soc_percent == 10


def test_ac_kind_capacity_and_cop_must_agree() -> None:
    ac = get_catalog_entry(ApplianceKind.INVERTER_AC)
    with pytest.raises(ValidationError, match="rated watts"):
        ac.with_updates(rated_watts=20.0)
    with pytest.raises(ValidationError, match="require cooling"):
        ac.with_updates(ac=None)
    with pytest.raises(ValidationError, match="inverter setting"):
        ac.with_updates(kind=ApplianceKind.FIXED_SPEED_AC)
    with pytest.raises(ValidationError, match="fixed-speed"):
        ACParameters(
            cooling_capacity_kw=3.5, cop=2.8, inverter=False, minimum_modulation_fraction=0.25
        )
    with pytest.raises(ValidationError, match="cannot carry cooling"):
        get_catalog_entry("computer").with_updates(ac=ac.ac)


def test_site_requires_unique_ids_and_valid_zone_references() -> None:
    site = get_preset("household")
    for updates in (
        {"zones": (site.zones[0], site.zones[0])},
        {"appliances": (site.appliances[0], site.appliances[0])},
        {"appliances": (site.appliances[0].with_updates(zone_id="unknown"),)},
        {"zones": ()},
        {"inverter_ac_limit_kw": 0.0},
    ):
        with pytest.raises(ValidationError):
            site.with_updates(**updates)


def test_zero_assets_and_zones_without_ac_are_valid() -> None:
    site = get_preset("household").with_updates(
        appliances=(),
        solar=SolarArray(),
        battery=Battery(),
        inverter_ac_limit_kw=0.0,
    )
    assert Site.model_validate_json(site.model_dump_json()) == site
    assert site.appliances == ()


def test_tariff_rejects_invalid_economic_inputs() -> None:
    tariff = example_tariff()
    for updates in (
        {"currency": "pkr"},
        {"export_price_per_kwh": -1.0},
        {"monthly_demand_charge_per_kw": float("inf")},
        {"prior_month_to_date_peak_kw": -1.0},
    ):
        with pytest.raises(ValidationError):
            tariff.with_updates(**updates)
    with pytest.raises(ValidationError):
        Tariff.model_validate({**tariff.model_dump(), "unexpected": "value"})


def test_scenario_round_trip_and_outage_validation() -> None:
    scenario = Scenario(
        id="example", name="Example", site=get_preset("clinic"), start_date=date(2026, 12, 16)
    )
    assert Scenario.model_validate_json(scenario.model_dump_json()) == scenario
    assert scenario.mode.value == "balanced"
    assert scenario.random_seed == 42
    assert scenario.grid_outages == ()
    with pytest.raises(ValidationError):
        scenario.with_updates(random_seed=-1)
    outage = TimeWindow(start_minute=1080, end_minute=1200)
    with pytest.raises(ValidationError, match="overlap"):
        scenario.with_updates(grid_outages=(outage, outage))
