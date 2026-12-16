"""End-to-end setpoint trajectories, preset stability, gain accounting and physical sanity."""

from datetime import UTC, date, datetime
from math import exp

import numpy as np
import pytest

from app.domain.catalog import make_appliance_group
from app.domain.models import ACParameters, ApplianceGroup, SiteType
from app.domain.presets import get_preset
from app.domain.schedules import OccupancySchedule
from app.domain.weather import WeatherRequest
from app.engine.environment.weather import generate_synthetic_weather
from app.engine.thermal.__main__ import main as thermal_main
from app.engine.thermal.rc import rc_step
from app.engine.thermal.sanity import controlled_weather, controlled_zone, run_sanity_scenarios
from app.engine.thermal.simulation import (
    SiteThermalResult,
    occupied_at,
    simulate_site,
    simulate_zone,
)


def cooling_group(*, capacity: float = 8.0) -> ApplianceGroup:
    return make_appliance_group(
        "inverter_ac",
        group_id="ac",
        zone_id="living",
        count=1,
        ac=ACParameters(
            cooling_capacity_kw=capacity, cop=3.2, inverter=True, minimum_modulation_fraction=0.25
        ),
    )


def test_required_physical_scenarios_match_independent_analytical_results() -> None:
    values = run_sanity_scenarios()
    off = values["ac_off_hot_day"]
    assert isinstance(off, dict)
    assert off["capacitance_3_temperature_after_6h_c"] == pytest.approx(40 - 15 * exp(-1))
    assert off["capacitance_6_temperature_after_6h_c"] == pytest.approx(40 - 15 * exp(-0.5))
    small = values["undersized_ac"]
    assert isinstance(small, dict)
    assert small["temperature_after_24h_c"] == pytest.approx(38 - 13 * exp(-4))
    report = small["comfort"]
    assert isinstance(report, dict)
    reference_degree_hours = sum(
        max(38 - 13 * exp(-step / 24) - 27, 0) * 0.25 for step in range(1, 97)
    )
    assert report["unmet_degree_hours"] == pytest.approx(reference_degree_hours, abs=1e-10)
    assert report["violating_intervals"] == 92
    assert report["violation_percent"] == pytest.approx(92 / 96 * 100)
    pre = values["precooled_vs_normal"]
    assert isinstance(pre, dict)
    assert pre["normal_coast_initial_c"] == 25
    assert pre["precooled_coast_initial_c"] == 23
    assert pre["normal_first_sampled_violation_minutes"] == 60
    assert pre["precooled_first_sampled_violation_minutes"] == 105
    assert pre["preparation_electrical_kwh"] != 0


def test_all_cooling_capacity_shortfall_stays_visible_in_temperature_and_reason() -> None:
    result = simulate_zone(
        controlled_zone(),
        controlled_weather((40.0,) * 96),
        (25.0,) * 96,
        ac_groups=(cooling_group(capacity=1.0),),
    )
    assert result.indoor_temperature_c.max() > 37
    assert result.comfort.unmet_degree_hours > 0
    assert result.comfort.violation_percent is not None
    assert result.comfort.violation_percent > 90
    assert all(item.reason_code == "AC_CAPACITY_LIMIT" for item in result.intervals)
    np.testing.assert_allclose(result.cooling_kw, np.ones(96))
    np.testing.assert_allclose(result.electrical_power_kw, np.full(96, 1 / 3.2))


def test_background_occupancy_appliance_and_solar_gains_are_counted_once() -> None:
    zone = controlled_zone().with_updates(
        thermal=controlled_zone().thermal.with_updates(
            background_gain_kw=0.15,
            occupied_gain_kw=0.4,
            effective_solar_area_m2=1.5,
        )
    )
    weather = controlled_weather((35.0,) * 96).with_updates(irradiance_w_m2=(1000.0,) * 96)
    result = simulate_zone(zone, weather, (None,) * 96, additional_internal_gain_kw=(0.4,) * 96)
    assert result.intervals[0].internal_gain_kw == pytest.approx(0.95)
    assert result.intervals[0].solar_gain_kw == 1.5
    expected = rc_step(zone.thermal, 25.0, 35.0, internal_gain_kw=0.95, solar_gain_kw=1.5)
    assert result.intervals[0].end_temperature_c == pytest.approx(expected.end_temperature_c)
    cooled = simulate_zone(zone, weather, (25.0,) * 96, ac_groups=(cooling_group(),))
    assert cooled.intervals[0].internal_gain_kw == pytest.approx(0.55)


def test_unoccupied_rooms_disable_cooling_and_never_claim_occupied_comfort() -> None:
    zone = controlled_zone().with_updates(occupancy=OccupancySchedule(weekday=(), weekend=()))
    weather = controlled_weather((40.0,) * 96)
    result = simulate_zone(zone, weather, (25.0,) * 96, ac_groups=(cooling_group(),))
    np.testing.assert_array_equal(result.cooling_kw, np.zeros(96))
    assert result.comfort.status == "not_applicable"
    assert result.comfort.comfort_percent is None
    assert all(item.reason_code == "UNOCCUPIED_NO_COOLING" for item in result.intervals)
    prepared = simulate_zone(
        zone, weather, (25.0,) * 96, ac_groups=(cooling_group(),), allow_unoccupied_cooling=True
    )
    np.testing.assert_array_equal(prepared.indoor_temperature_c, np.full(96, 25.0))
    assert prepared.comfort.status == "not_applicable"


def test_none_setpoint_and_availability_caps_disable_or_limit_actual_cooling() -> None:
    zone = controlled_zone()
    weather = controlled_weather((40.0,) * 96)
    group = cooling_group()
    disabled = simulate_zone(zone, weather, (None,) * 96, ac_groups=(group,))
    assert all(item.reason_code == "AC_DISABLED" for item in disabled.intervals)
    limited = simulate_zone(
        zone, weather, (25.0,) * 96, ac_groups=(group,), availability_by_group={"ac": (0.125,) * 96}
    )
    np.testing.assert_allclose(limited.cooling_kw, np.ones(96))
    assert limited.comfort.unmet_degree_hours > 0


def test_target_boundaries_do_not_gain_a_hidden_comfort_tolerance() -> None:
    zone = controlled_zone()
    weather = controlled_weather((40.0,) * 96)
    group = cooling_group(capacity=50.0)
    for target in (23.0, 27.0):
        result = simulate_zone(zone, weather, (target,) * 96, ac_groups=(group,))
        # A cooling-only controller cannot warm a room up to a higher target.
        free_coast = 40 - 15 * np.exp(-np.arange(1, 97) * 0.25 / 6)
        np.testing.assert_allclose(
            result.indoor_temperature_c, np.minimum(free_coast, target), rtol=0, atol=1e-12
        )
        assert np.all(result.indoor_temperature_c <= target)
        assert np.all(result.indoor_temperature_c >= 23)
        np.testing.assert_array_equal(result.indoor_temperature_c[-10:], np.full(10, target))
        assert result.comfort.unmet_degree_hours == 0
        assert result.comfort.comfort_percent == 100


@pytest.mark.parametrize("kind", list(SiteType))
def test_all_presets_are_finite_repeatable_and_have_reconcilable_zone_power(kind: SiteType) -> None:
    site = get_preset(kind)
    original = site.model_dump_json()
    weather = generate_synthetic_weather(
        WeatherRequest(location=site.location, start_date=date(2026, 6, 15), days=1),
        retrieved_at=datetime(2026, 6, 14, tzinfo=UTC),
    )
    targets = {zone.id: (zone.comfort.preferred_c,) * 96 for zone in site.zones}
    result = simulate_site(site, weather, targets)
    assert simulate_site(site, weather, targets) == result
    assert SiteThermalResult.model_validate_json(result.model_dump_json()) == result
    assert site.model_dump_json() == original
    assert result.electrical_power_kw.shape == (96,)
    np.testing.assert_allclose(
        result.electrical_power_kw,
        np.sum([zone.electrical_power_kw for zone in result.zones], axis=0),
    )
    for output, zone in zip(result.zones, site.zones, strict=True):
        assert output.initial_temperature_c == zone.comfort.preferred_c
        assert output.states_c.shape == (97,)
        assert np.all(np.isfinite(output.indoor_temperature_c))
        assert not output.indoor_temperature_c.flags.writeable
        assert all(item.reason_code and item.explanation for item in output.intervals)
        for item in output.intervals:
            assert sum(equipment.electrical_kw for equipment in item.equipment) == pytest.approx(
                item.electrical_kw
            )
            assert sum(equipment.cooling_kw for equipment in item.equipment) == pytest.approx(
                item.delivered_cooling_kw
            )


def test_multiple_ac_groups_are_deterministic_and_respect_capacity() -> None:
    first = cooling_group(capacity=3.0)
    second = first.with_updates(id="second")
    weather = controlled_weather((40.0,) * 96)
    a = simulate_zone(controlled_zone(), weather, (25.0,) * 96, ac_groups=(first, second))
    b = simulate_zone(controlled_zone(), weather, (25.0,) * 96, ac_groups=(second, first))
    assert a == b
    assert a.cooling_kw.max() <= 6
    assert a.comfort.unmet_degree_hours > 0


def test_thermal_occupancy_obeys_midnight_weekend_and_exclusive_end() -> None:
    household = get_preset("household")
    stamps = controlled_weather((40.0,) * 96).timestamps
    living, bedroom = household.zones
    assert occupied_at(living, stamps[24])
    assert not occupied_at(living, stamps[36])
    assert occupied_at(bedroom, stamps[0])
    assert occupied_at(bedroom, stamps[31])
    assert not occupied_at(bedroom, stamps[32])
    saturday_7 = stamps[28].replace(day=20)
    saturday_8 = stamps[32].replace(day=20)
    assert not occupied_at(living, saturday_7)
    assert occupied_at(living, saturday_8)


def test_served_request_split_between_many_units_has_no_spurious_comfort_residual() -> None:
    group = cooling_group(capacity=0.7)
    groups = tuple(group.with_updates(id=f"ac-{index}") for index in range(10))
    result = simulate_zone(
        controlled_zone(), controlled_weather((40.0,) * 96), (27.0,) * 96, ac_groups=groups
    )
    assert result.comfort.unmet_degree_hours == 0
    assert result.comfort.comfort_percent == 100
    assert all(
        item.delivered_cooling_kw == item.requested_cooling_kw
        for item in result.intervals
        if item.reason_code == "AC_SETPOINT_CONTROL"
    )


def test_cold_weather_reports_lower_band_violations_instead_of_inventing_heating() -> None:
    result = simulate_zone(
        controlled_zone(),
        controlled_weather((15.0,) * 96),
        (25.0,) * 96,
        ac_groups=(cooling_group(),),
    )
    assert np.all(result.cooling_kw == 0)
    assert result.comfort.lower_degree_hours > 0
    assert result.comfort.upper_degree_hours == 0


def test_bad_schedules_references_and_gains_fail_clearly() -> None:
    zone, weather, group = controlled_zone(), controlled_weather((40.0,) * 96), cooling_group()
    for targets in ((25.0,), (22.0,) * 96, (float("nan"),) * 96):
        with pytest.raises(ValueError):
            simulate_zone(zone, weather, targets, ac_groups=(group,))
    with pytest.raises(ValueError):
        simulate_zone(zone, weather, (25.0,) * 96, ac_groups=(group, group))
    with pytest.raises(ValueError):
        simulate_zone(zone, weather, (25.0,) * 96, ac_groups=(group.with_updates(zone_id="other"),))
    with pytest.raises(ValueError):
        simulate_zone(zone, weather, (25.0,) * 96, additional_internal_gain_kw=(-1.0,) * 96)
    with pytest.raises(ValueError):
        simulate_zone(
            zone,
            weather,
            (25.0,) * 96,
            ac_groups=(group,),
            availability_by_group={"other": (1.0,) * 96},
        )
    with pytest.raises(ValueError):
        simulate_site(get_preset("household"), weather, {})


def test_sanity_command_prints_computed_results(capsys: pytest.CaptureFixture[str]) -> None:
    thermal_main()
    output = capsys.readouterr().out
    assert '"ac_off_hot_day"' in output
    assert '"precooled_vs_normal"' in output
    assert '"unmet_degree_hours"' in output
