# M4 simulated baseline results

Reproduce from `backend/`: `uv run --locked python -m app.engine.baseline_report`.

Reference: Monday 2026-06-15, Asia/Karachi, seeded synthetic 48-hour weather (seed 42), 96 decision intervals, no outages, unchanged M1 presets/catalog. This is an offline simulation example, not a calibrated building prediction or a savings claim. All costs are simulated PKR/day, including actual terminal-restoration charging and prorated demand cost (default demand tariff zero). Net metering is disabled by default.

PV/battery capacities and inverter ratings retain each preset's approved values when present. Absent assets have zero capacity/power; no-asset cases use no inverter. Identical shared appliance schedules and occupied preferred-setpoint control apply to all four configurations. Grid bypass supplies remaining load, so asset removal changes the bill, not comfort, on this grid-available reference day.

Self-consumption = 100 × (direct PV + PV charged into storage) / potential PV energy; curtailment stays in the denominator and later storage losses are not deducted. N/A means zero potential PV. Comfort uses unrounded occupied interval-end temperatures. Comfort % and unmet degree-hours must always accompany costs.

| Preset | Configuration | Cost PKR | Comfort % | Unmet °C·h | PV self-use % | End SOC % | Feasible |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Household | Grid only | 992.87 | 57.89 | 48.057 | N/A | N/A | yes |
| Household | Solar only | 799.16 | 57.89 | 48.057 | 17.71 | N/A | yes |
| Household | Battery only | 1002.77 | 57.89 | 48.057 | N/A | 50.000000 | yes |
| Household | Solar + battery | 349.40 | 57.89 | 48.057 | 52.39 | 50.000000 | yes |
| Apartment | Grid only | 925.34 | 56.25 | 31.066 | N/A | N/A | yes |
| Apartment | Solar only | 813.41 | 56.25 | 31.066 | 25.58 | N/A | yes |
| Apartment | Battery only | 930.87 | 56.25 | 31.066 | N/A | 50.000000 | yes |
| Apartment | Solar + battery | 597.38 | 56.25 | 31.066 | 68.93 | 50.000000 | yes |
| School or Institute | Grid only | 2346.06 | 42.50 | 18.226 | N/A | N/A | yes |
| School or Institute | Solar only | 392.51 | 42.50 | 18.226 | 74.40 | N/A | yes |
| School or Institute | Battery only | 2329.36 | 42.50 | 18.226 | N/A | 50.000000 | yes |
| School or Institute | Solar + battery | 0.00 | 42.50 | 18.226 | 100.00 | 75.754320 | yes |
| Clinic | Grid only | 2757.99 | 5.92 | 89.190 | N/A | N/A | yes |
| Clinic | Solar only | 1214.31 | 5.92 | 89.190 | 88.19 | N/A | yes |
| Clinic | Battery only | 2745.85 | 5.92 | 89.190 | N/A | 50.000000 | yes |
| Clinic | Solar + battery | 1016.08 | 5.92 | 89.190 | 100.00 | 50.000000 | yes |
| Small Office or Shop | Grid only | 1817.96 | 0.00 | 61.128 | N/A | N/A | yes |
| Small Office or Shop | Solar only | 705.46 | 0.00 | 61.128 | 84.74 | N/A | yes |
| Small Office or Shop | Battery only | 1817.22 | 0.00 | 61.128 | N/A | 50.000000 | yes |
| Small Office or Shop | Solar + battery | 524.42 | 0.00 | 61.128 | 100.00 | 50.000000 | yes |
| Mosque or Community Hall | Grid only | 2221.09 | 14.29 | 12.818 | N/A | N/A | yes |
| Mosque or Community Hall | Solar only | 1623.84 | 14.29 | 12.818 | 27.30 | N/A | yes |
| Mosque or Community Hall | Battery only | 2237.69 | 14.29 | 12.818 | N/A | 50.000000 | yes |
| Mosque or Community Hall | Solar + battery | 982.13 | 14.29 | 12.818 | 54.30 | 50.000000 | yes |

## Comfort and sizing check

Every preset is below the 95% comfort goal. No defaults have been retuned. The table below separates startup delay from sustained capacity: an occupied start above the ceiling reveals warm-up before AC starts; peak steady cooling at preferred temperature includes envelope, background, occupied, served-appliance and solar heat. This is a sizing diagnostic, not the much larger first-step pull-down request.

| Preset / zone | Comfort % | Unmet °C·h | Warm occupancy starts / total | Installed cooling kW | Peak steady preferred kW | Proposed cooling kW if current envelope is retained |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Household / Living room | 33.33 | 36.765 | 1/2 | 3.50 | 7.28 | 8.50 |
| Household / Bedroom | 80.00 | 11.292 | 1/2 | 2.60 | 2.70 | 3.50 |
| Apartment / Main room | 56.25 | 31.066 | 1/2 | 3.50 | 5.81 | 7.00 |
| School or Institute / Classroom A | 70.83 | 0.800 | 0/1 | 7.00 | 12.49 | 14.50 |
| School or Institute / Classroom B | 70.83 | 0.800 | 0/1 | 7.00 | 12.49 | 14.50 |
| School or Institute / School office | 0.00 | 16.626 | 1/1 | 3.50 | 8.32 | 10.00 |
| Clinic / Waiting room | 18.75 | 19.183 | 0/1 | 5.00 | 9.43 | 11.00 |
| Clinic / Treatment room | 0.00 | 31.994 | 1/1 | 3.50 | 7.84 | 9.50 |
| Clinic / Dispensary | 0.00 | 38.013 | 1/1 | 2.60 | 6.44 | 7.50 |
| Small Office or Shop / Workspace | 0.00 | 18.605 | 1/1 | 5.00 | 9.02 | 10.50 |
| Small Office or Shop / Shop front | 0.00 | 42.523 | 1/1 | 3.50 | 8.86 | 10.50 |
| Mosque or Community Hall / Main hall | 14.29 | 12.818 | 2/3 | 14.00 | 17.31 | 20.00 |

## Proposals requiring approval

1. **Capacity:** if the current envelope/gain estimates are retained, consider the per-zone cooling capacities above: round 115% of the occupied peak steady preferred load up to 0.5 kW, never below existing capacity. The 15% headroom is a proposed estimate for recovery; it does not guarantee a pull-down time or 95% comfort. Keep COP unchanged initially and recompute rated electrical watts from capacity/COP. Review inverter/battery sizing after rerunning the revised cooling loads.
2. **Envelope calibration:** retain existing R/C until measured. Their current R values 1.2–2.5 °C/kW imply envelope conductance 400–833 W/K per zone. They are very leaky for small rooms and may explain excessive simulated cooling needs. Before purchasing equipment, propose a calibration experiment at R = 4.0 °C/kW for the household/apartment/clinic/office zones, R = 3.0 for school classrooms, and R = 2.0 for the hall, holding C and gains fixed. These are specific **unapproved what-if values**, not new defaults or measurements. Fit R, C and solar gains against indoor/outdoor measurements before selecting replacement defaults.
3. **Occupancy startup:** test a separate operator variant that starts cooling 60 minutes before occupied windows at the preferred setpoint (90 minutes for school classrooms/hall), without lowering it. Early cooling adds accounted energy and can reduce startup discomfort; it cannot fix sustained undersizing. This would change the approved occupancy-only baseline policy, so it needs approval and must remain a separately labelled variant. No pre-start or pre-cooling was used in these results.

## Interpretation and limits

Battery-only bills can exceed grid-only bills: the naive operator discharges without price awareness, then pays the current tariff and round-trip losses to restore SOC. A zero bill (for example an oversized solar/storage reference) is a calculated result; savings percentages against a zero/nonpositive reference are N/A. End SOC may exceed initial SOC when surplus solar remains stored; stored surplus receives no bill credit. The output records per-zone comfort, 96 reasons/explanations, all flows, and feasibility. Infeasible runs retain diagnostic costs/temperatures but are ineligible for savings comparisons.
