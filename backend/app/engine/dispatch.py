"""Shared single-inverter physical routing; policy supplies only protected energy targets."""

from dataclasses import dataclass

from app.domain.models import Site
from app.engine.battery import battery_limits, battery_transition, energy_bounds, initial_energy
from app.engine.environment.timebase import STEP_HOURS
from app.engine.thermal.rc import finite_number


@dataclass(frozen=True)
class EnergyFlows:
    solar_to_load_kw: float
    solar_to_battery_kw: float
    solar_export_kw: float
    solar_curtailed_kw: float
    grid_to_load_kw: float
    grid_to_battery_kw: float
    battery_discharge_kw: float
    served_load_kw: float
    battery_energy_end_kwh: float
    terminal_restoration: bool
    grid_charging_equivalent_kw: float = 0.0


def terminal_energy_floor(site: Site, future_grid_slots: int) -> float:
    """Common end-SOC reachability safeguard, with fully accounted numerical margin."""
    if type(future_grid_slots) is not int or future_grid_slots < 0:
        raise ValueError("future grid slots must be a nonnegative integer")
    b = site.battery
    minimum, maximum = energy_bounds(b)
    capacity = min(b.max_charge_kw, site.inverter_ac_limit_kw) * b.charge_efficiency * STEP_HOURS
    floor = max(minimum, initial_energy(b) - future_grid_slots * capacity)
    return min(maximum, floor + 1e-8) if b.capacity_kwh else 0.0


def route_baseline_energy(
    site: Site,
    energy_kwh: float,
    load_kw: float,
    solar_kw: float,
    *,
    grid_available: bool,
    future_grid_slots: int,
) -> EnergyFlows:
    floor = terminal_energy_floor(site, future_grid_slots)
    return route_energy(
        site,
        energy_kwh,
        load_kw,
        solar_kw,
        grid_available=grid_available,
        minimum_end_energy_kwh=floor,
        discharge_floor_kwh=floor,
    )


def route_energy(
    site: Site,
    energy_kwh: float,
    load_kw: float,
    solar_kw: float,
    *,
    grid_available: bool,
    minimum_end_energy_kwh: float = 0.0,
    discharge_floor_kwh: float = 0.0,
    grid_charge_target_kwh: float = 0.0,
    charge_limit_kw: float | None = None,
    discharge_limit_kw: float | None = None,
    solar_load_limit_kw: float | None = None,
    export_limit_kw: float | None = None,
) -> EnergyFlows:
    demand = finite_number(load_kw, "load", minimum=0.0)
    solar = finite_number(solar_kw, "solar", minimum=0.0)
    battery = site.battery
    inverter = site.inverter_ac_limit_kw
    floor = finite_number(minimum_end_energy_kwh, "minimum end energy", minimum=0.0)
    protected = max(floor, finite_number(discharge_floor_kwh, "discharge floor", minimum=0.0))
    target = max(floor, finite_number(grid_charge_target_kwh, "grid charge target", minimum=0.0))
    limits = battery_limits(
        battery,
        energy_kwh,
        grid_available=grid_available,
        discharge_floor_kwh=protected if grid_available else None,
    )
    charge_cap = (
        limits.charge_kw
        if charge_limit_kw is None
        else min(limits.charge_kw, finite_number(charge_limit_kw, "charge command", minimum=0.0))
    )
    discharge_cap = (
        limits.discharge_kw
        if discharge_limit_kw is None
        else min(
            limits.discharge_kw, finite_number(discharge_limit_kw, "discharge command", minimum=0.0)
        )
    )
    direct = min(demand, solar, inverter)
    if solar_load_limit_kw is not None:
        direct = min(direct, finite_number(solar_load_limit_kw, "solar load command", minimum=0.0))
    surplus = max(0.0, solar - direct)
    solar_charge = min(surplus, charge_cap)
    discharge = (
        0.0
        if solar_charge > 0
        else min(
            max(0.0, demand - direct),
            discharge_cap,
            max(0.0, inverter - direct),
        )
    )
    grid_charge = 0.0
    restoration = False
    grid_equivalent = 0.0
    if grid_available:
        after_solar = energy_kwh + battery.charge_efficiency * solar_charge * STEP_HOURS
        if after_solar < target:
            discharge = 0.0
            grid_charge = min(
                max(0.0, charge_cap - solar_charge),
                inverter,
                (target - after_solar) / (battery.charge_efficiency * STEP_HOURS),
            )
            restoration = grid_charge > 0 and after_solar < floor
            grid_equivalent = grid_charge
            # Resolve virtual opposite AC flows: divert PV to storage before rectifying grid power.
            diverted = min(direct, grid_charge)
            direct -= diverted
            solar_charge += diverted
            grid_charge -= diverted
    served = demand if grid_available else min(demand, direct + discharge)
    grid_load = max(0.0, served - direct - discharge) if grid_available else 0.0
    remainder = max(0.0, solar - direct - solar_charge)
    export = (
        min(remainder, max(0.0, inverter - direct - discharge))
        if grid_available and site.solar.net_metering_enabled
        else 0.0
    )
    if export_limit_kw is not None:
        export = min(export, finite_number(export_limit_kw, "export command", minimum=0.0))
    curtailed = max(0.0, remainder - export)
    end = battery_transition(
        battery, energy_kwh, solar_charge + grid_charge, discharge, grid_available=grid_available
    )
    return EnergyFlows(
        direct,
        solar_charge,
        export,
        curtailed,
        grid_load,
        grid_charge,
        discharge,
        served,
        end,
        restoration,
        grid_equivalent,
    )
