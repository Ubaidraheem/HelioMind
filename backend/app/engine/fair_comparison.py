"""Symmetric inventory accounting against two explicitly labelled comfort references."""

from dataclasses import dataclass

from app.domain.results import PlanResult
from app.engine.metrics import simulated_savings_percent
from app.engine.prestart import comfort_is_matched, simulate_prestart_baseline
from app.engine.rules import simulate_rules


@dataclass(frozen=True)
class RuleComparison:
    configuration: str
    baseline: PlanResult
    rules: PlanResult
    comfort_baseline: PlanResult

    @property
    def comfort_matched(self) -> bool:
        return comfort_is_matched(self.comfort_baseline, self.rules)

    @property
    def savings_vs_occupancy_percent(self) -> float | None:
        return simulated_savings_percent(self.baseline.kpis, self.rules.kpis)

    @property
    def savings_vs_comfort_percent(self) -> float | None:
        if not self.comfort_matched:
            return None
        return simulated_savings_percent(self.comfort_baseline.kpis, self.rules.kpis)


def compare_baseline(baseline: PlanResult, configuration: str) -> RuleComparison:
    if baseline.strategy != "baseline":
        raise ValueError("occupancy-only reference must be the original baseline strategy")
    rules = simulate_rules(
        baseline.scenario,
        baseline.weather,
        schedule=baseline.schedule,
        load_settings=baseline.load_settings,
        metrics_settings=baseline.metrics_settings,
    )
    # Do not benchmark against gratuitous preparation when O already meets the same comfort.
    lead = 0 if comfort_is_matched(baseline, rules) else 360
    reference = simulate_prestart_baseline(
        baseline.scenario,
        baseline.weather,
        lead_minutes=lead,
        schedule=baseline.schedule,
        load_settings=baseline.load_settings,
        metrics_settings=baseline.metrics_settings,
    )
    return RuleComparison(configuration, baseline, rules, reference)


def number(value: float | None, places: int = 2) -> str:
    return "N/A" if value is None else f"{value:.{places}f}"


def render_fair_table(rows: tuple[RuleComparison, ...]) -> list[str]:
    lines = [
        "All figures are **simulated**. O = original occupancy-only baseline; "
        "C = comfort reference (zero lead if O already matches, otherwise fixed six-hour "
        "preferred-setpoint pre-start); R = rules. "
        "Costs are valuation-adjusted PKR/day (gross bill minus explicit terminal credit). "
        "Comfort % and degree-hours must match C before savings versus C are reported. "
        "N/A indicates an unmatched/infeasible or nonpositive-cost reference. "
        "Peak is peak-tariff grid kWh; cycles use the common internal-storage boundary.",
        "",
        "| Preset | Assets | Cost O / C / R | Savings vs O % | Savings vs C % | "
        "Comfort % O / C / R | Unmet DH O / C / R | Peak kWh O / C / R | Cycles O / C / R |",
        "| --- | --- | --- | ---: | ---: | --- | --- | --- | --- |",
    ]
    for row in rows:
        plans = (row.baseline, row.comfort_baseline, row.rules)

        def triple(values: tuple[float | None, ...], places: int = 2) -> str:
            return " / ".join(number(v, places) for v in values)

        lines.append(
            f"| {row.rules.scenario.site.name} | {row.configuration} | "
            f"{triple(tuple(p.kpis.comparison_cost for p in plans))} | "
            f"{number(row.savings_vs_occupancy_percent)} | "
            f"{number(row.savings_vs_comfort_percent)} | "
            f"{triple(tuple(p.kpis.comfort.comfort_percent for p in plans))} | "
            f"{triple(tuple(p.kpis.comfort.unmet_degree_hours for p in plans), 3)} | "
            f"{triple(tuple(p.kpis.peak_hour_grid_kwh for p in plans), 3)} | "
            f"{triple(tuple(p.kpis.battery_equivalent_cycles for p in plans), 3)} |"
        )
    return lines
