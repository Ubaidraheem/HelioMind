"""Sparse continuous LP using the shared exact RC coefficients and AC COPs."""

from calendar import monthrange
from dataclasses import dataclass
from math import fsum
from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.sparse import coo_matrix

from app.domain.models import AC_KINDS, Mode
from app.domain.optimizer import OptimizerSettings
from app.domain.results import PlanResult
from app.domain.rules import ObjectiveWeights
from app.engine.battery import energy_bounds, initial_energy
from app.engine.dispatch import terminal_energy_floor
from app.engine.objective import evaluate_objective
from app.engine.thermal.rc import rc_coefficients
from app.engine.thermal.simulation import profile_fraction_at

Vector = NDArray[np.float64]


class LPBuilder:
    def __init__(self) -> None:
        self.bounds: list[tuple[float | None, float | None]] = []
        self.names: dict[str, list[int]] = {}
        self.equalities: list[dict[int, float]] = []
        self.equal_values: list[float] = []
        self.inequalities: list[dict[int, float]] = []
        self.inequal_values: list[float] = []

    def variables(
        self, name: str, count: int, low: float | None = 0.0, high: float | None = None
    ) -> list[int]:
        indices = list(range(len(self.bounds), len(self.bounds) + count))
        self.bounds.extend([(low, high)] * count)
        self.names[name] = indices
        return indices

    def equal(self, terms: dict[int, float], value: float) -> None:
        self.equalities.append(terms)
        self.equal_values.append(value)

    def at_most(self, terms: dict[int, float], value: float) -> None:
        self.inequalities.append(terms)
        self.inequal_values.append(value)

    def sparse(self, rows: list[dict[int, float]]) -> Any:
        data, row_ids, column_ids = [], [], []
        for r, row in enumerate(rows):
            for column, value in row.items():
                if value:
                    data.append(value)
                    row_ids.append(r)
                    column_ids.append(column)
        return coo_matrix(
            (data, (row_ids, column_ids)), shape=(len(rows), len(self.bounds))
        ).tocsr()


@dataclass(frozen=True)
class LPModel:
    builder: LPBuilder
    objective: Vector
    cost: Vector
    constant: float
    weights: ObjectiveWeights
    rules: PlanResult

    def series(self, x: Vector, name: str) -> tuple[float, ...]:
        return tuple(float(x[i]) for i in self.builder.names[name])


def build_lp(rules: PlanResult, weights: ObjectiveWeights, settings: OptimizerSettings) -> LPModel:
    site, intervals = rules.scenario.site, rules.intervals
    battery, tariff = site.battery, site.tariff
    inv = site.inverter_ac_limit_kw
    b = LPBuilder()
    sl = b.variables("solar_load", 96)
    sb = b.variables("solar_charge", 96, high=battery.max_charge_kw)
    gl = b.variables("grid_load", 96)
    gb = b.variables("grid_charge", 96, high=min(inv, battery.max_charge_kw))
    dis = b.variables("discharge", 96, high=min(inv, battery.max_discharge_kw))
    export = b.variables("export", 96, high=inv if site.solar.net_metering_enabled else 0.0)
    curtail = b.variables("curtail", 96)
    minimum, maximum = energy_bounds(battery)
    energy = b.variables("energy", 97, minimum, maximum)
    b.bounds[energy[0]] = (initial_energy(battery), initial_energy(battery))
    peak = b.variables("peak", 1)[0]
    demand = b.variables("demand", 1, tariff.prior_month_to_date_peak_kw)[0]
    b.at_most({peak: 1, demand: -1}, 0)
    temps: dict[str, list[int]] = {}
    slack_low: dict[str, list[int]] = {}
    slack_high: dict[str, list[int]] = {}
    q: dict[str, list[int]] = {}
    for group in site.appliances:
        if group.ac is not None:
            q[group.id] = b.variables(f"cooling:{group.id}", 96)
    for zone in site.zones:
        lower = min(
            zone.comfort.minimum_c, zone.initial_temperature_c, min(rules.weather.temperature_c)
        )
        temps[zone.id] = b.variables(f"temperature:{zone.id}", 97, lower)
        b.bounds[temps[zone.id][0]] = (zone.initial_temperature_c, zone.initial_temperature_c)
        slack_low[zone.id] = b.variables(f"slack_low:{zone.id}", 96)
        slack_high[zone.id] = b.variables(f"slack_high:{zone.id}", 96)
    objective = np.zeros(len(b.bounds), dtype=np.float64)
    cost = np.zeros_like(objective)
    cost[energy[-1]] = -rules.kpis.terminal_value_per_stored_kwh
    constant = initial_energy(battery) * rules.kpis.terminal_value_per_stored_kwh
    days = monthrange(rules.scenario.start_date.year, rules.scenario.start_date.month)[1]
    cost[demand] = tariff.monthly_demand_charge_per_kw / days
    objective[peak] = weights.peak_per_kw
    for t, interval in enumerate(intervals):
        on = interval.grid_available
        price = interval.price_per_kwh
        cost[gl[t]] = cost[gb[t]] = price * 0.25
        cost[export[t]] = -tariff.export_price_per_kwh * 0.25
        for var in (sb[t], gb[t], dis[t]):
            objective[var] = weights.battery_wear_multiplier * battery.wear_cost_per_kwh * 0.25
        if not on:
            for var in (gl[t], gb[t], export[t]):
                b.bounds[var] = (0, 0)
        b.equal({sl[t]: 1, sb[t]: 1, export[t]: 1, curtail[t]: 1}, interval.solar_potential_kw)
        base = fsum(a.served_kw for a in interval.appliances if a.kind not in AC_KINDS)
        terms = {sl[t]: 1.0, gl[t]: 1.0, dis[t]: 1.0}
        for group in site.appliances:
            if group.ac is None:
                continue
            cap = (
                group.ac.cooling_capacity_kw
                * group.count
                * profile_fraction_at(group.duty_profile, interval.starts_at)
                if on
                else 0.0
            )
            b.bounds[q[group.id][t]] = (0, cap)
            terms[q[group.id][t]] = -1 / group.ac.cop
        b.equal(terms, base)
        b.equal(
            {
                energy[t + 1]: 1,
                energy[t]: -1,
                sb[t]: -battery.charge_efficiency * 0.25,
                gb[t]: -battery.charge_efficiency * 0.25,
                dis[t]: 0.25 / battery.discharge_efficiency,
            },
            0,
        )
        b.at_most({sb[t]: 1, gb[t]: 1}, battery.max_charge_kw)
        b.at_most({sl[t]: 1, export[t]: 1, dis[t]: 1}, inv)
        b.at_most({gl[t]: 1, gb[t]: 1, peak: -1}, 0)
        floor = terminal_energy_floor(site, sum(i.grid_available for i in intervals[t + 1 :]))
        b.bounds[energy[t + 1]] = (max(minimum, floor), maximum)
        reserve = (
            max(
                minimum,
                battery.capacity_kwh * battery.reserve_soc_percent / 100,
                battery.capacity_kwh
                * (
                    rules.rule_metadata.parameters.grid_reserve_fraction
                    if rules.rule_metadata is not None
                    else 0.0
                ),
            )
            if on
            else minimum
        )
        # Linear safe region anchored to the feasible reference when an outage/initial SOC
        # leaves storage below reserve. No discharge is permitted from such a state.
        if interval.battery_energy_start_kwh < reserve - 1e-8:
            b.bounds[dis[t]] = (0, 0)
        else:
            b.at_most({dis[t]: 0.25 / battery.discharge_efficiency, energy[t]: -1}, -reserve)
        for zone in site.zones:
            z = next(z for z in interval.zones if z.zone_id == zone.id)
            co = rc_coefficients(zone.thermal)
            terms = {temps[zone.id][t + 1]: 1.0, temps[zone.id][t]: -co.retention}
            for group in site.appliances:
                if group.ac is not None and group.zone_id == zone.id:
                    terms[q[group.id][t]] = co.power_gain_c_per_kw
            forcing = co.outdoor_gain * rules.weather.temperature_c[t] + co.power_gain_c_per_kw * (
                z.internal_gain_kw + z.solar_gain_kw
            )
            b.equal(terms, forcing)
            if z.occupied:
                margin = max(
                    0.0,
                    min(
                        settings.comfort_margin_c,
                        z.indoor_temperature_c - zone.comfort.minimum_c,
                        zone.comfort.maximum_c - z.indoor_temperature_c,
                    ),
                )
                objective[slack_low[zone.id][t]] = weights.discomfort_per_degree_hour * 0.25
                objective[slack_high[zone.id][t]] = weights.discomfort_per_degree_hour * 0.25
                b.at_most(
                    {temps[zone.id][t + 1]: 1, slack_high[zone.id][t]: -1},
                    zone.comfort.maximum_c - margin,
                )
                b.at_most(
                    {temps[zone.id][t + 1]: -1, slack_low[zone.id][t]: -1},
                    -zone.comfort.minimum_c - margin,
                )
                if rules.scenario.mode == Mode.COST_SAVER:
                    # No newly violating sample or worse per-sample deviation than Rules.
                    b.at_most(
                        {temps[zone.id][t + 1]: 1},
                        max(
                            zone.comfort.maximum_c - settings.comfort_margin_c,
                            z.indoor_temperature_c,
                        ),
                    )
                    b.at_most(
                        {temps[zone.id][t + 1]: -1},
                        -min(zone.comfort.minimum_c, z.indoor_temperature_c),
                    )
    objective += cost
    reference = evaluate_objective(rules, weights)
    b.at_most({i: float(c) for i, c in enumerate(objective) if c}, reference.total - constant)
    if rules.scenario.mode == Mode.COST_SAVER:
        b.at_most(
            {i: float(c) for i, c in enumerate(cost) if c}, rules.kpis.comparison_cost - constant
        )
    return LPModel(b, objective, cost, constant, weights, rules)
