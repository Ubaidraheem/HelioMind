"""Exact zero-order-hold solution of the blueprint RC differential equation."""

from dataclasses import dataclass
from math import exp, expm1, isfinite, log1p

from app.domain.models import ThermalParameters
from app.engine.environment.timebase import STEP_HOURS


def finite_number(value: float, name: str, *, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return float(value)


def temperature(value: float, name: str) -> float:
    result = finite_number(value, name)
    if result <= -273.15:
        raise ValueError(f"{name} must exceed absolute zero")
    return result


@dataclass(frozen=True)
class RCCoefficients:
    time_constant_hours: float
    retention: float
    outdoor_gain: float
    power_gain_c_per_kw: float
    mean_retention: float


def rc_coefficients(parameters: ThermalParameters, *, hours: float = STEP_HOURS) -> RCCoefficients:
    duration = finite_number(hours, "hours", minimum=0.0)
    if duration == 0:
        raise ValueError("hours must be positive")
    tau = parameters.resistance_c_per_kw * parameters.capacitance_kwh_per_c
    if not isfinite(tau) or tau <= 0:
        raise ValueError("R*C must be positive and numerically representable")
    ratio = duration / tau
    gain = -expm1(-ratio)
    power_gain = parameters.resistance_c_per_kw * gain
    if power_gain <= 0 or not isfinite(power_gain):
        raise ValueError("thermal power gain is outside the supported numeric range")
    return RCCoefficients(tau, exp(-ratio), gain, power_gain, gain / ratio)


@dataclass(frozen=True)
class RCStep:
    end_temperature_c: float
    mean_temperature_c: float
    stored_energy_change_kwh: float
    envelope_energy_kwh: float
    internal_energy_kwh: float
    solar_energy_kwh: float
    cooling_energy_kwh: float


def rc_step(
    parameters: ThermalParameters,
    indoor_temperature_c: float,
    outdoor_temperature_c: float,
    *,
    internal_gain_kw: float = 0.0,
    solar_gain_kw: float = 0.0,
    cooling_kw: float = 0.0,
    hours: float = STEP_HOURS,
    reference_temperature_c: float | None = None,
) -> RCStep:
    """Gains are explicit total powers; do not add the preset gains again here.

    A control reference evaluates the same affine equation around its target to
    avoid machine-epsilon comfort violations when requested cooling is delivered.
    It never clips the physical temperature to a comfort bound.
    """
    initial = temperature(indoor_temperature_c, "indoor_temperature_c")
    outdoor = temperature(outdoor_temperature_c, "outdoor_temperature_c")
    internal = finite_number(internal_gain_kw, "internal_gain_kw", minimum=0.0)
    solar = finite_number(solar_gain_kw, "solar_gain_kw", minimum=0.0)
    cooling = finite_number(cooling_kw, "cooling_kw", minimum=0.0)
    coefficients = rc_coefficients(parameters, hours=hours)
    resistance = parameters.resistance_c_per_kw
    free_equilibrium = outdoor + resistance * (internal + solar)
    equilibrium = outdoor + resistance * (internal + solar - cooling)
    if not isfinite(free_equilibrium) or not isfinite(equilibrium):
        raise ValueError("thermal equilibrium is outside the supported numeric range")
    free_end = initial + coefficients.outdoor_gain * (free_equilibrium - initial)
    if reference_temperature_c is None:
        end = initial + coefficients.outdoor_gain * (equilibrium - initial)
    else:
        reference = temperature(reference_temperature_c, "reference_temperature_c")
        reference_cooling = (free_end - reference) / coefficients.power_gain_c_per_kw
        end = reference + coefficients.power_gain_c_per_kw * (reference_cooling - cooling)
    mean = initial + (1 - coefficients.mean_retention) * (equilibrium - initial)
    temperature(end, "resulting indoor temperature")
    temperature(mean, "mean indoor temperature")
    result = RCStep(
        end_temperature_c=end,
        mean_temperature_c=mean,
        stored_energy_change_kwh=parameters.capacitance_kwh_per_c * (end - initial),
        envelope_energy_kwh=(outdoor - mean) / resistance * hours,
        internal_energy_kwh=internal * hours,
        solar_energy_kwh=solar * hours,
        cooling_energy_kwh=cooling * hours,
    )
    for value in (
        result.stored_energy_change_kwh,
        result.envelope_energy_kwh,
        result.internal_energy_kwh,
        result.solar_energy_kwh,
        result.cooling_energy_kwh,
    ):
        finite_number(value, "thermal energy")
    return result


def cooling_required_kw(
    parameters: ThermalParameters,
    indoor_temperature_c: float,
    outdoor_temperature_c: float,
    setpoint_c: float,
    *,
    internal_gain_kw: float = 0.0,
    solar_gain_kw: float = 0.0,
) -> float:
    target = temperature(setpoint_c, "setpoint_c")
    free = rc_step(
        parameters,
        indoor_temperature_c,
        outdoor_temperature_c,
        internal_gain_kw=internal_gain_kw,
        solar_gain_kw=solar_gain_kw,
    )
    gain = rc_coefficients(parameters).power_gain_c_per_kw
    requested = max(0.0, (free.end_temperature_c - target) / gain)
    return finite_number(requested, "requested cooling", minimum=0.0)


def predict_drift(
    parameters: ThermalParameters,
    indoor_temperature_c: float,
    outdoor_temperature_c: float,
    comfort_ceiling_c: float,
    *,
    internal_gain_kw: float = 0.0,
    solar_gain_kw: float = 0.0,
) -> float | None:
    """Hours to upper-bound crossing under constant forcing and no AC; None means no crossing."""
    initial = temperature(indoor_temperature_c, "indoor_temperature_c")
    outdoor = temperature(outdoor_temperature_c, "outdoor_temperature_c")
    ceiling = temperature(comfort_ceiling_c, "comfort_ceiling_c")
    internal = finite_number(internal_gain_kw, "internal_gain_kw", minimum=0.0)
    solar = finite_number(solar_gain_kw, "solar_gain_kw", minimum=0.0)
    coefficients = rc_coefficients(parameters)
    equilibrium = outdoor + parameters.resistance_c_per_kw * (internal + solar)
    finite_number(equilibrium, "equilibrium")
    if initial > ceiling:
        return 0.0
    if equilibrium <= ceiling:
        return None
    crossing = coefficients.time_constant_hours * log1p(
        (ceiling - initial) / (equilibrium - ceiling)
    )
    return finite_number(crossing, "ceiling crossing hours", minimum=0.0)
