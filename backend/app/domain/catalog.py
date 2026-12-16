"""Editable electrical estimates; no hardware values or savings are asserted as measured."""

from app.domain.base import Label
from app.domain.models import (
    ACParameters,
    ApplianceConfiguration,
    ApplianceGroup,
    ApplianceKind,
    Flexibility,
    ShiftableRun,
)
from app.domain.schedules import DutyPeriod, DutyProfile, TimeWindow


class CatalogEntry(ApplianceConfiguration):
    justification: Label


def constant_profile(fraction: float) -> DutyProfile:
    period = DutyPeriod(window=TimeWindow(start_minute=0, end_minute=1440), fraction=fraction)
    return DutyProfile(weekday=(period,), weekend=(period,))


def get_catalog() -> tuple[CatalogEntry, ...]:
    pump_periods = tuple(
        DutyPeriod(window=TimeWindow(start_minute=start, end_minute=end), fraction=1.0)
        for start, end in ((420, 450), (1080, 1110))
    )
    pump_profile = DutyProfile(weekday=pump_periods, weekend=pump_periods)
    entries: list[CatalogEntry] = []
    specifications = (
        (
            ApplianceKind.CEILING_FAN,
            "Ceiling fan",
            70.0,
            Flexibility.THERMAL,
            False,
            True,
            1.0,
            "A small example fan provides a comfort load without claiming dry-bulb cooling.",
        ),
        (
            ApplianceKind.LED_LIGHT,
            "LED light",
            12.0,
            Flexibility.CRITICAL,
            True,
            True,
            1.0,
            "An example LED circuit is essential when demanded, "
            "with occupancy limiting its demand.",
        ),
        (
            ApplianceKind.INVERTER_AC,
            "Inverter split AC",
            1093.75,
            Flexibility.THERMAL,
            False,
            True,
            1.0,
            "A 3.5 kW cooling unit at COP 3.2 illustrates modulating cooling availability.",
        ),
        (
            ApplianceKind.FIXED_SPEED_AC,
            "Fixed-speed split AC",
            1250.0,
            Flexibility.THERMAL,
            False,
            True,
            1.0,
            "A 3.5 kW unit at COP 2.8 illustrates full-output operation with duty cycling.",
        ),
        (
            ApplianceKind.WATER_PUMP,
            "Water pump motor",
            750.0,
            Flexibility.CRITICAL,
            True,
            False,
            1.0,
            "Two mandatory half-hour pumping windows illustrate essential water service.",
        ),
        (
            ApplianceKind.REFRIGERATOR,
            "Refrigerator",
            150.0,
            Flexibility.CRITICAL,
            True,
            False,
            0.35,
            "A fractional compressor duty illustrates always-available critical refrigeration.",
        ),
        (
            ApplianceKind.WATER_HEATER,
            "Water heater",
            2000.0,
            Flexibility.SHIFTABLE,
            False,
            False,
            0.0,
            "One daytime resistive-heating run provides a simple uninterrupted flexible load.",
        ),
        (
            ApplianceKind.WASHING_MACHINE,
            "Washing machine",
            500.0,
            Flexibility.SHIFTABLE,
            False,
            False,
            0.0,
            "One one-hour average-power wash illustrates a complete non-interruptible run.",
        ),
        (
            ApplianceKind.COMPUTER,
            "Computer",
            120.0,
            Flexibility.NORMAL,
            False,
            True,
            0.65,
            "An occupied office computer is a normal load with an illustrative utilization factor.",
        ),
        (
            ApplianceKind.EV_CHARGER,
            "EV charger",
            7000.0,
            Flexibility.SHIFTABLE,
            False,
            False,
            0.0,
            "A two-hour overnight charging request illustrates "
            "a deadline-constrained flexible load.",
        ),
        (
            ApplianceKind.SERVER,
            "Server and network circuit",
            250.0,
            Flexibility.NORMAL,
            False,
            False,
            0.9,
            "An always-on IT circuit can be designated critical by the school preset.",
        ),
        (
            ApplianceKind.MEDICAL_EQUIPMENT,
            "Designated medical circuit",
            300.0,
            Flexibility.CRITICAL,
            True,
            False,
            0.6,
            "An essential clinic circuit illustrates service continuity, "
            "not a certified medical device.",
        ),
    )
    run_specs = {
        ApplianceKind.WATER_HEATER: (2.0, 60, 600, 960),
        ApplianceKind.WASHING_MACHINE: (0.5, 60, 540, 1020),
        ApplianceKind.EV_CHARGER: (14.0, 120, 0, 420),
    }
    for kind, name, watts, flexibility, critical, occupied, fraction, reason in specifications:
        ac: ACParameters | None = None
        if kind in (ApplianceKind.INVERTER_AC, ApplianceKind.FIXED_SPEED_AC):
            inverter = kind == ApplianceKind.INVERTER_AC
            ac = ACParameters(
                cooling_capacity_kw=3.5,
                cop=3.2 if inverter else 2.8,
                inverter=inverter,
                minimum_modulation_fraction=0.25 if inverter else 1.0,
            )
        runs: tuple[ShiftableRun, ...] = ()
        if kind in run_specs:
            energy, duration, earliest, deadline = run_specs[kind]
            runs = (
                ShiftableRun(
                    id="daily-run",
                    energy_per_run_kwh=energy,
                    duration_minutes=duration,
                    earliest_start_minute=earliest,
                    deadline_minute=deadline,
                ),
            )
        profile = (
            pump_profile
            if kind == ApplianceKind.WATER_PUMP
            else DutyProfile(weekday=(), weekend=())
            if flexibility == Flexibility.SHIFTABLE
            else constant_profile(fraction)
        )
        entries.append(
            CatalogEntry(
                name=name,
                kind=kind,
                rated_watts=watts,
                flexibility=flexibility,
                critical=critical,
                follows_occupancy=occupied,
                duty_profile=profile,
                ac=ac,
                runs=runs,
                justification=reason,
            )
        )
    return tuple(entries)


def get_catalog_entry(kind: ApplianceKind | str) -> CatalogEntry:
    requested = ApplianceKind(kind)
    return next(entry for entry in get_catalog() if entry.kind == requested)


def make_appliance_group(
    kind: ApplianceKind | str,
    *,
    group_id: str,
    zone_id: str | None,
    count: int,
    ac: ACParameters | None = None,
    critical: bool | None = None,
    follows_occupancy: bool | None = None,
) -> ApplianceGroup:
    entry = get_catalog_entry(kind)
    cooling = ac if ac is not None else entry.ac
    is_critical = entry.critical if critical is None else critical
    runs = (
        tuple(
            run.with_updates(
                energy_per_run_kwh=run.energy_per_run_kwh * count,
                power_profile_kw=(
                    tuple(power * count for power in run.power_profile_kw)
                    if run.power_profile_kw is not None
                    else None
                ),
            )
            for run in entry.runs
        )
        if count
        else ()
    )
    return ApplianceGroup(
        id=group_id,
        zone_id=zone_id,
        count=count,
        name=entry.name,
        kind=entry.kind,
        rated_watts=cooling.rated_watts if cooling is not None else entry.rated_watts,
        flexibility=Flexibility.CRITICAL if is_critical else entry.flexibility,
        critical=is_critical,
        follows_occupancy=entry.follows_occupancy
        if follows_occupancy is None
        else follows_occupancy,
        duty_profile=entry.duty_profile,
        ac=cooling,
        runs=runs,
    )
