"""Shared deterministic whole-run scheduling and requested appliance power profiles."""

import hashlib
import json
from collections.abc import Sequence
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.domain.models import AC_KINDS, ApplianceGroup, Flexibility, Scenario, ShiftableRun, Site
from app.domain.results import FeasibilityIssue, ScheduledRun, SharedLoadSchedule
from app.engine.environment.timebase import STEP_HOURS, STEP_SECONDS, validate_timebase
from app.engine.thermal.simulation import occupied_at, profile_fraction_at


def grid_availability(scenario: Scenario, timestamps: tuple[datetime, ...]) -> tuple[bool, ...]:
    validate_timebase(timestamps)
    zone = ZoneInfo(scenario.site.location.timezone)
    return tuple(
        not any(
            start <= stamp.astimezone(zone).hour * 60 + stamp.astimezone(zone).minute < end
            for outage in scenario.grid_outages
            for start, end in outage.segments()
        )
        for stamp in timestamps
    )


def schedule_digest(site: Site, timestamps: tuple[datetime, ...], grid_on: Sequence[bool]) -> str:
    data = {
        "appliances": [
            group.model_dump(mode="json") for group in sorted(site.appliances, key=lambda g: g.id)
        ],
        "timebase": [stamp.isoformat() for stamp in timestamps],
        "grid_on": list(grid_on),
        "timezone": site.location.timezone,
    }
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _starts(
    run: ShiftableRun, timestamps: tuple[datetime, ...], grid_on: Sequence[bool], timezone: str
) -> tuple[int, ...]:
    zone = ZoneInfo(timezone)
    day = timestamps[0].astimezone(zone).date()
    midnight = datetime.combine(day, time.min, zone)
    boundaries: list[datetime] = []
    for minutes in (run.earliest_start_minute, run.deadline_minute):
        boundary = midnight + timedelta(minutes=minutes)
        if boundary.astimezone(UTC).astimezone(zone).replace(tzinfo=None) != boundary.replace(
            tzinfo=None
        ):
            return ()
        boundaries.append(boundary)
    duration = run.duration_minutes // 15
    return tuple(
        index
        for index, stamp in enumerate(timestamps)
        if index + duration <= len(timestamps)
        and stamp.timestamp() >= boundaries[0].timestamp()
        and stamp.timestamp() + duration * STEP_SECONDS <= boundaries[1].timestamp()
        and all(grid_on[index : index + duration])
    )


def _schedule_group(
    group: ApplianceGroup,
    timestamps: tuple[datetime, ...],
    grid_on: Sequence[bool],
    timezone: str,
) -> tuple[ScheduledRun, ...] | None:
    runs = tuple(
        sorted(group.runs, key=lambda run: (run.deadline_minute, run.earliest_start_minute, run.id))
    )
    if sum(run.duration_minutes // 15 for run in runs) > len(timestamps):
        return None
    starts = tuple(_starts(run, timestamps, grid_on, timezone) for run in runs)
    failed: set[tuple[int, int]] = set()

    def search(index: int, occupied_mask: int) -> tuple[ScheduledRun, ...] | None:
        if index == len(runs):
            return ()
        if (index, occupied_mask) in failed:
            return None
        run = runs[index]
        duration = run.duration_minutes // 15
        profile = (
            run.power_profile_kw
            if run.power_profile_kw is not None
            else (run.energy_per_run_kwh / (duration * STEP_HOURS),) * duration
        )
        for start in starts[index]:
            mask = ((1 << duration) - 1) << start
            if mask & occupied_mask:
                continue
            tail = search(index + 1, occupied_mask | mask)
            if tail is not None:
                return (
                    ScheduledRun(
                        group_id=group.id, run_id=run.id, start_step=start, power_kw=profile
                    ),
                    *tail,
                )
        failed.add((index, occupied_mask))
        return None

    return search(0, 0)


def build_shared_schedule(
    site: Site, timestamps: tuple[datetime, ...], grid_on: Sequence[bool]
) -> SharedLoadSchedule:
    validate_timebase(timestamps)
    if (
        len(timestamps) != 96
        or len(grid_on) != 96
        or any(type(value) is not bool for value in grid_on)
    ):
        raise ValueError("a shared daily schedule needs 96 timestamps and boolean grid states")
    scheduled: list[ScheduledRun] = []
    issues: list[FeasibilityIssue] = []
    for group in sorted(site.appliances, key=lambda item: item.id):
        if group.flexibility != Flexibility.SHIFTABLE or not group.count:
            continue
        placement = _schedule_group(group, timestamps, grid_on, site.location.timezone)
        if placement is None:
            issues.append(
                FeasibilityIssue(
                    code="RUN_SCHEDULE_INFEASIBLE",
                    group_id=group.id,
                    unit="kWh",
                    shortfall=sum(run.energy_per_run_kwh for run in group.runs),
                    explanation=(
                        "Requested complete runs cannot fit their windows "
                        "without overlap or outage interruption."
                    ),
                )
            )
        else:
            scheduled.extend(placement)
    return SharedLoadSchedule(
        input_digest=schedule_digest(site, timestamps, grid_on),
        runs=tuple(scheduled),
        issues=tuple(issues),
    )


def build_load_profiles(
    site: Site,
    timestamps: tuple[datetime, ...],
    schedule: SharedLoadSchedule,
) -> dict[str, tuple[float, ...]]:
    zones = {zone.id: zone for zone in site.zones}
    result: dict[str, tuple[float, ...]] = {}
    local = tuple(stamp.astimezone(ZoneInfo(site.location.timezone)) for stamp in timestamps)
    for group in site.appliances:
        if group.kind in AC_KINDS:
            continue
        if group.flexibility == Flexibility.SHIFTABLE:
            values = [0.0] * len(timestamps)
            for run in schedule.runs:
                if run.group_id == group.id:
                    for offset, power in enumerate(run.power_kw):
                        values[run.start_step + offset] += power
            result[group.id] = tuple(values)
        else:
            result[group.id] = tuple(
                group.rated_watts
                / 1000
                * group.count
                * profile_fraction_at(group.duty_profile, stamp)
                * (
                    1.0
                    if not group.follows_occupancy
                    else float(
                        group.zone_id is not None and occupied_at(zones[group.zone_id], stamp)
                    )
                )
                for stamp in local
            )
    return result
