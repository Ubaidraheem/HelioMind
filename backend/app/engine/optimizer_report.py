"""Offline four-strategy reference and untouched-date optimizer evaluation reports."""

import argparse
import hashlib
import platform
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from statistics import median

from app.domain.models import Mode, Scenario, SiteType
from app.domain.presets import list_presets
from app.domain.results import PlanResult
from app.domain.weather import WeatherRequest
from app.engine.baseline import simulate_baseline
from app.engine.environment.weather import generate_synthetic_weather
from app.engine.fair_comparison import RuleComparison, compare_baseline, number
from app.engine.optimizer import simulate_optimizer
from app.engine.rules_report import run_rule_comparisons

# Declared before hold-out evaluation. These inputs are never used for tuning.
HOLDOUTS = (
    (date(2026, 1, 19), 103),
    (date(2026, 4, 18), 211),
    (date(2026, 7, 21), 307),
    (date(2026, 9, 23), 401),
    (date(2026, 12, 6), 503),
)


@dataclass(frozen=True)
class OptimizerComparison:
    reference: RuleComparison
    optimizer: PlanResult

    @property
    def plans(self) -> tuple[PlanResult, ...]:
        r = self.reference
        return self.optimizer, r.rules, r.comfort_baseline, r.baseline


def optimize_comparisons(rows: tuple[RuleComparison, ...]) -> tuple[OptimizerComparison, ...]:
    return tuple(
        OptimizerComparison(
            row,
            simulate_optimizer(row.rules.scenario, row.rules.weather, reference_rules=row.rules),
        )
        for row in rows
    )


def run_optimizer_comparisons() -> tuple[OptimizerComparison, ...]:
    return optimize_comparisons(run_rule_comparisons())


def run_holdouts() -> tuple[OptimizerComparison, ...]:
    rows = []
    for day, seed in HOLDOUTS:
        for site in list_presets():
            weather = generate_synthetic_weather(
                WeatherRequest(location=site.location, start_date=day, days=2, seed=seed),
                retrieved_at=datetime(2026, 12, 16, tzinfo=UTC),
            )
            for mode in Mode:
                scenario = Scenario(
                    id=site.id,
                    name=site.name,
                    site=site,
                    start_date=day,
                    random_seed=seed,
                    mode=mode,
                )
                baseline = simulate_baseline(scenario, weather)
                reference = compare_baseline(baseline, "Solar + battery")
                rows.append(
                    OptimizerComparison(
                        reference,
                        simulate_optimizer(
                            scenario,
                            weather,
                            reference_rules=reference.rules,
                        ),
                    )
                )
    return tuple(rows)


def source_fingerprint() -> str:
    root = Path(__file__).parents[2]
    paths = (
        "engine/optimizer.py",
        "engine/optimizer_lp.py",
        "engine/objective.py",
        "domain/optimizer.py",
        "engine/simulation.py",
        "engine/dispatch.py",
    )
    return hashlib.sha256(b"".join((root / "app" / p).read_bytes() for p in paths)).hexdigest()


def _triple(values: tuple[float | None, ...], places: int = 2) -> str:
    return " / ".join(number(value, places) for value in values)


def render_optimizer_report(rows: tuple[OptimizerComparison, ...], *, holdout: bool = False) -> str:
    title = "Untouched-date evaluation" if holdout else "Reference comparisons"
    lines = [
        f"# M6 {title}: all figures simulated",
        "",
        f"Implementation fingerprint SHA256: `{source_fingerprint()}`. "
        f"Runtime: {platform.platform()}, Python {platform.python_version()}. "
        "Forecasts equal actual weather for all four strategies (perfect foresight); "
        "these are simulations, not measured or forecast-error-robust savings.",
        "",
        "Appliance start times are scheduled by the shared deterministic rules, not optimized "
        "by the LP. Rules' normal-load service, including fan cycling, is fixed for the LP; "
        "the LP optimizes cooling, battery and grid around that service. All strategies share "
        "weather, initial state, physical models, terminal SOC rules and inventory credit. "
        "Every candidate is replayed through the same full simulator and independent audits. "
        "A fallback is explicitly labelled and is not an optimizer success.",
        "",
        "Order P / R / C / O: Optimizer / Rules / comfort reference / occupancy-only baseline. "
        "Costs are inventory-adjusted PKR/day. DH is unmet occupied degree-hours; peak is "
        "peak-tariff grid kWh, while objective peak penalty uses daily maximum 15-minute kW. "
        "J = adjusted cost + lambda*DH + mu*daily maximum kW + weighted battery wear. "
        "Acceptance tolerance is 1e-6*max(1,abs(reference)) in cost/objective units. "
        "Cost Saver also requires cost no worse and per-zone comfort at least Rules'.",
        "",
    ]
    if holdout:
        lines += [
            "Hold-outs fixed before evaluation, no tuning on their results: "
            + ", ".join(f"{day} / seed {seed}" for day, seed in HOLDOUTS)
            + ". Scope: all six presets with solar+battery, all five modes (150 cases). "
            "Other asset configurations on these dates were not evaluated. Weekend closures "
            "can give N/A occupied comfort; this is not 100% comfort.",
            "",
        ]
    else:
        lines += [
            "Reference: 2026-06-15, seed 42; six presets, four asset configurations, five modes.",
            "",
        ]
    total = len(rows)
    solved = sum(
        r.optimizer.optimizer_metadata is not None
        and r.optimizer.optimizer_metadata.status == "solved"
        for r in rows
    )
    objective_passes = sum(
        r.optimizer.optimizer_metadata is not None
        and r.optimizer.optimizer_metadata.objective_accepted
        for r in rows
    )
    cost_rows = tuple(r for r in rows if r.optimizer.scenario.mode == Mode.COST_SAVER)
    cost_passes = sum(
        r.optimizer.optimizer_metadata is not None
        and r.optimizer.optimizer_metadata.cost_saver_accepted
        for r in cost_rows
    )
    gaps = [
        abs(r.optimizer.optimizer_metadata.cost_gap)
        for r in rows
        if r.optimizer.optimizer_metadata is not None
        and r.optimizer.optimizer_metadata.cost_gap is not None
    ]
    lines += [
        f"Solved/replayed: {solved}/{total}; labelled fallbacks: {total - solved}. "
        f"Weighted acceptance: {objective_passes}/{total}; Cost Saver cost/comfort: "
        f"{cost_passes}/{len(cost_rows)}. Maximum absolute predicted/replayed cost gap: "
        f"{max(gaps, default=0):.9f} PKR.",
        "",
        "## Household/Both five-mode comparison: simulated",
        "",
        "| Mode / date | Cost P / R / C / O | Comfort % P / R / C / O | "
        "Unmet DH P / R / C / O | Peak kWh P / R / C / O | Cycles P / R / C / O | "
        "J P / R | Solve ms |",
        "| --- | --- | --- | --- | --- | --- | --- | ---: |",
    ]

    def row_line(row: OptimizerComparison, label: str) -> str:
        plans = row.plans
        m = row.optimizer.optimizer_metadata
        assert m is not None
        return (
            f"| {label} | {_triple(tuple(p.kpis.comparison_cost for p in plans))} | "
            f"{_triple(tuple(p.kpis.comfort.comfort_percent for p in plans))} | "
            f"{_triple(tuple(p.kpis.comfort.unmet_degree_hours for p in plans), 4)} | "
            f"{_triple(tuple(p.kpis.peak_hour_grid_kwh for p in plans), 3)} | "
            f"{_triple(tuple(p.kpis.battery_equivalent_cycles for p in plans), 3)} | "
            f"{m.simulated_objective.total:.4f} / {m.rules_objective.total:.4f} | "
            f"{m.solve_seconds * 1000:.3f} |"
        )

    for row in rows:
        p = row.optimizer
        if (
            p.scenario.site.site_type == SiteType.HOUSEHOLD
            and row.reference.configuration == "Solar + battery"
        ):
            lines.append(row_line(row, f"{p.scenario.mode.value} / {p.scenario.start_date}"))
    for mode in (Mode.BALANCED, Mode.COST_SAVER, Mode.COMFORT_FIRST, Mode.ECO, Mode.OUTAGE_READY):
        selected = tuple(r for r in rows if r.optimizer.scenario.mode == mode)
        lines += [
            "",
            f"## {mode.value}: all {len(selected)} simulated comparisons",
            "",
            "| Preset / assets / date | Cost P / R / C / O | Comfort % P / R / C / O | "
            "Unmet DH P / R / C / O | Peak kWh P / R / C / O | Cycles P / R / C / O | "
            "J P / R | Solve ms |",
            "| --- | --- | --- | --- | --- | --- | --- | ---: |",
        ]
        for row in selected:
            p = row.optimizer
            lines.append(
                row_line(
                    row,
                    f"{p.scenario.site.name} / {row.reference.configuration} / "
                    f"{p.scenario.start_date}",
                )
            )
        p_loses = sum(
            r.optimizer.kpis.comparison_cost > r.reference.rules.kpis.comparison_cost + 1e-8
            for r in selected
        )
        r_loses = sum(
            r.reference.rules.kpis.comparison_cost
            > r.reference.comfort_baseline.kpis.comparison_cost + 1e-8
            for r in selected
        )
        lines += [
            "",
            f"Raw adjusted-cost losses: Optimizer versus Rules {p_loses}/{len(selected)}; "
            f"Rules versus C {r_loses}/{len(selected)}. Weighted acceptance is audited separately.",
        ]
    lines += [
        "",
        "## Prediction, replay and acceptance audit: all figures simulated",
        "",
        "Solve time includes HiGHS calls and sparse conversion, including any opposing-flow "
        "direction refinements. Elapsed here reuses an already computed Rules reference; "
        "the separate benchmark measures complete fresh calls including Rules. Timing columns "
        "are measurements and vary on regeneration. Gross bills and inventory credits remain "
        "visible; no prediction replaces a replayed KPI.",
        "",
        "| Mode / preset / assets / date | Status | LP / replay adjusted cost | Gap PKR | "
        "Gross bills P / R / C / O | Credits P / R / C / O | J pass | Cost Saver pass | "
        "Solve / elapsed ms |",
        "| --- | --- | --- | ---: | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        p = row.optimizer
        m = p.optimizer_metadata
        assert m is not None
        lines.append(
            f"| {p.scenario.mode.value} / {p.scenario.site.name} / {row.reference.configuration} / "
            f"{p.scenario.start_date} | {m.status} | {number(m.predicted_cost, 6)} / "
            f"{p.kpis.comparison_cost:.6f} | {number(m.cost_gap, 9)} | "
            f"{_triple(tuple(x.kpis.electricity_cost for x in row.plans))} | "
            f"{_triple(tuple(x.kpis.terminal_energy_credit for x in row.plans))} | "
            f"{m.objective_accepted} | {m.cost_saver_accepted} | "
            f"{m.solve_seconds * 1000:.3f} / {m.elapsed_seconds * 1000:.3f} |"
        )
    lines += ["", "## Every cost loss, acceptance failure or fallback", ""]
    for row in rows:
        p = row.optimizer
        m = p.optimizer_metadata
        assert m is not None
        cost_loss = p.kpis.comparison_cost > row.reference.rules.kpis.comparison_cost + 1e-8
        rule_loss = (
            row.reference.rules.kpis.comparison_cost
            > row.reference.comfort_baseline.kpis.comparison_cost + 1e-8
        )
        failed = m.status != "solved" or not m.objective_accepted or not m.cost_saver_accepted
        if not (cost_loss or rule_loss or failed):
            continue
        optimizer_cost_delta = p.kpis.comparison_cost - row.reference.rules.kpis.comparison_cost
        rules_cost_delta = (
            row.reference.rules.kpis.comparison_cost
            - row.reference.comfort_baseline.kpis.comparison_cost
        )
        lines += [
            f"### {p.scenario.mode.value} / {p.scenario.site.name} / "
            f"{row.reference.configuration} / {p.scenario.start_date}",
            "",
            f"Optimizer-Rules cost delta {optimizer_cost_delta:+.6f}; "
            f"Rules-C cost delta {rules_cost_delta:+.6f}. "
            f"J delta {m.simulated_objective.total - m.rules_objective.total:+.6f}. "
            f"Status {m.status}: {m.message}",
            "",
        ]
        if failed:
            lines += [
                "| Time | Predicted / replay / Rules grid kW | Predicted / replay SOC kWh | "
                "Max temperature gap C | Replay explanation |",
                "| --- | --- | --- | ---: | --- |",
            ]
            for i, (actual, rule) in enumerate(
                zip(p.intervals, row.reference.rules.intervals, strict=True)
            ):
                prediction = m.predictions[i] if m.predictions else None
                gap = (
                    max(
                        (
                            abs(
                                z.temperature_c
                                - next(
                                    a.indoor_temperature_c
                                    for a in actual.zones
                                    if a.zone_id == z.zone_id
                                )
                            )
                            for z in prediction.zones
                        ),
                        default=0,
                    )
                    if prediction
                    else 0
                )
                if (
                    prediction is None
                    or gap > 1e-8
                    or abs(actual.grid_import_kw - rule.grid_import_kw) > 1e-8
                ):
                    lines.append(
                        f"| {actual.starts_at.isoformat()} | "
                        f"{number(prediction.grid_import_kw if prediction else None, 6)} / "
                        f"{actual.grid_import_kw:.6f} / {rule.grid_import_kw:.6f} | "
                        f"{number(prediction.stored_kwh if prediction else None, 6)} / "
                        f"{actual.battery_energy_end_kwh:.6f} | {gap:.9f} | {actual.explanation} |"
                    )
        else:
            lines.append(
                "These are raw cost comparisons, not objective failures. Rules may buy "
                "cooler preferences or preparedness inventory; the LP trades import cost, "
                "band discomfort, daily peak and wear under the documented weights. "
                "Both real comfort and inventory credit are shown above."
            )
        lines.append("")
    lines += [
        "",
        "## Timing summary for these measured solves",
        "",
        "| Mode | Median solve ms | Worst solve ms |",
        "| --- | ---: | ---: |",
    ]
    for mode in Mode:
        times = [
            r.optimizer.optimizer_metadata.solve_seconds
            for r in rows
            if r.optimizer.scenario.mode == mode and r.optimizer.optimizer_metadata is not None
        ]
        if times:
            lines.append(f"| {mode.value} | {median(times) * 1000:.3f} | {max(times) * 1000:.3f} |")
    lines += [
        "",
        "Exact formulas, solver tolerances, limitations, fallback and perfect-foresight "
        "assumptions are in [ASSUMPTIONS.md](ASSUMPTIONS.md#m6-lp-optimizer). "
        "No M7 API or persistence is implemented.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--holdouts", action="store_true")
    args = parser.parse_args()
    rows = run_holdouts() if args.holdouts else run_optimizer_comparisons()
    args.output.write_text(
        render_optimizer_report(rows, holdout=args.holdouts), encoding="utf-8", newline="\n"
    )
    print(f"Wrote {len(rows)} simulated comparisons to {args.output}")
    for row in rows:
        m = row.optimizer.optimizer_metadata
        assert m is not None
        if m.status != "solved" or not m.objective_accepted or not m.cost_saver_accepted:
            print(
                "CHECK",
                row.optimizer.scenario.mode.value,
                row.optimizer.scenario.site.id,
                row.reference.configuration,
                row.optimizer.scenario.start_date,
                m.status,
                m.objective_accepted,
                m.cost_saver_accepted,
                m.message,
            )


if __name__ == "__main__":
    main()
