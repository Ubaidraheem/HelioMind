"""HiGHS cooling/storage LP, replayed through the common full physical simulator."""

from collections.abc import Mapping
from math import fsum
from time import perf_counter
from typing import Literal

import numpy as np
from scipy.optimize import linprog as linprog

from app.domain.models import ApplianceGroup, Mode, Scenario, Zone
from app.domain.optimizer import (
    OptimizerMetadata,
    OptimizerPrediction,
    OptimizerSettings,
    PredictedZone,
)
from app.domain.results import LoadSettings, MetricsSettings, PlanResult, SharedLoadSchedule
from app.domain.rules import RuleParameters
from app.domain.weather import WeatherSeries
from app.engine.dispatch import EnergyFlows, route_energy, terminal_energy_floor
from app.engine.loads import build_shared_schedule, grid_availability
from app.engine.metrics import compute_metrics
from app.engine.modes import get_mode
from app.engine.objective import evaluate_objective, no_worse
from app.engine.optimizer_lp import LPModel, Vector, build_lp
from app.engine.rules import simulate_rules
from app.engine.simulation import SimulationInputs, ZoneControl, simulate_plan
from app.engine.validation import audit_intervals


class OptimizerPolicy:
    strategy: Literal["optimizer"] = "optimizer"

    def __init__(self, inputs: SimulationInputs, model: LPModel, solution: Vector) -> None:
        self.inputs, self.model, self.x = inputs, model, solution
        self.mode = inputs.scenario.mode
        self.rows = model.rules.intervals

    def value(self, name: str, index: int) -> float:
        return max(0.0, float(self.x[self.model.builder.names[name][index]]))

    def normal_fraction(
        self, index: int, group: ApplianceGroup, states: Mapping[str, float]
    ) -> float:
        reference = next(a for a in self.rows[index].appliances if a.group_id == group.id)
        return reference.served_kw / reference.requested_kw if reference.requested_kw else 1.0

    def choose_target(
        self, index: int, zone: Zone, state: float, extra_heat_kw: float, energy_kwh: float
    ) -> ZoneControl:
        availability = {}
        total = 0.0
        for group in self.inputs.scenario.site.appliances:
            if group.ac is None or group.zone_id != zone.id:
                continue
            q = self.value(f"cooling:{group.id}", index)
            capacity = group.ac.cooling_capacity_kw * group.count
            availability[group.id] = min(1.0, q / capacity) if capacity else 0.0
            total += q
        if total < 1e-10:
            return ZoneControl(None, ("OPTIMIZER_COAST",), availability)
        temperature = float(self.x[self.model.builder.names[f"temperature:{zone.id}"][index + 1]])
        target = max(zone.comfort.minimum_c, min(zone.comfort.maximum_c, temperature - 1e-6))
        return ZoneControl(target, ("OPTIMIZER_COOLING",), availability)

    def route(
        self,
        index: int,
        energy_kwh: float,
        load_kw: float,
        solar_kw: float,
        *,
        grid_available: bool,
    ) -> EnergyFlows:
        site = self.inputs.scenario.site
        charge = self.value("solar_charge", index) + self.value("grid_charge", index)
        discharge = self.value("discharge", index)
        floor = terminal_energy_floor(site, sum(self.inputs.grid_on[index + 1 : 96]))
        target = self.value("energy", index + 1) if charge > 1e-10 else floor
        charge = max(
            charge, max(0.0, target - energy_kwh) / (site.battery.charge_efficiency * 0.25)
        )
        return route_energy(
            site,
            energy_kwh,
            load_kw,
            solar_kw,
            grid_available=grid_available,
            minimum_end_energy_kwh=floor,
            discharge_floor_kwh=max(
                0.0, energy_kwh - discharge * 0.25 / site.battery.discharge_efficiency
            ),
            grid_charge_target_kwh=target,
            charge_limit_kw=charge,
            discharge_limit_kw=discharge,
            solar_load_limit_kw=self.value("solar_load", index),
            export_limit_kw=self.value("export", index),
        )

    def interval_actions(self, index: int) -> tuple[str, ...]:
        actions = ["OPTIMIZER_DISPATCH"]
        for zone in self.inputs.scenario.site.zones:
            temperature = float(
                self.x[self.model.builder.names[f"temperature:{zone.id}"][index + 1]]
            )
            occupied = next(z.occupied for z in self.rows[index].zones if z.zone_id == zone.id)
            if occupied and not zone.comfort.minimum_c <= temperature <= zone.comfort.maximum_c:
                actions.append("OPTIMIZER_COMFORT_SLACK")
                break
        return tuple(actions)


def simulate_optimizer(
    scenario: Scenario,
    weather: WeatherSeries,
    *,
    parameters: RuleParameters | None = None,
    settings: OptimizerSettings | None = None,
    schedule: SharedLoadSchedule | None = None,
    load_settings: LoadSettings | None = None,
    metrics_settings: MetricsSettings | None = None,
    reference_rules: PlanResult | None = None,
) -> PlanResult:
    start = perf_counter()
    p = parameters or get_mode(scenario.mode)
    if p.mode != scenario.mode:
        raise ValueError("optimizer mode parameters must match the scenario")
    options = settings or OptimizerSettings()
    rules = reference_rules or simulate_rules(
        scenario,
        weather,
        parameters=p,
        schedule=schedule,
        load_settings=load_settings,
        metrics_settings=metrics_settings,
    )
    if rules.strategy != "rules" or rules.scenario != scenario or rules.weather != weather:
        raise ValueError("optimizer reference must be Rules on identical scenario and weather")
    if rules.rule_metadata is None or rules.rule_metadata.parameters != p:
        raise ValueError("optimizer and Rules must use identical mode parameters")
    stamps = tuple(i.starts_at for i in rules.intervals)
    canonical = build_shared_schedule(scenario.site, stamps, grid_availability(scenario, stamps))
    if canonical != rules.schedule:
        raise ValueError("optimizer reference must use the canonical shared appliance scheduler")
    audited = (
        *canonical.issues,
        *audit_intervals(
            scenario,
            rules.intervals,
            weather=weather,
            schedule=canonical,
            load_settings=rules.load_settings,
        ),
    )
    if (bool(audited) and not rules.issues) or compute_metrics(
        scenario, rules.intervals, rules.metrics_settings, feasible=not rules.issues
    ) != rules.kpis:
        raise ValueError("optimizer reference failed independent physical/accounting validation")
    if any(
        (supplied is not None and supplied != actual)
        for supplied, actual in (
            (schedule, rules.schedule),
            (load_settings, rules.load_settings),
            (metrics_settings, rules.metrics_settings),
        )
    ):
        raise ValueError("optimizer and Rules must share schedule and accounting settings")
    weights = p.weights
    rule_objective = evaluate_objective(rules, weights)
    predictions: tuple[OptimizerPrediction, ...] = ()
    solve_seconds = 0.0
    solver_status: int | None = None
    predicted_cost: float | None = None
    predicted_objective: float | None = None
    candidate = rules
    fallback = not rules.kpis.valid_for_comparison
    message = "Rules reference is physically infeasible; no feasible optimizer claim."
    if not fallback:
        model = build_lp(rules, weights, options)
        builder = model.builder
        try:
            for attempt in range(3):
                before = perf_counter()
                solver_objective = model.objective.copy()
                for key, indices in builder.names.items():
                    if key in {
                        "solar_charge",
                        "grid_charge",
                        "discharge",
                        "export",
                    } or key.startswith("cooling:"):
                        solver_objective[indices] += 1e-10
                result = linprog(
                    solver_objective,
                    A_ub=builder.sparse(builder.inequalities),
                    b_ub=np.asarray(builder.inequal_values),
                    A_eq=builder.sparse(builder.equalities),
                    b_eq=np.asarray(builder.equal_values),
                    bounds=builder.bounds,
                    method="highs",
                    options={
                        "primal_feasibility_tolerance": options.feasibility_tolerance,
                        "dual_feasibility_tolerance": options.feasibility_tolerance,
                        "time_limit": options.time_limit_seconds,
                    },
                )
                solve_seconds += perf_counter() - before
                solver_status = int(result.status)
                if not result.success or result.x is None:
                    raise RuntimeError(f"HiGHS status {solver_status}: {result.message}")
                x = np.asarray(result.x, dtype=np.float64)
                if x.shape != model.objective.shape or not np.all(np.isfinite(x)):
                    raise RuntimeError("HiGHS returned a nonfinite or incorrectly sized solution")
                residual = max(
                    float(
                        np.max(
                            np.abs(
                                builder.sparse(builder.equalities) @ x
                                - np.asarray(builder.equal_values)
                            ),
                            initial=0.0,
                        )
                    ),
                    float(
                        np.max(
                            builder.sparse(builder.inequalities) @ x
                            - np.asarray(builder.inequal_values),
                            initial=0.0,
                        )
                    ),
                    max(
                        (
                            max(
                                (low - float(x[i])) if low is not None else 0.0,
                                (float(x[i]) - high) if high is not None else 0.0,
                            )
                            for i, (low, high) in enumerate(builder.bounds)
                        ),
                        default=0.0,
                    ),
                )
                if residual > 1e-8:
                    raise RuntimeError(
                        f"HiGHS certificate violates LP constraints by {residual:.9g}"
                    )
                opposing = False
                for t in range(96):
                    charge = fsum(
                        float(x[builder.names[key][t]]) for key in ("solar_charge", "grid_charge")
                    )
                    dis = float(x[builder.names["discharge"][t]])
                    imported = fsum(
                        float(x[builder.names[key][t]]) for key in ("grid_load", "grid_charge")
                    )
                    exported = float(x[builder.names["export"][t]])
                    if charge > 1e-8 and dis > 1e-8:
                        opposing = True
                        charge_net = (
                            scenario.site.battery.charge_efficiency * charge
                            - dis / scenario.site.battery.discharge_efficiency
                        )
                        keys = (
                            ("discharge",) if charge_net >= 0 else ("solar_charge", "grid_charge")
                        )
                        for key in keys:
                            builder.bounds[builder.names[key][t]] = (0, 0)
                    if imported > 1e-8 and exported > 1e-8:
                        opposing = True
                        keys = ("export",) if imported >= exported else ("grid_load", "grid_charge")
                        for key in keys:
                            builder.bounds[builder.names[key][t]] = (0, 0)
                if not opposing:
                    break
                if attempt == 2:
                    raise RuntimeError(
                        "Continuous LP still has opposing flows after direction refinement"
                    )
            predictions = tuple(
                OptimizerPrediction(
                    index=t,
                    grid_import_kw=max(
                        0.0,
                        float(
                            x[builder.names["grid_load"][t]] + x[builder.names["grid_charge"][t]]
                        ),
                    ),
                    export_kw=max(0.0, float(x[builder.names["export"][t]])),
                    charge_kw=max(
                        0.0,
                        float(
                            x[builder.names["solar_charge"][t]] + x[builder.names["grid_charge"][t]]
                        ),
                    ),
                    discharge_kw=max(0.0, float(x[builder.names["discharge"][t]])),
                    stored_kwh=max(0.0, float(x[builder.names["energy"][t + 1]])),
                    zones=tuple(
                        PredictedZone(
                            zone_id=z.id,
                            temperature_c=float(x[builder.names[f"temperature:{z.id}"][t + 1]]),
                            cooling_kw=fsum(
                                max(0.0, float(x[builder.names[f"cooling:{g.id}"][t]]))
                                for g in scenario.site.appliances
                                if g.ac is not None and g.zone_id == z.id
                            ),
                        )
                        for z in scenario.site.zones
                    ),
                )
                for t in range(96)
            )
            predicted_cost = float(model.cost @ x) + model.constant
            predicted_objective = float(model.objective @ x) + model.constant
            candidate = simulate_plan(
                scenario,
                weather,
                schedule=rules.schedule,
                load_settings=rules.load_settings,
                metrics_settings=rules.metrics_settings,
                policy_factory=lambda inputs: OptimizerPolicy(inputs, model, x),
            )
            if candidate.issues:
                raise RuntimeError(
                    "Full simulator rejected LP replay: "
                    + ", ".join(i.code for i in candidate.issues)
                )
            message = (
                "HiGHS solution replayed through the shared full simulator and independent audits."
            )
        except (RuntimeError, ValueError, FloatingPointError) as error:
            fallback, message, candidate = True, str(error), rules
    if fallback:
        candidate = rules.with_updates(
            strategy="optimizer",
            intervals=tuple(
                i.with_updates(
                    reason_code="OPTIMIZER_FALLBACK",
                    action_codes=("OPTIMIZER_FALLBACK", *i.action_codes),
                    explanation=f"Optimizer fallback: {message} "
                    "Using the fully simulated Rules plan. " + i.explanation,
                )
                for i in rules.intervals
            ),
        )
    actual = evaluate_objective(candidate, weights)
    valid = candidate.kpis.valid_for_comparison
    cost_ok = valid and no_worse(candidate.kpis.comparison_cost, rules.kpis.comparison_cost)
    comfort_ok = all(
        a.comfort.violating_intervals <= b.comfort.violating_intervals
        and a.comfort.unmet_degree_hours <= b.comfort.unmet_degree_hours + 1e-9
        for a, b in zip(candidate.kpis.zone_comfort, rules.kpis.zone_comfort, strict=True)
    )
    return candidate.with_updates(
        strategy="optimizer",
        optimizer_metadata=OptimizerMetadata(
            status="fallback" if fallback else "solved",
            message=message,
            settings=options,
            weights=weights,
            solve_seconds=solve_seconds,
            elapsed_seconds=perf_counter() - start,
            reference_reused=reference_rules is not None,
            solver_status=solver_status,
            predicted_cost=predicted_cost,
            predicted_objective=predicted_objective,
            cost_gap=candidate.kpis.comparison_cost - predicted_cost
            if predicted_cost is not None and not fallback
            else None,
            simulated_objective=actual,
            rules_objective=rule_objective,
            objective_accepted=valid
            and not fallback
            and no_worse(actual.total, rule_objective.total),
            cost_saver_accepted=(cost_ok and comfort_ok and not fallback)
            if scenario.mode == Mode.COST_SAVER
            else valid and not fallback,
            predictions=predictions,
        ),
    )
