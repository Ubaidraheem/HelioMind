"""Reproducible controlled physical checks, not performance or savings claims."""

from datetime import UTC, date, datetime

import numpy as np
from pydantic import JsonValue

from app.domain.catalog import make_appliance_group
from app.domain.models import ACParameters, Zone
from app.domain.presets import get_preset
from app.domain.schedules import OccupancySchedule, TimeWindow
from app.domain.weather import WeatherMetadata, WeatherSeries
from app.engine.environment.timebase import STEP_HOURS, build_timebase
from app.engine.thermal.rc import predict_drift
from app.engine.thermal.simulation import ZoneThermalResult, simulate_zone


def controlled_zone(*, capacitance: float = 3.0) -> Zone:
    original = get_preset("household").zones[0]
    all_day = (TimeWindow(start_minute=0, end_minute=1440),)
    return original.with_updates(
        thermal=original.thermal.with_updates(
            resistance_c_per_kw=2.0,
            capacitance_kwh_per_c=capacitance,
            background_gain_kw=0.0,
            occupied_gain_kw=0.0,
            effective_solar_area_m2=0.0,
        ),
        occupancy=OccupancySchedule(weekday=all_day, weekend=all_day),
    )


def controlled_weather(temperatures: tuple[float, ...]) -> WeatherSeries:
    return WeatherSeries(
        timestamps=build_timebase(date(2026, 6, 15)),
        temperature_c=temperatures,
        humidity_percent=(60.0,) * 96,
        cloud_cover_percent=(0.0,) * 96,
        irradiance_w_m2=(0.0,) * 96,
        metadata=WeatherMetadata(
            source="synthetic",
            retrieved_at=datetime(2026, 6, 15, tzinfo=UTC),
            cache_status="bypass",
            fallback_reason="offline_requested",
        ),
    )


def _first_violation_minutes(result: ZoneThermalResult, *, start: int = 0) -> float | None:
    for index, item in enumerate(result.intervals[start:], start=1):
        if item.end_temperature_c > 27.0:
            return index * STEP_HOURS * 60
    return None


def run_sanity_scenarios() -> dict[str, JsonValue]:
    zone = controlled_zone()
    hot = controlled_weather((40.0,) * 96)
    off = simulate_zone(zone, hot, (None,) * 96)
    slower = simulate_zone(controlled_zone(capacitance=6.0), hot, (None,) * 96)
    for trajectory in (off, slower):
        if not (
            np.all(np.diff(trajectory.states_c) > 0)
            and np.all(trajectory.indoor_temperature_c < 40.0)
        ):
            raise RuntimeError("AC-off room must warm monotonically toward outdoor temperature")
    if not slower.intervals[23].end_temperature_c < off.intervals[23].end_temperature_c:
        raise RuntimeError("Higher thermal capacitance must slow hot-day warming")

    preparation = controlled_weather((25.0,) * 4 + (40.0,) * 92)
    strong_unit = ACParameters(
        cooling_capacity_kw=8.0, cop=3.2, inverter=True, minimum_modulation_fraction=0.25
    )
    equipment = (
        make_appliance_group(
            "inverter_ac", group_id="ac", zone_id=zone.id, count=1, ac=strong_unit
        ),
    )
    precooled = simulate_zone(zone, preparation, (23.0,) * 4 + (None,) * 92, ac_groups=equipment)
    normal = simulate_zone(zone, preparation, (25.0,) * 4 + (None,) * 92, ac_groups=equipment)
    cold_start = precooled.intervals[3].end_temperature_c
    normal_start = normal.intervals[3].end_temperature_c
    cold_drift = predict_drift(zone.thermal, cold_start, 40.0, zone.comfort.maximum_c)
    normal_drift = predict_drift(zone.thermal, normal_start, 40.0, zone.comfort.maximum_c)
    if cold_drift is None or normal_drift is None or cold_drift <= normal_drift:
        raise RuntimeError("Actual pre-cooling must prolong the AC-off comfort interval")
    if np.any(precooled.cooling_kw[4:]) or np.any(normal.cooling_kw[4:]):
        raise RuntimeError("Both comparison rooms must have AC off throughout coasting")

    small = strong_unit.with_updates(cooling_capacity_kw=1.0)
    small_group = make_appliance_group(
        "inverter_ac", group_id="ac", zone_id=zone.id, count=1, ac=small
    )
    undersized = simulate_zone(zone, hot, (25.0,) * 96, ac_groups=(small_group,))
    if undersized.comfort.unmet_degree_hours <= 0 or undersized.indoor_temperature_c[-1] <= 27:
        raise RuntimeError(
            "An undersized AC must expose unmet comfort rather than clip temperature"
        )
    return {
        "conditions": {
            "initial_temperature_c": zone.initial_temperature_c,
            "resistance_c_per_kw": zone.thermal.resistance_c_per_kw,
            "comfort_minimum_c": zone.comfort.minimum_c,
            "comfort_ceiling_c": zone.comfort.maximum_c,
            "gains_kw": 0.0,
            "step_minutes": 15,
            "horizon_hours": 24,
        },
        "ac_off_hot_day": {
            "outdoor_temperature_c": 40.0,
            "capacitance_3_temperature_after_6h_c": off.intervals[23].end_temperature_c,
            "capacitance_6_temperature_after_6h_c": slower.intervals[23].end_temperature_c,
            "capacitance_3_temperature_after_24h_c": off.intervals[-1].end_temperature_c,
            "capacitance_6_temperature_after_24h_c": slower.intervals[-1].end_temperature_c,
        },
        "precooled_vs_normal": {
            "preparation_hours": 1.0,
            "preparation_outdoor_c": 25.0,
            "preparation_ac_capacity_kw": 8.0,
            "cop": 3.2,
            "coast_outdoor_c": 40.0,
            "coast_ac_kw": 0.0,
            "precooled_coast_initial_c": cold_start,
            "normal_coast_initial_c": normal_start,
            "precooled_analytic_minutes_to_ceiling": cold_drift * 60,
            "normal_analytic_minutes_to_ceiling": normal_drift * 60,
            "extra_minutes_to_ceiling": (cold_drift - normal_drift) * 60,
            "precooled_first_sampled_violation_minutes": _first_violation_minutes(
                precooled, start=4
            ),
            "normal_first_sampled_violation_minutes": _first_violation_minutes(normal, start=4),
            "preparation_electrical_kwh": _preparation_energy_kwh(precooled),
        },
        "undersized_ac": {
            "cooling_capacity_kw": 1.0,
            "outdoor_temperature_c": 40.0,
            "setpoint_c": 25.0,
            "temperature_after_24h_c": undersized.intervals[-1].end_temperature_c,
            "electrical_energy_kwh": float(undersized.electrical_power_kw.sum()) * STEP_HOURS,
            "comfort": undersized.comfort.model_dump(mode="json"),
        },
    }


def _preparation_energy_kwh(result: ZoneThermalResult) -> float:
    return sum(item.electrical_kw for item in result.intervals[:4]) * STEP_HOURS
