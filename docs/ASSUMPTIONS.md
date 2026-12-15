# HelioMind assumptions and specification amendments

Status: Approved specification. The user approved the Phase 2 plan and every marked proposal, with the additional conditions recorded below. Only M0 is authorized for implementation; engine requirements remain specifications until their modules are approved.

Read this file with `BLUEPRINT.md` and `../AGENTS.md` before implementing a module. The blueprint remains unchanged. These eight decisions control where they explicitly amend it; all other blueprint requirements still apply. Ask before any further specification change.

## 1. Optimizer acceptance

- Compare optimizer and rules using the same scenario, mode weights, physical constraints, accounting, initial state, and terminal requirements.
- The optimizer's weighted objective must be less than or equal to the rule engine's objective, within a documented numerical tolerance. This replaces the unconditional electricity-cost comparison in blueprint M6.
- In Cost Saver mode, electricity cost must also be less than or equal to rule-engine cost within a small tolerance.
- Always report electricity cost and comfort side by side, including when another mode improves the objective but increases electricity cost.
- Use the blueprint objective: electricity cost + lambda * discomfort + mu * peak kW + battery wear. Record weights and objective components with results.
- Solver failure falls back to rules and is explicitly labelled; a fallback is not an optimizer success.

Approved numerical policy: for reference value `R`, `tolerance(R) = 1e-6 * max(1, abs(R))` in the same cost/objective units. Accept candidate `A` exactly when `A <= R + tolerance(R)`. Thus require `J_optimizer <= J_rules + tolerance(J_rules)` in every mode and additionally `cost_optimizer <= cost_rules + tolerance(cost_rules)` in Cost Saver. Reject nonfinite values. Report raw differences; never round a failure into a pass. Cost Saver can include a rule-cost upper-bound constraint. Solver feasibility tolerances are separate and must be documented in M6, not substituted for these comparison formulas.

## 2. Comfort infeasibility and priorities

- Safety limits and service to critical loads are hard constraints.
- Comfort is soft, with explicit slack. Never conceal a comfort failure.
- Report unmet comfort as degree-hours and as the percentage of occupied intervals outside the comfort band, alongside cost in comparisons, dashboard, API, and exports.
- Shed shiftable loads first, then thermal comfort loads, then normal loads. Never intentionally shed critical loads.
- The blueprint's critical-only outage operation still applies; reserve access is specified below.
- If available supply cannot serve critical demand within safety limits, report physical infeasibility, time, and demand/supply shortfall. Never fabricate service or silently violate a hard constraint. Resilience may report the first failure time.

Approved metric formulas (implemented in M3/M4):

- Occupied temperature deviation is `max(T_min - T, 0) + max(T - T_max, 0)` degrees C per zone-interval.
- Unmet comfort is the sum of deviation times `0.25 h`. Return lower/upper contributions, per-zone totals, and the site total in degree-hours.
- Site violation percentage is `100 * violating occupied zone-intervals / occupied zone-intervals`; comfort score is its complement. Also return per-zone percentages so aggregation is visible.
- With no occupied intervals, return not-applicable comfort score and zero occupied degree-hours rather than dividing by zero or claiming measured comfort.

Precisely, for zone `z` and interval `t`, let `O[z,t]` be 1 if occupied, otherwise 0; `T[z,t]` is the model's interval temperature, and bounds are the configured zone comfort minimum and maximum. Define `D_low[z,t] = max(T_min[z] - T[z,t], 0)`, `D_high[z,t] = max(T[z,t] - T_max[z], 0)`, and `V[z,t] = 1` if `D_low[z,t] + D_high[z,t] > 0`, otherwise 0. Bounds themselves count as comfortable. `N = sum_z,t O[z,t]`; `unmet_degree_hours = 0.25 * sum_z,t O[z,t] * (D_low[z,t] + D_high[z,t])`; `violation_percent = 100 * sum_z,t O[z,t] * V[z,t] / N`; `comfort_fraction = 1 - sum_z,t O[z,t] * V[z,t] / N`; `comfort_percent = 100 * comfort_fraction`. Use the same formulas restricted to one zone for per-zone metrics. When `N = 0`, percentage/fraction fields are null with a not-applicable status and occupied degree-hours are zero. Sum zone degree-hours without dividing by zone count; expose per-zone figures too. Compute from unrounded temperatures, with no hidden comfort tolerance. M3 must document which physical interval temperature its shared discretization returns; all strategies use that same convention.

## 3. Battery and inverter

- Default initial SOC is 50%, editable.
- Every completed 24-hour strategy, including baseline, must finish at or above its initial SOC. No strategy may win by borrowing battery energy from beyond the horizon.
- Default reserve is 20%, usable during outages; absolute physical bounds still apply.
- Split efficiency evenly: `eta_charge = eta_discharge = sqrt(eta_round_trip)`.
- At a consistent flow boundary, stored energy changes by `eta_charge * charge_kW * 0.25 - discharge_kW * 0.25 / eta_discharge` kWh.
- Model a single hybrid inverter with an AC output limit. Shared solar/battery output respects it; document and test exact flow boundaries in M4.
- All strategies use identical starting SOC, capacity, efficiency, reserve, power/inverter limits, and terminal requirements.
- If an outage or other condition prevents terminal restoration, report terminal infeasibility. Do not silently waive the requirement or call the comparison feasible.

Approved baseline reconciliation: preserve the naive fixed-setpoint, surplus-charge, load-following-discharge policy while applying a common terminal-feasibility guard. Restoration uses naive grid charging at whatever price applies; no tariff-aware selection of cheap slots. Include all restoration import, efficiency losses, limits, explanations, and cost inside the same 96 intervals. Never refill SOC artificially, outside the horizon, or without accounted energy. If physical charging cannot restore SOC, report infeasibility. Rules and optimization meet the same ending-SOC requirement.

## 4. Loads and appliance runs

- Each shiftable run has energy per run (kWh), duration, earliest start, and deadline.
- A started run is uninterrupted, completes by its deadline, and has consistent duration, power profile, and energy. Do not truncate at the horizon or use fractional starts.
- Refrigerator, lights, and pumps are critical. Clinic and school presets add their own critical loads.
- Criticality takes precedence over shiftability: critical pumps cannot be deferred or shed because the blueprint also mentions pumps as shiftable examples.
- Distinguish normal non-critical loads from thermal and shiftable loads for shedding. Preserve blueprint flexibility classes while representing criticality explicitly.

Approved preset additions: clinic treatment-room lighting and designated medical-equipment circuits; school essential/emergency lighting and designated server/network circuits. Their powers, counts, duty profiles, and schedules are editable and documented in M1. These presets are simulation examples, not clinical power-system certification.

## 5. Thermal model and approved editable defaults

- Use the blueprint RC equation with consistent kW/kWh units: `C * dT/dt = (T_out - T_in) / R + Q_internal + Q_solar_gain - Q_cooling`.
- Every thermal default is editable and documented per preset. Initial indoor temperature equals the zone's preferred setpoint.
- The following starting defaults are approved editable demo estimates, not measured/calibrated buildings.
- `R`: degrees C/kW; `C`: kWh/degrees C; `Q_base`: background non-appliance heat kW; `Q_occ`: additional occupied heat kW. Do not double-count modeled appliance heat in these gains.
- `A_eff` is effective solar-gain area in square metres, not floor area. Solar gain is `A_eff * irradiance_kW_per_m2`; document the simplified orientation/shading assumption.
- Cooling capacity is thermal kW; electrical power is cooling output/COP. Default AC is inverter with 25% minimum continuous modulation; fixed-speed AC remains selectable with on/off duty cycling. Cooling stays within rated capacity.

| Preset / zone | R | C | Q_base | Q_occ | A_eff | Cooling kW | COP | Min / preferred / max degrees C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Household / living | 2.0 | 3.0 | 0.15 | 0.40 | 1.5 | 3.5 | 3.2 | 23 / 25 / 27 |
| Household / bedroom | 2.5 | 2.5 | 0.08 | 0.20 | 0.8 | 2.6 | 3.2 | 23 / 25 / 27 |
| Apartment / main room | 2.5 | 3.0 | 0.12 | 0.30 | 1.0 | 3.5 | 3.2 | 23 / 25 / 27 |
| School / classroom A | 1.5 | 5.0 | 0.10 | 2.00 | 2.0 | 7.0 | 3.0 | 23 / 25 / 28 |
| School / classroom B | 1.5 | 5.0 | 0.10 | 2.00 | 2.0 | 7.0 | 3.0 | 23 / 25 / 28 |
| School / office | 2.0 | 3.0 | 0.10 | 0.40 | 1.0 | 3.5 | 3.2 | 23 / 25 / 27 |
| Clinic / waiting | 1.8 | 4.0 | 0.15 | 0.80 | 1.5 | 5.0 | 3.2 | 23 / 25 / 27 |
| Clinic / treatment | 2.2 | 3.5 | 0.15 | 0.40 | 0.8 | 3.5 | 3.2 | 22 / 24 / 26 |
| Clinic / dispensary | 2.5 | 3.0 | 0.10 | 0.20 | 0.5 | 2.6 | 3.2 | 22 / 24 / 26 |
| Small Office / workspace | 2.0 | 4.0 | 0.15 | 0.60 | 1.5 | 5.0 | 3.2 | 23 / 25 / 27 |
| Small Office / shop front | 1.8 | 3.0 | 0.15 | 0.40 | 1.2 | 3.5 | 3.2 | 23 / 25 / 27 |
| Community Hall / main hall | 1.2 | 8.0 | 0.20 | 3.00 | 3.0 | 14.0 | 3.0 | 23 / 25 / 28 |

Approved editable occupancy examples below use local start-inclusive/end-exclusive windows. Outside them, occupied heat is zero and occupied comfort scoring does not apply; background heat and thermal evolution continue.

| Preset / zone | Weekdays | Weekends |
| --- | --- | --- |
| Household / living | 06:00-09:00, 17:00-23:00 | 08:00-23:00 |
| Household / bedroom | 22:00-08:00, crossing midnight | 22:00-08:00, crossing midnight |
| Apartment / main room | 00:00-09:00, 17:00-24:00 | All day |
| School / classrooms A and B | 08:00-14:00 | Unoccupied |
| School / office | 08:00-16:00 | Unoccupied |
| Clinic / waiting and treatment | 08:00-20:00 | 08:00-20:00 |
| Clinic / dispensary | 08:00-22:00 | 08:00-22:00 |
| Small Office / workspace | 09:00-18:00 | Unoccupied |
| Small Office / shop front | 10:00-20:00 | 10:00-20:00 |
| Community Hall / main hall | 05:00-06:00, 12:00-14:00, 17:00-21:00 | 05:00-06:00, 12:00-14:00, 17:00-21:00 |

All zones start at preferred temperature even if initially unoccupied. Weather, occupancy, initial conditions, RC discretization, and AC accounting match across strategies. M3 verifies stability and documents interval-temperature and sub-interval duty-cycle semantics.

## 6. Horizon, forecasts, and time

- Dispatch covers 24 hours: 96 intervals of 15 minutes.
- Use 48 hours of weather, 192 aligned intervals, to inspect tomorrow's solar; return a 96-interval plan.
- Default timezone is `Asia/Karachi`. Preserve dated, timezone-aware timestamps and weekday/weekend selection.
- Midnight-crossing tariff periods work. Boundary convention is start-inclusive/end-exclusive; validate gaps/overlaps instead of inventing unpriced intervals.
- Retain blueprint 24-hour and seven-day forecast capabilities; 48-hour dispatch look-ahead is additional.
- Cached and seeded synthetic weather carry source/freshness metadata. Tests use fixed clocks/seeds and mocked provider traffic.

## 7. Economics, emissions, and labels

- Default currency is PKR and remains configurable.
- Demand charge uses the monthly maximum 15-minute average kW, applied pro rata to a one-day plan.
- Equipment prices, emissions factor, and annualization are editable defaults labelled estimates; save their values with results.
- Always label savings "simulated" in UI, API/report metadata, exports, and documentation.
- Compute costs, savings, carbon, and payback from simulation and visible inputs. Never hard-code performance or invent positive payback.
- Advisor uses the blueprint 30-day simulation and documented annual scaling. Disclose weather representativeness, repeated-day assumptions, and omitted degradation/financing.

Approved demand formula: `monthly_rate_per_kW * max(prior_month_to_date_peak_kW, plan_max_15_minute_kW) / days_in_local_billing_month`. Prior month-to-date peak is editable, default zero with an estimate label when unknown. Use actual calendar-month length. Show demand charge separately from import cost/export credit; all strategies use the same prior peak. This is a prorated modeled charge, not a promise about the actual incremental bill.

Document emissions/demand numeric estimates in M4 and equipment prices/annualization in M11 when introduced. Present them for review as proposed editable estimates, never as verified current market/utility values.

## 8. Performance

- Reference: household, 96 decision intervals, one to three zones, normal laptop.
- Goals: under two seconds for plan/optimizer; about one second for what-if. They are not guarantees.
- Record hardware, OS, dependency versions, zones, warm/cold state, and timing scope. Separate solver-only and end-to-end timings; disclose weather/API overhead and caching.
- Physical correctness is mandatory even when a performance goal is missed; report the miss honestly.

## Approved implementation conventions

1. **Uninterrupted scheduling versus continuous LP.** Appliance start times are scheduled by deterministic rules, not optimized by the LP. The shared appliance scheduler must run identically for Baseline, Rules, and Optimizer and supply the same complete-run schedule. Rules/LP optimize cooling and energy around it; all serve the same run energy. LP optimality is limited to that fixed schedule. State this limitation in README and results documentation. If joint start-time optimization is required, ask before changing solver or adding integer optimization.
2. **Baseline terminal SOC.** Apply the naive, costed, within-horizon terminal-feasibility guard described above, without pre-cooling, tariff arbitrage, free energy, or artificial refill.
3. **Metric/default conventions.** The exact comfort and comparison-tolerance formulas, no-occupancy handling, time boundaries, demand formula, critical additions, and thermal/occupancy tables above are approved.
4. **LP validity.** M6 checks solutions against the common simulator, including inverter, terminal SOC, and opposing flows. If the specified formulation cannot produce a physically valid solution for an allowed scenario, expose the issue and ask before changing the model. Solver success alone is insufficient.

## Change control

- The Phase 2 plan is approved. Implement exactly M0, run tests/linters, update progress, commit `M0: Foundation and repo setup`, and stop. Ask `Proceed to M1?` and wait.
- Keep PROGRESS.md in sync with every change. Each later module requires a separate explicit proceed.
- Document editable defaults and approved clarifications as modules introduce them; never infer approval for further blueprint changes.
