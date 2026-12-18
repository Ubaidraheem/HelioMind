# HelioMind assumptions and specification amendments

Status: Approved specification. The user approved the Phase 2 plan and every marked proposal, with the additional conditions recorded below. M0-M5 and M4b are complete; M5b and the explicitly authorized M5c solar-aware correction are complete at their separate checkpoints. M4b and occupancy-only baseline controls remain unchanged. M5b supersedes gross-bill-only savings, adds a labelled comfort reference and a generic marginal-arbitrage check. M6 is complete at its checkpoint; M7 and later modules require explicit proceed. The M4b section supersedes the original preset R/capacity values. Baseline pre-start remains a separate labelled experiment and is not applied to the original occupancy-only controller; M5 rules may prepare/pre-cool rooms independently.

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

Approved metric formulas (thermal implementation in M3, shared accounting in M4):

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
- The following current defaults include the user-approved M4b calibration. They remain editable demo estimates, not measured/calibrated buildings. The M4b ledger below records every previous value and justification.
- `R`: degrees C/kW; `C`: kWh/degrees C; `Q_base`: background non-appliance heat kW; `Q_occ`: additional occupied heat kW. Do not double-count modeled appliance heat in these gains.
- `A_eff` is effective solar-gain area in square metres, not floor area. Solar gain is `A_eff * irradiance_kW_per_m2`; document the simplified orientation/shading assumption.
- Cooling capacity is thermal kW; electrical power is cooling output/COP. Default AC is inverter with 25% minimum continuous modulation; fixed-speed AC remains selectable with on/off duty cycling. Cooling stays within rated capacity.

| Preset / zone | R | C | Q_base | Q_occ | A_eff | Cooling kW | COP | Min / preferred / max degrees C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Household / living | 4.0 | 3.0 | 0.15 | 0.40 | 1.5 | 8.5 | 3.2 | 23 / 25 / 27 |
| Household / bedroom | 4.0 | 2.5 | 0.08 | 0.20 | 0.8 | 3.5 | 3.2 | 23 / 25 / 27 |
| Apartment / main room | 4.0 | 3.0 | 0.12 | 0.30 | 1.0 | 7.0 | 3.2 | 23 / 25 / 27 |
| School / classroom A | 3.0 | 5.0 | 0.10 | 2.00 | 2.0 | 14.5 | 3.0 | 23 / 25 / 28 |
| School / classroom B | 3.0 | 5.0 | 0.10 | 2.00 | 2.0 | 14.5 | 3.0 | 23 / 25 / 28 |
| School / office | 4.0 | 3.0 | 0.10 | 0.40 | 1.0 | 10.0 | 3.2 | 23 / 25 / 27 |
| Clinic / waiting | 4.0 | 4.0 | 0.15 | 0.80 | 1.5 | 11.0 | 3.2 | 23 / 25 / 27 |
| Clinic / treatment | 4.0 | 3.5 | 0.15 | 0.40 | 0.8 | 9.5 | 3.2 | 22 / 24 / 26 |
| Clinic / dispensary | 4.0 | 3.0 | 0.10 | 0.20 | 0.5 | 7.5 | 3.2 | 22 / 24 / 26 |
| Small Office / workspace | 4.0 | 4.0 | 0.15 | 0.60 | 1.5 | 10.5 | 3.2 | 23 / 25 / 27 |
| Small Office / shop front | 4.0 | 3.0 | 0.15 | 0.40 | 1.2 | 10.5 | 3.2 | 23 / 25 / 27 |
| Community Hall / main hall | 2.0 | 8.0 | 0.20 | 3.00 | 3.0 | 20.0 | 3.0 | 23 / 25 / 28 |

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

- M3 is complete, including the three required physical sanity scenarios and exact comfort/drift documentation. Its checkpoint commit is `M3: Thermal and comfort model`. Stop, ask `Proceed to M4?`, and wait before M4 work.
- Keep PROGRESS.md in sync with every change. Each later module requires a separate explicit proceed.
- Document editable defaults and approved clarifications as modules introduce them; never infer approval for further blueprint changes.

## M1 input validation conventions

All site/catalog defaults below are editable estimates within validated constraints. Required critical service, nonnegative counts, finite physical values, 15-minute alignment, and positive capacities/COP are input constraints, not estimated defaults. Normal non-critical loads have the `normal` flexibility class alongside the blueprint's three classes to represent the approved shedding tier. Refrigerators, lights, and pumps cannot be edited into non-critical service. Criticality and critical flexibility must agree; AC groups use thermal flexibility.

Input snapshots are immutable to prevent accidental edits leaking across presets. `with_updates(...)` rebuilds and validates the full nested model; JSON validation is also supported. There are no implicit site/zone IDs, run dates, or current-clock inputs. Required fields must be supplied. The complete reference below documents the convenience defaults on standalone assets and scenarios as well as every value used by the catalog and presets.

For numerical consistency of input descriptions, AC watts are `cooling_capacity_kw / cop * 1000`; an explicit run profile's energy is `0.25 * sum(power_profile_kw)`. Each equality uses `abs(a-b) <= 1e-9 * max(abs(a), abs(b))` with zero absolute tolerance (`math.isclose`, `rel_tol=1e-9`, `abs_tol=0`). Requested maximum run power must be `<= rated_watts / 1000 * count + 1e-9` kW. This tiny capacity allowance only handles float representation; it is separate from the approved strategy-comparison tolerance and does not alter comfort metrics. Derived powers must remain finite. A null run profile uses constant total-group power `energy_per_run_kwh / (duration_minutes / 60)`.

Shiftable profiles contribute no separate idle or window demand: their complete run requests specify all requested energy, avoiding double counting. Whole-run scheduling and combined-job feasibility are M4 responsibilities; M1 validates each request's timing, energy, profile, and installed capacity. Built-in catalog runs describe one unit and the factory multiplies run energy/profile by group count; zero count produces no requests. All other unlisted appliance kinds have an editable estimate of zero installed units. No thermal trajectory, appliance start, SOC restoration, or KPI is computed in M1.

<!-- M1-DEFAULTS:START -->
## M1 complete default reference

Every value below is an **editable estimate**, not a measured rating, calibrated building, current tariff, or simulation result. Each leaf value has a one-line justification. Edits must still satisfy hard safety rules, reference integrity, and physical validation. IDs and names are example labels; enum choices and booleans are example configuration. The 15-minute grid and required critical service are specification constraints, not estimates.

Models are immutable snapshots. Edit through `with_updates(...)` or validated JSON, including dependent fields together (for example AC capacity, COP, and rated watts). Pydantic's unchecked `model_copy(update=...)` is not a validated edit API.

Duty fractions are interval-average fractions of rated watts; for AC they are availability, with actual power determined later by the thermal model. Unlisted duty times use idle_fraction. Occupancy-following demand is gated by that zone's weekday/weekend occupancy. Each weekday/weekend variant describes that calendar day's clock coverage, including both pieces of a crossing-midnight window. Saturdays and Sundays are weekends. Empty occupancy means unoccupied, not missing data. Shiftable run energy is total group energy; the group factory scales one-unit catalog runs by count. A null run power profile means constant power = energy / (duration_minutes / 60). No start time is scheduled in M1.

### Standalone asset defaults

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `solar.capacity_kw` | `0.0` | Illustrative solar size; zero in the standalone model represents absent solar. |
| `solar.derate_fraction` | `0.8` | The blueprint's 0.8 example allows aggregate solar conversion losses. |
| `solar.net_metering_enabled` | `false` | Disabled until the user supplies an applicable export arrangement. |
| `battery.capacity_kwh` | `0.0` | Example storage size; zero represents an absent battery. |
| `battery.max_charge_kw` | `0.0` | Example charge limit; zero disables an absent battery. |
| `battery.max_discharge_kw` | `0.0` | Example discharge limit; zero disables an absent battery. |
| `battery.initial_soc_percent` | `50.0` | Approved 50% starting state makes comparisons fair. |
| `battery.reserve_soc_percent` | `20.0` | Approved 20% reserve is accessible during outages. |
| `battery.minimum_soc_percent` | `0.0` | Example physical minimum; replace with hardware limits. |
| `battery.maximum_soc_percent` | `100.0` | Example physical maximum; replace with hardware limits. |
| `battery.round_trip_efficiency` | `0.9` | Example 90% efficiency, split evenly by square root. |
| `battery.wear_cost_per_kwh` | `0.0` | Zero until a monetary wear estimate is supplied. |

### Scenario defaults

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `mode` | `"balanced"` | Neutral example mode; weights arrive in M5. |
| `random_seed` | `42` | Fixed example seed makes later synthetic runs reproducible. |
| `grid_outages` | `[]` | No outage is assumed until the user requests one. |

Scenario id, name, site and start_date are required; there is no implicit current date. An empty site appliance tuple represents no installed appliances; zones may exist without AC. Zero-count non-running groups are valid. Every unlisted appliance kind has an editable estimated count of zero: no unlisted equipment is assumed installed. Missing runs are rejected for installed shiftable groups. The additional normal flexibility class represents the approved non-critical normal shedding tier; critical, shiftable and thermal classes are preserved.

### Shared preset location and tariff

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `location.city` | `"Karachi"` | Karachi is the illustrative hot-climate location; users select their actual city. |
| `location.latitude` | `24.86` | Rounded example Karachi latitude; verify actual site coordinates. |
| `location.longitude` | `67.01` | Rounded example Karachi longitude; verify actual site coordinates. |
| `location.timezone` | `"Asia/Karachi"` | Asia/Karachi is the user-approved editable timezone default. |
| `tariff.name` | `"Editable example tariff"` | Human-readable example label; replace with the site's actual label. |
| `tariff.currency` | `"PKR"` | PKR is the user-approved example currency, configurable independently of amounts. |
| `tariff.weekday[0].name` | `"Off-peak"` | Human-readable example label; replace with the site's actual label. |
| `tariff.weekday[0].kind` | `"off_peak"` | Example equipment category selects the relevant validated input structure. |
| `tariff.weekday[0].window.start_minute` | `1320` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `tariff.weekday[0].window.end_minute` | `360` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `tariff.weekday[0].price_per_kwh` | `35.0` | Invented tariff example; replace with the actual billed rate. |
| `tariff.weekday[1].name` | `"Shoulder"` | Human-readable example label; replace with the site's actual label. |
| `tariff.weekday[1].kind` | `"shoulder"` | Example equipment category selects the relevant validated input structure. |
| `tariff.weekday[1].window.start_minute` | `360` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `tariff.weekday[1].window.end_minute` | `1080` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `tariff.weekday[1].price_per_kwh` | `45.0` | Invented tariff example; replace with the actual billed rate. |
| `tariff.weekday[2].name` | `"Peak"` | Human-readable example label; replace with the site's actual label. |
| `tariff.weekday[2].kind` | `"peak"` | Example equipment category selects the relevant validated input structure. |
| `tariff.weekday[2].window.start_minute` | `1080` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `tariff.weekday[2].window.end_minute` | `1320` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `tariff.weekday[2].price_per_kwh` | `65.0` | Invented tariff example; replace with the actual billed rate. |
| `tariff.weekend[0].name` | `"Off-peak"` | Human-readable example label; replace with the site's actual label. |
| `tariff.weekend[0].kind` | `"off_peak"` | Example equipment category selects the relevant validated input structure. |
| `tariff.weekend[0].window.start_minute` | `1320` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `tariff.weekend[0].window.end_minute` | `360` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `tariff.weekend[0].price_per_kwh` | `35.0` | Invented tariff example; replace with the actual billed rate. |
| `tariff.weekend[1].name` | `"Shoulder"` | Human-readable example label; replace with the site's actual label. |
| `tariff.weekend[1].kind` | `"shoulder"` | Example equipment category selects the relevant validated input structure. |
| `tariff.weekend[1].window.start_minute` | `360` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `tariff.weekend[1].window.end_minute` | `1080` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `tariff.weekend[1].price_per_kwh` | `40.0` | Invented tariff example; replace with the actual billed rate. |
| `tariff.weekend[2].name` | `"Peak"` | Human-readable example label; replace with the site's actual label. |
| `tariff.weekend[2].kind` | `"peak"` | Example equipment category selects the relevant validated input structure. |
| `tariff.weekend[2].window.start_minute` | `1080` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `tariff.weekend[2].window.end_minute` | `1320` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `tariff.weekend[2].price_per_kwh` | `60.0` | Invented tariff example; replace with the actual billed rate. |
| `tariff.export_price_per_kwh` | `0.0` | Zero avoids assuming export revenue before an agreement is supplied. |
| `tariff.monthly_demand_charge_per_kw` | `0.0` | Zero until the actual demand-charge rate is supplied. |
| `tariff.prior_month_to_date_peak_kw` | `0.0` | Unknown peak estimated as zero; disclose in cost reports. |

### Catalog: ceiling_fan

A small example fan provides a comfort load without claiming dry-bulb cooling.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"Ceiling fan"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"ceiling_fan"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `70.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"thermal"` | Example demand class implements the approved shedding tiers. |
| `critical` | `false` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `true` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekday[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekday[0].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.weekend[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekend[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekend[0].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac` | `null` | Null means this appliance has no AC cooling model. |
| `runs` | `[]` | Empty means this fixed or thermal load has no scheduler-controlled runs. |

### Catalog: led_light

An example LED circuit is essential when demanded, with occupancy limiting its demand.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"LED light"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"led_light"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `12.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"critical"` | Example demand class implements the approved shedding tiers. |
| `critical` | `true` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `true` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekday[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekday[0].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.weekend[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekend[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekend[0].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac` | `null` | Null means this appliance has no AC cooling model. |
| `runs` | `[]` | Empty means this fixed or thermal load has no scheduler-controlled runs. |

### Catalog: inverter_ac

A 3.5 kW cooling unit at COP 3.2 illustrates modulating cooling availability.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"Inverter split AC"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"inverter_ac"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `1093.75` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"thermal"` | Example demand class implements the approved shedding tiers. |
| `critical` | `false` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `true` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekday[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekday[0].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.weekend[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekend[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekend[0].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac.cooling_capacity_kw` | `3.5` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.2` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `runs` | `[]` | Empty means this fixed or thermal load has no scheduler-controlled runs. |

### Catalog: fixed_speed_ac

A 3.5 kW unit at COP 2.8 illustrates full-output operation with duty cycling.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"Fixed-speed split AC"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"fixed_speed_ac"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `1250.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"thermal"` | Example demand class implements the approved shedding tiers. |
| `critical` | `false` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `true` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekday[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekday[0].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.weekend[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekend[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekend[0].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac.cooling_capacity_kw` | `3.5` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `2.8` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `false` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `1.0` | Estimated minimum output; fixed-speed output is full when on. |
| `runs` | `[]` | Empty means this fixed or thermal load has no scheduler-controlled runs. |

### Catalog: water_pump

Two mandatory half-hour pumping windows illustrate essential water service.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"Water pump motor"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"water_pump"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `750.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"critical"` | Example demand class implements the approved shedding tiers. |
| `critical` | `true` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `false` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday[0].window.start_minute` | `420` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekday[0].window.end_minute` | `450` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekday[0].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.weekday[1].window.start_minute` | `1080` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekday[1].window.end_minute` | `1110` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekday[1].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.weekend[0].window.start_minute` | `420` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekend[0].window.end_minute` | `450` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekend[0].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.weekend[1].window.start_minute` | `1080` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekend[1].window.end_minute` | `1110` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekend[1].fraction` | `1.0` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac` | `null` | Null means this appliance has no AC cooling model. |
| `runs` | `[]` | Empty means this fixed or thermal load has no scheduler-controlled runs. |

### Catalog: refrigerator

A fractional compressor duty illustrates always-available critical refrigeration.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"Refrigerator"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"refrigerator"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `150.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"critical"` | Example demand class implements the approved shedding tiers. |
| `critical` | `true` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `false` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekday[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekday[0].fraction` | `0.35` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.weekend[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekend[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekend[0].fraction` | `0.35` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac` | `null` | Null means this appliance has no AC cooling model. |
| `runs` | `[]` | Empty means this fixed or thermal load has no scheduler-controlled runs. |

### Catalog: water_heater

One daytime resistive-heating run provides a simple uninterrupted flexible load.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"Water heater"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"water_heater"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `2000.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"shiftable"` | Example demand class implements the approved shedding tiers. |
| `critical` | `false` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `false` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday` | `[]` | Empty weekday windows represent no scheduled weekday use. |
| `duty_profile.weekend` | `[]` | Empty weekend windows represent no scheduled weekend use. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac` | `null` | Null means this appliance has no AC cooling model. |
| `runs[0].id` | `"daily-run"` | Readable example reference key; update linked references together when editing. |
| `runs[0].energy_per_run_kwh` | `2.0` | Example job energy request; replace with actual required kWh. |
| `runs[0].duration_minutes` | `60` | Example uninterrupted run length on the 15-minute simulation grid. |
| `runs[0].earliest_start_minute` | `600` | Example permitted start boundary, not a scheduled start. |
| `runs[0].deadline_minute` | `960` | Example same-day completion deadline; the whole run must fit before it. |
| `runs[0].power_profile_kw` | `null` | Null means constant requested energy divided by run hours. |

### Catalog: washing_machine

One one-hour average-power wash illustrates a complete non-interruptible run.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"Washing machine"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"washing_machine"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `500.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"shiftable"` | Example demand class implements the approved shedding tiers. |
| `critical` | `false` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `false` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday` | `[]` | Empty weekday windows represent no scheduled weekday use. |
| `duty_profile.weekend` | `[]` | Empty weekend windows represent no scheduled weekend use. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac` | `null` | Null means this appliance has no AC cooling model. |
| `runs[0].id` | `"daily-run"` | Readable example reference key; update linked references together when editing. |
| `runs[0].energy_per_run_kwh` | `0.5` | Example job energy request; replace with actual required kWh. |
| `runs[0].duration_minutes` | `60` | Example uninterrupted run length on the 15-minute simulation grid. |
| `runs[0].earliest_start_minute` | `540` | Example permitted start boundary, not a scheduled start. |
| `runs[0].deadline_minute` | `1020` | Example same-day completion deadline; the whole run must fit before it. |
| `runs[0].power_profile_kw` | `null` | Null means constant requested energy divided by run hours. |

### Catalog: computer

An occupied office computer is a normal load with an illustrative utilization factor.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"Computer"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"computer"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `120.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"normal"` | Example demand class implements the approved shedding tiers. |
| `critical` | `false` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `true` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekday[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekday[0].fraction` | `0.65` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.weekend[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekend[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekend[0].fraction` | `0.65` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac` | `null` | Null means this appliance has no AC cooling model. |
| `runs` | `[]` | Empty means this fixed or thermal load has no scheduler-controlled runs. |

### Catalog: ev_charger

A two-hour overnight charging request illustrates a deadline-constrained flexible load.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"EV charger"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"ev_charger"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `7000.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"shiftable"` | Example demand class implements the approved shedding tiers. |
| `critical` | `false` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `false` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday` | `[]` | Empty weekday windows represent no scheduled weekday use. |
| `duty_profile.weekend` | `[]` | Empty weekend windows represent no scheduled weekend use. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac` | `null` | Null means this appliance has no AC cooling model. |
| `runs[0].id` | `"daily-run"` | Readable example reference key; update linked references together when editing. |
| `runs[0].energy_per_run_kwh` | `14.0` | Example job energy request; replace with actual required kWh. |
| `runs[0].duration_minutes` | `120` | Example uninterrupted run length on the 15-minute simulation grid. |
| `runs[0].earliest_start_minute` | `0` | Example permitted start boundary, not a scheduled start. |
| `runs[0].deadline_minute` | `420` | Example same-day completion deadline; the whole run must fit before it. |
| `runs[0].power_profile_kw` | `null` | Null means constant requested energy divided by run hours. |

### Catalog: server

An always-on IT circuit can be designated critical by the school preset.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"Server and network circuit"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"server"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `250.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"normal"` | Example demand class implements the approved shedding tiers. |
| `critical` | `false` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `false` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekday[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekday[0].fraction` | `0.9` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.weekend[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekend[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekend[0].fraction` | `0.9` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac` | `null` | Null means this appliance has no AC cooling model. |
| `runs` | `[]` | Empty means this fixed or thermal load has no scheduler-controlled runs. |

### Catalog: medical_equipment

An essential clinic circuit illustrates service continuity, not a certified medical device.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `name` | `"Designated medical circuit"` | Human-readable example label; replace with the site's actual label. |
| `kind` | `"medical_equipment"` | Example equipment category selects the relevant validated input structure. |
| `rated_watts` | `300.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `flexibility` | `"critical"` | Example demand class implements the approved shedding tiers. |
| `critical` | `true` | Approved essential service; mandatory kinds cannot be downgraded. |
| `follows_occupancy` | `false` | Example gating limits demand to occupied rooms. |
| `duty_profile.weekday[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekday[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekday[0].fraction` | `0.6` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.weekend[0].window.start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `duty_profile.weekend[0].window.end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `duty_profile.weekend[0].fraction` | `0.6` | Example power fraction or AC availability; replace with actual duty. |
| `duty_profile.idle_fraction` | `0.0` | Zero avoids inventing operation outside the documented duty windows. |
| `ac` | `null` | Null means this appliance has no AC cooling model. |
| `runs` | `[]` | Empty means this fixed or thermal load has no scheduler-controlled runs. |

### Preset: household

Location and tariff use the shared table except explicit overrides below. Appliance groups inherit every catalog value except the explicit overrides below. All listed values and inherited values remain editable estimates.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"household"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Household"` | Human-readable example label; replace with the site's actual label. |
| `site_type` | `"household"` | Example site category selects a starting inventory, not measured behavior. |
| `solar.capacity_kw` | `5.0` | Illustrative solar size; zero in the standalone model represents absent solar. |
| `solar.derate_fraction` | `0.8` | The blueprint's 0.8 example allows aggregate solar conversion losses. |
| `solar.net_metering_enabled` | `false` | Disabled until the user supplies an applicable export arrangement. |
| `battery.capacity_kwh` | `10.0` | Example storage size; zero represents an absent battery. |
| `battery.max_charge_kw` | `3.0` | Example charge limit; zero disables an absent battery. |
| `battery.max_discharge_kw` | `3.0` | Example discharge limit; zero disables an absent battery. |
| `battery.initial_soc_percent` | `50.0` | Approved 50% starting state makes comparisons fair. |
| `battery.reserve_soc_percent` | `20.0` | Approved 20% reserve is accessible during outages. |
| `battery.minimum_soc_percent` | `0.0` | Example physical minimum; replace with hardware limits. |
| `battery.maximum_soc_percent` | `100.0` | Example physical maximum; replace with hardware limits. |
| `battery.round_trip_efficiency` | `0.9` | Example 90% efficiency, split evenly by square root. |
| `battery.wear_cost_per_kwh` | `0.0` | Zero until a monetary wear estimate is supplied. |
| `inverter_ac_limit_kw` | `5.0` | Example single-hybrid-inverter AC output limit. |

#### Zone: household/living

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"living"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Living room"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `23.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `25.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `27.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `4.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `3.0` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.15` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `0.4` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `1.5` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `360` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `540` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekday[1].start_minute` | `1020` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[1].end_minute` | `1380` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend[0].start_minute` | `480` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekend[0].end_minute` | `1380` | Example exclusive local-clock end; 1440 means the end of the same day. |

Initial indoor temperature is `25.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Zone: household/bedroom

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"bedroom"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Bedroom"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `23.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `25.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `27.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `4.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `2.5` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.08` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `0.2` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `0.8` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `1320` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `480` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend[0].start_minute` | `1320` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekend[0].end_minute` | `480` | Example exclusive local-clock end; 1440 means the end of the same day. |

Initial indoor temperature is `25.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Group: household/living-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"living-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"living"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `2` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: household/living-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"living-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"living"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `6` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: household/living-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `rated_watts` | `2656.25` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `8.5` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.2` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `id` | `"living-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"living"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: household/living-computers

Inherits `computer` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"living-computers"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"living"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: household/bedroom-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"bedroom-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"bedroom"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: household/bedroom-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"bedroom-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"bedroom"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `2` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: household/bedroom-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"bedroom-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"bedroom"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: household/refrigerator

Inherits `refrigerator` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"refrigerator"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: household/pump

Inherits `water_pump` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"pump"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: household/washer

Inherits `washing_machine` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"washer"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

### Preset: apartment

Location and tariff use the shared table except explicit overrides below. Appliance groups inherit every catalog value except the explicit overrides below. All listed values and inherited values remain editable estimates.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"apartment"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Apartment"` | Human-readable example label; replace with the site's actual label. |
| `site_type` | `"apartment"` | Example site category selects a starting inventory, not measured behavior. |
| `solar.capacity_kw` | `2.0` | Illustrative solar size; zero in the standalone model represents absent solar. |
| `solar.derate_fraction` | `0.8` | The blueprint's 0.8 example allows aggregate solar conversion losses. |
| `solar.net_metering_enabled` | `false` | Disabled until the user supplies an applicable export arrangement. |
| `battery.capacity_kwh` | `5.0` | Example storage size; zero represents an absent battery. |
| `battery.max_charge_kw` | `2.0` | Example charge limit; zero disables an absent battery. |
| `battery.max_discharge_kw` | `2.0` | Example discharge limit; zero disables an absent battery. |
| `battery.initial_soc_percent` | `50.0` | Approved 50% starting state makes comparisons fair. |
| `battery.reserve_soc_percent` | `20.0` | Approved 20% reserve is accessible during outages. |
| `battery.minimum_soc_percent` | `0.0` | Example physical minimum; replace with hardware limits. |
| `battery.maximum_soc_percent` | `100.0` | Example physical maximum; replace with hardware limits. |
| `battery.round_trip_efficiency` | `0.9` | Example 90% efficiency, split evenly by square root. |
| `battery.wear_cost_per_kwh` | `0.0` | Zero until a monetary wear estimate is supplied. |
| `inverter_ac_limit_kw` | `3.0` | Example single-hybrid-inverter AC output limit. |

#### Zone: apartment/main

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"main"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Main room"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `23.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `25.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `27.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `4.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `3.0` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.12` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `0.3` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `1.0` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `540` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekday[1].start_minute` | `1020` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[1].end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend[0].start_minute` | `0` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekend[0].end_minute` | `1440` | Example exclusive local-clock end; 1440 means the end of the same day. |

Initial indoor temperature is `25.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Group: apartment/main-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"main-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"main"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `2` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: apartment/main-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"main-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"main"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `4` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: apartment/main-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `rated_watts` | `2187.5` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `7.0` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.2` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `id` | `"main-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"main"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: apartment/main-computers

Inherits `computer` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"main-computers"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"main"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: apartment/refrigerator

Inherits `refrigerator` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"refrigerator"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: apartment/pump

Inherits `water_pump` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"pump"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: apartment/washer

Inherits `washing_machine` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"washer"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

### Preset: school

Location and tariff use the shared table except explicit overrides below. Appliance groups inherit every catalog value except the explicit overrides below. All listed values and inherited values remain editable estimates.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"school"` | Readable example reference key; update linked references together when editing. |
| `name` | `"School or Institute"` | Human-readable example label; replace with the site's actual label. |
| `site_type` | `"school"` | Example site category selects a starting inventory, not measured behavior. |
| `solar.capacity_kw` | `12.0` | Illustrative solar size; zero in the standalone model represents absent solar. |
| `solar.derate_fraction` | `0.8` | The blueprint's 0.8 example allows aggregate solar conversion losses. |
| `solar.net_metering_enabled` | `false` | Disabled until the user supplies an applicable export arrangement. |
| `battery.capacity_kwh` | `20.0` | Example storage size; zero represents an absent battery. |
| `battery.max_charge_kw` | `8.0` | Example charge limit; zero disables an absent battery. |
| `battery.max_discharge_kw` | `8.0` | Example discharge limit; zero disables an absent battery. |
| `battery.initial_soc_percent` | `50.0` | Approved 50% starting state makes comparisons fair. |
| `battery.reserve_soc_percent` | `20.0` | Approved 20% reserve is accessible during outages. |
| `battery.minimum_soc_percent` | `0.0` | Example physical minimum; replace with hardware limits. |
| `battery.maximum_soc_percent` | `100.0` | Example physical maximum; replace with hardware limits. |
| `battery.round_trip_efficiency` | `0.9` | Example 90% efficiency, split evenly by square root. |
| `battery.wear_cost_per_kwh` | `0.0` | Zero until a monetary wear estimate is supplied. |
| `inverter_ac_limit_kw` | `15.0` | Example single-hybrid-inverter AC output limit. |

#### Zone: school/classroom-a

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"classroom-a"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Classroom A"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `23.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `25.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `28.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `3.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `5.0` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.1` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `2.0` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `2.0` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `480` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `840` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend` | `[]` | Empty weekend windows represent no scheduled weekend use. |

Initial indoor temperature is `25.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Zone: school/classroom-b

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"classroom-b"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Classroom B"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `23.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `25.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `28.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `3.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `5.0` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.1` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `2.0` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `2.0` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `480` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `840` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend` | `[]` | Empty weekend windows represent no scheduled weekend use. |

Initial indoor temperature is `25.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Zone: school/office

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"office"` | Readable example reference key; update linked references together when editing. |
| `name` | `"School office"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `23.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `25.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `27.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `4.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `3.0` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.1` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `0.4` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `1.0` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `480` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `960` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend` | `[]` | Empty weekend windows represent no scheduled weekend use. |

Initial indoor temperature is `25.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Group: school/classroom-a-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"classroom-a-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"classroom-a"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `4` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/classroom-a-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"classroom-a-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"classroom-a"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `8` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/classroom-a-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `rated_watts` | `4833.333333333333` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `14.5` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.0` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `id` | `"classroom-a-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"classroom-a"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/classroom-b-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"classroom-b-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"classroom-b"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `4` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/classroom-b-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"classroom-b-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"classroom-b"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `8` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/classroom-b-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `rated_watts` | `4833.333333333333` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `14.5` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.0` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `id` | `"classroom-b-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"classroom-b"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/office-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"office-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"office"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/office-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"office-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"office"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `3` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/office-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `rated_watts` | `3125.0` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `10.0` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.2` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `id` | `"office-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"office"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/office-computers

Inherits `computer` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"office-computers"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"office"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `3` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/refrigerator

Inherits `refrigerator` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"refrigerator"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/pump

Inherits `water_pump` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"pump"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/essential-network

Inherits `server` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `flexibility` | `"critical"` | Example demand class implements the approved shedding tiers. |
| `critical` | `true` | Approved essential service; mandatory kinds cannot be downgraded. |
| `id` | `"essential-network"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"office"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: school/essential-lighting

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `follows_occupancy` | `false` | Example gating limits demand to occupied rooms. |
| `id` | `"essential-lighting"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `2` | Small illustrative inventory; replace with surveyed appliance counts. |

### Preset: clinic

Location and tariff use the shared table except explicit overrides below. Appliance groups inherit every catalog value except the explicit overrides below. All listed values and inherited values remain editable estimates.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"clinic"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Clinic"` | Human-readable example label; replace with the site's actual label. |
| `site_type` | `"clinic"` | Example site category selects a starting inventory, not measured behavior. |
| `solar.capacity_kw` | `8.0` | Illustrative solar size; zero in the standalone model represents absent solar. |
| `solar.derate_fraction` | `0.8` | The blueprint's 0.8 example allows aggregate solar conversion losses. |
| `solar.net_metering_enabled` | `false` | Disabled until the user supplies an applicable export arrangement. |
| `battery.capacity_kwh` | `15.0` | Example storage size; zero represents an absent battery. |
| `battery.max_charge_kw` | `5.0` | Example charge limit; zero disables an absent battery. |
| `battery.max_discharge_kw` | `5.0` | Example discharge limit; zero disables an absent battery. |
| `battery.initial_soc_percent` | `50.0` | Approved 50% starting state makes comparisons fair. |
| `battery.reserve_soc_percent` | `20.0` | Approved 20% reserve is accessible during outages. |
| `battery.minimum_soc_percent` | `0.0` | Example physical minimum; replace with hardware limits. |
| `battery.maximum_soc_percent` | `100.0` | Example physical maximum; replace with hardware limits. |
| `battery.round_trip_efficiency` | `0.9` | Example 90% efficiency, split evenly by square root. |
| `battery.wear_cost_per_kwh` | `0.0` | Zero until a monetary wear estimate is supplied. |
| `inverter_ac_limit_kw` | `10.0` | Example single-hybrid-inverter AC output limit. |

#### Zone: clinic/waiting

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"waiting"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Waiting room"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `23.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `25.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `27.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `4.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `4.0` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.15` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `0.8` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `1.5` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `480` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `1200` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend[0].start_minute` | `480` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekend[0].end_minute` | `1200` | Example exclusive local-clock end; 1440 means the end of the same day. |

Initial indoor temperature is `25.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Zone: clinic/treatment

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"treatment"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Treatment room"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `22.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `24.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `26.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `4.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `3.5` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.15` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `0.4` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `0.8` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `480` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `1200` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend[0].start_minute` | `480` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekend[0].end_minute` | `1200` | Example exclusive local-clock end; 1440 means the end of the same day. |

Initial indoor temperature is `24.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Zone: clinic/dispensary

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"dispensary"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Dispensary"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `22.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `24.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `26.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `4.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `3.0` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.1` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `0.2` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `0.5` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `480` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `1320` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend[0].start_minute` | `480` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekend[0].end_minute` | `1320` | Example exclusive local-clock end; 1440 means the end of the same day. |

Initial indoor temperature is `24.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Group: clinic/waiting-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"waiting-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"waiting"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `2` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/waiting-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"waiting-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"waiting"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `6` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/waiting-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `rated_watts` | `3437.5` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `11.0` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.2` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `id` | `"waiting-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"waiting"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/treatment-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"treatment-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"treatment"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/treatment-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"treatment-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"treatment"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `4` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/treatment-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `rated_watts` | `2968.75` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `9.5` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.2` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `id` | `"treatment-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"treatment"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/dispensary-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"dispensary-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"dispensary"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/dispensary-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"dispensary-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"dispensary"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `2` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/dispensary-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `rated_watts` | `2343.75` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `7.5` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.2` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `id` | `"dispensary-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"dispensary"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/refrigerator

Inherits `refrigerator` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"refrigerator"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/pump

Inherits `water_pump` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"pump"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/medical-circuit

Inherits `medical_equipment` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"medical-circuit"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"treatment"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: clinic/water-heater

Inherits `water_heater` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"water-heater"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

### Preset: small_office

Location and tariff use the shared table except explicit overrides below. Appliance groups inherit every catalog value except the explicit overrides below. All listed values and inherited values remain editable estimates.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"small_office"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Small Office or Shop"` | Human-readable example label; replace with the site's actual label. |
| `site_type` | `"small_office"` | Example site category selects a starting inventory, not measured behavior. |
| `solar.capacity_kw` | `6.0` | Illustrative solar size; zero in the standalone model represents absent solar. |
| `solar.derate_fraction` | `0.8` | The blueprint's 0.8 example allows aggregate solar conversion losses. |
| `solar.net_metering_enabled` | `false` | Disabled until the user supplies an applicable export arrangement. |
| `battery.capacity_kwh` | `10.0` | Example storage size; zero represents an absent battery. |
| `battery.max_charge_kw` | `4.0` | Example charge limit; zero disables an absent battery. |
| `battery.max_discharge_kw` | `4.0` | Example discharge limit; zero disables an absent battery. |
| `battery.initial_soc_percent` | `50.0` | Approved 50% starting state makes comparisons fair. |
| `battery.reserve_soc_percent` | `20.0` | Approved 20% reserve is accessible during outages. |
| `battery.minimum_soc_percent` | `0.0` | Example physical minimum; replace with hardware limits. |
| `battery.maximum_soc_percent` | `100.0` | Example physical maximum; replace with hardware limits. |
| `battery.round_trip_efficiency` | `0.9` | Example 90% efficiency, split evenly by square root. |
| `battery.wear_cost_per_kwh` | `0.0` | Zero until a monetary wear estimate is supplied. |
| `inverter_ac_limit_kw` | `8.0` | Example single-hybrid-inverter AC output limit. |

#### Zone: small_office/workspace

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"workspace"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Workspace"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `23.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `25.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `27.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `4.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `4.0` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.15` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `0.6` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `1.5` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `540` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `1080` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend` | `[]` | Empty weekend windows represent no scheduled weekend use. |

Initial indoor temperature is `25.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Zone: small_office/shop

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"shop"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Shop front"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `23.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `25.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `27.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `4.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `3.0` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.15` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `0.4` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `1.2` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `600` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `1200` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend[0].start_minute` | `600` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekend[0].end_minute` | `1200` | Example exclusive local-clock end; 1440 means the end of the same day. |

Initial indoor temperature is `25.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Group: small_office/workspace-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"workspace-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"workspace"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `2` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: small_office/workspace-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"workspace-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"workspace"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `6` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: small_office/workspace-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `rated_watts` | `3281.25` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `10.5` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.2` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `id` | `"workspace-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"workspace"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: small_office/workspace-computers

Inherits `computer` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"workspace-computers"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"workspace"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `4` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: small_office/shop-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"shop-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"shop"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: small_office/shop-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"shop-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"shop"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `4` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: small_office/shop-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `rated_watts` | `3281.25` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `10.5` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.2` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `id` | `"shop-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"shop"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: small_office/shop-computers

Inherits `computer` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"shop-computers"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"shop"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: small_office/refrigerator

Inherits `refrigerator` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"refrigerator"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: small_office/pump

Inherits `water_pump` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"pump"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: small_office/server

Inherits `server` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"server"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"workspace"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

### Preset: community_hall

Location and tariff use the shared table except explicit overrides below. Appliance groups inherit every catalog value except the explicit overrides below. All listed values and inherited values remain editable estimates.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"community_hall"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Mosque or Community Hall"` | Human-readable example label; replace with the site's actual label. |
| `site_type` | `"community_hall"` | Example site category selects a starting inventory, not measured behavior. |
| `solar.capacity_kw` | `10.0` | Illustrative solar size; zero in the standalone model represents absent solar. |
| `solar.derate_fraction` | `0.8` | The blueprint's 0.8 example allows aggregate solar conversion losses. |
| `solar.net_metering_enabled` | `false` | Disabled until the user supplies an applicable export arrangement. |
| `battery.capacity_kwh` | `15.0` | Example storage size; zero represents an absent battery. |
| `battery.max_charge_kw` | `6.0` | Example charge limit; zero disables an absent battery. |
| `battery.max_discharge_kw` | `6.0` | Example discharge limit; zero disables an absent battery. |
| `battery.initial_soc_percent` | `50.0` | Approved 50% starting state makes comparisons fair. |
| `battery.reserve_soc_percent` | `20.0` | Approved 20% reserve is accessible during outages. |
| `battery.minimum_soc_percent` | `0.0` | Example physical minimum; replace with hardware limits. |
| `battery.maximum_soc_percent` | `100.0` | Example physical maximum; replace with hardware limits. |
| `battery.round_trip_efficiency` | `0.9` | Example 90% efficiency, split evenly by square root. |
| `battery.wear_cost_per_kwh` | `0.0` | Zero until a monetary wear estimate is supplied. |
| `inverter_ac_limit_kw` | `12.0` | Example single-hybrid-inverter AC output limit. |

#### Zone: community_hall/hall

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"hall"` | Readable example reference key; update linked references together when editing. |
| `name` | `"Main hall"` | Human-readable example label; replace with the site's actual label. |
| `comfort.minimum_c` | `23.0` | Example lower bound allows limited pre-cooling. |
| `comfort.preferred_c` | `25.0` | Example preference also sets initial indoor temperature. |
| `comfort.maximum_c` | `28.0` | Example ceiling measures discomfort; feasibility is not promised. |
| `thermal.resistance_c_per_kw` | `2.0` | Envelope-resistance estimate; calibrate from building data. |
| `thermal.capacitance_kwh_per_c` | `8.0` | Thermal-mass estimate represents temperature inertia. |
| `thermal.background_gain_kw` | `0.2` | Residual heat estimate excludes modeled appliance heat. |
| `thermal.occupied_gain_kw` | `3.0` | Added occupant-heat estimate; calibrate to actual use. |
| `thermal.effective_solar_area_m2` | `3.0` | Effective glazing/shading estimate, not floor area. |
| `occupancy.weekday[0].start_minute` | `300` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[0].end_minute` | `360` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekday[1].start_minute` | `720` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[1].end_minute` | `840` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekday[2].start_minute` | `1020` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekday[2].end_minute` | `1260` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend[0].start_minute` | `300` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekend[0].end_minute` | `360` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend[1].start_minute` | `720` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekend[1].end_minute` | `840` | Example exclusive local-clock end; 1440 means the end of the same day. |
| `occupancy.weekend[2].start_minute` | `1020` | Example local-clock start on the 15-minute grid; edit to match actual use. |
| `occupancy.weekend[2].end_minute` | `1260` | Example exclusive local-clock end; 1440 means the end of the same day. |

Initial indoor temperature is `25.0` degrees C, derived from the editable preferred setpoint as required by the specification.

#### Group: community_hall/hall-fans

Inherits `ceiling_fan` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"hall-fans"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"hall"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `12` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: community_hall/hall-lights

Inherits `led_light` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"hall-lights"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"hall"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `24` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: community_hall/hall-ac

Inherits `inverter_ac` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `rated_watts` | `6666.666666666667` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `20.0` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.0` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
| `id` | `"hall-ac"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `"hall"` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: community_hall/refrigerator

Inherits `refrigerator` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"refrigerator"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `1` | Small illustrative inventory; replace with surveyed appliance counts. |

#### Group: community_hall/pump

Inherits `water_pump` catalog defaults.

| Field | Editable estimate | One-line justification |
| --- | --- | --- |
| `id` | `"pump"` | Readable example reference key; update linked references together when editing. |
| `zone_id` | `null` | Example equipment placement associates demand with its room or the whole site. |
| `count` | `2` | Small illustrative inventory; replace with surveyed appliance counts. |

<!-- M1-DEFAULTS:END -->

## M2 environment conventions and editable estimates

### Timebase, alignment and units

`build_timebase(start_date, timezone, days=...)` starts at local midnight and advances in UTC by 900 elapsed seconds per interval, converting each timestamp back to the requested timezone. Supported horizons are 1, 2 and 7 elapsed days, producing 96, 192 and 672 intervals. Default timezone remains Asia/Karachi; WeatherRequest defaults to two days for tomorrow's solar look-ahead and seed 42 for reproducibility. The default tariff resolver returns one day. `WeatherSeries.day(i)` selects a 96-step block without changing provenance. WeatherSeries stores validated immutable tuples for serialization; `.arrays()` returns aligned, read-only float64 NumPy arrays backed by immutable bytes.

Each timestamp labels the interval start. Temperature, humidity and cloud estimates are evaluated at the interval midpoint. Tariff prices apply to the start-inclusive/exclusive-end clock windows, using the interval's actual local calendar date. Saturday and Sunday use the weekend variant; a crossing-midnight tariff window covers both clock pieces of that variant, as documented in M1. Units are degrees C, percent humidity/cloud, irradiance W/m², power kW, energy kWh, and configured currency per kWh.

The invariant is always 96 steps per 24 elapsed hours. In a timezone with daylight-saving transitions, a fixed elapsed-day block can end at a different local clock hour; repeated/skipped local hours retain their correct UTC offsets. The default Asia/Karachi is unaffected. Dates with no valid local midnight (for example a skipped calendar date) are rejected. The synthetic daylight curve is a local-clock demo approximation, not an astronomical sunrise model.

### Offline generation and exact formulas

`WeatherProvider.get_weather(request, offline=True)` bypasses HTTP and cache reads entirely. It works with an empty cache and no internet. Pure `generate_synthetic_weather` requires explicit retrieval time; its numeric arrays depend only on the request and editable settings. The provider's clock only supplies provenance. For each local date, use `Generator(PCG64(SeedSequence([seed, local_date.toordinal()])))` to draw a 96-by-3 matrix of standard normal values. Select its quarter-hour row for temperature, humidity and cloud noise. This preserves matching values across 24-hour, 48-hour, seven-day and overlapping-date requests and does not modify global NumPy random state. Dependency versions are locked for repeatability.

Let `h` be local midpoint hours and `c = cos(2*pi*(h - temperature_peak_hour)/24)`. Temperature is `mean_temperature_c + temperature_amplitude_c*c + temperature_noise_std_c*Z_temperature`. Humidity is `clip(mean_humidity_percent - humidity_amplitude_percent*c + humidity_noise_std_percent*Z_humidity, 0, 100)`. Cloud cover is `clip(mean_cloud_cover_percent + cloud_noise_std_percent*Z_cloud, 0, 100)`.

For synthetic daylight, `p = (h - sunrise_hour)/(sunset_hour - sunrise_hour)`. Clear-sky irradiance is `peak_irradiance_w_m2 * sin(pi*p)` for `0 < p < 1`, otherwise exactly zero. Cloud-adjusted synthetic irradiance is `clear_sky * (1 - cloud_attenuation_fraction * cloud_cover_percent / 100)`. These convenience settings are uncalibrated editable hot-day estimates; location coordinates do not add climate/season/astronomical corrections to synthetic weather. The timezone still determines local dates and clock hours.

| Editable estimate / setting | Default | One-line justification |
| --- | --- | --- |
| WeatherRequest.days | 2 (48 h) | Provides the approved tomorrow-solar look-ahead while dispatch stays 24 h. |
| WeatherRequest.seed | 42 | A fixed editable seed makes demonstrations reproducible. |
| mean_temperature_c | 32 degrees C | Illustrates a hot day without claiming a location-specific forecast. |
| temperature_amplitude_c | 6 degrees C | Provides an illustrative daily heating/cooling swing. |
| temperature_peak_hour | 15:00 | Illustrates afternoon heat lag behind solar noon. |
| temperature_noise_std_c | 0.25 degrees C | Adds small seeded variability to the smooth temperature cycle. |
| mean_humidity_percent | 60% | Supplies an editable moderate-humidity example. |
| humidity_amplitude_percent | 15 percentage points | Illustrates lower relative humidity during afternoon warmth. |
| humidity_noise_std_percent | 1 percentage point | Adds small reproducible humidity variation. |
| mean_cloud_cover_percent | 25% | Illustrates a mostly sunny day and is editable for weak-solar scenarios. |
| cloud_noise_std_percent | 10 percentage points | Adds reproducible quarter-hour cloud variation. |
| sunrise_hour | 06:00 | Simple editable demo daylight start, not calculated sunrise. |
| sunset_hour | 18:00 | Simple editable demo daylight end, not calculated sunset. |
| peak_irradiance_w_m2 | 1000 W/m² | A convenient clear-sky reference matching the kW conversion normalization. |
| cloud_attenuation_fraction | 0.75 | An illustrative linear attenuation leaves 25% irradiance at 100% cloud. |
| cache_ttl_seconds | 3600 s | Reuses recent forecasts for an hour while exposing their age. |
| timeout_seconds | 5 s per HTTP timeout phase | Bounds ordinary network waits before seeded fallback; not an end-to-end guarantee. |
| cache implementation | Per-provider memory cache | Avoids implicit filesystem writes; persistent JSON caching is opt-in. |
| offline option on the Python provider | False | Permits the blueprint live/cache/fallback workflow; set True to force synthetic. |
| offline demonstration command | Always synthetic; household preset | Makes the documented command safe to run without network or forecast availability. |

Synthetic settings are changed through `WeatherProviderSettings(synthetic=...)` / `SyntheticWeatherSettings`; daylight/cloud parameters are in `SolarCurveSettings`. The CLI allows date, horizon, seed and site selection. Its default horizon and seed match WeatherRequest. All energy reported by that command is labelled simulated and calculated from output, never a claimed saving.

### Forecast normalization and cloud accounting

The adapter follows the [Open-Meteo forecast API](https://open-meteo.com/en/docs). It requests UTC Unix timestamps and hourly `temperature_2m`, `relative_humidity_2m`, `cloud_cover` and `shortwave_radiation` using explicit coordinates and padded UTC dates. Returned units must be Celsius, percent and W/m². Hourly samples must be consecutive and cover all requested midpoints; missing/null/nonfinite/out-of-range values, wrong units, gaps, or insufficient coverage trigger a labelled synthetic fallback instead of extrapolation.

Temperature, humidity and cloud are linearly interpolated to quarter-hour midpoints. Open-Meteo defines hourly shortwave radiation at time H as the preceding-hour mean; each quarter of `[H-1h,H)` therefore receives that mean. This conserves each complete hourly radiation integral and avoids shifting it one hour. Near sunrise/sunset this is an hourly-resolution approximation and can distribute part of an hour's daylight energy into a dark quarter-hour; synthetic curves have exact configured nighttime zeros. We do not invent sub-hour forecast detail or apply synthetic sunrise masking to real irradiance.

Solar kW is `array.capacity_kw * (irradiance_w_m2 / 1000) * array.derate_fraction`. Both forecast and synthetic irradiance already account for clouds, so no second cloud attenuation is applied. This model treats forecast horizontal shortwave radiation as effective panel irradiance; no panel tilt, temperature coefficient or shading calibration is claimed. PV nameplate is a reference rating rather than an additional clipping rule: shared inverter clipping/curtailment belongs to M4. Zero installed solar produces zero kW, and nonfinite computed output is rejected. Interval energy is `solar_kw * 0.25` kWh.

### Cache, provenance and failure behavior

The cache key is SHA-256 of a version tag and canonical location/date/horizon request JSON, excluding seed because only actual forecast series are cached. Synthetic settings do not affect a forecast-cache key; synthetic fallbacks are never written as forecasts. A cache is fresh exactly when its source is Open-Meteo, its timestamps match the request, and `0 <= now - retrieved_at < cache_ttl_seconds`. Future-dated, expired or mismatched entries are discarded for serving purposes; the provider attempts a refresh and uses synthetic weather if that fails. It never silently presents expired data as fresh.

Provenance records source (`open_meteo` or `synthetic`), retrieval time, cache status (`bypass`, `miss`, `hit`, `expired`, `unavailable`), nonnegative age, fallback reason (`offline_requested`, `transport_error`, `invalid_response`), and optional cache read/write warning. Retrieval time is the adapter's retrieval/generation time, not an upstream model issue time. A cached hit keeps its original retrieval time. Cache I/O failure is visible but does not prevent a fresh forecast or synthetic response. Persistent `JsonWeatherCache` uses a caller-selected directory, validated hashed filenames and atomic replacement; it has no SQLite dependency.

### Test isolation and verification limits

Every pytest test blocks the default real HTTP transport before socket creation. Forecast behavior uses injected `httpx2.MockTransport`, fixed clocks and a hand-authored checked-in JSON fixture; no test calls the real Open-Meteo API. The explicit offline path and command are tested with that guard active. Disk-cache tests use a dedicated repository-owned `.pytest_cache/tmp` root so shared Windows temp ACLs cannot block them. No live forecast request is required to validate or run the offline calculation. Real service availability and upstream accuracy are not claimed by the mocked tests.

## M3 thermal, comfort and drift formulas

### Exact RC interval dynamics and units

The blueprint equation is `C*dT/dt = (T_out - T)/R + Q_internal + Q_solar - Q_cooling`. Resistance `R` is degrees C/kW, capacitance `C` is kWh/degrees C, all Q terms are thermal kW, time is hours, and each simulation interval has `dt = 0.25 h`. Outdoor temperature and average gain/cooling powers are held constant inside an interval. All approved preset thermal/AC/occupancy defaults above are unchanged editable estimates.

Define `tau = R*C`, `a = exp(-dt/tau)`, `g = 1-a` (implemented as `-expm1(-dt/tau)` for numerical stability), and `b = R*g`. For `Q = Q_internal + Q_solar - Q_cooling`, `T_eq = T_out + R*Q`. The exact update is:

```text
T_next = T_current + g*(T_eq - T_current)
       = a*T_current + g*T_out + b*(Q_internal + Q_solar - Q_cooling)
```

This is the exact constant-forcing exponential solution, rather than a forward Euler approximation. With no gains or AC, `T(t) = T_out + (T_initial - T_out)*exp(-t/(R*C))`; it approaches outdoor temperature monotonically and does not overshoot it. With gains, it approaches `T_out + R*(Q_internal + Q_solar)`, which can exceed outdoor temperature. Doubling C doubles the time constant and the constant-forcing time to any given warming threshold. `rc_coefficients` exposes the same affine coefficients for M6; M3 has not implemented optimization.

The interval mean temperature is also exact for constant forcing: `phi = g/(dt/tau)` and `T_mean = T_current + (1-phi)*(T_eq - T_current)`. Integrated envelope energy is `(T_out - T_mean)/R * dt`. The heat-balance check is:

```text
C*(T_next - T_current)
  = envelope_energy_kwh
    + Q_internal*dt + Q_solar*dt - Q_cooling*dt
```

Numerically unrepresentable parameters/results, nonfinite inputs, nonpositive duration, negative gain/cooling powers, and temperatures at/below absolute zero are rejected. The public simulation always uses 15-minute intervals; the primitive allows other positive durations for analytical checks. There is no artificial clamp of indoor temperature to a setpoint or comfort bound, and no active heating model.

### Gains, occupancy and initial state

New simulations begin at the zone's preferred temperature, as approved. A lower coasting temperature in the pre-cooling sanity comparison is produced by actually simulating its preparation phase, not by granting free initial cold.

`Q_internal = background_gain_kw + occupied_gain_kw*O + additional_internal_gain_kw[t]`, where `O` is the actual zone occupancy boolean for the local interval start. `Q_solar = effective_solar_area_m2 * irradiance_w_m2[t] / 1000`. Background gain continues in empty rooms; occupancy gain stops. Additional appliance heat is supplied explicitly as a sensible thermal-gain series. Its convenience default is zero, meaning no extra appliance heat is assumed by this thermal-only call. M4 will supply accounted appliance heat from its load model; M3 does not invent heat fractions or duplicate the electrical-load engine. Background values explicitly exclude that separately supplied heat.

AC compressor electrical power is not added again as indoor heat; cooling capacity is already the delivered indoor sensible heat removal for the split-AC approximation. The one-node zones are independent: there is no inter-zone exchange, latent/humidity/dehumidification state, ventilation state beyond effective R, or equipment performance curve beyond the editable COP. Weather humidity remains available but does not alter this dry-bulb RC calculation.

Occupancy and AC duty/availability use each local calendar day's weekday/weekend windows and their start-inclusive/end-exclusive boundaries, including midnight crossings. AC groups normally obey their `follows_occupancy` flag. Explicit `allow_unoccupied_cooling=True` permits intentional pre-cooling in empty rooms while preserving actual occupancy for comfort scoring. Additional group-availability fractions cap running duty; the effective fraction is the minimum of the profile and the extra cap. Extra caps default to unconstrained (1). An entry `None` in a supplied setpoint schedule disables cooling for that interval. Numeric setpoints must remain inside the configured comfort band.

### AC control, modulation and energy

First compute the no-cooling endpoint `T_free`. For a numeric setpoint `S`, requested average cooling is `Q_req = max(0, (T_free-S)/b)`; for a disabled setpoint it is zero. There is no heating request if the room is colder than S. Multiple AC groups serve the remaining request in stable group-ID order; this is deterministic thermostat plumbing, not an optimized equipment schedule. Identical units in a group are represented as synchronized aggregate capacity, an interval-average approximation rather than independent unit staging.

For a group with count n, rated cooling q, COP, minimum modulation fraction m, and available interval fraction f: `Q_cap = n*q`, `Q_delivered = min(Q_req, Q_cap*f)`, and average electrical power is `P_electric = Q_delivered/COP`.

- Fixed-speed units use `Q_on = Q_cap` and `duty = Q_delivered/Q_on`.
- Inverter units use `Q_on = max(m*Q_cap, Q_delivered/f)` and `duty = Q_delivered/Q_on` when f and delivered cooling are positive. Above their minimum output they modulate; below it they cycle at the minimum output.
- Zero request/capacity/availability gives zero cooling, on-output, duty and electricity. Actual duty never exceeds f. When fixed-speed duty is one it is labelled full operation, not cycling.
- The final serving group receives the remaining demand. When it fully serves that remainder, total delivery closes to the original request rather than creating a spurious floating-point residual during re-summation. Partially served requests retain their actual delivered group sum.

Interval cooling/electrical energy is the corresponding average kW times 0.25 hours. COP is constant; identical COP and delivered cooling therefore give identical average electrical energy for inverter and fixed-speed operation. No unsupported startup penalty, part-load benefit or advertised inverter savings is added. Cycling is averaged within the quarter-hour and does not predict compressor start count, minimum on/off durations or sub-minute temperature ripple.

When `Q_req > 0`, evaluating `T_next = S + b*(Q_req - Q_delivered)` is algebraically identical to the RC update. The implementation uses this target reference so a fully served target is represented exactly, rather than falsely violating a strict boundary by machine epsilon. A capacity deficit remains in the residual and raises actual temperature above S; this is not comfort clipping. With zero request, the ordinary RC evolution applies. Interval mean temperature and heat accounting still use actual delivered average cooling.

Every thermal interval reports start/end/mean temperatures, gains, requested/delivered cooling, electrical power, per-group duty/on-output, and a nonempty reason code/explanation. Capacity shortfalls use `AC_CAPACITY_LIMIT`; no equipment, disabled schedules, unoccupied gating and unavailable equipment have distinct reasons. These thermal explanations do not claim the economic rule strategy in M5 has been built.

### Exact comfort scoring convention

The approved discrete comfort formulas in section 2 are implemented without a temperature epsilon or rounding. Specifically, **T[z,t] is the unrounded temperature at the end of interval t**, `O[z,t]` is occupancy during that interval, and `dt=0.25`. Bounds themselves are comfortable.

```text
D_low[z,t]  = max(T_min[z] - T[z,t], 0)
D_high[z,t] = max(T[z,t] - T_max[z], 0)
V[z,t]     = 1 if D_low[z,t] + D_high[z,t] > 0 else 0
N          = sum_z,t O[z,t]
lower_degree_hours = 0.25 * sum_z,t O[z,t] * D_low[z,t]
upper_degree_hours = 0.25 * sum_z,t O[z,t] * D_high[z,t]
unmet_degree_hours = lower_degree_hours + upper_degree_hours
violation_percent = 100 * sum_z,t O[z,t]*V[z,t] / N
comfort_fraction  = 1 - sum_z,t O[z,t]*V[z,t] / N
comfort_percent   = 100 * comfort_fraction
occupied_hours    = 0.25 * N
```

For `N=0`, percentage/fraction fields are null, status is `not_applicable`, and occupied degree-hours are zero. Per-zone scores use the same formulas restricted to one zone. Site aggregation sums counts and degree-hours before dividing, rather than averaging zone percentages. Site occupied_hours therefore means occupied **zone-hours** and may exceed the elapsed horizon when multiple zones are occupied.

Degree-hours are the specified quarter-hour endpoint approximation, not an exact continuous discomfort integral. Start/end/mean temperatures remain visible; end-sample comfort is not a claim that every instant inside a cycling interval stayed in band. No unmet temperature is clipped or replaced with a target. Test tolerances on analytical/energy identities account only for floating arithmetic; they never alter the comfort comparison or reported samples.

### Exact AC-off drift formula

`predict_drift` assumes the stated outdoor temperature and total internal/solar gain powers remain constant after AC shutdown. Its primitive gain arguments default to zero; callers pass their total assumed gains explicitly, avoiding duplicate preset gains. Let `T0` be the actual post-cooling state, `H` the comfort ceiling, `tau=R*C`, and `T_eq=T_out+R*(Q_internal+Q_solar)` with no cooling.

```text
If T0 > H:                    crossing_hours = 0
If T0 <= H and T_eq <= H:      crossing_hours = None (no future upper crossing)
Otherwise:
  crossing_hours = tau * ln((T_eq - T0)/(T_eq - H))
                 = tau * log1p((H - T0)/(T_eq - H))
```

At `T0=H` with a warmer equilibrium, the future upper violation begins immediately, so the time is zero. Equality at an equilibrium ceiling never crosses it in finite time. This is an analytical constant-forcing estimate, not a promise about changing future weather. The step simulation separately resolves varying forecasts. The first sampled violation occurs at a quarter-hour endpoint and can be later than the analytical crossing.

### Controlled sanity scenarios and computed evidence

Reproduce with `uv run --locked python -m app.engine.thermal` from backend. These are controlled simulation inputs, not newly recommended preset values. All runs start at preferred 25 degrees C; band 23..27; R=2 degrees C/kW; zero background, occupancy and solar gains isolate the mechanisms; all intervals are occupied. C=3 kWh/degrees C uses the approved household living-room mass; C=6 doubles only that mass. The fixed offline weather contract uses 60% RH and zero irradiance; humidity is inactive in this sensible-only model.

| Requested check | Explicit conditions | Computed result |
| --- | --- | --- |
| AC off: approach outdoor temperature | Outdoor 40 degrees C, no cooling, R=2, initial 25 | C=3: 34.481808 degrees C after 6 h and 39.725265 after 24 h; C=6: 30.902040 after 6 h and 37.969971 after 24 h. Both warm monotonically toward 40 without overshoot. |
| Pre-cooled versus normal | Both start at 25; first 1 h outdoors 25 with the same 8 kW cooling unit, COP 3.2; targets 23 versus 25. Then outdoors 40 with both ACs off. | Actual coasting states are 23 and 25 degrees C. Analytical times to 27 are 96.575035 versus 51.516304 min: 45.058731 extra min. First sampled violations occur at 105 versus 60 min after shutdown. Pre-cooling consumes 2.063252 kWh electrical energy; stored cold is not free. |
| Undersized AC | Outdoors 40 for 24 h; 1 kW thermal cooling capacity, COP 3.2, target 25; same R/C and no gains | Ends at 37.761897 degrees C; 189.739470 unmet degree-hours; 92/96 occupied intervals violate the band (95.833333%); comfort 4.166667%. Simulated electricity is 7.5 kWh; temperatures are not clipped. |

Independent tests compare trajectories and drift roots with closed-form equations, check integrated heat balance and COP/duty identities, and verify zero-cooling coasting after the actual preparation phase. A cold-outdoor case also reports lower-band discomfort instead of inventing heating. No physical failure was hidden by weakening a test or changing an approved preset default.

### Historical M3 unchanged-preset sizing diagnostic (before M4b)

An additional offline diagnostic uses all six unchanged presets, their preferred setpoints, normal occupancy gating, June 15 2026 synthetic weather with seed 42, and zero additional appliance heat. These are thermal-control outputs, not Baseline/Rules/Optimizer comparisons or savings estimates:

| Preset | Occupied comfort percent | Unmet degree-hours |
| --- | ---: | ---: |
| Household | 57.894737 | 46.429965 |
| Apartment | 56.250000 | 29.327317 |
| School | 52.500000 | 11.839813 |
| Clinic | 7.236842 | 79.657420 |
| Small Office | 0.000000 | 52.038728 |
| Community Hall | 14.285714 | 10.878114 |

The poor comfort is exposed, not normalized away. Some approved R/gain/cooling estimates imply undersized AC during hot occupied periods; empty rooms also absorb heat before occupancy-only cooling begins. The supplied example inputs are not a calibrated building design, and these results do not establish that any real site performs this way. The solver follows the stated RC physics and capacities; its analytical and conservation checks pass. No thermal or appliance default has been changed to manufacture the blueprint's comfort target. Calibration/sizing of the reference strategies must be reviewed before claiming that target in later modules.


## M4 baseline, storage, loads and accounting

The original M4 commit `440c434` implemented the approved naive baseline and shared accounting without changing the original presets. M4b subsequently approves the capacity/envelope proposals only, as recorded below. [M4_BASELINE_REPORT.md](M4_BASELINE_REPORT.md) now reproduces the current M4b inputs; original results remain in Git history. Pre-start remains excluded from baseline. Poor comfort remains visible and is not a physical feasibility failure by itself.

### Baseline operator and time

The baseline uses 192 aligned quarter-hour weather intervals beginning at local midnight on the scenario date and returns the first 96. The remaining forecast is retained for later strategies; baseline dispatch ignores future solar and all tariff prices. AC requests the preferred setpoint only in occupied intervals, starts from the preferred initial temperature, and has no pre-start or pre-cooling. Empty zones continue to evolve thermally with AC off. Installed capacity/duty limits can leave comfort unmet. There is no active heating. All dates, duty profiles, occupancy and outage windows use the site's local timezone, default Asia/Karachi; midnight-crossing windows retain M1/M2 start-inclusive/end-exclusive semantics. The horizon is 24 elapsed hours (not a variable-length DST calendar day).

Within each interval, compute requested non-AC loads; apply outage service; compute sensible heat from actual served loads; dispatch AC with the shared M3 single-step RC/control function; route PV/battery/grid power; then compute cost. Grid bypass can serve residual grid-connected loads without passing through the hybrid inverter. There is no site grid import limit in the approved inputs. Every interval records a primary reason, concurrent action codes, an explanation, tariff, flows, actual served appliances and zone states. Capacities, temperatures or comfort metrics are never substituted with hard-coded results.

During outages, shed shiftable, thermal, then normal loads; the baseline's critical-only outage policy disables all three classes even if surplus energy exists. Critical demand includes occupied lighting and fixed pump/fridge/medical/network profiles where installed. It is never intentionally placed in the shedding list. If physical critical demand exceeds PV plus allowed storage supply, distribute available power proportionally across critical requests only for balanced diagnostic output; record each interval's critical kW shortfall, unserved kWh, and CRITICAL_SUPPLY_INFEASIBLE. Such a trace is not a feasible service plan and cannot enter savings comparisons. Thermal evolution uses the heat from actual service, including during shortages.

### Shared deterministic appliance scheduler

Appliance start times are scheduled by deterministic rules, **not optimized by the LP**. The exact same `build_shared_schedule` and immutable schedule contract apply to Baseline, Rules and Optimizer. The latter two strategies belong to later modules.

Group order is ascending group ID. Within each shiftable group sort runs by `(deadline_minute, earliest_start_minute, run_id)`, then use depth-first backtracking over ascending candidate start indices. Select the first complete placement. Whole runs cannot overlap within a group; distinct groups can run concurrently because no shared appliance-circuit limit is specified. Candidate placement must fit the local earliest/deadline boundaries, the 96-step horizon, and uninterrupted known grid-available slots. Consequently a known outage moves a job before it starts, rather than interrupting a started job. Energy per run describes the whole group, as in M1. Use the explicit power profile if supplied; otherwise `P_run = E_run / (duration_minutes/60)` for every interval of the run. No fractional/truncated jobs. Impossible groups return RUN_SCHEDULE_INFEASIBLE with all their unscheduled requested energy; other groups can still produce diagnostic schedules. No claim of a completed run is made for an infeasible group.

The scheduler uses no prices, PV/battery capacity, mode, weather or objective weights. Its SHA-256 identity includes sorted appliance inputs, timezone, dated timebase and grid-availability vector; identical obligations therefore produce identical starts across asset variants/strategies. Baseline validates a supplied schedule against fresh canonical output, rejecting tampered or stale starts. Fixed loads use `rated_watts/1000 * count * applicable_duty_fraction * occupancy_gate`; the gate is one unless follows_occupancy is true, in which case it is the assigned zone's occupancy. Critical pump times are fixed, not jobs. Ambiguous local run boundary times use Python's fold=0 occurrence consistently; nonexistent boundaries yield an infeasible run. General scheduler search is combinatorial; the performance goal refers to the small approved reference scenario, not arbitrary job counts.

### Editable appliance heat estimates introduced in M4

All values below are **editable estimates**, stored in `LoadSettings.heat_fractions` and copied into PlanResult. They are sensible heat entering the assigned modeled zone per kW of actual served appliance electrical input; they are not measured heat fractions. Zone-less equipment contributes electrical load but no heat to any modeled zone. Existing Q_base is non-appliance background and Q_occ is occupant heat, avoiding duplicate appliance gains. `Q_appliance[z,t] = sum served_kW[a,t] * fraction[kind[a]]` over appliances assigned to that zone.

| Kind | Default heat fraction | One-line justification (editable estimate) |
| --- | ---: | --- |
| Ceiling fan | 1.0 | Motor energy becomes room heat; air movement's perceived comfort benefit is outside the temperature-only metric. |
| LED light | 1.0 | In-room lighting electrical energy ultimately dissipates as sensible heat. |
| Inverter AC | 0.0 | Electrical input is rejected outside; delivered cooling is already subtracted separately in the RC equation. |
| Fixed-speed AC | 0.0 | The same outdoor-rejection boundary prevents double-counting cooling-system input as indoor heat. |
| Water pump | 0.0 | Default pumping is outside the modeled conditioned rooms; edit if a motor is indoors. |
| Refrigerator | 1.0 | A refrigerator assigned inside a modeled zone adds its net electrical input as room heat. |
| Water heater | 0.0 | Default energy is stored in water outside the modeled conditioned-room heat balance. |
| Washing machine | 0.1 | Illustrative small motor/casing heat fraction; remaining energy leaves with water or other unmodeled paths. |
| Computer | 1.0 | Assigned in-room electronics dissipate their served power as heat. |
| EV charger | 0.0 | Default charging/storage is outside the conditioned-room boundary. |
| Server | 1.0 | Assigned in-room server/network equipment dissipates served power as heat. |
| Medical equipment | 1.0 | Illustrative in-room circuit heat; actual equipment requires measured calibration. |

These are model completion estimates, not changes to the approved appliance wattages, duty cycles, occupancy or thermal defaults. Heat fractions require one entry per kind and stay between zero and one. Appliance heat can worsen comfort relative to the standalone M3 diagnostic, which explicitly passed zero additional heat. No default was retuned to offset this accounted load.

### Battery equations, terminal guard and single inverter boundary

Use AC-equivalent powers throughout. Potential PV already includes the editable M1 derate. `eta_c = eta_d = sqrt(round_trip_efficiency)` and `dt = 0.25 h`:

```text
E0 = capacity_kWh * initial_SOC_percent / 100
E_min/max = capacity_kWh * minimum/maximum_SOC_percent / 100
E_reserve = capacity_kWh * reserve_SOC_percent / 100
floor_normal = max(E_min, E_reserve); floor_outage = E_min
P_charge_limit = min(max_charge_kW, max(0, E_max-E)/(eta_c*dt))
P_discharge_limit = min(max_discharge_kW, max(0, E-floor)*eta_d/dt)
E_next = E + eta_c*(PV_to_battery + grid_to_battery)*dt - battery_discharge*dt/eta_d
```

Default initial SOC 50%, reserve 20%, physical bounds 0..100%, round-trip efficiency 90% and wear price zero retain M1 values and remain editable estimates. Reserve is a discharge threshold, not a mandatory starting/ending SOC when the user explicitly chooses an initial SOC below reserve. Capacity zero means no storage, zero flows/throughput and N/A SOC/cycles. Charge and discharge cannot occur simultaneously. There is no unmodeled self-discharge, standby demand, rate-dependent efficiency or degradation adjustment.

One hybrid inverter has a single bidirectional AC port. Require `PV_to_load + PV_export + battery_discharge <= inverter_AC_limit` and `grid_to_battery <= inverter_AC_limit`. Internal DC-coupled `PV_to_battery` bypasses the AC output port but respects battery charge/energy limits. This AC-equivalent simplification uses the same split storage efficiency for PV and grid charging; it does not add an unapproved second inverter. Grid bypass supplies site load directly. Prevent simultaneous AC-port import/output, simultaneous site grid import/export, and export during outages or with net metering disabled. No battery-to-grid export is modeled. Excess PV is curtailed explicitly.

Normal routing is PV direct first, then surplus storage charging, then battery discharge against remaining load, then grid residual. The terminal guard is the approved exception to naive load-following: it uses only known remaining grid availability and physical charging power, never price or future PV. Let `n_future_grid` count grid-available intervals strictly after the current interval and `c = min(max_charge_kW, inverter_AC_limit)*eta_c*dt`. At each grid-available interval set `F = min(E_max, max(E_min, E0 - n_future_grid*c) + 1e-8 kWh)` for an installed battery. The `1e-8 kWh` margin is a fixed accounting roundoff safeguard, not a free SOC increment: every joule of it comes from recorded PV/grid charging and is billed when imported. Cap the discharge floor at least at F, and if stored energy after surplus PV charging is below F, suspend discharge and charge the deficit from the current grid up to physical limits. End-of-day grid charging therefore occurs as late as physically necessary, at whatever tariff applies. With no battery F=0.

To avoid virtual opposing flows through the single AC port during restoration, divert `min(PV_to_load, grid_to_battery)` from PV-to-load to PV-to-battery and replace that load supply with grid power. Total import, total storage charge, SOC change and cost remain identical; this is explicit PV allocation, not artificial refill. The restoration reason remains present even when this diversion makes the final grid-to-battery leg zero. During outages reserve remains usable; a terminal outage can leave SOC unrestorable. Report TERMINAL_SOC_INFEASIBLE at interval 95 with the kWh deficit rather than inventing a feasible end state.

### Energy conservation and numerical policy

Every interval must satisfy both identities in kW:

```text
PV_potential + grid_import + battery_discharge
  = served_load + PV_to_battery + grid_to_battery + PV_export + PV_curtailed
grid_import = grid_to_load + grid_to_battery
served_load = PV_to_load + grid_to_load + battery_discharge
PV_potential = PV_to_load + PV_to_battery + PV_export + PV_curtailed
```

Also check appliance sums, shared run/fixed-load requests, installed power/COP, actual sensible heat, RC continuity/dynamics, SOC continuity/dynamics, bounds, reserve and power/inverter limits. Critical-shortage diagnostics still conserve physical energy. Comfort is soft and stays unrounded with the exact M3 endpoint formulas above; it uses **no numerical comfort tolerance**.

Battery command checks allow absolute floating-point residuals up to `1e-9 kW`/`1e-9 kWh`. Only a physical-bound overshoot within that energy tolerance is normalized to the bound; no material SOC is clipped. The independent output audit uses absolute tolerance `1e-8` in each checked identity's own units (kW, kWh, degrees C, percentage points, seconds or currency), relative tolerance zero. A shortage exceeding `1e-8 kW`, or terminal deficit exceeding `1e-8 kWh`, is infeasible. Tests additionally assert interval balance to `1e-12 kW` on reference runs. The accounted terminal margin above makes the reference ending SOC actually >= initial before rounding. These physical roundoff tolerances do not replace the approved optimizer objective/cost comparison tolerance in section 1.

### Exact KPI formulas and editable emissions estimate

All sums below span the 96 output intervals. Compute from unrounded flow values, not display-rounded tables. `I[t]=grid_import_kW`, `X[t]=PV_export_kW`, `p[t]=tariff_price`, `e=export_price`, `B=nominal_battery_capacity_kWh`.

```text
import_kWh       = dt * sum I[t]
export_kWh       = dt * sum X[t]
import_cost      = dt * sum I[t]*p[t]
export_credit    = export_kWh * e
max_grid_kW      = max I[t]
demand_cost      = monthly_demand_rate * max(prior_month_to_date_peak, max_grid_kW)
                   / calendar_days_in_scenario_start_month
electricity_cost = import_cost - export_credit + demand_cost
peak_grid_kWh    = dt * sum I[t] where tariff_kind[t] == peak
PV_potential_kWh = dt * sum PV_potential[t]
PV_direct_kWh    = dt * sum PV_to_load[t]
PV_charge_kWh    = dt * sum PV_to_battery[t]
PV_curtailed_kWh = dt * sum PV_curtailed[t]
PV_self_use_pct  = 100 * (PV_direct_kWh + PV_charge_kWh) / PV_potential_kWh
internal_battery_throughput_kWh
                 = dt * sum (eta_c*charge[t] + discharge[t]/eta_d)
equivalent_cycles = internal_battery_throughput_kWh / (2*B)
battery_wear_cost = wear_price_per_kWh * dt * sum (charge[t] + discharge[t])
grid_carbon_kg   = import_kWh * editable_grid_emission_factor_kg_per_kWh
critical_unserved_kWh = dt * sum critical_shortfall_kW[t]
simulated_savings_pct = 100 * (reference_electricity_cost - candidate_electricity_cost)
                       / reference_electricity_cost
```

Self-use includes charging input, so later battery losses are included in self-consumption rather than treated as useful appliance energy; curtailed PV stays in potential's denominator. No PV means null self-use, not 0%/100%. A numerical maximum of 100% only normalizes summation roundoff. Cycles are null without storage. Wear is reported separately and excluded from the electricity bill; the later weighted objective adds it. Emissions are grid imports only, without an assumed avoided-carbon credit for exports. No carbon claim accounts for embodied emissions or time-varying grid mix.

`MetricsSettings.grid_emission_factor_kg_per_kwh = 0.5` is a **proposed editable estimate** introduced for M4 accounting demonstrations, not a verified current Pakistan grid value; justification: a visible, replaceable illustrative factor makes import-based accounting testable without inventing live utility data. It is stored with results and can be set to any nonnegative value, including zero. The inherited monthly demand rate and prior peak defaults are each 0 (editable estimates); justification: no utility-specific charge/history was supplied, so no unsupported fee is invented. Actual month length includes leap years. Equipment prices and annualization remain M11 work.

`simulated_savings_percent` returns null for a zero/nonpositive reference cost or either infeasible plan and rejects mismatched currencies for eligible comparisons. Negative simulated savings remain negative. A zero bill does not imply 100% comfort. Baseline results retain their simulated label, settings, complete weather/schedule inputs, per-zone comfort, and all infeasibility reasons. There is no hard-coded savings number or claim of measured performance.


## M4b approved preset calibration

Authorization: the user explicitly approved the proposed per-zone AC capacities and envelope resistance estimates as a separate `M4b: Preset calibration` commit. This section supersedes only those defaults and their dependent AC rated watts. The baseline must remain occupied-hours-only, with no pre-start or pre-cooling. Roughly 85-95% occupied comfort is a diagnostic target, not an instruction to manufacture violations or silently tune other parameters. The exact approved values are applied even where the target is missed.

### Physical basis and limitations

These are **editable archetype estimates**, not an empirical calibration or a purchase specification. No measured floor plans, construction survey, air-change measurements or humidity loads were supplied. The representative dimensions below make the plausibility assumptions explicit; they are documentation-only estimates, not new hidden simulator inputs. Floor area is not `effective_solar_area_m2`. Users edit the documented geometry assumptions and corresponding RC/capacity inputs after surveying a real site. Area-based checks below were not used to optimize a comfort percentage.

For a hot-climate sizing screen, [Daikin's tropical-climate guide](https://www.daikin.co.id/en/insights/artikel/panduan-lengkap-menghitung-kebutuhan-pk-ac-untuk-rumah) uses 600-700 BTU/h per square metre, approximately 176-205 W/m2, with adjustments for height, solar exposure, people and electronics. This is a manufacturer's rough **total** capacity screen, not a Karachi standard or the sensible-only load computed here. The approved capacities below span 133-250 W/m2 of assumed floor area: many fit or bracket that screen, while the school office is at the high side and needs a real load calculation. We did not add any extra percentage to the approved capacities after checking the screen.

[ASHRAE's educational-facilities guidance](https://handbook.ashrae.org/Handbooks/A15/SI/A15_CH07/a15_ch07_si.aspx) describes typical classrooms of 80-100 m2 with 20-30 students and emphasizes occupants, ventilation and humidity control in school design. The 90 m2 classroom estimate is consistent with that example range. The existing 2 kW occupied sensible gain corresponds to roughly 25 seated people at an illustrative 80 W each; this is a plausibility explanation, not a new occupant-count input. Existing appliances add heat separately. Fresh-air and latent loads need a detailed design and are not introduced in this sensible-only calibration.

As a local envelope benchmark, [NEECA ECBC-2023, tables 4-1 and 4-2](https://neeca.gov.pk/SiteImage/Downloads/ecbc23%20%282%29.pdf#page=37) lists wall/roof U values 0.57/0.44 W/m2 K and glazing U=3.5 W/m2 K for the stated glazing category. Those are code benchmarks, not measurements of these presets. Our illustrative older masonry buildings assume weaker insulation and ordinary glazing; they do not claim code compliance. Whole-zone `R` in degrees C/kW is **not** a wall assembly's R-value in m2 K/W.

For the plausibility checks assume masonry, generally 3 m ceilings (classrooms 3.3 m, hall 4 m), wall U around 1.8 W/m2 K, lightly insulated/exposed roof U around 1.5-2.0, and ordinary single glazing U around 5.7. All are editable scenario estimates, not values asserted by the sources above. The more exposed bedroom can have roof U about 3, wall U about 2.2 and higher leakage. Illustrative background air change is 0.4-1.5 ACH, with a leaky bedroom sensitivity up to 2.5 ACH. These are closed-room/background assumptions, not ventilation/clinical compliance rates. Occupied door opening and mechanical fresh air can increase loads beyond this model.

The whole-zone conductance screen is `UA_W_per_K = sum(U_i * exposed_area_i) + 0.33 * ACH * volume_m3`; `R_C_per_kW = 1000 / UA_W_per_K`. The coefficient 0.33 Wh/(m3 K) approximates volumetric air heat capacity for this editable plausibility calculation. R=4, 3 and 2 imply total UA=250, 333.33 and 500 W/K respectively, instead of the prior 400-833 W/K. For example:

- A 40 m2, 3 m high room with 39 m2 gross exposed wall, 6 m2 windows, wall U=1.8, roof U=2, glazing U=5.7 and 1.5 ACH gives UA=233 W/K before thermal bridges; rounding conservatively to 250 gives R=4.
- A 90 m2 classroom with 62.7 m2 gross exposed wall, 12 m2 windows, wall U=1.8, roof U=1.5, glazing U=5.7, 297 m3 volume and 0.4 ACH gives UA about 334 W/K, consistent with R=3.
- A 150 m2 hall with 100 m2 gross exposed wall, 12 m2 windows, wall U=1.8, roof U=1.5, glazing U=5.7, 600 m3 volume and 0.25 ACH gives UA about 501 W/K, consistent with R=2.

These calculations illustrate the scale, rather than claiming one surveyed envelope for every room. Using the same rounded R=4 for several differently sized/exposed rooms is a coarse archetype simplification. Better envelopes require measured U/area/infiltration data. R and capacity were not iterated against the comfort score. Thermal C, sensible/solar gains, windows' effective gain areas, COP, minimum modulation, appliance counts/duties, occupancy, comfort limits, PV/battery/inverter sizes, tariffs and weather remain unchanged.

### Every applied change: old value, new value, reason

Every entry is an **editable estimate**. Capacities are thermal kW; watts are per AC group unit with count unchanged. Rated watts change only because `rated_W = cooling_kW / unchanged_COP * 1000`. The school office is included in the approved office-zone envelope category (R=4).

| Preset / zone | R old -> new C/kW | Cooling old -> new kW | Rated electrical W old -> new | Physical justification |
| --- | --- | --- | --- | --- |
| Household / living | 2 -> 4 | 3.5 -> 8.5 | 1093.75 -> 2656.25 | 40 m2 sunny living/dining archetype: 213 W/m2 is a high hot-climate allowance; the R=4 masonry/roof/window budget reduces implausibly high whole-room leakage. |
| Household / bedroom | 2.5 -> 4 | 2.6 -> 3.5 | 812.5 -> 1093.75 | 20 m2 bedroom: 175 W/m2 is a moderate tropical allowance; exposed roof/older glazing/leakage justify a conservative UA=250 W/K rather than assuming a highly insulated bedroom. |
| Apartment / main | 2.5 -> 4 | 3.5 -> 7 | 1093.75 -> 2187.5 | 35 m2 combined living space: 200 W/m2 allows sunny glazing and ordinary insulation; R=4 reduces the earlier high envelope load without inventing a sealed modern apartment. |
| School / classroom A | 1.5 -> 3 | 7 -> 14.5 | 2333.333333 -> 4833.333333 | 90 m2, roughly 25 seated occupants: 161 W/m2 is plausible installed capacity for a dense warm-climate room; roof/window/background-leakage budget gives UA about 334 W/K. |
| School / classroom B | 1.5 -> 3 | 7 -> 14.5 | 2333.333333 -> 4833.333333 | Same 90 m2 classroom construction and density as A; identical values preserve the explicit symmetric archetype. |
| School / office | 2 -> 4 | 3.5 -> 10 | 1093.75 -> 3125 | 40 m2 administrative room with computers/network and sunny exposure: 250 W/m2 is a conservative high installed rating, not an efficient steady-load recommendation; R=4 follows the office envelope category. |
| Clinic / waiting | 1.8 -> 4 | 5 -> 11 | 1562.5 -> 3437.5 | 60 m2 waiting room: 183 W/m2 allows people and solar gains; ordinary masonry, shaded windows and improved roof/leakage estimate support R=4. |
| Clinic / treatment | 2.2 -> 4 | 3.5 -> 9.5 | 1093.75 -> 2968.75 | 45 m2 treatment suite: 211 W/m2 provides installed headroom for the lower 24 C target and medical electrical heat; R=4 represents the same ordinary envelope, not clinical ventilation certification. |
| Clinic / dispensary | 2.5 -> 4 | 2.6 -> 7.5 | 812.5 -> 2343.75 | 35 m2 dispensary: 214 W/m2 is a high allowance for a lower 24 C setpoint and long opening hours; ordinary shaded glazing/roof insulation support lower UA than the earlier 400 W/K. |
| Small Office / workspace | 2 -> 4 | 5 -> 10.5 | 1562.5 -> 3281.25 | 55 m2 office: 191 W/m2 allows computers, people and sunny exposure; R=4 is a conservative moderate-insulation/background-leakage envelope estimate. |
| Small Office / shop | 1.8 -> 4 | 3.5 -> 10.5 | 1093.75 -> 3281.25 | 50 m2 shop: 210 W/m2 allows frontage and door-opening headroom; R=4 is a closed-room average and does not model every door-opening event. |
| Community Hall / hall | 1.2 -> 2 | 14 -> 20 | 4666.666667 -> 6666.666667 | 150 m2 hall: 133 W/m2 covers an intermittently occupied masonry hall with shaded windows; its larger roof/exposure warrants UA about 500 W/K rather than using a small-room R=4. |

The larger class/hall AC entries represent aggregate zone equipment capacity in the simplified existing group, not a claim that every value is a domestic wall split product. No unit count was changed. A real installation would split the duty across suitable equipment, circuits and outdoor units. The existing single PV/battery hybrid inverter limits renewable/storage AC output; grid bypass serves remaining load, so installed AC electrical ratings may exceed inverter output. No hidden inverter upgrade was applied.

### Representative geometry and solar assumptions (editable documentation estimates)

| Zone | Floor area m2 (representative dimensions) | Ceiling m | Glazing m2 | Effective solar-gain area m2 (unchanged) | New installed W/m2 |
| --- | --- | ---: | ---: | ---: | ---: |
| Household living | 40 (8 x 5 m) | 3 | 6 | 1.5 | 212.5 |
| Household bedroom | 20 (5 x 4 m) | 3 | 4 | 0.8 | 175.0 |
| Apartment main | 35 (7 x 5 m) | 3 | 4 | 1.0 | 200.0 |
| Classroom A | 90 (10 x 9 m) | 3.3 | 12 | 2.0 | 161.1 |
| Classroom B | 90 (10 x 9 m) | 3.3 | 12 | 2.0 | 161.1 |
| School office | 40 (8 x 5 m) | 3 | 4 | 1.0 | 250.0 |
| Clinic waiting | 60 (10 x 6 m) | 3 | 6 | 1.5 | 183.3 |
| Clinic treatment | 45 (9 x 5 m) | 3 | 4 | 0.8 | 211.1 |
| Clinic dispensary | 35 (7 x 5 m) | 3 | 2 | 0.5 | 214.3 |
| Workspace | 55 (11 x 5 m) | 3 | 6 | 1.5 | 190.9 |
| Shop front | 50 (10 x 5 m) | 3 | 6 | 1.2 | 210.0 |
| Main hall | 150 (15 x 10 m) | 4 | 12 | 3.0 | 133.3 |

For solar plausibility only, `A_effective = glazing_area * solar_transmittance * shading_factor`. For example glazing transmittance 0.5 and shading 0.5 gives 1.5 m2 effective from 6 m2 glazing; classroom shading about 1/3 gives 2 m2 effective from 12 m2. Orientation and shading are still folded into the existing effective area, not a dynamic facade model. No solar-gain parameter changed. Thermal mass per assumed floor area remains approximately 53-125 Wh/(m2 K), representing an effective masonry/furniture mass, not indoor air alone. Large stored wall heat explains slow evening pull-down despite a larger compressor.

### Target misses, unusual results and separate pre-start experiment

The previous M4 capacity proposals were calculated from the **old**, leakier envelope, with 15% steady-load headroom. Applying those capacities **and** improved R jointly (as now approved) is not a re-sizing calculation for the new envelope. Nameplate capacity can be plausible under a conservative hot-climate/height/occupancy screen yet oversized for this model's new sensible steady load. We disclose that difference instead of claiming these values are optimal or adjusting them to force 85-95% comfort. Particularly for school/clinic, 100% interval-end dry-bulb comfort is not 100% human comfort: latent load, humidity, ventilation and short-cycle losses are absent from the existing M3 model. Those limitations are unchanged.

On the fixed reference day, household is 75% and apartment 81.25%: no-cooling daytime gaps leave the household living/bedroom at 32.708/33.492 C and apartment at 32.054 C when evening occupancy starts. Unchanged thermal mass limits recovery. School and clinic reach 100%: morning-start temperatures are milder and larger equipment can recover before the first occupied endpoint exceeds the band. Small office is 98.684211%, with one shop interval ending at 27.300049 C versus a 27 C ceiling. Hall is 89.285714%, with three startup-affected occupied intervals. These are computed outcomes, not acceptance values inserted in the engine. The report computes and exposes below/within/above target labels from actual comfort scores.

The full report's 24 costs are now positive. In particular, school solar+battery imports 3.545974 kWh and costs a simulated 159.568831 PKR, rather than the original zero bill. Serving previously unmet cooling increases electrical energy even though envelope heat transfer is lower. School, clinic and office still reach 100% PV self-consumption because all potential PV is used directly or charged, with zero curtailment; they also import grid energy. Self-consumption is not solar autonomy. For example school uses 58.348119 kWh PV (45.954187 direct plus 12.393932 charging input) while serving 60.184201 kWh loads, paying for grid imports/storage losses and ending with 10.495949 kWh stored versus 10 initial. No unaccounted refill, free energy or stored-energy revenue is introduced.

**EXPERIMENT_ONLY_PRESTART** remains separately labelled, not implemented in baseline and not run in this report: preferred-setpoint cooling 60 minutes before occupancy (90 minutes for classrooms/hall). It is an optional comparison experiment only. No pre-start, lower pre-cooling target, new occupancy, changed comfort formula, altered capacity cap or artificially degraded control was added to produce a target score. M5 remains unstarted.


## M5 rule engine policy and fairness

Authorization: implement blueprint section 5 using the same physical models, appliance scheduler, initial conditions, terminal SOC and costs as baseline. The user explicitly requires honest reporting of any cost non-win, no preset-specific tuning, and no worse occupied comfort than baseline. Where baseline comfort is below 95%, rules should improve it. All M4b presets stand unchanged. No M6 solver or objective evaluator is implemented here.

### Shared simulation and unchanged baseline

`engine/simulation.py` owns the chronological physical/accounting loop. `simulate_baseline` is now a thin wrapper around that loop with the original naive controls. `simulate_rules` supplies only targets and storage decisions. Both call the same `simulate_zone_step`, exact RC/AC model, split-efficiency battery transitions, single-inverter router, shared job scheduler, interval audit and `compute_metrics`. The M4b baseline report remains identical after extraction; existing tests compare its full generated output. Site inputs, appliance settings, tariff, units, weather and comfort formulas have not changed.

The rules use a fresh baseline on the **same** scenario, weather, load settings and metrics settings as their comfort reference, and pass its immutable canonical appliance schedule into the shared simulator. A supplied schedule must still match the same rule scheduler exactly. No extra jobs, shifted starts, fractional runs or critical-pump deferrals are introduced. Blueprint surplus jobs execute at their already-shared scheduled times; deterministic scheduling takes precedence over strategy-specific opportunistic starts under the user's approved scheduler amendment. Battery capacity zero produces no storage decisions and null cycles, not invented battery benefits.

### Five editable parameter presets and why they differ

Every numeric value here is an **editable demo-policy estimate**, stored with results in `rule_metadata.parameters`. It is not a calibrated optimal parameter or a preset-specific branch. `parameters.mode` must match `scenario.mode`. All sites and assets use the same mode logic. Weight defaults are serialized for the later M6 objective `cost + lambda*unmet_degree_hours + mu*maximum_grid_kW + wear_multiplier*battery_wear_cost`; M5 uses explicit rule controls and does not search candidate plans by objective or cost. Electricity cost coefficient remains one.

| Mode | Pre-peak hours | Lower setpoint C | Peak relaxation C | Occupied preferred offset C | Peak SOC fraction | Night SOC fraction | Weak-PV ratio | Extra grid reserve fraction | Fan peak duty | Lambda PKR/degree-hour | Mu PKR/kW | Wear multiplier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cost Saver | 2 | 1 | 1.9 | 0 | 0.9 | 0.55 | 0.6 | 0 | 0.5 | 100 | 20 | 1 |
| Balanced | 3 | 1.5 | 1 | 0 | 0.9 | 0.65 | 0.8 | 0 | 0.75 | 500 | 50 | 1 |
| Comfort First | 4 | 2 | 0 | -0.5 | 1 | 0.8 | 1 | 0 | 1 | 5000 | 10 | 0.5 |
| Eco | 4 | 2 | 1.5 | 0 | 1 | 0.5 | 0.5 | 0 | 0.5 | 500 | 100 | 1 |
| Outage Ready | 2 | 1 | 0.5 | 0 | 1 | 0.9 | 1.2 | 0.6 | 1 | 1000 | 50 | 1 |

One-line justifications for **all parameter defaults**:

- Pre-peak duration 2/3/4 h and lowering 1/1.5/2 C span the blueprint's suggested preparation window and depth: short/modest for cost, middle for balance, deeper for comfort/solar storage.
- Peak relaxation 1.9/1/0/1.5/0.5 C trades temperature preference within the band for peak demand; Comfort First does not relax, and Outage Ready stays closer to preferred. Values are always clipped to the configured band.
- Occupied preferred offset zero retains the user's preference; Comfort First -0.5 C is a visible additional cooling preference, with the same comfort guard and band clipping.
- Peak SOC targets 90%/100% leave high forecast peak coverage; Comfort First, Eco and Outage Ready allow full storage. They are capped by physical maximum SOC and are aspirations, not a free energy allocation.
- Night targets 55/65/80/50/90% distinguish minimal refill, balance, comfort provision, restrained grid use, and outage inventory. All are accounted inside the day; final surplus storage receives no cost credit.
- Weak-PV ratios 0.6/0.8/1/0.5/1.2 compare forecast PV to load over the next 24 elapsed hours; more conservative modes classify weakness sooner. These thresholds are estimates, not probabilities.
- Extra grid reserve zero adds no floor above the configured battery reserve; Outage Ready 60% deliberately retains more energy on-grid. During outages the physical minimum remains accessible.
- Fan duty 50/75/100% permits limited cycling only for non-critical fans after thermal demand coasts off; Comfort First and Outage Ready keep fans on. Computer/server/medical/critical loads are never arbitrarily cycled for savings.
- Lambda 100/500/5000/500/1000 gives future discomfort progressively greater weight; mu 20/50/10/100/50 emphasizes peak reduction differently; wear multiplier 1 is neutral, with Comfort First 0.5 accepting more cycling. These are declared objective estimates for M6, not a claim of M5 objective minimization.
- All modes use `comfort_margin_c=0.1` C: an actual control headroom below the ceiling for forecasts. This changes setpoint decisions, **not** the scoring formula or a hidden comfort tolerance. The margin is capped at the band minimum for a narrow band.
- Every mode defaults to editable `night_window={start_minute:1320,end_minute:360}` (22:00 through 05:59 local), stored in the parameter snapshot; justification: it matches the example night tariff and uses the shared midnight-crossing TimeWindow contract. Cheapness still comes from dated tariff samples, never an assumed price by clock. A user tariff can put its cheapest period elsewhere; only needed feasibility charging overrides the price test.
- Optional preparation serves an occupied peak interval or the first quarter-hour immediately after that peak block; it does not cool a room that closes before peak merely because it is occupied now. This avoids pointless stored cold after closing and is the same rule for every site.

The editable boolean `allow_grid_arbitrage` defaults to false for Eco and true for all other modes; justification: Eco prioritizes renewable use while the other modes may exploit an economic price spread. Eco therefore avoids discretionary grid price arbitrage; it may still import for load, comfort, outage safety, weak-night targets and terminal SOC. Its mode emphasizes renewable capture with a long/deep pre-cooling window and no extra on-grid reserve. The shared constant grid-emission estimate cannot support claims about hourly marginal carbon; an Eco label does not guarantee minimum carbon in every scenario. Outage Ready can cost more and finish with more stored energy; neither extra inventory nor a mode label is treated as savings.

### Forecast construction and thermal comfort guard equations

Dispatch remains 96 intervals with a 192-interval weather input. Forecasts use actual local occupancy, duty profiles and outage availability for both days. Tomorrow's appliance runs are computed by the same deterministic scheduler for forecast demand only; tomorrow's starts are not added to today's schedule. TimeWindow outage inputs repeat by local clock in the forecast helper, matching their existing daily-window semantics. No real API is contacted by these pure engine calls or tests.

For preferred-load forecasts, advance all 192 intervals with the shared RC/AC step from the preferred initial state, occupied preferred targets and zero AC availability during outages. Non-AC loads use the same profiles/heat fractions; outage demand includes critical loads only. Add predicted appliance heat, background and occupied heat, and explicit solar gains. These are forecasts, not a substitute for the actual dispatched state; actual states are always advanced separately by the common simulator. Known critical shortages can invalidate a result rather than silently assume service.

For each zone form a backward upper-temperature reachability bound from the exact M3 equation. Let `a=exp(-dt/(R*C))`, `g=1-a`, `F_t=T_out[t]+R*(Q_internal[t]+Q_solar[t]-Q_available_cooling[t])`. `Q_available_cooling` is installed capacity times count and the AC duty/availability profile, even in empty rooms because rules may prepare them; it is zero during an outage. With `U[192]=+infinity`, walk backward:

```text
H = max(T_min, T_max - comfort_margin_c)
L_end[t] = min(U[t+1], H if occupied[t] else +infinity)
U[t] = (L_end[t] - g*F_t) / a
```

Store the occupied endpoint limit in the corresponding bound. For floating-point `a=0`, the endpoint no longer depends on initial state: the start bound is +infinity when `F_t <= L_end[t]`, otherwise -infinity (unreachable). This avoids division by zero without relaxing the capacity or temperature model. Bounds may be unreachable; comfort stays soft, and actual unmet degree-hours remain visible.

For the actual current state/gains calculate the AC-off endpoint `T_free`. The default target is preferred plus the mode's occupied offset, clipped at minimum, or disabled in empty rooms. During occupied peak intervals use `min(T_max-margin, preferred+relaxation)`, also clipped at minimum. If `T_free > U[t+1]`, lower the active target to `clip(U[t+1], T_min, T_max)` (or activate it if empty). This COMFORT_OVERRIDE starts as early as physically needed by the forecast, even if economic-only pre-cooling is ineligible or costly. It is not the separate baseline pre-start experiment; baseline control remains unchanged. Where capacity cannot recover, the shared model reports the real temperature/slack.

Optional economic pre-cooling runs only 2-4 h before a dated peak block when that zone will be occupied during the peak or first post-peak interval. The battery must already reach its mode peak-SOC target (or be absent), and forecast surplus PV or **unprotected** battery discharge capacity must be available. The desired target is `max(T_min, preferred - delta)`. Available incremental electrical budget is `max(0, min(inverter_limit, PV + allowed_battery_discharge) - forecast_preferred_load)`, shared across zones in site input order for this interval. Allowed discharge respects reserve, protected peak/outage energy and terminal reachability. Previously protected battery kWh cannot be labelled as optional pre-cooling supply.

Use the real AC step to compare optional and normal electrical power at candidate targets. Eighteen deterministic bisection iterations select a partial lower target whose extra electrical power fits the remaining budget. For a previously disabled room, even the band-maximum target must fit, otherwise optional pre-cooling is skipped. The branch uses no cost comparison or preset identifier. Comfort preparation can still override this optional budget and import grid power; all actual flow/cost is counted. PRECOOL_ON_SOLAR/PRECOOL_ON_BATTERY means the resource-eligible target actually requests positive cooling, not an invented energy saving.

After the complete physical simulation, compare each zone's occupied violation count and degree-hours with its baseline reference. If either worsens, rerun the whole day for that zone with baseline preferred/disabled thermal controls and no fan cycling; retain the rule battery policy and recompute **all** physical flows/costs from the start. This BASELINE_COMFORT_GUARD is a comfort constraint, not a cost-based fallback or stitched output. It is recorded in metadata and interval explanations. Scoring has no tolerance; degree-hour dominance alone allows `1e-9 C*h` summation roundoff, while violation-count dominance is exact. If physical service differences still prevent dominance, record COMFORT_COMPARISON_INFEASIBLE and disallow savings comparison. Infeasible reference service is never presented as an attainable hard comfort guarantee. Cold-day tests exercise the guard where no heating exists.

### Forecast battery targets, cheap charging and outage priority

All powers, split efficiencies, reserve accessibility, single-inverter AC/DC boundary, no-opposing-flow requirements and the accounted `1e-8 kWh` terminal margin remain M4 formulas. `route_energy` is the same router for both strategies. Policies pass only protected floors and accounted charging targets. Surplus PV charges toward physical maximum; the mode peak target is the threshold for discretionary pre-cooling, not permission to discard usable PV above that target. Existing inverter/charge bounds and explicit curtailment/export still apply.

Let `E_res = min(E_max, max(E_min, configured_reserve, capacity*mode_grid_reserve))`. Look for the next remaining peak block within today's 96 steps. From the preferred-load forecast compute `E_peak_need = dt/eta_d * sum_peak max(load_forecast - PV,0)`. The peak target is `min(E_max,max(E_res,capacity*mode_peak_SOC))`; before the peak protect `min(peak_target,E_res+E_peak_need)`, and during/after peak release to `E_res`. Known outage requirements can raise this floor. This is a demand forecast, not a guarantee that a greedy policy is globally cost-optimal.

For the next known contiguous outage, compute `E_outage_need = dt/eta_d * sum max(critical_forecast - min(PV,inverter_limit),0)`. Target up to `E_max` at `E_min+need+1e-8`; when the outage ends at the plan boundary, use `E_initial+need+1e-8` so mandatory outage service need not consume the terminal inventory. Subtract maximum possible stored grid charging in grid-available intervals before that outage to obtain the required **current** readiness floor. This need can force charging even at an expensive price. It never authorizes a physical bound violation. During outages discharge can use the configured reserve down to physical minimum; only critical loads operate. Impossible power/energy requirements remain explicit infeasibility.

At every grid-available interval, the common minimum-end floor remains `max(E_min, E_initial - future_grid_slots*max_possible_stored_grid_charge_per_slot) + accounted_margin`, capped at maximum as in M4. The rule grid charging target also includes the current outage-readiness floor. This ensures restoration within the horizon; no result wins by net battery depletion.

Discretionary cheap-grid charging is allowed only if the current tariff equals the minimum among **remaining grid-available** prices in today's plan within `1e-9 currency/kWh`. This price equality tolerance is not a comfort/objective tolerance. For pre-peak arbitrage (all modes except Eco), require `price_now/round_trip_efficiency + wear_price*(1+1/round_trip_efficiency) < maximum_forecast_peak_price`. Deduct predicted storable PV surplus before that peak from the protected energy target before requesting grid energy. Actual charging remains power/energy/inverter limited; necessary terminal/outage charging can override price.

During cheap night slots, sum forecast potential PV and preferred load over the next 96 elapsed intervals, using up to the full 192-window input. If `PV_ahead < weak_solar_ratio*load_ahead`, raise the target to at least `capacity*night_SOC`. Outage Ready also requests its night target to maintain preparedness. Targets are clipped to physical maximum. This makes a cloudy following day visible at 22:00; tests keep today's weather identical and vary only tomorrow's solar to prove the branch. Higher future inventory is billed and not credited against today's cost.

The single hybrid AC port cannot rectify and invert simultaneously. As in M4, any forced grid charge that coincides with PV-to-load is resolved by diverting PV into storage and replacing that load supply with grid power. `grid_charging_equivalent_kw` records the pre-diversion accounted charging request internally, so explanations do not falsely claim cheap grid charging merely because **solar alone** increased SOC. Final interval fields retain only physical allocations; every imported kWh is counted once.

### Normal-load cycling, explanations and numerical rules

Critical loads are never intentionally shed. Complete shiftable runs are identical and uninterrupted. During outages shed shiftable, thermal, then normal classes and serve critical demand within hard bounds, as in M4. At peak, optional cycling affects **only non-critical ceiling fans** when that zone's predicted free endpoint is within its relaxed setpoint and reachable comfort bound, no active shared appliance job exists, and temperature is not below the band. Thus it follows thermal coasting rather than impairing required cooling or run completion. The deterministic switch is on when `interval_index % 4 < round(fan_duty*4)`, otherwise off. The illustrative defaults are exact quarter-hour duty fractions; other edits are rounded to quarter-hour counts. Actual requested/served fan kW, heat and shedding IDs remain visible. Fan air movement has no perceived-comfort benefit in the existing temperature-only model; the report discloses that limitation instead of claiming equivalent real-life sensation.

Every interval has a primary reason chosen by safety/comfort priority, concurrent action codes and an explanation of actual served kW, grid import, starting/ending kWh and critical shortfall. Primary priority begins with critical infeasibility, outage-only operation, baseline comfort guard, comfort override, required terminal restoration and cheap charging, then resource pre-cooling/peak actions. Common flow codes use actual positive flows. An outage does not get a false discretionary fan-cycle explanation. Explanations/metadata distinguish a target, actual charge/discharge, capacity limitation and infeasibility. Tests reject empty/unknown codes and assert explanations across all 120 reference comparisons.

New computational constants are editable implementation conventions: 192 forecast/96 dispatch slots and 0.25 h remain fixed specification constraints; 18 optional-target bisection iterations give deterministic control precision without changing physical dynamics; the fan phase is a four-step hour; physical/audit tolerances and comfort scoring remain M4/M3 values. Mode controls and weights are explicit validated snapshots. No hard-coded cost, savings, temperature trace, score or preset-specific rule exists.

### Computed evidence and honest acceptance status

[The full M5 report](M5_RULES_REPORT.md) computes all 120 preset/asset/mode comparisons, showing baseline/rule cost, simulated savings, comfort, unmet degree-hours, peak-hour grid kWh and battery cycles. The first full table is Balanced; subsequent tables cover Cost Saver, Comfort First, Eco and Outage Ready. It also lists every non-win and differences in served load, grid imports and ending stored energy. Savings remain labelled simulated, can be negative, and are null for infeasible or zero/nonpositive reference bills under the shared M4 calculation.

All 120 reference runs preserve or improve baseline comfort; the below-95% household, apartment and hall improve to 100% endpoint temperature comfort. The original blueprint household cost-win acceptance is **not met**: Balanced household solar+battery costs 907.066296 versus baseline 662.229871 PKR (simulated savings -36.971516%), while comfort improves 75% to 100% and unmet degree-hours 16.712120 to zero. The rule supplies about 8.085 additional kWh of real load/cooling service and imports about 7.412 additional kWh. The user explicitly allows honest reporting of cost failures; this is not marked as a passing original cost target and no presets or policy parameters were fitted to manufacture a win.

Balanced has 16 cost wins, 2 ties and 6 cost increases among 24 cases. Household costs more in all four configurations because supplying missing comfort is not free. School grid-only and solar-only tie: little occupied evening cooling is available to shift. School storage costs rise under weak-following-day inventory targets and storage losses; its solar+battery ending inventory is about 1.667 kWh above baseline and receives no artificial credit. All other Balanced reference cases lower cost with equal or better comfort. Other modes differ without changing appliance jobs or the baseline: strict cost wins are 17/24 Cost Saver, 4/24 Comfort First, 17/24 Eco and 11/24 Outage Ready. The report computes these counts; they are not acceptance outputs returned by the engine.

For the reference household solar+battery, simulated rule costs by mode are 859.684526 (Cost Saver), 907.066296 (Balanced), 1207.047106 (Comfort First), 834.517147 (Eco) and 1295.813922 (Outage Ready) PKR. All show 100% temperature comfort; peak-grid energy and cycling/inventory differ and remain visible. Comfort First and Outage Ready may finish above starting SOC due to their declared night/reserve settings. A local warm-process timing observation on this Windows/Python 3.11 environment was about 0.216-0.248 seconds per reference mode plan including its baseline and forecast; this is limited local evidence, not a general laptop guarantee or a solver benchmark.

No baseline cost/physics change, M4b retuning, new LP, API/UI route, financial claim or optimization result is included. Impossible outage and cold/no-heating cases still expose real limitations. The next module requires explicit `Proceed to M6?` approval after this checkpoint.


## M5b fair cost comparison

The user explicitly authorized this separate checkpoint: symmetric terminal treatment, a labelled comfort-matched reference, controlled Eco/Cost Saver investigation, a generic fix for harmful arbitrage, and all 120 comparisons. This section supersedes M4/M5 statements that comparison savings use gross bills only or give no surplus credit. Historical results remain in `b2d53a8`; the original occupancy-only controller and M4b presets remain unchanged. No M6 work is included.

### Terminal inventory: chosen value, formulas and editable defaults

Choose an explicit stock credit instead of forcing every mode to discard desired ending inventory. O (occupancy-only baseline), C (separate pre-start reference) and all five rule modes use identical `MetricsSettings` and accounting. Hard ending SOC >= initial remains; financial credit never excuses a deficit beyond the existing physical audit tolerance.

New defaults are **editable estimates**, saved with results: `terminal_soc_tolerance_kwh=1e-6` ignores only tiny accounted roundoff; `terminal_value_multiplier=1.0` applies the full conservative value unless discounted; `terminal_value_per_stored_kwh_override=None` derives a scenario price instead of inventing a market value. A supplied override is nonnegative currency per stored kWh. Multiplier is in [0,1]. These are accounting estimates, not measured utility promises.

```text
E0 = capacity * initial_SOC_percent / 100
S = max(0, E_end - E0); if S <= terminal_soc_tolerance_kwh: S = 0
p_low = minimum import price among today's dated OFF_PEAK intervals
        (fallback: minimum dated import price if no OFF_PEAK label exists)
v = override if provided, otherwise p_low * eta_discharge
v *= terminal_value_multiplier
terminal_energy_credit = S * v
gross_bill = import_cost - export_credit + prorated_demand_cost
comparison_cost = gross_bill - terminal_energy_credit
savings_vs_reference_pct = 100 * (reference.comparison_cost - rule.comparison_cost)
                          / reference.comparison_cost
```

Absent storage has zero surplus/value/credit. The 1e-6 kWh threshold does not relax the existing 1e-8 kWh terminal-feasibility audit; it suppresses only numerical credit. M4's 1e-8 kWh reachability margin is still physically charged/billed. No stored energy is added or removed by valuation.

At default 35 PKR/AC-kWh and round-trip efficiency 0.9, a stored kWh is worth `35*sqrt(0.9)=33.203915 PKR`. Its replacement cost would be `35/eta_charge`; the chosen value/replacement ratio is `eta_charge*eta_discharge=0.9`. Thus the credit is round-trip-discounted relative to replacement cost while respecting the **stored** kWh boundary. Multiplying a stored kWh by round-trip efficiency again would double-count the boundary adjustment. PV- and grid-sourced stored energy are valued identically.

This is **unrealized inventory value**, not export revenue or cash bill reduction. Keep actual gross bills/import/export/demand components visible. KPI fields save surplus, unit value and credit; `comparison_cost` is a derived property, reproducible after JSON roundtrip from those components. Adjusted cost can be negative: do not clamp it into a false positive bill. Percentage savings are N/A for nonpositive adjusted reference costs, mismatched/infeasible comparisons as applicable; negative valid savings remain negative. The same treatment is required for future optimizer comparisons, without implementing M6 now.

### Separate comfort reference: fixed six-hour preferred-setpoint pre-start

O is exactly the original occupancy-only naive controller and battery behavior. C is a separate `baseline_prestart` strategy. If O already comfort-matches R under the per-zone check below, C uses `reference_prestart_minutes=0`; this avoids burdening an already comfortable naive operator with unnecessary cooling. Otherwise C uses `reference_prestart_minutes=360`. This decision uses comfort only, never cost. The 360-minute lead is one **editable estimate** shared across all zones/sites/assets/modes that need preparation. Reason: unchanged M4b effective masonry time constants are about 10-16 hours, so the earlier 60-90-minute example can be too short after long warm vacancies. Six hours is a clearly labelled commissioning example, not an optimized lead or a real building recommendation. It was not selected by cost or adjusted to individual presets.

C enables the preferred-setpoint thermostat during occupancy and up to six hours beforehand. It never lowers preferred temperature, raises peak setpoints, cycles fans, or performs smart charging. There is no tariff/weather/solar awareness. Battery routing is exactly O's surplus-charge/load-discharge/costed naive restoration. Initial temperature/SOC, actual occupancy gains and comfort masks, appliance jobs, critical-only outage behavior, safety limits and all cost/credit formulas are shared. Pre-start does not pretend people/fans/lights are present. Mode tags do not change C's controls.

At interval i, enable C if any occupied sample exists from i through `min(i+lead_minutes/15,95)`, inclusive. Do not pre-start solely for tomorrow's occupancy outside today's scored horizon or invent unbilled negative-time preparation. Lead must be an integer multiple of 15 minutes in [0,1440]. A zero lead reproduces every original physical interval and gross bill, apart from reference/reason labels; this is tested.

Before reporting savings **versus comfort-matched C**, require identical scenario, weather, jobs, load/metrics settings and physical eligibility. Per zone require equal occupied sample count, equal violating sample count, and degree-hours equal within 1e-9 C*h summation roundoff. Scoring itself has no epsilon or clipping. If an adverse capacity/outage/cold-no-heating case does not match, show real comfort and N/A matched savings. Matching these occupied band metrics does not mean identical temperatures or identical cooler-temperature preferences.

All 120 warm reference cases match C and R at 100% occupied band comfort and zero degree-hours. O's physical comfort stays unchanged. Both report commands now show savings versus O and C; the baseline report retains its gross-bill diagnostic and appends Balanced fairness/bill/credit tables. The full rule report gives every mode, loss, inventory component and arbitrage check.

### Eco versus Cost Saver and the real arbitrage defect

For household solar+battery, holding all Cost Saver controls fixed gives raw adjusted costs 859.684526 PKR with arbitrage either enabled or disabled; physical KPIs and charging are identical. Eco is 834.517147 PKR, cheaper by 25.167379, with no terminal credit in either case. Eco's other declared controls (longer/deeper pre-cooling and different relaxation/storage settings) use about 0.820313 more PV kWh, reduce grid imports about 0.425755 kWh and peak imports about 0.476135 kWh. The flag therefore does **not** explain this gap. Tests reproduce the matched-control ablation; no preset-specific rule is added.

The broader controlled check found harmful optional arbitrage in Cost Saver: clinic battery-only enabled/disabled adjusted costs 2643.017956 / 2636.906090 PKR, clinic solar+battery 918.754714 / 912.868889, plus a smaller office battery-only loss. The old local price-spread estimate could overfill against preferred-load forecasts when actual relaxed demand or later PV made the energy less useful. Charging losses remain real even after symmetric stock credit. This is a marginal-profit assumption defect, not evidence that all grid charging is harmful.

### Generic marginal-arbitrage guard and audit metadata

Retain existing physical/comfort priorities, cheap-slot and round-trip/wear screens. If the mode requests arbitrage, run two deterministic forecast rollouts through the **same** rule/physics/baseline-comfort-guard pipeline, changing only `allow_grid_arbitrage`. The disabled branch still performs necessary restoration, outage readiness and weak-night-target charging; it is neither O nor C. Initial state, jobs, weather, mode settings and valuation are identical.

If disabled is feasible, reject enabled when enabled is infeasible, worsens per-zone violation counts/degree-hours, or its adjusted comparison cost exceeds disabled by more than `1e-8` currency units absolute. Ties retain the requested flag. If disabled is infeasible but enabled is feasible retain enabled; if both fail, retain an explicit diagnostic with no savings claim. This checks one optional marginal action, not a cost-winning plan against a baseline. It supersedes M5's earlier no-branch-cost-evaluation statement under the user's explicit request to fix harmful arbitrage; it is a narrow binary profitability guard, not an LP or broader optimizer.

Metadata saves requested `parameters`, actual `effective_allow_grid_arbitrage`, raw enabled/disabled comparison costs and `arbitrage_rejected`. Rejections carry ARBITRAGE_REJECTED plus a first-interval explanation. Only the wholly simulated selected trajectory is reported; no interval/cost stitching, fake KPIs, preset lookup or baseline cost substitution occurs. Existing comfort dominance remains active in both rollouts. The original declared mode parameter values are unchanged.

### Recomputed outcomes and remaining limits

[M5_RULES_REPORT.md](M5_RULES_REPORT.md) contains all 120 O/C/R comparisons, both savings columns, comfort/DH, peak kWh, cycles, actual gross bills, stock credits, final energy, raw arbitrage checks and every remaining C loss with exact accounting-component deltas and reasons. Wins versus O/C are: Balanced 17/15; Cost Saver 17/16; Comfort First 8/9; Eco 17/18; Outage Ready 15/14, each out of 24. There are still **40 losses versus C**, with no unmatched reference in this fixed warm dataset. Counts are computed, not inserted in engine output.

Balanced's C losses are household solar-only and solar+battery; apartment solar-only; school solar+battery; office solar-only; hall solar-only and solar+battery. Earlier fixed pre-start can capture PV better: Rules can consume **less** total electricity yet import **more** grid kWh because of timing. Cooler preferences and high reserves explain further mode losses, while extra inventory has already been credited. Detailed component reconciliation is `delta import - delta export + delta demand - delta stock_credit = delta adjusted cost`. Every mode/configuration loss is listed rather than claiming the fairness fix makes Rules optimal.

For household solar+battery, O/C adjusted costs are 662.23/701.66 PKR. R is 859.68 Cost Saver, 907.07 Balanced, 1117.66 Comfort First, 834.52 Eco and 1173.85 Outage Ready. Comfort First and Outage Ready keep their actual larger bills and receive the same conservative stock treatment as both baselines. Negative comfort-matched savings remain visible.

M4b inputs and O dispatch are untouched. There is no free SOC refill, export-income assumption, job rescheduling, skipped test or M6 implementation. All figures are simulated and depend on the explicitly labelled controller and inventory-value estimate.

M5b verification (2026-12-16): all 438 backend tests and 6 frontend tests pass, with real HTTP blocked. Ruff/format, mypy, TypeScript, ESLint/Prettier and the production build pass. Both offline reports are regenerated and checked against simulation output. The original baseline, M4b inputs and blueprint are unchanged; M6 remains unstarted.


## M5c solar-aware pre-cooling

The user explicitly authorized this separate correction before M6: diagnose missed solar by interval, introduce general solar-aware control, preserve full reference comfort, meet a 2% inventory-adjusted cost ceiling against C for Cost Saver/Balanced/Eco solar cases, and protect every previous winner within 1%. This section supersedes M5's peak-only/full-SOC restriction for optional solar cooling and its peak hold without forecast replenishment. No preset, appliance, thermal parameter, occupancy, tariff, baseline/reference controller, scheduler, physical equation or inventory valuation is changed. M5b historical outcomes remain in commit `0e651e4`; the current reports are regenerated.

### Editable control estimates and exact solar window

New `RuleParameters` defaults apply to all five modes and are stored with each result:

| Field | Default | One-line justification; all are editable estimates |
| --- | --- | --- |
| `solar_aware_precooling` | `True` | Capture useful forecast PV outside a fixed evening window instead of curtailing it. |
| `solar_recharge_aware_reserve` | `True` | Later forecast PV can replenish optional peak inventory before it is needed. |
| `solar_cold_retention` | `0.5` | A thermal half-life gives a physical preparation window shared across buildings, rather than fitting hours to a preset. Valid strictly between 0 and 1. |

For zone z, `tau_z = R_z*C_z` hours. The solar lead is `h_z = min(24, -tau_z*ln(solar_cold_retention))`. The 24-hour cap is the already approved plan horizon, not a tuned lead. Let j be the next occupied interval in `[t+1,95]`. A solar opportunity exists when enabled, grid is on, `PV[t] > preferred_load_forecast[t]`, j exists, and `(j-t)*0.25 <= h_z`. It can operate during occupancy to store cold for a later occupied sample; it never prepares an unscored tomorrow. There is no opportunity without forecast PV surplus or useful future occupancy. Existing baseline comfort-guard zones and outage service retain their higher priority.

A solar opportunity bypasses the old 2-4-hour peak-only window and full-SOC gate. The old mode-specific `precool_hours`, depth, setpoint relaxation, preference, fan duty, storage targets and objective weights are unchanged. Desired temperature remains `max(comfort.minimum, preferred - precool_delta_c)`. The existing fixed peak/battery opportunity remains available under its prior gates, including its occupied-peak requirement. The physical comfort guard can still request necessary grid cooling and cannot conceal capacity limitations.

The shared optional-power budget at interval t is `max(0, min(inverter_limit, PV[t] + eligible_discharge[t]) - preferred_load_forecast[t])`. When solar-aware cooling is enabled and a forecast solar surplus exists, `eligible_discharge=0`; otherwise it is the existing available discharge above the protected floor. Every zone consumes its incremental AC power from this same interval budget. The existing 18-step bisection chooses a partial target inside the comfort band, and the shared RC/AC simulator advances actual temperature. No per-zone copy of the full PV budget is created. The budget is a forecast estimate, not a guarantee of zero total grid import: other comfort requests, actual thermal states and normal loads are subsequently reconciled through the same physical dispatch, cost and marginal checks.

### Recharge-aware optional peak hold

Using the existing 48-hour preferred-load/solar forecast, for the next peak block starting at p within today:

```text
F_t = sum(i=t+1..p-1) min(battery.max_charge_kw, inverter_AC_limit,
                         max(0, PV_i - preferred_forecast_load_i)) * eta_charge * 0.25
H_old = min(peak_SOC_target_kWh, reserve_kWh + forecast_peak_deficit_kWh)
H_new = max(reserve_kWh, H_old - F_t)
protected_floor = max(H_new, configured/mode_reserve, outage_target,
                      terminal_reachability_floor)
```

Only the optional peak hold is reduced. Configured battery reserve, mode preparedness reserve, known-outage protection, inverter/power/efficiency limits and physical ending SOC remain unchanged. Charging is still real and billed; forecast replenishment does not add energy. F can overestimate future headroom after optional thermal control, which is why the combined-policy check below is necessary.

### General marginal checks and explanations

First compare a solar-cooling rollout against the same rules with only `solar_aware_precooling=False`, keeping the recharge setting, mode, jobs, forecasts, starting state, accounting and comfort guard identical. Keep the disabled branch if feasible and the enabled branch is infeasible, has worse per-zone occupied violation counts or degree-hours (existing 1e-9 C*h roundoff), or costs more by over 1e-8 currency units. Ties retain the requested setting. Then apply M5b's existing optional-arbitrage check to those coherent rule results.

Finally compare this combined solar/recharge policy against the same mode's rule controller with both new flags disabled. The latter retains its own M5b arbitrage and baseline-comfort guard; it is neither O nor C. Apply the same feasibility/comfort/cost test. This general compatibility check prevents harmful interactions, such as extra thermal storage consuming PV that was expected to refill the battery. Both flags are false in the nested call, so the check terminates after exactly one nested level. At most six policy rollouts precede any per-zone comfort reruns. No preset identifier, previous-result fixture, reference cost, savings target or desired acceptance count selects an engine result. Only a complete simulated trajectory is retained; no interval stitching or overwritten KPI occurs. Invalid scenarios remain diagnostic and ineligible for savings.

Requested parameters and effective solar/recharge/arbitrage flags, enabled/disabled projected comparison costs and rejection flags are saved in `RuleRunMetadata`. `SOLAR_THERMAL_WINDOW`, `FORECAST_SOLAR_RECHARGE`, `SOLAR_PRECOOL_REJECTED` and `SOLAR_POLICY_REJECTED` have plain-language explanations; any rejection also explains its projected costs at the first interval. All original interval/action reasons remain. The checks use the same gross bill less inventory credit as both references; extra stored energy does not create uncounted savings.

### Evidence and acceptance definitions

The historical JSON snapshots under `backend/tests/fixtures/m5b_*` were computed from all 120 M5b simulations before changing policy, with source commit/date/seed. They are regression/report evidence only, never controller inputs. The household trace includes all 96 intervals; it is not reconstructed from selected favorable examples. The M5b causal ablation tests explicitly disable both new options, preserving their historical arbitrage investigation without assuming that Eco must remain cheaper after a policy change.

[M5C_SOLAR_REPORT.md](M5C_SOLAR_REPORT.md) compares every old/new/reference household interval and all 36 required solar cases, and audits every prior winner. A previous winner means adjusted rule cost lower than either labelled reference by over 1e-8 currency units. The regression ceiling is `new_rule_cost <= previous_rule_cost*1.01 + 1e-8`. Solar acceptance is `rule_cost <= C_cost*1.02 + 1e-8`, strict per-zone comfort matching and 100% occupied band comfort. Wins/ties/losses use adjusted cost with absolute 1e-8 currency tolerance, separately against O and C. Percentage savings use the unchanged M5b formulas; no 2% loss is relabelled a win.

For Household/Both, at 11:00 M5b curtails 3.183 kW with full battery and no thermostat request. C has already started the living room; M5c is holding it at 23.5 C while charging from remaining solar. At 14:00 M5b curtails 2.458 kW and its living room reaches 30.58 C; M5c is at 23.5 C with zero curtailment. At 16:00 M5b imports 2.357 kW while M5c imports zero. The old deeper setpoint did not overcome a late start, a full-SOC gate, or the protected peak hold. New depth is unchanged; timing and coordination are corrected.

The reported conservative PV-to-unoccupied-AC allocation supplies non-AC and occupied AC first: `min(unoccupied_AC_kw, max(0, PV_to_load_kw - non_AC_kw - occupied_AC_kw))*0.25`, summed over intervals. This is an explicit shared-bus attribution convention, not a separate appliance meter. For this household before/after/C it is 3.519041/11.925130/9.504996 kWh; non-AC service is identical during these PV hours. All actual imports, curtailment, storage, grid charging and inventory credits remain separately visible.

Current simulated results: all 36/36 required solar cases meet the 2% ceiling at 100% comfort; all 86/86 previous wins meet the 1% regression ceiling. Balanced has no losses against C (22 wins, 2 ties), with Household/Both adjusted cost 568.48 versus C 701.66 PKR, and Hall/Both 206.70 versus C 590.64. Cost Saver and Eco also have 22 wins/2 ties/0 losses against C. Comfort First has 11/0/13; Outage Ready 20/1/3. All 120 rule/reference C cases remain 100% comfort with zero unmet degree-hours; all 16 remaining C losses belong to the exempt modes and remain in the full report. No preset-specific fitting or change to O/C creates these results. These reference-day findings are simulated, not guarantees for other weather/buildings; performance remains a measured goal, not a guarantee. M6 remains unstarted.

M5c verification (2026-12-16): 484 backend and 6 frontend tests pass with real HTTP blocked; all linters/type checks and production build pass, and all three current reports are fresh. A local three-run-per-mode warm observation on the household/two-zone/96-step reference was 0.818-1.763 seconds including forecasts, guards and baseline while tests also ran. This limited Windows/Python 3.11 observation is not a controlled benchmark or a performance guarantee. The new bounded forecast checks increase report/test runtime. Hosted CI was not observed; local equivalents passed. M6 remains unstarted.


## M6 LP optimizer

The user approved M5c and explicitly authorized M6 only: SciPy `linprog(method="highs")`, common physical replay, the approved objective/Cost Saver checks, forced solver-failure fallback, 120 reference comparisons, real median/worst timings and an untouched-date evaluation. No baseline, M5c rule, preset, tariff or thermal calibration is changed.

### Fair inputs, fixed appliances and perfect foresight

**Appliance start times are scheduled by the shared deterministic rules, not optimized by the LP.** Whole-run obligations are identical for Baseline, C, Rules and Optimizer. The LP holds Rules' actual normal-load service pattern, including any fan cycling, fixed; it optimizes cooling, battery and grid flows around those loads. It does not quietly obtain savings by dropping normal or critical service. Baseline and C retain their original naive normal-load controls.

**Forecasts equal actual weather (perfect foresight) for all strategies.** This is a known limitation, not evidence of robustness to forecast errors. Every input is an aligned 48-hour weather window. As prescribed by the blueprint, the LP dispatch/objective has 96 intervals for today's 24 hours; tomorrow is context in the shared rule benchmark and terminal-inventory convention, not an unbilled extra day of dispatch or hidden next-day savings. The rule benchmark uses its full 48-hour forecast; the LP's explicit thermal/flow rows cover today only. The terminal stock value is the previously approved estimate rather than a full second-day value function. An extended-horizon optimizer or forecast-error study would be separate future work.

The deterministic synthetic provider is an editable hot-day model without geographic seasonal calibration. Changing held-out dates/seeds changes daily noise/occupancy/tariff resolution, not a validated seasonal climate model. Neither seeded demos nor perfect foresight establish real-world or year-round savings.

### Objective and exact physical equations

Use the same mode weights already recorded in M5: Cost Saver lambda/mu/wear multiplier 100/20/1; Balanced 500/50/1; Comfort First 5000/10/0.5; Eco 500/100/1; Outage Ready 1000/50/1. Evaluate every output and reference using the shared `evaluate_objective`:

```text
J = inventory_adjusted_electricity_cost
    + lambda * occupied_unmet_degree_hours
    + mu * daily_maximum_15_minute_grid_import_kW
    + wear_multiplier * battery_wear_cost
```

Peak kW in J is the daily maximum, distinct from peak-tariff grid kWh reported alongside it. Wear uses the unchanged KPI boundary `(charge_AC_equivalent_kW + discharge_AC_kW)*0.25*wear_price`. Mode names do not add an undocumented preferred-temperature, carbon or tomorrow-cost term. In particular Comfort First's larger lambda prices band discomfort; its Rule preferred-offset behavior is not an extra LP objective component. All objective components and exact weights are saved.

The LP has PV-to-load, PV-to-battery, grid-to-load, grid-to-battery, export, curtailment, battery discharge, 97 storage states, per-AC-group cooling, 97 temperatures per zone, occupied lower/upper comfort slack, daily peak and monthly-demand epigraph variables. Independent AC groups can receive different commands, while retaining their existing capacity, duty profiles, COP and 15-minute average cycling model. Cooling/electrical relation `P_AC=Q_cooling/COP` is already linear in the shared model; no invented constant-power HVAC approximation is substituted.

For `a=exp(-0.25/(R*C))` and `b=R*(1-a)`, thermal equality is `T[t+1]=a*T[t]+(1-a)*T_out[t]+b*(Q_internal[t]+Q_solar[t]-sum Q_AC[t])`. Gains include the same fixed served-appliance heat, background and actual occupied gains as Rules. This is the exact shared zero-order-hold RC discretization. The internal lower temperature bound is `min(comfort_minimum, initial_temperature, minimum_input_outdoor_temperature)`, so cold/no-heating cases can report real unmet lower comfort.

PV allocation sums to available PV. Load supply equals fixed normal demand plus AC electrical power. Storage obeys `E[t+1]=E[t]+eta_charge*(PV_charge+grid_charge)*0.25-discharge*0.25/eta_discharge`. Charge/discharge ratings, storage bounds, shared single-inverter AC output, grid rectifier rating, export permission and zero outage grid flows are hard constraints. Outages retain the shared critical-only load behavior; the optimizer cannot invent or intentionally shed critical demand. An infeasible reference/LP remains explicit.

On-grid reserve includes the configured reserve and the mode's extra preparedness fraction. If the reference starts an interval below that floor, discharge is fixed to zero in that interval; otherwise the LP enforces `E_start-discharge*0.25/eta_discharge >= reserve`. This linear safe operating region is conservative when initial SOC/outages place storage below reserve, and preserves the feasible incumbent. Outage reserve access uses the physical minimum. The common terminal reachability floors, including the physically charged 1e-8 kWh margin where capacity permits, apply at every interval. Ending SOC must be at least initial. Extra ending stock receives exactly the same M5b credit as O, C and Rules.

Because the terminal floor makes ending surplus nonnegative, the LP stock term is linear: `-unit_value*E_end + unit_value*E_initial`. The shared actual metric still suppresses credit for surplus <=1e-6 kWh. This produces a visible tiny predicted/replayed cost gap (for example about 3.32e-7 PKR for a 1e-8 kWh terminal margin at the default value), not unbilled charging or a changed threshold. Monthly demand cost uses its unchanged prior/daily maximum and actual-month prorating.

### Numerical controls, continuous-flow limits and replay

New `OptimizerSettings` defaults are editable numerical controls: `feasibility_tolerance=1e-9` (allowed 1e-10..1e-7; accurate HiGHS primal/dual constraints), `comfort_margin_c=1e-6` (positive, at most 0.01 C; interior control buffer), and `time_limit_seconds=10` (positive, at most 120; bounded failure handling, distinct from the two-second performance goal). These do not replace the previously approved cost/objective acceptance tolerance.

For a comfortable reference sample the LP's soft band uses an interior margin `max(0,min(comfort_margin, T_rules-T_min, T_max-T_rules))`. For a reference violation that margin is zero, preserving its true slack cost and incumbent feasibility. Comfort scoring itself remains unrounded, with no epsilon or hidden clipping. Cost Saver adds per-occupied-sample bounds permitting no new/worse deviation than Rules, plus the rule-cost upper-bound constraint. The LP objective is capped at the actual rule objective under the same weights; acceptance is nevertheless recomputed from physical replay rather than trusting the cap. A 1e-10 tie coefficient on cooling and storage/export flows discourages gratuitous cycling; it is not added to the reported J.

Simultaneous charge/discharge and opposing import/export are nonconvex exclusions. The continuous relaxation detects them and fixes a direction by net energy/flow, then resolves, up to three HiGHS calls. A remaining artifact, infeasible refinement or bad certificate is an explicit solver failure. This is a continuous LP with bounded direction refinement, not a MILP or a claim of global optimality across all nonconvex operating directions. Neither refinement nor any engine branch reads a preset identifier, historical savings value or desired test result.

Before replay, all returned vector values must be finite and have the expected size; equality, inequality and bound residuals must each be <=1e-8 in their row units. Shared routing accepts optional physical power/allocation caps for optimizer commands; defaults preserve O/C/Rules exactly. It still applies the same battery transitions, reserve, inverter limits, PV accounting and physical clipping only for existing roundoff tolerances. Virtual grid/PV opposing AC-port flows are resolved by the existing PV diversion convention, not by adding energy.

The common full simulator receives LP-derived in-band setpoints, individual AC availability caps, fixed normal-load fractions and energy-flow commands. It independently advances RC/AC dynamics, battery transitions, service, interval costs, inventory metrics, reason codes and audits. No predicted temperature, SOC, cost or KPI is copied into the physical output. Setpoints clamp to the configured band; actual delivered cooling remains governed by the shared AC model. Any prediction/replay difference stays visible. The report gives each LP/replayed cost and raw gap; metadata also retains every interval's predicted temperature, cooling, grid/storage flow and ending stock.

`OPTIMIZER_DISPATCH`, `OPTIMIZER_COOLING`, `OPTIMIZER_COAST` and `OPTIMIZER_COMFORT_SLACK` explain decisions. A solver exception, failure status, nonfinite/wrong-size vector, bad certificate or hard replay failure returns the fully simulated Rules trajectory, explicitly labelled `OPTIMIZER_FALLBACK` on every interval. It is not counted as optimizer acceptance. A physically valid replay that misses weighted/Cost Saver acceptance is reported as a failed candidate with interval evidence, rather than replaced to force a win. Critical infeasibility remains in the returned issues and never becomes a valid savings claim.

Acceptance remains exactly section 1: `J_P <= J_R + 1e-6*max(1,abs(J_R))`; Cost Saver also requires `cost_P <= cost_R + 1e-6*max(1,abs(cost_R))` and per-zone violation count/degree-hours no worse than Rules. The 1e-9 degree-hour summation tolerance is unchanged. Nonfinite values fail. Other modes can spend more on cost if the weighted objective improves; cost and real comfort are always shown together. No acceptance tolerance is increased to pass a scenario.

### Evaluation protocol fixed before hold-outs

The reference report covers all 120 combinations of six presets, four asset configurations and five modes on 2026-06-15/seed 42. Out-of-sample inputs were recorded in PROGRESS.md before evaluation: 2026-01-19/103, 2026-04-18/211, 2026-07-21/307, 2026-09-23/401 and 2026-12-06/503. Scope is all six solar+battery presets and five modes on each date (150 cases); other asset configurations on those dates are not claimed. They are evaluated after the reference implementation/tests are frozen, with no tuning on their outcomes. Both reports record a SHA256 fingerprint of the optimizer, objective, settings and shared replay/routing source.

Solve timing covers HiGHS and sparse conversion, including direction refinements. Comparison runs reuse a fully computed Rules reference and label that scope. The separate household/two-zone/96-step benchmark measures fresh calls including Rules, LP construction, solve, full replay and audits, retains the first sample and reports median/worst over five calls per mode. Timings are actual measurements and vary on regeneration; they are the explicit exception to deterministic numeric dispatch output. The two-second reference goal is not a guarantee. Reference and hold-out outcomes, final timing and verification are recorded after those runs complete.

Implementation follows the official [SciPy linprog/HiGHS documentation](https://docs.scipy.org/doc/scipy/reference/optimize.linprog-highs.html), with SciPy 1.17.1 locked for Python 3.11. Type checking remains strict for project code; only the untyped SciPy optimize/sparse boundary uses targeted missing-stub overrides. Benchmarks are included in the root lint/type-check command. M7 remains unstarted.


### M6 measured results and final verification

All 120 reference and 150 held-out cases solve and replay with zero fallbacks, passing all weighted acceptance checks. Cost Saver passes all 24 reference and 30 held-out cost/comfort checks. No Optimizer raw-cost loss against Rules occurs in either set. Source SHA256 remains `a301d42dd0c548209f9581b45e4f2ebc7dae6e7750e29999e2721bacd5f15c1f` across freeze, reference, held-out and explanatory evidence. No policy or weight was tuned after held-out evaluation began. The maximum reported absolute cost prediction/replay gap in each set is 0.000000332 PKR (rounded), from the shared terminal-credit threshold. All solved outputs pass full independent physical audits.

Non-Cost Saver comfort is deliberately soft. Reference Balanced/Eco hall grid-only and battery-only give 96.428571% comfort and 0.049851409 degree-hours versus Rules 100%/zero. At 20:45, hall temperature is 28.199405635 C against its 28 C ceiling; this is an explicit weighted trade-off, not clipped scoring. Other reference Optimizer cases retain 100% occupied comfort. [M6_TRADEOFF_EVIDENCE.md](M6_TRADEOFF_EVIDENCE.md) gives the intervals and objective-component deltas.

The reference household grid-only Optimizer costs more than O in all modes while providing 100% instead of 75% comfort. Held-out household weekends (April 18/December 6) have Balanced/Eco/Outage Ready costs above O while giving 100% versus 92% comfort; Cost Saver and Comfort First avoid these household losses. Mode peak/service/readiness preferences differ, so not every extra cost is necessary solely to obtain comfort.

Outage Ready closed-school weekend Optimizer costs exceed C: April 18 P/C -117.46/-255.18 PKR; December 6 -117.77/-255.39 PKR. Comfort is N/A for both. Higher mode reserve and conservative LP safe regions cause paid early charging/holding, while C has no preparedness target; stock credits remain identical in treatment. The evidence report records grid/charge/stock intervals. Held-out Rules loses to C in 18/30 Comfort First and 17/30 Outage Ready cases; other modes have none. All 150 Optimizer costs remain no worse than Rules.

Negative adjusted cost is not cash income. Reference Balanced school solar+battery has zero gross bill and 255.20 PKR ending-stock credit, yielding -255.20 adjusted cost. Real loads and ending SOC are verified physically. Perfect foresight, band rather than preferred-temperature scoring, average cycling and editable stock valuation limit interpretation.

The benchmark retains all 25 fresh calls, five per mode, on Windows/Python 3.11.14 with household/two zones/96 steps. Median/worst solve is 0.027881/0.051277 seconds; median/worst total including Rules, LP construction, replay and audits is 1.140028/1.511196 seconds. Both meet the local two-second goal. [M6_BENCHMARK.md](M6_BENCHMARK.md) records per-mode values. Run `uv run --locked python -m benchmarks.benchmark_optimizer --repeats 5 --output ../docs/M6_BENCHMARK.md` from backend. A direct-file launch initially failed package import; module invocation fixed only developer tooling, leaving the frozen optimizer unchanged.

Final checks: 623 backend and 6 frontend tests pass, no skips; ruff/format (84 files), mypy (83 source files), TypeScript, ESLint, Prettier and production build pass. Real HTTP is blocked in tests. Independent audit of all 270 report rows verifies solved/acceptance flags, cost gaps, gross/credit reconciliation and matching source fingerprints. Hosted CI was not observed; local equivalents pass. M7 remains unstarted.

## M7: API, cost fields and persisted snapshots (assumptions version M7-v1)

M7 is an API/persistence layer over the accepted M6 engines. It changes no preset, physical equation, scheduler, mode weight, comfort scoring, stock valuation or acceptance tolerance. All strategies still use perfect foresight: the forecast weather supplied to decisions is the actual weather replayed by the simulator. Appliance start times are scheduled by the same deterministic rules for all strategies, not optimized by the LP. All costs and savings are **simulated**.

### Public monetary contract

For every strategy, including saved/listed scenarios and CSV summaries, expose these distinct fields in the scenario's configured currency:

```text
gross_bill       = KPIReport.electricity_cost
                = sum(import_kW[t] * import_price[t] * 0.25
                      - export_kW[t] * export_price[t] * 0.25) + prorated_demand_charge
inventory_credit = KPIReport.terminal_energy_credit  # unchanged symmetric M5b valuation
adjusted_cost    = gross_bill - inventory_credit
headline_savings.amount  = gross_bill_baseline - gross_bill_strategy
headline_savings.percent = 100 * headline_savings.amount / gross_bill_baseline
adjusted_cost_savings.amount  = adjusted_cost_baseline - adjusted_cost_strategy
adjusted_cost_savings.percent = 100 * adjusted_cost_savings.amount / adjusted_cost_baseline
```

Gross bill is the tariff bill, including actual export credit and demand charge; it excludes estimated ending-stock credit. Headline savings always use gross bill. Inventory-adjusted savings are a separately named field, never substituted for cash-bill savings. Negative savings are retained. If a reference denominator is zero or negative, percentage is null with `nonpositive_reference_cost`, while the absolute difference remains available. If either plan is infeasible, savings amount and percentage are null with `infeasible_plan`. Comfort-reference savings are additionally null with `comfort_not_matched` unless the existing per-zone violation-count/degree-hour match holds. A strict match is about the actual returned plan, not merely the reference's label.

Every strategy also exposes `comfort_percentage`, `unmet_degree_hours`, `comfort_violation_percentage`, `peak_hour_grid_kwh`, `battery_cycles`, `valid_for_comparison`, full plan issues and all explained intervals. No occupancy yields null comfort percentage; no battery yields null cycles, as in the existing KPI model. Numerical values are returned without presentation rounding or zero clipping. API tests use 1e-9 PKR absolute tolerance for nominal zero solver roundoff; this does not change solver/comfort/acceptance tolerances or stored values. A nominal zero school bill can therefore be about 5e-13 PKR. Every negative adjusted cost carries `negative_adjusted_cost_explanation`, explicitly stating that ending-stock inventory credit is stored energy, not income. Actual export revenue, when configured, remains part of gross bill.

### Inputs, metadata and labelled fallback

`SimulationRequest` accepts exactly one of a preset selection or full validated `Scenario` JSON, plus optional frozen weather and editable load, metric, rule and optimizer settings. Preset conveniences default to Balanced, seed 42 and both existing assets enabled; date is required and asset sizes are unchanged M4b estimates. `offline=true` is the API default for reproducible demonstrations without network access. Explicit `offline=false` enables the existing cached Open-Meteo adapter with seeded synthetic fallback; metadata reports the actual source, not the requested source. Simulation weather is a consecutive aligned 48-hour/192-step window for the supplied date/timezone, while each plan covers 24 hours/96 steps.

`/api/compare` returns Baseline (occupancy-only), the explicitly labelled Comfort-matched reference (unchanged M5b zero- or six-hour naive pre-start policy), Rules and Optimizer on one resolved input snapshot. It uses the baseline's deterministic appliance schedule for all four. `/api/simulate/comfort-reference` exposes that existing fourth role directly. The comfort reference is selected by the same rule-side comfort match used in M6; it is not silently tailored to an optimizer result.

Every simulation response and saved strategy has metadata with `simulated=true`, `perfect_foresight=true`, actual `weather_source` (`synthetic` or `Open-Meteo`), date, seed, strategy, mode and `assumptions_version="M7-v1"`. Full original weather provenance and input hash are retained. Every application response also supplies this metadata in `X-HelioMind-Metadata`. JSON API bodies include a metadata block. CSV has metadata JSON on every record plus the header. Standard OpenAPI/Swagger bodies remain standards-compliant and carry the metadata header. Configuration/catalog/health/error/list envelopes have no single simulated date, weather, seed or mode: those fields are present as null with `context=configuration` or `error`; saved rows retain their own actual metadata. Weather-only responses have no strategy mode and use null. `simulated=true` identifies the platform's planning data; it does not claim that a health check ran a simulation.

Solver failures keep the engine's fully simulated Rules fallback, with `fallback=true`, `actual_strategy="rules"`, a clear `fallback_reason`, optimizer status and `OPTIMIZER_FALLBACK` on all 96 explained intervals. Unexpected optimizer entrypoint exceptions are also converted to that actual Rules plan, reporting the exception class without leaking internal details. Fallback never becomes a claimed successful optimizer solve. Infeasible physical inputs still expose their issues and cannot claim valid savings. A physically valid optimizer candidate that misses weighted acceptance remains explicitly marked as in M6, rather than being replaced to manufacture acceptance.

### Comparison cache and timing scope

The chosen performance path is caching, not strategy concurrency. Comparisons use a process-local input-hash LRU, with configurable service defaults of 16 entries and 300 seconds. These are operational controls, not physical estimates. The SHA256 key includes the `M7-v1` version, canonical sorted complete resolved inputs, actual weather arrays/source, asset settings, date/seed, all physical/economic/mode/solver settings. Only volatile weather retrieval timestamp, age, cache-status and cache-warning fields are excluded. New forecast values or any substantive input change invalidate the key. The assumptions version must be advanced for future changes in semantics/engines/defaults.

Identical concurrent misses share one in-flight computation; different hashes can execute independently. Cache hits return the original computed snapshot/provenance/timing with `cache.hit=true`. The original weather retrieval time remains visible; cache hits do not invent a new retrieval or solver run. Expired/evicted entries recompute. Errors clear pending work; fallback results are never cached, allowing immediate solver retry. Cache is bounded and per-process, not durable or shared between workers. Every cold comparison still computes all four strategies. Real HTTP timing includes complete JSON transfer and client decoding; startup/migration/import time is excluded. The reference remains Household, two zones, 96 steps, Balanced, solar+battery, 2026-06-15 seed 42. Measured results are recorded in `M7_API_REPORT.md`; the two-second target is a goal, not a guarantee.

### SQLModel, SQLite, migrations and export

Default persistence is `backend/data/heliomind.db` (ignored by Git), overridden by `HELIOMIND_DATABASE_URL`. Application startup applies real Alembic `upgrade head`; importing the application does not create a database. Request-scoped SQLModel sessions commit writes explicitly. SQLite permits cross-thread request access with a 10-second busy timeout; temporary in-memory tests use a single shared connection pool. This is a local application store, not a claimed multi-host production service. JSON/text columns, UUID strings and ISO UTC timestamp strings are PostgreSQL-compatible; migration/table SQL is compiled against PostgreSQL in tests, without claiming a live PostgreSQL integration test or installed driver.

Sites support create/list/get/update/delete. Saved scenarios are immutable snapshots with generated UUID, name, UTC creation timestamp, original request, fully resolved inputs (including all 48-hour weather values), all four complete result plans and metadata. Scenario listing retains each strategy's three costs/KPIs/savings/metadata while omitting large interval plans. Loading returns the stored snapshot without invoking weather or engines; site edits/deletion and subsequent preset defaults cannot alter it. The restart test requires the entire saved/load JSON to match exactly and a recomputation from frozen inputs to reproduce every numeric KPI exactly. Rerun wall-clock solve times may differ and are not physical numeric KPIs. Saved results, costs and metadata are computed by the server; client-supplied results are rejected.

CSV export supports a fresh simulation request or saved scenario UUID. It contains one resolved-input record, four strategy summary records and 384 interval records, each with metadata. Daily cost/KPI fields are blank on interval rows to prevent summing a daily total 96 times. Negative monetary numbers remain numeric. User-provided site-name text is guarded against spreadsheet formula interpretation. PDF is the sole explicitly user-authorized deferred export: `/api/export/pdf` returns HTTP 501 with `code="pdf_deferred"` and `TODO M12`, not an empty or fabricated report.

Validation returns HTTP 422 with a consistent error envelope, field path, location, message and error type. Object-level conflicts identify `request` and name the conflicting fields in their message. Missing resources return 404, duplicate sites 409, unexpected failures a sanitized 500. OpenAPI `/openapi.json`, interactive `/docs` and `/redoc` expose actual schemas. API tests use FastAPI TestClient with temporary databases, block the real HTTP transport, and inject fixture weather/forced failures. Only the separately run localhost benchmark opens TCP sockets; it never calls external services.

### M7 measured evidence and final verification

The five-cold/five-warm real HTTP benchmark reports cold median/worst **2.554623/3.474003 seconds** and cache-hit **0.077454/0.084231 seconds**. Cold generation misses the two-second reference goal; the complete first response is **1,700,088 uncompressed bytes**, containing all four plans and LP diagnostics. Caching is the implemented remedy; no strategy concurrency is claimed. Startup/import/migration time is excluded, transfer and client JSON decode are included. All samples are retained in [M7_API_REPORT.md](M7_API_REPORT.md), with the actual request and response excerpt. Timings vary when rerun.

The simulated Household/Balanced/solar+battery example keeps baseline comfort 75% and 16.712120 occupied degree-hours visible. C, Rules and Optimizer all return 100%/zero. Gross bills are 662.229871/701.658169/568.483593/256.282526 PKR respectively; credit is zero in this particular example. Gross headline savings for Rules/Optimizer are 14.156154/61.300066%. Negative-adjusted-cost and nonzero-credit API/saved/CSV tests cover cases where gross and adjusted costs differ. No result was hard-coded into a service or retuned.

Final M7 verification passes **665 backend and 6 frontend tests**, no skips, including 42 new API/service tests and the unchanged physical/120-reference-comparison regressions. Saved/load JSON matches exactly across database restart; explicit frozen-input rerun reproduces numeric KPIs exactly. Ruff/format (114 files), strict mypy (113 source files), TypeScript, ESLint, Prettier and production build pass. Real HTTP is blocked in tests. PostgreSQL DDL compiles, but live PostgreSQL/hosted CI were not observed. The PDF 501 is the only explicitly user-authorized deferred endpoint. M8 remains unstarted.

## M8: Presentation and gzip transport conventions

M8 changes presentation and HTTP content encoding only. All physical models, defaults, simulation results, cost/savings bases, numerical tolerances, deterministic appliance scheduling and fallback rules remain the accepted M7/M6 specification. Simulation metadata retains `M7-v1`: no numerical assumption changed. The separately authorized gzip task uses Starlette GZipMiddleware with minimum size 1024 bytes and compression level 6; clients must request gzip. The response body after decoding is the same original JSON, not a reduced or rounded result.

The five-sample-per-pair actual localhost measurement retains all samples. Identical cached JSON is **1,700,087 bytes identity / 128,967 gzip**, a **92.414% reduction**. Median/worst times in seconds: cold identity 1.502424/1.613586, cold gzip 1.540250/1.587523, warm identity 0.055249/0.056365, warm gzip 0.081214/0.139455. Timing includes request, transfer, decompression and JSON parsing, excludes startup/imports/Alembic, and is not a guarantee. Compression adds CPU overhead on loopback; no measured latency improvement is claimed. The current identity/gzip pair comparison is not conflated with the earlier M7 run on a different machine load. Decoded cached bodies match byte for byte; all cold/warm KPI and physical interval outputs match exactly. Raw wire body bytes exclude HTTP headers/chunk framing. `M8_GZIP_REPORT.md` records the full methodology and samples.

The frontend never supplies example simulation results to fill unbuilt screens. All nine blueprint destinations have accessible navigation and explicitly labelled EmptyState previews. The M8 selector requests the twenty most recent actual saved scenarios and preserves selected name/date/mode context across routes; it does not rerun a simulation or implement M9/M10. The `/design` controls explicitly demonstrate component behavior and do not edit scenarios or imply achieved cost/comfort. Stat has no invented numeric result and always carries SimulatedBadge. The global footer states exactly: “All figures are simulated, with perfect-foresight weather”, linking to a summary and a downloadable copy of this specification. Vite serves/builds that copy from the same source file.

All authored UI colors originate in `frontend/src/design/tokens.ts`, including shadow/glass colors and semantic energy colors. The favicon and logo share token-derived SVG geometry. Midnight is confined to logo marks and pressed states; its palette specimen is a small logo. Brighter blues/energy colors are decorative accents or fills paired with readable text, never an assumed white-text button background. Battery and peak badges use colored dots on white because slate body text on the bright fills measures only 3.965:1 / 3.287:1, below normal-text AA. Main ratios: body/white 10.355:1, body/page 8.546:1, heading/white 10.201:1, heading/page 8.419:1, muted/white 4.759:1, white/primary 4.868:1, white/pressed 17.753:1. Secondary hover heading/fill is 7.590:1. Actual tests use unrounded values, >=4.5:1 for enabled normal text and >=3:1 for focus/input boundaries; disabled controls are not claimed as enabled-text contrast pairs. Frosted surfaces are 96% white over the light page gradient; worst-case muted contrast is independently checked. No extra preset/economic default is introduced by these display values.

Contrast uses WCAG sRGB relative luminance: normalize each six-digit channel `c=value/255`; linearize as `c/12.92` when `c<=0.04045`, else `((c+0.055)/1.055)^2.4`; `L=0.2126*R+0.7152*G+0.0722*B`; ratio `(max(L1,L2)+0.05)/(min(L1,L2)+0.05)`. This is a UI accessibility computation, not a new energy model. Plus Jakarta Sans Variable (headings) and Inter Variable (body) are self-hosted Fontsource npm assets. Tabular numerals apply throughout. Reduced motion disables the 200ms route entrance and CSS transitions/spinner/skeleton animation. Focus rings, skip navigation, route-heading focus, native inputs, roving tabs, focus/hover/click/Escape tooltip, politely announced dismissible/pausable toasts, and narrow-screen modal focus containment are verified.

Real headless Chrome checks use the live local API and no external HTTP, capturing desktop 1440×1000 and tablet 768×1024 plus the full gallery. Automated WCAG A/AA scans cover desktop/tablet shell, desktop/tablet gallery and mobile navigation at 390×844. Found label/name and modal-return-focus defects were corrected, not waived. Browser scans and manual screenshot inspection support accessibility but do not assert an independent full WCAG certification. Implementation/verification evidence is in `M8_UI_REPORT.md`, README and PROGRESS. M9 remains unstarted.

## M8b: Color refinement

The user's approved M8b palette supersedes blueprint section 9 and historical M8 color pairings for presentation only. Simulation inputs, results, assumptions version M7-v1, engine defaults and all numerical calculations remain unchanged. M9 remains unstarted.

| Token | Value | Usage |
| --- | --- | --- |
| `primary` | `#00BCD4` | Brand fills, active navigation, decorative icons, focus outline, badges and dark-surface large figures. |
| `accent` | `#00BCD4` | Shared chart/graphic accent; no new charts or invented data are introduced. |
| `heading` | `#1E293B` | Neutral slate headings/button text; dark slate value-panel background. |
| `body` | `#334155` | Neutral slate body text. |
| `muted` | `#64748B` | Muted slate text on white/frosted surfaces. |
| `textAccent` | `#00818D` | Accessible darker cyan links on solid white, functional icon strokes and focus-ring outer edge. |

Supporting blue fills/gradients retain the exact approved colors in tokens: supportBlue, secondary, highlight, soft, fill and page. Midnight is used only inside the logo; the optional midnight pressed state is not needed. No dark blue is assigned to text. Button default/hover/pressed fills are primary/highlight/soft, always with heading-slate text. The original solar/battery/grid/peak semantics remain labelled and unchanged.

Bright cyan on white is only 2.296592665:1, so it is never used as light-surface text, even at large sizes. A Stat emphasis variant puts its at-least-36px value on a dark slate panel, where cyan reaches 6.369749:1. Small unit text there is inverse neutral white (14.628718:1); labels/descriptions stay slate on the card's light surface. The empty design specimen continues to show no invented result. Small cyan links use textAccent on a **solid white** backing: 4.641170905585956:1 (computed by the shared WCAG utility; rounded display is 4.64:1). A tinted page is not a valid background for that small-text pair. The initially considered exact reference shade measured 4.522787846917201:1 nominally but one browser audit observed 4.46:1 during compositing; the final slightly deeper shade provides margin within the user's approved approximate-cyan choice. No pass threshold was reduced.

Focus uses a bright cyan outline plus a two-pixel darker-cyan outer edge with a white separator. The accessible outer edge is 4.641171:1 against white and 3.830250:1 against page tint; cyan alone is not claimed to pass non-text contrast on those surfaces. Contrast-critical functional icons use darker cyan; decorative icons may use bright cyan alongside their visible labels. The native slider retains keyboard operation with a cyan thumb and a slate boundary, and active steps/tabs retain a contrasting state boundary. The same WCAG formula and unrounded pass thresholds from M8 apply. Fresh captures and actual computed text-role/contrast checks pass on desktop, tablet and the gallery, with no automated WCAG A/AA violations. Browser audits wait for finite route/nav transitions to settle before validating exact token roles, while infinite loading animations remain permitted. `M8B_UI_REPORT.md` records the evidence and all ratios; M8 captures are retained as historical evidence.
## M9: Setup wizard and editable browser draft

M9 changes input editing and presentation only. M4b calibration, M5c rules, M6 optimization,
M7-v1 numerical assumptions and all accepted physical/default values remain unchanged. The
assumptions version in API results continues to identify that numerical specification.

- **Preset/catalog source:** all six site templates are fetched from `/api/presets`; the twelve
  existing appliance configurations and their justifications are fetched from the read-only
  `/api/catalog/appliances`. The client has no copied equipment/thermal/tariff defaults. Every
  preset wattage, count, schedule, capacity, SOC, efficiency, tariff and thermal parameter remains
  an **editable estimate**, as documented in the preceding preset/catalog tables. Advanced editors
  expose duty profiles, uninterrupted run requests and optional per-interval power profiles.
- **New draft controls:** selecting a preset copies it into a fresh unique site reference. The
  initial plan date is today's calendar date in Asia/Karachi, mode Balanced, seed 42, synthetic
  weather enabled, and no outages. Date/mode/seed/source/outages are editable. These are UI starting
  choices, not new physical calibration. A newly added outage is an editable example 19:00–20:00,
  chosen as an evening reliability example, with no outage applied until explicitly added.
- **New zones/appliances:** adding a zone copies the first existing zone's physical/comfort/schedule
  estimates under a fresh reference for editing; it does not invent another thermal calibration.
  Adding an appliance uses its canonical catalog configuration, one editable unit, and assigns the
  first zone when required. Changing appliance type explicitly loads that catalog configuration.
  Removing a zone requires moving/removing its assigned appliances first. Critical refrigerators,
  lights and pumps retain backend critical-load constraints.
- **Counter arithmetic:** installed electrical rating is `sum(count × rated_watts / 1000)` kW.
  This is a simulated estimate of connected nameplate power, not actual coincident load or a
  forecast energy KPI. Fractional/negative counts or incomplete rating inputs suppress the estimate.
  Shiftable requests are whole-group obligations: changing a count from `n > 0` to `m > 0` scales
  each run's energy and optional kW profile by `m/n`, preserving duration/window. At zero count,
  active runs are cleared and their last positive-count specification is backed up for restoration.
  A manually added run starts at 15 minutes of full current group rated power, with energy
  `count × rated_watts / 1000 × 0.25` kWh and a 00:00–24:00 editable same-day window. This derived
  editor seed is not a claim about typical appliance consumption; catalog run estimates remain
  documented separately. Start times are scheduled by the **shared deterministic rules**, identically
  for all four strategies, **not optimized by the LP**.
- **AC editing identity:** editing cooling capacity or COP updates rated electrical watts to
  `cooling_capacity_kw / COP × 1000`; editing watts updates capacity to `watts × COP / 1000`.
  No capacity/COP default is changed merely by opening the editor. Invalid intermediate values
  stay visible and block progression/submission.
- **Tariff editing:** all prices and both weekday/weekend schedules are editable. Peak boundaries
  snap to 15 minutes, support midnight crossing, and offer equivalent keyboard arrows/Home/End
  and exact start/end selectors. Moving a boundary overlays the selected peak window on a 96-slot
  day. Vacated old-peak slots inherit the nearest non-target neighbour's existing price/category
  (equal-distance tie: preceding slot). Adjacent equal-source slots are compressed; disconnected
  pieces receive unique names. No new price is invented. Splitting copies the existing price;
  merging explicitly uses the preceding neighbour's price. Direct row edits may temporarily
  create gaps/overlaps, which show errors and disable Next/Run and dragging until fixed. A new
  occupancy window is an editable full-day 00:00–24:00 example; overlapping windows remain invalid.
- **Validation/persistence:** the browser mirrors backend finite-number, integer-count, label,
  identifier, timezone, 15-minute schedule, tariff coverage, run/profile/rating, comfort ordering,
  asset/SOC and cross-field constraints. Backend validation remains authoritative. Zustand stores
  the draft, current step, numeric input buffers, run backups, saved site reference and a compact
  four-strategy summary in local storage (`heliomind-wizard-v1`). An unfinished numeric field stays
  unfinished across refresh; no NaN, fake zero or previous result is substituted. Every edit clears
  previous results. Full interval plans and request state stay in memory; storage errors are visible.
  Persistence is local to a browser profile/device and is not a backup or multi-tab conflict service.
- **Run/error behavior:** Run first creates/updates the site, then posts the exact editable scenario
  to `/api/compare`. A lost create acknowledgement may reuse an identical existing site, but never
  overwrites a different site with the same reference. Progress is visible and duplicate Runs are
  disabled. Field-level API errors and Rules fallback labels remain visible. Cancelling stops the
  browser wait; a server computation/site save already in flight may finish. A later Run can retry.
  Configuration screens edit the same local draft; API sites update on Run. Saving named result
  snapshots belongs to M12.
- **Results:** headline savings are `baseline.gross_bill − strategy.gross_bill` and, when baseline
  gross bill is positive, `100 × difference / baseline.gross_bill`. The second savings comparison
  uses the labelled comfort-matched reference's gross bill with the same formula. Cost and comfort
  are shown together for all four strategies; null comfort remains N/A for no occupied intervals.
  Negative savings remain negative; infeasible plans have no savings claim. Savings versus the
  comfort-matched reference also respect the API's existing comfort-match gate; a lower-comfort
  Baseline displays "Unavailable — comfort not matched" instead of claiming a cheaper equivalent
  service. The interface adds no new comfort tolerance. All figures carry a
  SimulatedBadge. Any nonzero inventory credit shows gross bill, credit and adjusted cost separately;
  negative adjusted cost is explicitly a stored-energy credit, not income. Display rounding is two
  decimals; no rounded value is fed back into simulation.
- **Weather/performance:** offline synthetic is the default; online requests retain the existing
  explicit synthetic-fallback provenance. The weather screen previews three-hour samples from the
  real 48-hour, 15-minute series, with date/timezone/seed/source. **Forecasts equal actual weather
  (perfect foresight) for every strategy.** The under-two-minute wizard target is measured with a
  scripted real Household/Balanced/96-step/two-zone flow on this machine, including API requests,
  screenshots and checks; it is not a human usability or hardware-independent guarantee.

## M11: What-If Lab, Resilience and Investment Advisor

The three exploration responses identify these conventions as `M11-v1`. Their underlying plans retain the comparison engine provenance and physical models. All exploration results are simulated with perfect-foresight weather.

### What-If replay

- The original and modified cases share the date, seed, resolved weather, operating mode, scheduling rules and metrics settings. The request can choose Rules or Optimizer. Optimizer uses the required Rules reference and falls back to it if solving fails. Both cases include the occupancy-only Baseline for their own inputs. Deltas are modified minus original for each role. Nullable metrics stay unavailable when either side is undefined. Negative adjusted cost retains its existing inventory-credit explanation.
- No override preserves the original models and numbers. A band override applies to all rooms. The preferred temperature is also the shared model’s starting temperature for that run. Peak-price overrides replace the peak rates on both tariff variants.
- Existing battery charge and discharge limits and inverter capacity stay fixed when equipment energy capacity changes. Turning storage off clears battery power limits. Adding storage where none is installed uses 0.3 kW per kWh, based on the reference household’s 3 kW / 10 kWh ratio. An added hybrid inverter, when none exists, is sized to the greatest of installed solar kW and either battery power limit. Existing clipping remains in the simulation.
- Completed subset results use the existing resolved input hash plus strategy. The app-owned separate LRU holds up to 16 entries for 300 seconds by default. Full comparisons can satisfy matching requests. Optimizer fallback responses are excluded from cache. The browser debounces edits by 250 ms and cancels obsolete waits. A running server computation may still finish and populate the cache.

### Outage continuation

- Both branches start from the selected plan’s start-of-interval battery energy and per-zone temperatures. Critical requests and solar come from the same plan and forecast. Critical demand is dispatched first. The critical-plus-cooling branch targets the upper comfort limit in occupied zones. Remaining electrical headroom constrains AC via a shared availability fraction. Critical-only survival tracks electricity service, even if rooms warm.
- The shared dispatch and RC functions apply inverter clipping, battery charge/discharge power, efficiency, available PV and per-zone AC capacity. The on-grid reserve is usable during outages. The physical minimum SOC remains the battery floor. A separate scenario continuation has no grid recovery or terminal SOC restoration within its test window.
- Survival counts fully successful 15-minute intervals before the first failed interval. A critical shortfall is reported at interval start. Occupied ceiling breaches are checked at both boundaries and reported at the first violating boundary. The comparison uses the existing 1e-8 numerical audit tolerance for shortfalls and crossing detection. Reasons can identify inverter capacity, battery power, physical reserve, absence of storage, AC capacity, and the occupied ceiling. Exact within-interval failure times are unavailable.
- The horizon is the earlier of the requested duration or midnight on the selected plan day. If service lasts throughout, the API reports a finite capped duration. Charts continue through the requested simulated horizon after loss. The countdown shows how much tested service remains from a selected elapsed sample.

### Advisor defaults and formulas

| Editable input | Default | Reason |
| --- | --- | --- |
| Installed solar cost | 175,000 PKR/kW | Round illustrative budget for modules, balance of system and installation. Enter a current local quote for planning. |
| Installed battery cost | 95,000 PKR/kWh | Round illustrative installed storage budget including pack and integration. Enter a current local quote for planning. |
| Discount rate | 8% per year | Illustrative constant real hurdle rate for time value. |
| Annual savings degradation | 1% per year | Sensitivity assumption for declining useful generation and storage contribution. |
| Analysis horizon | 20 years | Bounded illustrative equipment planning horizon. No replacements are included. |
| Seasonal dates | January 15, April 15, July 15, October 15 | Four mid-month dates in the scenario year represent one quarter each. The dates are fixed. |
| Seasonal mean temperature | 23, 30, 33, 28 °C | Illustrative cool, warming, hot and retreating-season inputs for a Karachi-style example. The values are synthetic scenarios. |
| Days represented | 90, 92, 92, 91 | Quarter lengths in a 365-day year. Their sum is the annualization basis and is editable even in leap years. |
| Equipment options | +2 kW, +5 kWh, or both | Small increments relative to the reference household. The price panel also accepts custom additions. |

The configured tariff currency is used throughout. The PKR price estimates are examples and do not convert to other currencies. Sites billed in another currency must supply their own unit prices.

Each representative date generates 48 hours of seeded synthetic weather for a 24-hour Rules run. The existing synthetic diurnal amplitude, noise, humidity, cloud and solar curve apply. The seasonal mean changes per bucket. Site location, user tariff, mode and seed are retained. The date selects its normal weekday or weekend schedule for the whole bucket, so the four weighted days do not sample both day types in every quarter. Scheduled outages are excluded from annual bills. Each day starts at its original SOC percentage and preferred temperatures. The advisor shares the same asset-sizing convention as What-If.

For each option, annual year-one savings are `sum(weight × (current Rules gross_bill − upgraded Rules gross_bill))`. Equipment options compare with the current asset mix and the same Rules policy. Inventory credit contributes nothing to the annual savings. Seasonal detail exposes both occupied comfort percentages so a gross-bill difference can be read beside comfort. Any infeasible sample makes the projection unavailable. Capital cost is added solar kW times the installed solar unit price plus added storage kWh times the installed battery unit price. The model excludes maintenance, replacements, financing, rebates, salvage and tariff escalation.

For year `y`, discounted savings equal `year_one_savings × (1 − degradation)^(y − 1) / (1 + discount)^y`. Payback interpolates within the first year whose cumulative discounted savings cover capital cost. An option may have negative bill savings, zero bill savings, or positive savings that never recover the equipment cost inside the chosen analysis horizon. These have separate labels. Perfect foresight, independent representative days and omitted ownership costs can overstate real-world savings. Results are scenario estimates and depend on the actual site, weather, prices, schedules and tariffs.


## M12 release assumptions

- **Offline demo.** A new workspace opens the Household preset in Balanced mode with solar and storage on 15 June 2026, seed 42, Asia/Karachi. The real comparison service generates the 48-hour synthetic weather and all four plans. An existing saved scenario or locally completed draft can take precedence.
- **Investment price basis.** The installed solar default changes from PKR 175,000 to **85,000 per kW**. An October 2026 Pakistan seller estimates PKR 330,000–450,000 for a 5 kW on-grid installation without batteries, equivalent to PKR 66,000–90,000/kW. PKR 85,000/kW is toward the upper end to allow installation and balance-of-system costs for a smaller incremental upgrade. This is an editable estimate. [Zell Pakistan pricing guide](https://www.zell.pk/solar-panel-price-in-pakistan).
- **Battery price basis.** The storage default changes from PKR 95,000 to **55,000 per rated battery kWh**. Published 5.12 kWh lithium packs at PKR 228,000 and 255,000 imply approximately PKR 44,500 and 49,800/kWh before integration. The default includes an allowance for integration, wiring and labour. Compatibility, local installation quotations and applicable taxes vary. The sizing model separately applies reserve and conversion loss. [Hajvery Solar Dyness listing](https://hajverysolar.com/product/dyness-dl5-0c-5-12kwh-lithium-battery/), [Salman Traders lithium listings](https://salmantraders.com/lithium-batteries/).
- **Discount basis.** Retain the editable **8% real discount rate** as a scenario assumption for constant-price cash flows. The State Bank of Pakistan announced a **12% nominal policy rate** on 14 December 2026. That benchmark describes short-term nominal monetary conditions. HelioMind uses a real project hurdle rate for a multiyear estimate. Users can enter their own real hurdle rate. [State Bank of Pakistan monetary policy statement](https://www.sbp.org.pk/assets/documents/press-release/PR-14-December-2026.pdf).
- **Advisor outputs.** Simple payback years = installed incremental cost ÷ first-year gross-bill savings when those savings are positive. It excludes discounting and degradation. Discounted payback uses the existing interpolated crossing of cumulative discounted cash flows with 1% annual degradation and a 20-year default horizon. Zero or negative savings have no payback and infeasible samples have unavailable payback. The four seasonal days, their weights, the simulations and the three upgrade options remain the same. The stream yields after each completed option and complete results are cached by input hash for up to five minutes, with up to 16 entries per process.
- **Projection estimates.** Run the selected day's configuration for seven successive synthetic or provider forecast dates, using a date-aligned 48-hour weather window per simulation. Report each date's weather source and gross-bill results. The week is the sum of the seven daily bills. For a calendar month with N days, each sampled weekday's gross bill is weighted by the number of times that weekday occurs in the anchor date's month. Each run resets indoor temperatures and SOC and repeats configured outage windows. All gross bills include the daily demand-charge allocation. The totals compare the Rules strategy with the occupancy-only Baseline. An infeasible contributing day suppresses the savings figure.
- **Dashboard alerts.** At the first transition into peak, flag the preceding end-of-step battery SOC below the greater of 30% or the configured reserve. Flag occupied temperatures within 0.5 °C of the upper comfort bound or above it, and report the plan's total unmet degree-hours whenever positive. A Rules fallback is flagged from optimizer metadata. Flag cloudy conditions when mean forecast cloud cover across intervals with positive solar irradiance is at least 60%.
- **Saved results and exports.** The existing snapshot store saves resolved simulation inputs, weather and all four outputs. Gross bills are the headline and inventory credit remains separate. The PDF includes the four-strategy comparison, optimizer power/SOC charts, all 96 dispatch intervals, fallback when applicable and an assumptions page. CSV retains detailed interval explanations. Both exports can retrieve a saved snapshot without rerunning it.
