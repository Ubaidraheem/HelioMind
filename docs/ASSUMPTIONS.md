# HelioMind assumptions and specification amendments

Status: Approved specification. The user approved the Phase 2 plan and every marked proposal, with the additional conditions recorded below. M0-M3 are complete; M4 requires explicit proceed. Battery/dispatch/optimization requirements remain specifications until their modules are approved.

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
| `thermal.resistance_c_per_kw` | `2.0` | Envelope-resistance estimate; calibrate from building data. |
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
| `thermal.resistance_c_per_kw` | `2.5` | Envelope-resistance estimate; calibrate from building data. |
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
| `rated_watts` | `812.5` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `2.6` | Thermal capacity estimate; replace with installed cooling kW. |
| `ac.cop` | `3.2` | Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate. |
| `ac.inverter` | `true` | Example AC technology determines modulation versus fixed-speed cycling. |
| `ac.minimum_modulation_fraction` | `0.25` | Estimated minimum output; fixed-speed output is full when on. |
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
| `thermal.resistance_c_per_kw` | `2.5` | Envelope-resistance estimate; calibrate from building data. |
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
| `thermal.resistance_c_per_kw` | `1.5` | Envelope-resistance estimate; calibrate from building data. |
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
| `thermal.resistance_c_per_kw` | `1.5` | Envelope-resistance estimate; calibrate from building data. |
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
| `thermal.resistance_c_per_kw` | `2.0` | Envelope-resistance estimate; calibrate from building data. |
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
| `rated_watts` | `2333.3333333333335` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `7.0` | Thermal capacity estimate; replace with installed cooling kW. |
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
| `rated_watts` | `2333.3333333333335` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `7.0` | Thermal capacity estimate; replace with installed cooling kW. |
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
| `thermal.resistance_c_per_kw` | `1.8` | Envelope-resistance estimate; calibrate from building data. |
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
| `thermal.resistance_c_per_kw` | `2.2` | Envelope-resistance estimate; calibrate from building data. |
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
| `thermal.resistance_c_per_kw` | `2.5` | Envelope-resistance estimate; calibrate from building data. |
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
| `rated_watts` | `1562.5` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `5.0` | Thermal capacity estimate; replace with installed cooling kW. |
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
| `rated_watts` | `812.5` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `2.6` | Thermal capacity estimate; replace with installed cooling kW. |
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
| `thermal.resistance_c_per_kw` | `2.0` | Envelope-resistance estimate; calibrate from building data. |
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
| `thermal.resistance_c_per_kw` | `1.8` | Envelope-resistance estimate; calibrate from building data. |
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
| `rated_watts` | `1562.5` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `5.0` | Thermal capacity estimate; replace with installed cooling kW. |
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
| `thermal.resistance_c_per_kw` | `1.2` | Envelope-resistance estimate; calibrate from building data. |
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
| `rated_watts` | `4666.666666666667` | Per-unit electrical estimate; replace with actual nameplate watts. |
| `ac.cooling_capacity_kw` | `14.0` | Thermal capacity estimate; replace with installed cooling kW. |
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

### Unchanged-preset sizing diagnostic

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
