"""Setpoint-controlled zone trajectories; energy dispatch and load scheduling remain separate."""

from collections.abc import Mapping, Sequence
from datetime import datetime
from math import fsum
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field, StrictBool

from app.domain.base import DomainModel, Fraction, Identifier, Label, NonNegative
from app.domain.models import AC_KINDS, ApplianceGroup, Site, Zone
from app.domain.schedules import DutyProfile
from app.domain.weather import FloatArray, WeatherSeries, readonly_array
from app.engine.environment.timebase import STEP_SECONDS
from app.engine.thermal.ac import ACDispatch, dispatch_ac
from app.engine.thermal.comfort import ComfortReport, aggregate_comfort, score_comfort
from app.engine.thermal.rc import cooling_required_kw, finite_number, rc_step, temperature


class UnitCoolingInterval(DomainModel):
    group_id: Identifier
    cooling_kw: NonNegative
    electrical_kw: NonNegative
    on_cooling_kw: NonNegative
    duty_fraction: Fraction
    reason_code: Label
    explanation: Annotated[str, Field(min_length=1)]


class ThermalInterval(DomainModel):
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    occupied: StrictBool
    setpoint_c: float | None
    start_temperature_c: float
    end_temperature_c: float
    mean_temperature_c: float
    internal_gain_kw: NonNegative
    solar_gain_kw: NonNegative
    requested_cooling_kw: NonNegative
    delivered_cooling_kw: NonNegative
    electrical_kw: NonNegative
    equipment: tuple[UnitCoolingInterval, ...]
    reason_code: Label
    explanation: Annotated[str, Field(min_length=1)]


class ZoneThermalResult(DomainModel):
    zone_id: Identifier
    initial_temperature_c: float
    intervals: tuple[ThermalInterval, ...]
    comfort: ComfortReport

    @property
    def indoor_temperature_c(self) -> FloatArray:
        return readonly_array(tuple(item.end_temperature_c for item in self.intervals))

    @property
    def electrical_power_kw(self) -> FloatArray:
        return readonly_array(tuple(item.electrical_kw for item in self.intervals))

    @property
    def cooling_kw(self) -> FloatArray:
        return readonly_array(tuple(item.delivered_cooling_kw for item in self.intervals))

    @property
    def states_c(self) -> FloatArray:
        return readonly_array(
            (self.initial_temperature_c, *(item.end_temperature_c for item in self.intervals))
        )


class SiteThermalResult(DomainModel):
    site_id: Identifier
    zones: tuple[ZoneThermalResult, ...]
    comfort: ComfortReport

    @property
    def electrical_power_kw(self) -> FloatArray:
        return readonly_array(
            tuple(
                fsum(zone.intervals[index].electrical_kw for zone in self.zones)
                for index in range(len(self.zones[0].intervals))
            )
        )


def occupied_at(zone: Zone, stamp: datetime) -> bool:
    periods = zone.occupancy.weekend if stamp.weekday() >= 5 else zone.occupancy.weekday
    minute = stamp.hour * 60 + stamp.minute
    return any(start <= minute < end for window in periods for start, end in window.segments())


def profile_fraction_at(profile: DutyProfile, stamp: datetime) -> float:
    periods = profile.weekend if stamp.weekday() >= 5 else profile.weekday
    minute = stamp.hour * 60 + stamp.minute
    for period in periods:
        if any(start <= minute < end for start, end in period.window.segments()):
            return period.fraction
    return profile.idle_fraction


def _power_series(values: Sequence[float] | None, count: int, name: str) -> tuple[float, ...]:
    if values is None:
        return (0.0,) * count
    if len(values) != count:
        raise ValueError(f"{name} must have one value per weather interval")
    return tuple(finite_number(value, name, minimum=0.0) for value in values)


def _unit_result(group: ApplianceGroup, dispatch: ACDispatch) -> UnitCoolingInterval:
    return UnitCoolingInterval(
        group_id=group.id,
        cooling_kw=dispatch.cooling_kw,
        electrical_kw=dispatch.electrical_kw,
        on_cooling_kw=dispatch.on_cooling_kw,
        duty_fraction=dispatch.duty_fraction,
        reason_code=dispatch.reason_code,
        explanation=dispatch.explanation,
    )


def simulate_zone_step(
    zone: Zone,
    *,
    starts_at: datetime,
    indoor_temperature_c: float,
    outdoor_temperature_c: float,
    irradiance_w_m2: float,
    setpoint_c: float | None,
    ac_groups: Sequence[ApplianceGroup] = (),
    additional_internal_gain_kw: float = 0.0,
    availability_by_group: Mapping[str, float] | None = None,
    allow_unoccupied_cooling: bool = False,
) -> ThermalInterval:
    """Advance one already-localized interval from an explicit continuation state."""
    if starts_at.utcoffset() is None:
        raise ValueError("interval start must be timezone-aware")
    state = temperature(indoor_temperature_c, "indoor_temperature_c")
    stamp = starts_at
    additional_internal_gain_kw = finite_number(
        additional_internal_gain_kw, "additional gain", minimum=0.0
    )
    irradiance_w_m2 = finite_number(irradiance_w_m2, "irradiance", minimum=0.0)
    if setpoint_c is not None:
        temperature(setpoint_c, "setpoint")
        if not zone.comfort.minimum_c <= setpoint_c <= zone.comfort.maximum_c:
            raise ValueError("setpoints must stay inside the configured comfort band")
    groups = tuple(sorted(ac_groups, key=lambda group: group.id))
    if len({group.id for group in groups}) != len(groups):
        raise ValueError("AC group IDs must be unique")
    if any(group.kind not in AC_KINDS or group.zone_id != zone.id for group in groups):
        raise ValueError("cooling groups must be AC units assigned to this zone")
    custom = availability_by_group if availability_by_group is not None else {}
    if set(custom) - {group.id for group in groups}:
        raise ValueError("availability references an unknown cooling group")
    availability = {
        key: finite_number(value, "availability", minimum=0.0) for key, value in custom.items()
    }
    if any(value > 1 for value in availability.values()):
        raise ValueError("availability must not exceed one")
    occupied = occupied_at(zone, stamp)
    internal = zone.thermal.background_gain_kw + additional_internal_gain_kw
    if occupied:
        internal += zone.thermal.occupied_gain_kw
    solar = zone.thermal.effective_solar_area_m2 * irradiance_w_m2 / 1000
    target = setpoint_c
    requested = (
        0.0
        if target is None
        else cooling_required_kw(
            zone.thermal,
            state,
            outdoor_temperature_c,
            target,
            internal_gain_kw=internal,
            solar_gain_kw=solar,
        )
    )
    remaining = requested
    equipment: list[UnitCoolingInterval] = []
    available_total = 0.0
    occupancy_blocked = False
    for group in groups:
        if group.ac is None:
            raise ValueError("AC parameters are required")
        available = profile_fraction_at(group.duty_profile, stamp)
        if group.id in availability:
            available = min(available, availability[group.id])
        if group.follows_occupancy and (not occupied) and (not allow_unoccupied_cooling):
            occupancy_blocked = True
            available = 0.0
        available_total += group.ac.cooling_capacity_kw * group.count * available
        dispatch = dispatch_ac(group.ac, remaining, count=group.count, available_fraction=available)
        equipment.append(_unit_result(group, dispatch))
        remaining = max(0.0, remaining - dispatch.cooling_kw)
    delivered = requested if remaining == 0 else fsum(unit.cooling_kw for unit in equipment)
    electrical = fsum(unit.electrical_kw for unit in equipment)
    step = rc_step(
        zone.thermal,
        state,
        outdoor_temperature_c,
        internal_gain_kw=internal,
        solar_gain_kw=solar,
        cooling_kw=delivered,
        reference_temperature_c=target if requested > 0 else None,
    )
    if not groups or all(group.count == 0 for group in groups):
        reason, explanation = ("NO_AC_INSTALLED", "No installed AC serves this zone.")
    elif target is None:
        reason, explanation = ("AC_DISABLED", "The supplied schedule disables cooling.")
    elif available_total == 0 and occupancy_blocked:
        reason, explanation = (
            "UNOCCUPIED_NO_COOLING",
            "Occupancy gating disables cooling in this empty zone.",
        )
    elif requested == 0:
        reason, explanation = (
            "AC_OFF_NO_DEMAND",
            "The room needs no cooling to meet this setpoint.",
        )
    elif available_total == 0:
        reason, explanation = (
            "AC_UNAVAILABLE",
            "No cooling availability remains in this interval.",
        )
    elif remaining > 0:
        reason, explanation = (
            "AC_CAPACITY_LIMIT",
            "Available cooling cannot reach the requested setpoint.",
        )
    else:
        reason, explanation = ("AC_SETPOINT_CONTROL", "Cooling meets the supplied setpoint.")
    explanation += (
        f" Indoor temperature moves from {state:.3f} to {step.end_temperature_c:.3f} degrees C; "
        f"requested/delivered cooling is {requested:.3f}/{delivered:.3f} kW, "
        f"with {electrical:.3f} kW electrical power."
    )
    return ThermalInterval(
        starts_at=stamp,
        ends_at=datetime.fromtimestamp(stamp.timestamp() + STEP_SECONDS, tz=stamp.tzinfo),
        occupied=occupied,
        setpoint_c=target,
        start_temperature_c=state,
        end_temperature_c=step.end_temperature_c,
        mean_temperature_c=step.mean_temperature_c,
        internal_gain_kw=internal,
        solar_gain_kw=solar,
        requested_cooling_kw=requested,
        delivered_cooling_kw=delivered,
        electrical_kw=electrical,
        equipment=tuple(equipment),
        reason_code=reason,
        explanation=explanation,
    )


def simulate_zone(
    zone: Zone,
    weather: WeatherSeries,
    setpoints_c: Sequence[float | None],
    *,
    ac_groups: Sequence[ApplianceGroup] = (),
    additional_internal_gain_kw: Sequence[float] | None = None,
    availability_by_group: Mapping[str, Sequence[float]] | None = None,
    timezone: str | None = None,
    allow_unoccupied_cooling: bool = False,
) -> ZoneThermalResult:
    count = len(weather.timestamps)
    if len(setpoints_c) != count:
        raise ValueError("setpoints must have one value per weather interval")
    targets: list[float | None] = []
    for target in setpoints_c:
        if target is not None:
            temperature(target, "setpoint")
            if not zone.comfort.minimum_c <= target <= zone.comfort.maximum_c:
                raise ValueError("setpoints must stay inside the configured comfort band")
        targets.append(target)
    groups = tuple(sorted(ac_groups, key=lambda group: group.id))
    if len({group.id for group in groups}) != len(groups):
        raise ValueError("AC group IDs must be unique")
    if any(group.kind not in AC_KINDS or group.zone_id != zone.id for group in groups):
        raise ValueError("cooling groups must be AC units assigned to this zone")
    custom = availability_by_group if availability_by_group is not None else {}
    if set(custom) - {group.id for group in groups}:
        raise ValueError("availability references an unknown cooling group")
    availability = {
        key: _power_series(values, count, "availability") for key, values in custom.items()
    }
    if any(value > 1 for values in availability.values() for value in values):
        raise ValueError("availability must be a fraction between zero and one")
    gains = _power_series(additional_internal_gain_kw, count, "additional internal gain")
    local_stamps = tuple(
        stamp.astimezone(ZoneInfo(timezone)) if timezone is not None else stamp
        for stamp in weather.timestamps
    )
    state = zone.initial_temperature_c
    intervals: list[ThermalInterval] = []
    for index, stamp in enumerate(local_stamps):
        step = simulate_zone_step(
            zone,
            starts_at=stamp,
            indoor_temperature_c=state,
            outdoor_temperature_c=weather.temperature_c[index],
            irradiance_w_m2=weather.irradiance_w_m2[index],
            setpoint_c=targets[index],
            ac_groups=groups,
            additional_internal_gain_kw=gains[index],
            availability_by_group={key: values[index] for key, values in availability.items()},
            allow_unoccupied_cooling=allow_unoccupied_cooling,
        )
        intervals.append(step)
        state = step.end_temperature_c
    comfort = score_comfort(
        tuple(item.end_temperature_c for item in intervals),
        tuple(item.occupied for item in intervals),
        zone.comfort,
    )
    return ZoneThermalResult(
        zone_id=zone.id,
        initial_temperature_c=zone.initial_temperature_c,
        intervals=tuple(intervals),
        comfort=comfort,
    )


def simulate_site(
    site: Site,
    weather: WeatherSeries,
    setpoints_by_zone: Mapping[str, Sequence[float | None]],
    *,
    additional_gains_by_zone: Mapping[str, Sequence[float]] | None = None,
    availability_by_group: Mapping[str, Sequence[float]] | None = None,
    allow_unoccupied_cooling: bool = False,
) -> SiteThermalResult:
    zone_ids = {zone.id for zone in site.zones}
    if set(setpoints_by_zone) != zone_ids:
        raise ValueError("setpoints must reference every site zone exactly once")
    gains = additional_gains_by_zone if additional_gains_by_zone is not None else {}
    if set(gains) - zone_ids:
        raise ValueError("additional gains reference an unknown zone")
    groups = tuple(group for group in site.appliances if group.kind in AC_KINDS)
    availability = availability_by_group if availability_by_group is not None else {}
    if set(availability) - {group.id for group in groups}:
        raise ValueError("availability references an unknown site cooling group")
    results = tuple(
        simulate_zone(
            zone,
            weather,
            setpoints_by_zone[zone.id],
            ac_groups=tuple(group for group in groups if group.zone_id == zone.id),
            additional_internal_gain_kw=gains.get(zone.id),
            availability_by_group={
                key: values
                for key, values in availability.items()
                if any(group.id == key and group.zone_id == zone.id for group in groups)
            },
            timezone=site.location.timezone,
            allow_unoccupied_cooling=allow_unoccupied_cooling,
        )
        for zone in site.zones
    )
    return SiteThermalResult(
        site_id=site.id,
        zones=results,
        comfort=aggregate_comfort(tuple(result.comfort for result in results)),
    )
