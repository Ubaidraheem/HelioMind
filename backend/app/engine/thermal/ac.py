"""Average 15-minute AC output with explicit on-power and cycling duty."""

from dataclasses import dataclass

from app.domain.models import ACParameters
from app.engine.thermal.rc import finite_number


@dataclass(frozen=True)
class ACDispatch:
    requested_cooling_kw: float
    cooling_kw: float
    electrical_kw: float
    on_cooling_kw: float
    duty_fraction: float
    unmet_cooling_kw: float
    reason_code: str
    explanation: str


def dispatch_ac(
    unit: ACParameters,
    requested_cooling_kw: float,
    *,
    count: int = 1,
    available_fraction: float = 1.0,
) -> ACDispatch:
    requested = finite_number(requested_cooling_kw, "requested cooling", minimum=0.0)
    available = finite_number(available_fraction, "available fraction", minimum=0.0)
    if available > 1 or type(count) is not int or count < 0:
        raise ValueError("availability must be at most one and count a nonnegative integer")
    capacity = finite_number(unit.cooling_capacity_kw * count, "installed cooling", minimum=0.0)
    delivered = min(requested, capacity * available)
    if delivered == 0:
        reason = "AC_OFF_NO_DEMAND" if requested == 0 else "AC_UNAVAILABLE"
        return ACDispatch(
            requested,
            0.0,
            0.0,
            0.0,
            0.0,
            requested,
            reason,
            "No cooling is required."
            if requested == 0
            else "No cooling capacity is available during this interval.",
        )
    if unit.inverter:
        on_power = max(capacity * unit.minimum_modulation_fraction, delivered / available)
        reason = (
            "AC_MINIMUM_CYCLING"
            if delivered < capacity * unit.minimum_modulation_fraction * available
            else "AC_INVERTER_MODULATION"
        )
    else:
        on_power = capacity
        reason = "AC_FIXED_SPEED_CYCLING"
    duty = min(available, delivered / on_power)
    if not unit.inverter and duty == 1.0:
        reason = "AC_FIXED_SPEED_FULL"
    unmet = max(0.0, requested - delivered)
    if unmet > 0:
        reason = "AC_CAPACITY_LIMIT"
    electrical = finite_number(delivered / unit.cop, "AC electrical power", minimum=0.0)
    return ACDispatch(
        requested,
        delivered,
        electrical,
        on_power,
        duty,
        unmet,
        reason,
        f"Requested {requested:.3f} kW of cooling; delivered {delivered:.3f} kW "
        f"using {electrical:.3f} kW electrical power at COP {unit.cop:g}. "
        f"On-output is {on_power:.3f} kW with {duty:.1%} interval duty.",
    )
