"""Plain-language explanations of actual rule actions and physical flows."""

from collections.abc import Sequence

from app.domain.models import Mode
from app.engine.dispatch import EnergyFlows

ACTION_TEXT = {
    "OPTIMIZER_DISPATCH": "HiGHS chooses cooling and energy flows around fixed appliance starts; "
    "the shared simulator verifies actual service, temperature, SOC and cost.",
    "OPTIMIZER_COOLING": "LP cooling commands operate within installed AC capacity and COP.",
    "OPTIMIZER_COAST": "The LP coasts this room without active cooling.",
    "OPTIMIZER_COMFORT_SLACK": "Unmet occupied comfort is permitted and reported as degree-hours.",
    "OPTIMIZER_FALLBACK": "The optimizer failed; use the fully simulated rule engine explicitly.",
    "SOLAR_POLICY_REJECTED": "The combined solar-window/recharge policy failed the marginal "
    "cost/comfort check; retain the same rule controller with those optional actions disabled.",
    "FORECAST_SOLAR_RECHARGE": "Forecast solar can refill storage before peak, so the battery "
    "can serve current loads above its safety, outage and terminal floors.",
    "SOLAR_PRECOOL_REJECTED": "The solar pre-cooling forecast increased adjusted cost or "
    "worsened comfort; retain the same rules without this optional thermal action.",
    "SOLAR_THERMAL_WINDOW": "Forecast occupancy is within the zone's thermal-retention window; "
    "available solar can store cold without waiting for the battery target or peak window.",
    "ARBITRAGE_REJECTED": "The optional arbitrage forecast failed the marginal cost/comfort check.",
    "NAIVE_PRESTART_REFERENCE": "This reference uses fixed pre-start at the preferred setpoint.",
    "RULE_OCCUPIED_CONTROL": "Occupied rooms request their mode's setpoint.",
    "SOLAR_DIRECT": "Available solar serves live load first.",
    "CHARGE_FROM_SURPLUS": "Surplus solar charges storage within its limits.",
    "PRECOOL_ON_SOLAR": "Available solar permits a lower pre-peak setpoint inside the band.",
    "PRECOOL_ON_BATTERY": "Available storage permits a lower pre-peak setpoint inside the band.",
    "PEAK_SETPOINT_RELAX": "Peak-hour setpoints rise within the band to reduce cooling demand.",
    "COMFORT_OVERRIDE": "Forecast comfort risk overrides economics and can start cooling early.",
    "PEAK_BATTERY_DISCHARGE": "Storage covers peak-hour demand above its protected floor.",
    "BATTERY_LOAD_SUPPORT": "Storage covers eligible residual load above its protected floor.",
    "HOLD_FOR_PEAK": "Storage is retained for forecast peak demand.",
    "OUTAGE_RESERVE_TARGET": "Known outage needs or Outage Ready reserve protect stored energy.",
    "GRID_CHARGE_CHEAP": "Available cheapest-price grid slots charge forecast-required storage.",
    "WEAK_SOLAR_NIGHT_TARGET": "Weak coming solar sets a higher night SOC target.",
    "TERMINAL_SOC_RESTORATION": "Accounted charging preserves the required ending SOC.",
    "OUTAGE_CRITICAL_ONLY": "Only critical loads operate during the outage; reserve is usable.",
    "NORMAL_FAN_CYCLE": "A fan cycles after cooling has coasted off, with no active appliance run.",
    "EXPORT_SURPLUS": "Remaining solar exports under the enabled net-metering agreement.",
    "SOLAR_CURTAILMENT": "Unused solar is curtailed after storage and inverter limits.",
    "AC_CAPACITY_LIMIT": "Installed cooling cannot reach the requested setpoint in this interval.",
    "CRITICAL_SUPPLY_INFEASIBLE": "Physical supply is insufficient for mandatory critical demand.",
    "BASELINE_COMFORT_GUARD": "This zone retains baseline thermal control to protect its comfort.",
}


def primary_rule_reason(actions: Sequence[str]) -> str:
    if not actions or any(action not in ACTION_TEXT for action in actions):
        raise ValueError("every rule action must have a known explanation")
    priority = (
        "CRITICAL_SUPPLY_INFEASIBLE",
        "OPTIMIZER_FALLBACK",
        "OUTAGE_CRITICAL_ONLY",
        "OPTIMIZER_DISPATCH",
        "BASELINE_COMFORT_GUARD",
        "COMFORT_OVERRIDE",
        "TERMINAL_SOC_RESTORATION",
        "GRID_CHARGE_CHEAP",
        "PRECOOL_ON_SOLAR",
        "PRECOOL_ON_BATTERY",
        "PEAK_BATTERY_DISCHARGE",
        "PEAK_SETPOINT_RELAX",
        "NORMAL_FAN_CYCLE",
        "CHARGE_FROM_SURPLUS",
        "SOLAR_DIRECT",
        "HOLD_FOR_PEAK",
        "OUTAGE_RESERVE_TARGET",
        "RULE_OCCUPIED_CONTROL",
    )
    return next((code for code in priority if code in actions), actions[0])


def explain_rule_interval(
    mode: Mode,
    actions: Sequence[str],
    flows: EnergyFlows,
    start_energy_kwh: float,
    *,
    critical_shortfall_kw: float,
) -> str:
    if not actions or any(action not in ACTION_TEXT for action in actions):
        raise ValueError("every rule action must have a known explanation")
    text = " ".join(ACTION_TEXT[action] for action in dict.fromkeys(actions))
    return (
        f"{mode.value}: {text} Served load {flows.served_load_kw:.6f} kW; "
        f"grid import {flows.grid_to_load_kw + flows.grid_to_battery_kw:.6f} kW; "
        f"storage {start_energy_kwh:.6f} to {flows.battery_energy_end_kwh:.6f} kWh; "
        f"critical shortfall {critical_shortfall_kw:.6f} kW. All costs use the actual tariff."
    )
