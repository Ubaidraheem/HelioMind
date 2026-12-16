"""Pure battery energy dynamics at an AC-equivalent charge/discharge boundary."""

from dataclasses import dataclass

from app.domain.models import Battery
from app.engine.environment.timebase import STEP_HOURS
from app.engine.thermal.rc import finite_number

ENERGY_TOLERANCE_KWH = 1e-9
POWER_TOLERANCE_KW = 1e-9


def initial_energy(battery: Battery) -> float:
    return battery.capacity_kwh * (battery.initial_soc_percent / 100)


def energy_bounds(battery: Battery) -> tuple[float, float]:
    return (
        battery.capacity_kwh * (battery.minimum_soc_percent / 100),
        battery.capacity_kwh * (battery.maximum_soc_percent / 100),
    )


@dataclass(frozen=True)
class BatteryLimits:
    charge_kw: float
    discharge_kw: float


def battery_limits(
    battery: Battery,
    energy_kwh: float,
    *,
    grid_available: bool,
    discharge_floor_kwh: float | None = None,
) -> BatteryLimits:
    energy = finite_number(energy_kwh, "battery energy", minimum=0.0)
    minimum, maximum = energy_bounds(battery)
    if not minimum - ENERGY_TOLERANCE_KWH <= energy <= maximum + ENERGY_TOLERANCE_KWH:
        raise ValueError("battery energy is outside physical bounds")
    floor = (
        minimum
        if not grid_available
        else max(minimum, battery.capacity_kwh * battery.reserve_soc_percent / 100)
    )
    if discharge_floor_kwh is not None:
        floor = max(floor, finite_number(discharge_floor_kwh, "discharge floor", minimum=0.0))
    return BatteryLimits(
        min(
            battery.max_charge_kw,
            max(0.0, maximum - energy) / (battery.charge_efficiency * STEP_HOURS),
        ),
        min(
            battery.max_discharge_kw,
            max(0.0, energy - floor) * battery.discharge_efficiency / STEP_HOURS,
        ),
    )


def battery_transition(
    battery: Battery,
    energy_kwh: float,
    charge_kw: float,
    discharge_kw: float,
    *,
    grid_available: bool,
) -> float:
    charge = finite_number(charge_kw, "battery charge", minimum=0.0)
    discharge = finite_number(discharge_kw, "battery discharge", minimum=0.0)
    if charge > 0 and discharge > 0:
        raise ValueError("battery cannot charge and discharge in the same interval")
    limits = battery_limits(battery, energy_kwh, grid_available=grid_available)
    if (
        charge > limits.charge_kw + POWER_TOLERANCE_KW
        or discharge > limits.discharge_kw + POWER_TOLERANCE_KW
    ):
        raise ValueError("battery command exceeds power, energy or reserve limits")
    end = (
        energy_kwh
        + battery.charge_efficiency * charge * STEP_HOURS
        - discharge * STEP_HOURS / battery.discharge_efficiency
    )
    minimum, maximum = energy_bounds(battery)
    if not minimum - ENERGY_TOLERANCE_KWH <= end <= maximum + ENERGY_TOLERANCE_KWH:
        raise ValueError("battery transition violates physical bounds")
    # Only floating-point boundary overshoot is normalized; every flow remains accounted.
    return min(maximum, max(minimum, end))
