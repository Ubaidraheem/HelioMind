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


## M5b Balanced fairness comparison: all figures simulated

The original table above retains actual gross bills and baseline thermal control. The comparison below applies identical terminal inventory valuation to O, C and R. Surplus value is not cash bill revenue. The complete five-mode gross/credit audit and every comfort-reference loss are in [M5_RULES_REPORT.md](M5_RULES_REPORT.md).

All figures are **simulated**. O = original occupancy-only baseline; C = comfort reference (zero lead if O already matches, otherwise fixed six-hour preferred-setpoint pre-start); R = rules. Costs are valuation-adjusted PKR/day (gross bill minus explicit terminal credit). Comfort % and degree-hours must match C before savings versus C are reported. N/A indicates an unmatched/infeasible or nonpositive-cost reference. Peak is peak-tariff grid kWh; cycles use the common internal-storage boundary.

| Preset | Assets | Cost O / C / R | Savings vs O % | Savings vs C % | Comfort % O / C / R | Unmet DH O / C / R | Peak kWh O / C / R | Cycles O / C / R |
| --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| Household | Grid only | 1286.53 / 1732.02 / 1617.00 | -25.69 | 6.64 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 8.940 | N/A / N/A / N/A |
| Household | Solar only | 1097.87 / 1115.63 / 1270.73 | -15.75 | -13.90 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 8.952 | N/A / N/A / N/A |
| Household | Battery only | 1292.12 / 1743.09 / 1449.13 | -12.15 | 16.86 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 2.299 | 0.300 / 0.300 / 0.791 |
| Household | Solar + battery | 662.23 / 701.66 / 907.07 | -36.97 | -29.27 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 5.138 / 5.658 / 2.311 | 1.100 / 1.100 / 0.800 |
| Apartment | Grid only | 1121.89 / 1182.95 / 1073.80 | 4.29 | 9.23 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 4.665 | N/A / N/A / N/A |
| Apartment | Solar only | 1009.96 / 818.34 / 891.08 | 11.77 | -8.89 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 4.665 | N/A / N/A / N/A |
| Apartment | Battery only | 1127.43 / 1188.48 / 990.69 | 12.13 | 16.64 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 1.345 | 0.300 / 0.300 / 0.839 |
| Apartment | Solar + battery | 808.84 / 758.17 / 740.51 | 8.45 | 2.33 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 7.750 / 5.171 / 1.345 | 1.100 / 0.608 / 0.939 |
| School or Institute | Grid only | 2715.79 / 2715.79 / 2715.79 | 0.00 | 0.00 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 1.581 | N/A / N/A / N/A |
| School or Institute | Solar only | 647.85 / 647.85 / 647.85 | 0.00 | 0.00 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 1.581 | N/A / N/A / N/A |
| School or Institute | Battery only | 2699.09 / 2699.09 / 2646.58 | 1.95 | 1.95 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 0.000 | 0.300 / 0.300 / 0.575 |
| School or Institute | Solar + battery | 143.10 / 143.10 / 158.91 | -11.05 | -11.05 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 | 0.575 / 0.575 / 0.534 |
| Clinic | Grid only | 3178.68 / 3178.68 / 2929.22 | 7.85 | 7.85 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 6.517 | N/A / N/A / N/A |
| Clinic | Solar only | 1546.05 / 1546.05 / 1296.58 | 16.14 | 16.14 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 6.517 | N/A / N/A / N/A |
| Clinic | Battery only | 3166.54 / 3166.54 / 2767.81 | 12.59 | 12.59 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 0.000 | 0.300 / 0.300 / 0.543 |
| Clinic | Solar + battery | 1427.88 / 1427.88 / 1043.55 | 26.92 | 26.92 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 0.000 | 0.466 / 0.466 / 0.543 |
| Small Office or Shop | Grid only | 2164.67 / 2204.45 / 2099.38 | 3.02 | 4.77 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 2.850 | N/A / N/A / N/A |
| Small Office or Shop | Solar only | 990.03 / 921.95 / 926.52 | 6.42 | -0.50 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 2.850 | N/A / N/A / N/A |
| Small Office or Shop | Battery only | 2163.93 / 2215.51 / 2031.79 | 6.11 | 8.29 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 0.000 | 0.300 / 0.300 / 0.508 |
| Small Office or Shop | Solar + battery | 864.92 / 905.71 / 732.95 | 15.26 | 19.07 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 0.000 | 0.591 / 0.364 / 0.804 |
| Mosque or Community Hall | Grid only | 2532.17 / 2613.67 / 2327.45 | 8.09 | 10.95 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 14.535 | N/A / N/A / N/A |
| Mosque or Community Hall | Solar only | 1896.07 / 1247.84 / 1320.59 | 30.35 | -5.83 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 10.475 | N/A / N/A / N/A |
| Mosque or Community Hall | Battery only | 2546.55 / 2630.28 / 2075.70 | 18.49 | 21.08 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 4.574 | 0.300 / 0.300 / 0.776 |
| Mosque or Community Hall | Solar + battery | 1139.84 / 590.64 / 715.57 | 37.22 | -21.15 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 13.944 / 6.040 / 0.225 | 1.335 / 1.126 / 0.900 |

| Preset / assets | Gross bills O / C / R | Inventory credits O / C / R | C lead minutes |
| --- | --- | --- | ---: |
| Household / Grid only | 1286.53 / 1732.02 / 1617.00 | 0.00 / 0.00 / 0.00 | 360 |
| Household / Solar only | 1097.87 / 1115.63 / 1270.73 | 0.00 / 0.00 / 0.00 | 360 |
| Household / Battery only | 1292.12 / 1743.09 / 1488.09 | 0.00 / 0.00 / 38.95 | 360 |
| Household / Solar + battery | 662.23 / 701.66 / 907.07 | 0.00 / 0.00 / 0.00 | 360 |
| Apartment / Grid only | 1121.89 / 1182.95 / 1073.80 | 0.00 / 0.00 / 0.00 | 360 |
| Apartment / Solar only | 1009.96 / 818.34 / 891.08 | 0.00 / 0.00 / 0.00 | 360 |
| Apartment / Battery only | 1127.43 / 1188.48 / 1009.01 | 0.00 / 0.00 / 18.32 | 360 |
| Apartment / Solar + battery | 808.84 / 758.17 / 758.84 | 0.00 / 0.00 / 18.32 | 360 |
| School or Institute / Grid only | 2715.79 / 2715.79 / 2715.79 | 0.00 / 0.00 / 0.00 | 0 |
| School or Institute / Solar only | 647.85 / 647.85 / 647.85 | 0.00 / 0.00 / 0.00 | 0 |
| School or Institute / Battery only | 2699.09 / 2699.09 / 2743.55 | 0.00 / 0.00 / 96.97 | 0 |
| School or Institute / Solar + battery | 159.57 / 159.57 / 230.71 | 16.47 / 16.47 / 71.80 | 0 |
| Clinic / Grid only | 3178.68 / 3178.68 / 2929.22 | 0.00 / 0.00 / 0.00 | 0 |
| Clinic / Solar only | 1546.05 / 1546.05 / 1296.58 | 0.00 / 0.00 / 0.00 | 0 |
| Clinic / Battery only | 3166.54 / 3166.54 / 2840.49 | 0.00 / 0.00 / 72.67 | 0 |
| Clinic / Solar + battery | 1427.88 / 1427.88 / 1116.22 | 0.00 / 0.00 / 72.67 | 0 |
| Small Office or Shop / Grid only | 2164.67 / 2204.45 / 2099.38 | 0.00 / 0.00 / 0.00 | 360 |
| Small Office or Shop / Solar only | 990.03 / 921.95 / 926.52 | 0.00 / 0.00 / 0.00 | 360 |
| Small Office or Shop / Battery only | 2163.93 / 2215.51 / 2081.59 | 0.00 / 0.00 / 49.81 | 360 |
| Small Office or Shop / Solar + battery | 864.92 / 905.71 / 782.76 | 0.00 / 0.00 / 49.81 | 360 |
| Mosque or Community Hall / Grid only | 2532.17 / 2613.67 / 2327.45 | 0.00 / 0.00 / 0.00 | 360 |
| Mosque or Community Hall / Solar only | 1896.07 / 1247.84 / 1320.59 | 0.00 / 0.00 / 0.00 | 360 |
| Mosque or Community Hall / Battery only | 2546.55 / 2630.28 / 2149.95 | 0.00 / 0.00 / 74.25 | 360 |
| Mosque or Community Hall / Solar + battery | 1139.84 / 590.64 / 715.57 | 0.00 / 0.00 / 0.00 | 360 |
