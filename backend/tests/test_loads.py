"""Whole appliance jobs, deterministic backtracking, time windows and outage handling."""

from datetime import date

import pytest

from app.domain.catalog import make_appliance_group
from app.domain.models import Battery, ShiftableRun
from app.domain.presets import get_preset
from app.domain.schedules import TimeWindow
from app.engine.environment.timebase import build_timebase
from app.engine.loads import build_load_profiles, build_shared_schedule, grid_availability
from tests.m4_fixtures import scenario_for


def test_earliest_full_job_and_explicit_profile_are_identical_across_assets_and_tariffs() -> None:
    original = get_preset("household")
    timestamps = build_timebase(date(2026, 6, 15))
    schedule = build_shared_schedule(original, timestamps, (True,) * 96)
    job = schedule.runs[0]
    assert job.start_step == 36
    assert job.power_kw == (0.5,) * 4
    assert sum(job.power_kw) / 4 == 0.5
    edited = original.with_updates(
        battery=Battery(),
        solar=original.solar.with_updates(capacity_kw=0.0),
        tariff=original.tariff.with_updates(export_price_per_kwh=1.0),
    )
    assert build_shared_schedule(edited, timestamps, (True,) * 96) == schedule
    profiles = build_load_profiles(original, timestamps, schedule)
    assert profiles["washer"][36:40] == (0.5,) * 4
    assert sum(profiles["washer"]) / 4 == 0.5


def test_backtracking_finds_feasible_schedule_that_greedy_edf_misses() -> None:
    # Flexible deadline-first job must move later to make room for a longer later-deadline job.
    a = ShiftableRun(
        id="flex",
        energy_per_run_kwh=0.125,
        duration_minutes=15,
        earliest_start_minute=0,
        deadline_minute=75,
    )
    b = ShiftableRun(
        id="long",
        energy_per_run_kwh=0.375,
        duration_minutes=45,
        earliest_start_minute=0,
        deadline_minute=90,
    )
    group = make_appliance_group(
        "washing_machine", group_id="washer", zone_id=None, count=1
    ).with_updates(runs=(a, b))
    site = get_preset("household").with_updates(appliances=(group,))
    # Slot 3 unavailable: long job can only occupy slots 0..2, so flexible job must move to 4.
    on = (True,) * 3 + (False,) + (True,) * 92
    schedule = build_shared_schedule(site, build_timebase(date(2026, 6, 15)), on)
    assert not schedule.issues
    assert [(r.run_id, r.start_step) for r in schedule.runs] == [("flex", 4), ("long", 0)]


def test_no_interruption_or_truncation_when_outage_fills_run_window() -> None:
    scenario = scenario_for().with_updates(
        grid_outages=(TimeWindow(start_minute=540, end_minute=1020),)
    )
    times = build_timebase(scenario.start_date)
    on = grid_availability(scenario, times)
    schedule = build_shared_schedule(scenario.site, times, on)
    assert schedule.runs == ()
    assert schedule.issues[0].code == "RUN_SCHEDULE_INFEASIBLE"
    assert schedule.issues[0].shortfall == 0.5


def test_outage_shifts_whole_run_past_interruption_and_fixed_critical_pump_does_not_move() -> None:
    scenario = scenario_for().with_updates(
        grid_outages=(TimeWindow(start_minute=570, end_minute=600),)
    )
    times = build_timebase(scenario.start_date)
    schedule = build_shared_schedule(scenario.site, times, grid_availability(scenario, times))
    assert schedule.runs[0].start_step == 40
    profile = build_load_profiles(scenario.site, times, schedule)
    assert profile["pump"][28:30] == (0.75,) * 2
    assert all(x.group_id != "pump" for x in schedule.runs)


def test_explicit_power_profile_is_preserved_and_midnight_outages_work() -> None:
    original = get_preset("household")
    washer = next(a for a in original.appliances if a.id == "washer")
    run = washer.runs[0].with_updates(power_profile_kw=(0.2, 0.4, 0.4, 1.0))
    # An edited rated group can support the requested one-kW peak.
    washer = washer.with_updates(rated_watts=1000.0, runs=(run,))
    site = original.with_updates(appliances=(washer,))
    scenario = scenario_for(site).with_updates(
        grid_outages=(TimeWindow(start_minute=1380, end_minute=60),)
    )
    times = build_timebase(scenario.start_date)
    on = grid_availability(scenario, times)
    assert not any(on[:4]) and not any(on[92:]) and all(on[4:92])
    assert build_shared_schedule(site, times, on).runs[0].power_kw == (0.2, 0.4, 0.4, 1.0)


def test_incorrect_horizon_is_rejected() -> None:
    with pytest.raises(ValueError):
        build_shared_schedule(
            get_preset("household"), build_timebase(date(2026, 6, 15)), (True,) * 95
        )
