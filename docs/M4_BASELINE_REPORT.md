# M4b simulated baseline results after approved preset calibration

Reproduce from `backend/`: `uv run --locked python -m app.engine.baseline_report`.

Reference: Monday 2026-06-15, Asia/Karachi, seeded synthetic 48-hour weather (seed 42), 96 decision intervals, no outages, user-approved M4b AC/envelope estimates. All other preset/catalog inputs and the baseline operator are unchanged. This is an offline archetype simulation, not a measured building calibration or savings claim. All costs are simulated PKR/day, including actual terminal-restoration charging and prorated demand cost (default demand tariff zero). Net metering is disabled by default.

PV/battery capacities and inverter ratings retain each preset's approved values when present. Absent assets have zero capacity/power; no-asset cases use no inverter. Identical shared appliance schedules and occupied preferred-setpoint control apply to all four configurations. Grid bypass supplies remaining load, so asset removal changes the bill, not comfort, on this grid-available reference day.

Self-consumption = 100 × (direct PV + PV charged into storage) / potential PV energy; curtailment stays in the denominator and later storage losses are not deducted. N/A means zero potential PV. Comfort uses unrounded occupied interval-end temperatures. Comfort % and unmet degree-hours must always accompany costs.

| Preset | Configuration | Cost PKR | Comfort % | Unmet °C·h | PV self-use % | End SOC % | Feasible |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Household | Grid only | 1286.53 | 75.00 | 16.712 | N/A | N/A | yes |
| Household | Solar only | 1097.87 | 75.00 | 16.712 | 17.24 | N/A | yes |
| Household | Battery only | 1292.12 | 75.00 | 16.712 | N/A | 50.000000 | yes |
| Household | Solar + battery | 662.23 | 75.00 | 16.712 | 51.93 | 50.000000 | yes |
| Apartment | Grid only | 1121.89 | 81.25 | 7.358 | N/A | N/A | yes |
| Apartment | Solar only | 1009.96 | 81.25 | 7.358 | 25.58 | N/A | yes |
| Apartment | Battery only | 1127.43 | 81.25 | 7.358 | N/A | 50.000000 | yes |
| Apartment | Solar + battery | 808.84 | 81.25 | 7.358 | 68.93 | 50.000000 | yes |
| School or Institute | Grid only | 2715.79 | 100.00 | 0.000 | N/A | N/A | yes |
| School or Institute | Solar only | 647.85 | 100.00 | 0.000 | 78.76 | N/A | yes |
| School or Institute | Battery only | 2699.09 | 100.00 | 0.000 | N/A | 50.000000 | yes |
| School or Institute | Solar + battery | 159.57 | 100.00 | 0.000 | 100.00 | 52.479746 | yes |
| Clinic | Grid only | 3178.68 | 100.00 | 0.000 | N/A | N/A | yes |
| Clinic | Solar only | 1546.05 | 100.00 | 0.000 | 93.27 | N/A | yes |
| Clinic | Battery only | 3166.54 | 100.00 | 0.000 | N/A | 50.000000 | yes |
| Clinic | Solar + battery | 1427.88 | 100.00 | 0.000 | 100.00 | 50.000000 | yes |
| Small Office or Shop | Grid only | 2164.67 | 98.68 | 0.075 | N/A | N/A | yes |
| Small Office or Shop | Solar only | 990.03 | 98.68 | 0.075 | 89.47 | N/A | yes |
| Small Office or Shop | Battery only | 2163.93 | 98.68 | 0.075 | N/A | 50.000000 | yes |
| Small Office or Shop | Solar + battery | 864.92 | 98.68 | 0.075 | 100.00 | 50.000000 | yes |
| Mosque or Community Hall | Grid only | 2532.17 | 89.29 | 0.161 | N/A | N/A | yes |
| Mosque or Community Hall | Solar only | 1896.07 | 89.29 | 0.161 | 29.07 | N/A | yes |
| Mosque or Community Hall | Battery only | 2546.55 | 89.29 | 0.161 | N/A | 50.000000 | yes |
| Mosque or Community Hall | Solar + battery | 1139.84 | 89.29 | 0.161 | 62.74 | 50.000000 | yes |

## Comfort and sizing check

The baseline comfort target is roughly 85–95%; values outside it remain visible. Only the approved AC capacities and envelope R values were changed. No score-driven retuning, baseline pre-start or pre-cooling was added. The table below separates startup delay from sustained capacity: an occupied start above the ceiling reveals warm-up before AC starts; peak steady cooling at preferred temperature includes envelope, background, occupied, served-appliance and solar heat. This is a sizing diagnostic, not the much larger first-step pull-down request.

| Preset / zone | Comfort % | Unmet °C·h | Warm occupancy starts / total | Installed cooling kW | Peak steady preferred kW | Occupied violating intervals |
| --- | ---: | ---: | --- | ---: | ---: | --- |
| Household / Living room | 69.44 | 7.210 | 1/2 | 8.50 | 4.20 | 11/36 |
| Household / Bedroom | 80.00 | 9.502 | 1/2 | 3.50 | 1.92 | 8/40 |
| Apartment / Main room | 81.25 | 7.358 | 1/2 | 7.00 | 3.95 | 12/64 |
| School or Institute / Classroom A | 100.00 | 0.000 | 0/1 | 14.50 | 8.41 | 0/24 |
| School or Institute / Classroom B | 100.00 | 0.000 | 0/1 | 14.50 | 8.41 | 0/24 |
| School or Institute / School office | 100.00 | 0.000 | 0/1 | 10.00 | 5.05 | 0/32 |
| Clinic / Waiting room | 100.00 | 0.000 | 0/1 | 11.00 | 5.61 | 0/48 |
| Clinic / Treatment room | 100.00 | 0.000 | 1/1 | 9.50 | 4.90 | 0/48 |
| Clinic / Dispensary | 100.00 | 0.000 | 0/1 | 7.50 | 4.27 | 0/56 |
| Small Office or Shop / Workspace | 100.00 | 0.000 | 1/1 | 10.50 | 5.95 | 0/36 |
| Small Office or Shop / Shop front | 97.50 | 0.075 | 1/1 | 10.50 | 4.92 | 1/40 |
| Mosque or Community Hall / Main hall | 89.29 | 0.161 | 2/3 | 20.00 | 13.23 | 3/28 |

## Calibration target and interpretation

[M4b assumptions](ASSUMPTIONS.md#m4b-approved-preset-calibration) record every old/new value, floor-area and insulation/window plausibility assumptions, primary references, and limits. The previous capacity proposals assumed the old envelope was retained. Applying both approved changes increases capacity relative to steady sensible load; a 100% dry-bulb score is therefore possible. It is not evidence of realistic humidity control or calibrated clinical/classroom conditions. No artificial discomfort is added.

Household/apartment remain below target because evening occupancy begins after a long AC-off interval; warm walls represented by unchanged thermal capacitance require hours to recover. School/clinic can exceed target because their early morning starts are cooler and the approved equipment removes their sensible gains rapidly. Office startup causes a small remaining violation; the intermittently occupied hall can remain in range. Per-zone startup/capacity data above expose these mechanisms.

Separate labelled experiment only: **EXPERIMENT_ONLY_PRESTART** would enable preferred-setpoint cooling 60 minutes before occupancy (90 minutes for classrooms/hall). It is not implemented or included in the baseline or these tables; it remains separate from baseline and is not an M5/optimizer implementation.

| Preset | Comfort % | Relative to 85–95% baseline target |
| --- | ---: | --- |
| Household | 75.00 | below target |
| Apartment | 81.25 | below target |
| School or Institute | 100.00 | above target |
| Clinic | 100.00 | above target |
| Small Office or Shop | 98.68 | above target |
| Mosque or Community Hall | 89.29 | within target |

## Solar, grid and storage reconciliation (solar + battery)

| Preset | Served load kWh | PV potential kWh | PV direct kWh | PV charge kWh | PV curtailed kWh | Grid import kWh | Final stored kWh |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Household | 25.357 | 24.312 | 4.192 | 8.433 | 11.686 | 13.891 | 5.000 |
| Apartment | 21.936 | 9.725 | 2.487 | 4.216 | 3.021 | 15.812 | 2.500 |
| School or Institute | 60.184 | 58.348 | 45.954 | 12.394 | 0.000 | 3.546 | 10.496 |
| Clinic | 66.449 | 38.899 | 36.281 | 2.618 | 0.000 | 28.286 | 7.500 |
| Small Office or Shop | 46.860 | 29.174 | 26.103 | 3.071 | 0.000 | 18.309 | 5.000 |
| Mosque or Community Hall | 48.705 | 48.623 | 14.136 | 16.368 | 18.119 | 20.313 | 7.500 |

Zero-cost configurations in this report: **0/24**. The earlier M4 school zero-cost day does not carry over: stronger cooling now serves previously unmet thermal demand, raising load and grid purchases despite improved insulation. Lower degree-hours can therefore accompany a higher bill.

100% PV self-consumption means every potential PV kWh goes directly to loads or into storage, with no curtailment/export. It does not mean 100% solar-powered loads, zero grid imports or zero storage losses. School/clinic/office imports remain visible above. PV charge is measured before battery losses; final storage is not credited to the bill. Rounded displayed values can differ slightly when summed.

## Interpretation and limits

Battery-only bills can exceed grid-only bills: the naive operator discharges without price awareness, then pays the current tariff and round-trip losses to restore SOC. A zero bill (for example an oversized solar/storage reference) is a calculated result; savings percentages against a zero/nonpositive reference are N/A. End SOC may exceed initial SOC when surplus solar remains stored; stored surplus receives no bill credit. The output records per-zone comfort, 96 reasons/explanations, all flows, and feasibility. Infeasible runs retain diagnostic costs/temperatures but are ineligible for savings comparisons.
