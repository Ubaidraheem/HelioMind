"""Solar-first baseline routing through one hybrid inverter; no tariff inputs."""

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


def route_baseline_energy(
    site: Site,
    energy_kwh: float,
    load_kw: float,
    solar_kw: float,
    *,
    grid_available: bool,
    future_grid_slots: int,
) -> EnergyFlows:
    demand = finite_number(load_kw, "load", minimum=0.0)
    solar = finite_number(solar_kw, "solar", minimum=0.0)
    if type(future_grid_slots) is not int or future_grid_slots < 0:
        raise ValueError("future grid slots must be a nonnegative integer")
    battery = site.battery
    inverter = site.inverter_ac_limit_kw
    minimum, maximum = energy_bounds(battery)
    # Guard only physical end-SOC reachability; it does not inspect tariff or solar forecasts.
    restoration_capacity = (
        min(battery.max_charge_kw, inverter) * battery.charge_efficiency * STEP_HOURS
    )
    floor = max(minimum, initial_energy(battery) - future_grid_slots * restoration_capacity)
    # A tiny, accounted reachability margin protects exact end-SOC comparisons from roundoff.
    if battery.capacity_kwh > 0:
        floor = min(maximum, floor + 1e-8)
    limits = battery_limits(
        battery,
        energy_kwh,
        grid_available=grid_available,
        discharge_floor_kwh=floor if grid_available else None,
    )
    direct = min(demand, solar, inverter)
    surplus = max(0.0, solar - direct)
    solar_charge = min(surplus, limits.charge_kw)
    discharge = (
        0.0
        if solar_charge > 0
        else min(
            max(0.0, demand - direct),
            limits.discharge_kw,
            max(0.0, inverter - direct),
        )
    )
    grid_charge = 0.0
    restoration = False
    if grid_available:
        after_solar = energy_kwh + battery.charge_efficiency * solar_charge * STEP_HOURS
        if after_solar < floor:
            discharge = 0.0
            grid_charge = min(
                max(0.0, limits.charge_kw - solar_charge),
                inverter,
                (floor - after_solar) / (battery.charge_efficiency * STEP_HOURS),
            )
            restoration = grid_charge > 0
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
    )
