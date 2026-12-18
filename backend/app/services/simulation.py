"""Fair simulation DTOs and a bounded single-flight input-hash comparison cache."""

import hashlib
import json
from collections import OrderedDict
from collections.abc import Callable
from concurrent.futures import Future
from threading import Lock
from time import monotonic

from app.api.errors import invalid
from app.api.schemas import (
    ASSUMPTIONS_VERSION,
    INVENTORY_EXPLANATION,
    CacheInfo,
    ComparisonResponse,
    ResolvedInputs,
    ResponseMetadata,
    Savings,
    SimulationRequest,
    SingleSimulationResponse,
    Strategy,
    StrategyResponse,
)
from app.domain.models import Battery, Scenario, SolarArray
from app.domain.optimizer import OptimizerMetadata
from app.domain.presets import get_preset
from app.domain.results import PlanResult
from app.domain.weather import WeatherRequest
from app.engine.baseline import simulate_baseline
from app.engine.environment.timebase import build_timebase
from app.engine.environment.weather import WeatherProvider
from app.engine.modes import get_mode
from app.engine.objective import evaluate_objective
from app.engine.optimizer import simulate_optimizer
from app.engine.prestart import comfort_is_matched, simulate_prestart_baseline
from app.engine.rules import simulate_rules


def metadata(inputs: ResolvedInputs, strategy: str, key: str) -> ResponseMetadata:
    s, weather = inputs.scenario, inputs.weather
    return ResponseMetadata(
        strategy=strategy,
        actual_strategy=strategy,
        date=s.start_date,
        seed=s.random_seed,
        mode=s.mode,
        input_hash=key,
        context="simulation",
        weather_source="synthetic" if weather.metadata.source == "synthetic" else "Open-Meteo",
        weather_provenance=weather.metadata,
    )


def input_hash(inputs: ResolvedInputs) -> str:
    data = inputs.model_dump(mode="json")
    provenance = data["weather"]["metadata"]
    for volatile in ("retrieved_at", "age_seconds", "cache_status", "cache_warning"):
        provenance.pop(volatile, None)
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(f"{ASSUMPTIONS_VERSION}:{encoded}".encode()).hexdigest()


def savings(
    candidate: PlanResult,
    reference: PlanResult,
    strategy: Strategy,
    *,
    adjusted: bool,
    matched: bool = True,
) -> Savings:
    basis = "adjusted_cost" if adjusted else "gross_bill"
    label = "Simulated adjusted-cost savings" if adjusted else "Simulated gross-bill savings"
    reason = None
    amount = percent = None
    if not candidate.kpis.valid_for_comparison or not reference.kpis.valid_for_comparison:
        reason = "infeasible_plan"
    elif not matched:
        reason = "comfort_not_matched"
    else:
        before = reference.kpis.comparison_cost if adjusted else reference.kpis.electricity_cost
        after = candidate.kpis.comparison_cost if adjusted else candidate.kpis.electricity_cost
        amount = before - after
        if before > 0:
            percent = 100 * amount / before
        else:
            reason = "nonpositive_reference_cost"
    return Savings(
        label=label,
        basis=basis,
        reference_strategy=strategy,
        amount=amount,
        percent=percent,
        reason=reason,
    )


def strategy_response(
    plan: PlanResult,
    baseline: PlanResult,
    inputs: ResolvedInputs,
    strategy: Strategy,
    key: str,
    comfort_reference: PlanResult | None = None,
) -> StrategyResponse:
    fallback = plan.optimizer_metadata is not None and plan.optimizer_metadata.status == "fallback"
    meta = metadata(inputs, strategy, key).with_updates(
        fallback=fallback,
        actual_strategy="rules" if fallback else strategy,
    )
    matched = comfort_is_matched(comfort_reference, plan) if comfort_reference is not None else None
    k = plan.kpis
    return StrategyResponse(
        metadata=meta,
        fallback=fallback,
        fallback_reason=plan.optimizer_metadata.message
        if fallback and plan.optimizer_metadata
        else None,
        valid_for_comparison=k.valid_for_comparison,
        gross_bill=k.electricity_cost,
        inventory_credit=k.terminal_energy_credit,
        adjusted_cost=k.comparison_cost,
        currency=k.currency,
        comfort_percentage=k.comfort.comfort_percent,
        unmet_degree_hours=k.comfort.unmet_degree_hours,
        comfort_violation_percentage=k.comfort.violation_percent,
        peak_hour_grid_kwh=k.peak_hour_grid_kwh,
        battery_cycles=k.battery_equivalent_cycles,
        negative_adjusted_cost_explanation=INVENTORY_EXPLANATION if k.comparison_cost < 0 else None,
        headline_savings=savings(plan, baseline, "baseline", adjusted=False),
        adjusted_cost_savings=savings(plan, baseline, "baseline", adjusted=True),
        comfort_reference_gross_bill_savings=savings(
            plan,
            comfort_reference,
            "comfort_matched_reference",
            adjusted=False,
            matched=bool(matched),
        )
        if comfort_reference is not None
        else None,
        comfort_reference_adjusted_cost_savings=savings(
            plan,
            comfort_reference,
            "comfort_matched_reference",
            adjusted=True,
            matched=bool(matched),
        )
        if comfort_reference is not None
        else None,
        comfort_matched_reference=matched,
        plan=plan,
    )


def safe_optimizer(inputs: ResolvedInputs, rules: PlanResult) -> PlanResult:
    try:
        result = simulate_optimizer(
            inputs.scenario,
            inputs.weather,
            parameters=inputs.rule_parameters,
            settings=inputs.optimizer_settings,
            reference_rules=rules,
        )
        if result.optimizer_metadata is None or result.strategy != "optimizer":
            raise RuntimeError("optimizer returned an invalid result contract")
        return result
    except Exception as error:
        message = f"Optimizer service failed ({type(error).__name__}); "
        message += "returning the fully simulated Rules plan."
        objective = evaluate_objective(rules, inputs.rule_parameters.weights)
        return rules.with_updates(
            strategy="optimizer",
            intervals=tuple(
                i.with_updates(
                    reason_code="OPTIMIZER_FALLBACK",
                    action_codes=("OPTIMIZER_FALLBACK", *i.action_codes),
                    explanation=message + " " + i.explanation,
                )
                for i in rules.intervals
            ),
            optimizer_metadata=OptimizerMetadata(
                status="fallback",
                message=message,
                weights=inputs.rule_parameters.weights,
                settings=inputs.optimizer_settings,
                solve_seconds=0.0,
                elapsed_seconds=0.0,
                reference_reused=True,
                simulated_objective=objective,
                rules_objective=objective,
                objective_accepted=False,
                cost_saver_accepted=False,
            ),
        )


class SimulationService:
    def __init__(
        self,
        weather: WeatherProvider,
        *,
        max_entries: int = 16,
        ttl_seconds: float = 300.0,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        if max_entries < 1 or ttl_seconds < 0:
            raise ValueError("cache needs positive capacity and nonnegative TTL")
        self.weather, self.max_entries, self.ttl_seconds, self.clock = (
            weather,
            max_entries,
            ttl_seconds,
            clock,
        )
        self._cache: OrderedDict[str, tuple[float, ComparisonResponse]] = OrderedDict()
        self._pending: dict[str, Future[ComparisonResponse]] = {}
        self._selected_cache: OrderedDict[str, tuple[float, dict[str, StrategyResponse]]] = (
            OrderedDict()
        )
        self._lock = Lock()

    def clear_cache(self) -> None:
        """Clear completed comparisons; in-flight requests are not cancelled."""
        with self._lock:
            self._cache.clear()
            self._selected_cache.clear()

    def selected_plans(
        self, inputs: ResolvedInputs, strategy: Strategy
    ) -> tuple[dict[str, StrategyResponse], bool]:
        """Reuse the full comparison when available or compute only the requested pair."""
        key = input_hash(inputs)
        selected_key = f"{key}:{strategy}"
        with self._lock:
            full = self._cache.get(key)
            if full is not None and self.clock() - full[0] < self.ttl_seconds:
                self._cache.move_to_end(key)
                return {name: full[1].results[name] for name in ("baseline", strategy)}, True
            cached = self._selected_cache.get(selected_key)
            if cached is not None and self.clock() - cached[0] < self.ttl_seconds:
                self._selected_cache.move_to_end(selected_key)
                return dict(cached[1]), True
            self._selected_cache.pop(selected_key, None)
        s, w = inputs.scenario, inputs.weather
        baseline = simulate_baseline(
            s, w, load_settings=inputs.load_settings, metrics_settings=inputs.metrics_settings
        )
        plan = baseline
        if strategy in ("rules", "optimizer"):
            plan = simulate_rules(
                s,
                w,
                parameters=inputs.rule_parameters,
                schedule=baseline.schedule,
                load_settings=inputs.load_settings,
                metrics_settings=inputs.metrics_settings,
            )
            if strategy == "optimizer":
                plan = safe_optimizer(inputs, plan)
        elif strategy == "comfort_matched_reference":
            # The reference's lead depends on the paired Rules plan.
            plan = self._plans(inputs, include_optimizer=False)[strategy]
        results: dict[str, StrategyResponse] = {
            "baseline": strategy_response(baseline, baseline, inputs, "baseline", key),
            strategy: strategy_response(plan, baseline, inputs, strategy, key),
        }
        if not results[strategy].fallback:
            with self._lock:
                self._selected_cache[selected_key] = (self.clock(), results)
                self._selected_cache.move_to_end(selected_key)
                while len(self._selected_cache) > self.max_entries:
                    self._selected_cache.popitem(last=False)
        return dict(results), False

    def resolve(self, request: SimulationRequest) -> ResolvedInputs:
        scenario = request.scenario
        if request.preset is not None:
            p = request.preset
            site = get_preset(p.id)
            solar = site.solar if p.solar_enabled else SolarArray()
            battery = site.battery if p.battery_enabled else Battery()
            site = site.with_updates(
                solar=solar,
                battery=battery,
                inverter_ac_limit_kw=site.inverter_ac_limit_kw
                if solar.capacity_kw or battery.capacity_kwh
                else 0.0,
            )
            scenario = Scenario(
                id=site.id,
                name=site.name,
                site=site,
                start_date=p.date,
                mode=p.mode,
                random_seed=p.seed,
            )
        assert scenario is not None
        weather = request.weather or self.weather.get_weather(
            WeatherRequest(
                location=scenario.site.location,
                start_date=scenario.start_date,
                days=2,
                seed=scenario.random_seed,
            ),
            offline=request.offline,
        )
        expected = build_timebase(scenario.start_date, scenario.site.location.timezone, days=2)
        if len(weather.timestamps) != 192 or any(
            a.timestamp() != b.timestamp()
            for a, b in zip(weather.timestamps, expected, strict=False)
        ):
            raise invalid(
                "weather.timestamps",
                "simulation requires an aligned 48-hour weather window for the scenario date",
            )
        return ResolvedInputs(
            scenario=scenario,
            weather=weather,
            load_settings=request.load_settings,
            metrics_settings=request.metrics_settings,
            rule_parameters=request.rule_parameters or get_mode(scenario.mode),
            optimizer_settings=request.optimizer_settings,
        )

    def _plans(
        self, inputs: ResolvedInputs, *, include_optimizer: bool = True
    ) -> dict[Strategy, PlanResult]:
        s, w = inputs.scenario, inputs.weather
        baseline = simulate_baseline(
            s, w, load_settings=inputs.load_settings, metrics_settings=inputs.metrics_settings
        )
        rules = simulate_rules(
            s,
            w,
            parameters=inputs.rule_parameters,
            schedule=baseline.schedule,
            load_settings=inputs.load_settings,
            metrics_settings=inputs.metrics_settings,
        )
        comfort = simulate_prestart_baseline(
            s,
            w,
            lead_minutes=0 if comfort_is_matched(baseline, rules) else 360,
            schedule=baseline.schedule,
            load_settings=inputs.load_settings,
            metrics_settings=inputs.metrics_settings,
        )
        plans: dict[Strategy, PlanResult] = {
            "baseline": baseline,
            "comfort_matched_reference": comfort,
            "rules": rules,
        }
        if include_optimizer:
            plans["optimizer"] = safe_optimizer(inputs, rules)
        return plans

    def _compute(self, inputs: ResolvedInputs, key: str) -> ComparisonResponse:
        plans = self._plans(inputs)
        results = {
            strategy: strategy_response(
                plan, plans["baseline"], inputs, strategy, key, plans["comfort_matched_reference"]
            )
            for strategy, plan in plans.items()
        }
        meta = metadata(inputs, "comparison", key).with_updates(
            fallback=any(r.fallback for r in results.values())
        )
        return ComparisonResponse(
            metadata=meta,
            input_hash=key,
            inputs=inputs,
            results=results,
            cache=CacheInfo(ttl_seconds=self.ttl_seconds),
        )

    def compare(self, request: SimulationRequest) -> ComparisonResponse:
        inputs = self.resolve(request)
        key = input_hash(inputs)
        with self._lock:
            entry = self._cache.get(key)
            if entry is not None and self.clock() - entry[0] < self.ttl_seconds:
                self._cache.move_to_end(key)
                return entry[1].model_copy(
                    update={"cache": CacheInfo(hit=True, ttl_seconds=self.ttl_seconds)}
                )
            self._cache.pop(key, None)
            future = self._pending.get(key)
            owner = future is None
            if future is None:
                future = Future()
                self._pending[key] = future
        if not owner:
            result = future.result()
            return result.model_copy(
                update={"cache": CacheInfo(hit=True, ttl_seconds=self.ttl_seconds)}
            )
        try:
            result = self._compute(inputs, key)
            with self._lock:
                if not result.metadata.fallback:
                    self._cache[key] = (self.clock(), result)
                    while len(self._cache) > self.max_entries:
                        self._cache.popitem(last=False)
                self._pending.pop(key, None)
                future.set_result(result)
            return result
        except BaseException as error:
            with self._lock:
                self._pending.pop(key, None)
                future.set_exception(error)
            raise

    def simulate(self, request: SimulationRequest, strategy: Strategy) -> SingleSimulationResponse:
        inputs = self.resolve(request)
        key = input_hash(inputs)
        if strategy == "baseline":
            p = simulate_baseline(
                inputs.scenario,
                inputs.weather,
                load_settings=inputs.load_settings,
                metrics_settings=inputs.metrics_settings,
            )
            result = strategy_response(p, p, inputs, strategy, key)
        else:
            plans = self._plans(inputs, include_optimizer=strategy == "optimizer")
            result = strategy_response(
                plans[strategy],
                plans["baseline"],
                inputs,
                strategy,
                key,
                plans["comfort_matched_reference"],
            )
        return SingleSimulationResponse(
            metadata=result.metadata, input_hash=key, inputs=inputs, result=result
        )
