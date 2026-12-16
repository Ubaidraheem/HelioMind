# M5b fair cost comparison: all figures simulated

Reproduce from `backend/`: `uv run --locked python -m app.engine.rules_report`. Reference: Monday 2026-06-15, Asia/Karachi, synthetic seed 42, 48-hour weather / 96 dispatch steps, no outages. M4b and occupancy-only baseline controls are unchanged.

## Accounting and comfort references

Every strategy keeps its actual gross electricity bill. Comparison cost subtracts an explicitly estimated inventory credit: max(0, ending stored kWh - initial stored kWh), above a 1e-6 kWh numerical threshold, times the lowest dated off-peak import price times discharge efficiency. With default tariffs/efficiency this is about 33.203915 PKR per stored kWh. No off-peak label falls back to the minimum dated import price. All strategies use the same settings, with editable value override and multiplier. This is unrealized inventory value, not cash export revenue. The original lower terminal-SOC feasibility constraint still applies.

C uses **zero pre-start when O already comfort-matches R**, avoiding needless cooling. Otherwise it is a separate naive six-hour fixed-pre-start experiment: preferred setpoint during occupancy and the preceding six hours, restricted to occupied intervals inside this plan. It has no tariff awareness, setpoint lowering, peak relaxation or fan cycling; its battery routing is exactly the naive baseline. Lead time is one editable 360-minute value wherever preparation is needed, never selected by cost. The zero/six-hour choice is based only on comfort metrics. All references share initial state, physical models, jobs, weather and cost/credit calculation. A strict per-zone comfort-match check gates savings versus C; an unmatched reference is explicitly N/A. This is a commissioning example, not an optimal comfort baseline.

## Five mode parameter presets: editable estimates

| Mode | Pre-peak h / lower C | Peak relaxation C | Preferred offset C | Peak / night SOC % | Grid reserve % | Arbitrage requested |
| --- | --- | ---: | ---: | --- | ---: | --- |
| cost_saver | 2 / 1 | 1.9 | 0 | 90 / 55 | 0 | True |
| balanced | 3 / 1.5 | 1 | 0 | 90 / 65 | 0 | True |
| comfort_first | 4 / 2 | 0 | -0.5 | 100 / 80 | 0 | True |
| eco | 4 / 2 | 1.5 | 0 | 100 / 50 | 0 | False |
| outage_ready | 2 / 1 | 0.5 | 0 | 100 / 90 | 60 | True |

## Household solar+battery: simulated five-mode results

| Mode | Adjusted cost O / C / R | Savings vs O % | Savings vs C % | Rule bill / credit | Comfort % O / C / R | Rule peak kWh | Rule cycles | Rule final SOC % |
| --- | --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| cost_saver | 662.23 / 701.66 / 859.68 | -29.82 | -22.52 | 859.68 / 0.00 | 75.00 / 100.00 / 100.00 | 1.152 | 0.800 | 50.00 |
| balanced | 662.23 / 701.66 / 907.07 | -36.97 | -29.27 | 907.07 / 0.00 | 75.00 / 100.00 / 100.00 | 2.311 | 0.800 | 50.00 |
| comfort_first | 662.23 / 701.66 / 1117.66 | -68.77 | -59.29 | 1207.05 / 89.39 | 75.00 / 100.00 / 100.00 | 3.368 | 0.935 | 76.92 |
| eco | 662.23 / 701.66 / 834.52 | -26.02 | -18.94 | 834.52 / 0.00 | 75.00 / 100.00 / 100.00 | 0.676 | 0.800 | 50.00 |
| outage_ready | 662.23 / 701.66 / 1173.85 | -77.26 | -67.30 | 1295.81 / 121.96 | 75.00 / 100.00 / 100.00 | 5.758 | 0.649 | 86.73 |

## balanced: all 24 simulated comparisons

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

Cost wins vs O: 17/24; vs C: 15/24. Comfort-matched comparisons: 24/24.

## cost_saver: all 24 simulated comparisons

All figures are **simulated**. O = original occupancy-only baseline; C = comfort reference (zero lead if O already matches, otherwise fixed six-hour preferred-setpoint pre-start); R = rules. Costs are valuation-adjusted PKR/day (gross bill minus explicit terminal credit). Comfort % and degree-hours must match C before savings versus C are reported. N/A indicates an unmatched/infeasible or nonpositive-cost reference. Peak is peak-tariff grid kWh; cycles use the common internal-storage boundary.

| Preset | Assets | Cost O / C / R | Savings vs O % | Savings vs C % | Comfort % O / C / R | Unmet DH O / C / R | Peak kWh O / C / R | Cycles O / C / R |
| --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| Household | Grid only | 1286.53 / 1732.02 / 1570.37 | -22.06 | 9.33 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 7.793 | N/A / N/A / N/A |
| Household | Solar only | 1097.87 / 1115.63 / 1223.35 | -11.43 | -9.65 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 7.793 | N/A / N/A / N/A |
| Household | Battery only | 1292.12 / 1743.09 / 1400.02 | -8.35 | 19.68 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 1.152 | 0.300 / 0.300 / 0.774 |
| Household | Solar + battery | 662.23 / 701.66 / 859.68 | -29.82 | -22.52 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 5.138 / 5.658 / 1.152 | 1.100 / 1.100 / 0.800 |
| Apartment | Grid only | 1121.89 / 1182.95 / 1025.21 | 8.62 | 13.33 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 3.494 | N/A / N/A / N/A |
| Apartment | Solar only | 1009.96 / 818.34 / 842.50 | 16.58 | -2.95 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 3.494 | N/A / N/A / N/A |
| Apartment | Battery only | 1127.43 / 1188.48 / 941.35 | 16.50 | 20.79 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 0.173 | 0.300 / 0.300 / 0.829 |
| Apartment | Solar + battery | 808.84 / 758.17 / 672.73 | 16.83 | 11.27 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 7.750 / 5.171 / 0.173 | 1.100 / 0.608 / 0.929 |
| School or Institute | Grid only | 2715.79 / 2715.79 / 2715.79 | 0.00 | 0.00 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 1.581 | N/A / N/A / N/A |
| School or Institute | Solar only | 647.85 / 647.85 / 647.85 | 0.00 | 0.00 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 1.581 | N/A / N/A / N/A |
| School or Institute | Battery only | 2699.09 / 2699.09 / 2651.84 | 1.75 | 1.75 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 0.000 | 0.300 / 0.300 / 0.427 |
| School or Institute | Solar + battery | 143.10 / 143.10 / 158.91 | -11.05 | -11.05 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 | 0.575 / 0.575 / 0.534 |
| Clinic | Grid only | 3178.68 / 3178.68 / 2719.66 | 14.44 | 14.44 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 3.293 | N/A / N/A / N/A |
| Clinic | Solar only | 1546.05 / 1546.05 / 1087.03 | 29.69 | 29.69 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 3.293 | N/A / N/A / N/A |
| Clinic | Battery only | 3166.54 / 3166.54 / 2636.91 | 16.73 | 16.73 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 0.000 | 0.300 / 0.300 / 0.267 |
| Clinic | Solar + battery | 1427.88 / 1427.88 / 912.87 | 36.07 | 36.07 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 0.000 | 0.466 / 0.466 / 0.271 |
| Small Office or Shop | Grid only | 2164.67 / 2204.45 / 2037.23 | 5.89 | 7.59 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 1.894 | N/A / N/A / N/A |
| Small Office or Shop | Solar only | 990.03 / 921.95 / 864.37 | 12.69 | 6.25 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 1.894 | N/A / N/A / N/A |
| Small Office or Shop | Battery only | 2163.93 / 2215.51 / 1990.15 | 8.03 | 10.17 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 0.000 | 0.300 / 0.300 / 0.243 |
| Small Office or Shop | Solar + battery | 864.92 / 905.71 / 697.04 | 19.41 | 23.04 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 0.000 | 0.591 / 0.364 / 0.427 |
| Mosque or Community Hall | Grid only | 2532.17 / 2613.67 / 2144.30 | 15.32 | 17.96 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 11.718 | N/A / N/A / N/A |
| Mosque or Community Hall | Solar only | 1896.07 / 1247.84 / 1348.68 | 28.87 | -8.08 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 10.907 | N/A / N/A / N/A |
| Mosque or Community Hall | Battery only | 2546.55 / 2630.28 / 1887.07 | 25.90 | 28.26 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 1.756 | 0.300 / 0.300 / 0.727 |
| Mosque or Community Hall | Solar + battery | 1139.84 / 590.64 / 720.55 | 36.79 | -22.00 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 13.944 / 6.040 / 0.000 | 1.335 / 1.126 / 0.866 |

Cost wins vs O: 17/24; vs C: 16/24. Comfort-matched comparisons: 24/24.

## comfort_first: all 24 simulated comparisons

All figures are **simulated**. O = original occupancy-only baseline; C = comfort reference (zero lead if O already matches, otherwise fixed six-hour preferred-setpoint pre-start); R = rules. Costs are valuation-adjusted PKR/day (gross bill minus explicit terminal credit). Comfort % and degree-hours must match C before savings versus C are reported. N/A indicates an unmatched/infeasible or nonpositive-cost reference. Peak is peak-tariff grid kWh; cycles use the common internal-storage boundary.

| Preset | Assets | Cost O / C / R | Savings vs O % | Savings vs C % | Comfort % O / C / R | Unmet DH O / C / R | Peak kWh O / C / R | Cycles O / C / R |
| --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| Household | Grid only | 1286.53 / 1732.02 / 1731.94 | -34.62 | 0.00 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 10.984 | N/A / N/A / N/A |
| Household | Solar only | 1097.87 / 1115.63 / 1379.68 | -25.67 | -23.67 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 10.957 | N/A / N/A / N/A |
| Household | Battery only | 1292.12 / 1743.09 / 1543.70 | -19.47 | 11.44 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 3.395 | 0.300 / 0.300 / 0.935 |
| Household | Solar + battery | 662.23 / 701.66 / 1117.66 | -68.77 | -59.29 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 5.138 / 5.658 / 3.368 | 1.100 / 1.100 / 0.935 |
| Apartment | Grid only | 1121.89 / 1182.95 / 1177.40 | -4.95 | 0.47 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 6.492 | N/A / N/A / N/A |
| Apartment | Solar only | 1009.96 / 818.34 / 1005.32 | 0.46 | -22.85 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 6.492 | N/A / N/A / N/A |
| Apartment | Battery only | 1127.43 / 1188.48 / 1083.85 | 3.87 | 8.80 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 2.698 | 0.300 / 0.300 / 0.971 |
| Apartment | Solar + battery | 808.84 / 758.17 / 874.87 | -8.16 | -15.39 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 7.750 / 5.171 / 2.698 | 1.100 / 0.608 / 0.971 |
| School or Institute | Grid only | 2715.79 / 2715.79 / 2850.46 | -4.96 | -4.96 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 1.581 | N/A / N/A / N/A |
| School or Institute | Solar only | 647.85 / 647.85 / 772.25 | -19.20 | -19.20 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 1.581 | N/A / N/A / N/A |
| School or Institute | Battery only | 2699.09 / 2699.09 / 2774.33 | -2.79 | -2.79 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 0.000 | 0.300 / 0.300 / 0.792 |
| School or Institute | Solar + battery | 143.10 / 143.10 / 259.11 | -81.07 | -81.07 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 | 0.575 / 0.575 / 0.906 |
| Clinic | Grid only | 3178.68 / 3178.68 / 3319.85 | -4.44 | -4.44 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 10.667 | N/A / N/A / N/A |
| Clinic | Solar only | 1546.05 / 1546.05 / 1676.21 | -8.42 | -8.42 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 10.667 | N/A / N/A / N/A |
| Clinic | Battery only | 3166.54 / 3166.54 / 3066.08 | 3.17 | 3.17 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 0.312 | 0.300 / 0.300 / 0.878 |
| Clinic | Solar + battery | 1427.88 / 1427.88 / 1337.42 | 6.34 | 6.34 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 0.312 | 0.466 / 0.466 / 0.900 |
| Small Office or Shop | Grid only | 2164.67 / 2204.45 / 2247.87 | -3.84 | -1.97 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 3.987 | N/A / N/A / N/A |
| Small Office or Shop | Solar only | 990.03 / 921.95 / 1073.61 | -8.44 | -16.45 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 3.987 | N/A / N/A / N/A |
| Small Office or Shop | Battery only | 2163.93 / 2215.51 / 2148.67 | 0.71 | 3.02 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 0.078 | 0.300 / 0.300 / 0.827 |
| Small Office or Shop | Solar + battery | 864.92 / 905.71 / 886.50 | -2.49 | 2.12 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 0.078 | 0.591 / 0.364 / 1.033 |
| Mosque or Community Hall | Grid only | 2532.17 / 2613.67 / 2623.99 | -3.63 | -0.39 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 19.020 | N/A / N/A / N/A |
| Mosque or Community Hall | Solar only | 1896.07 / 1247.84 / 1472.16 | 22.36 | -17.98 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 13.533 | N/A / N/A / N/A |
| Mosque or Community Hall | Battery only | 2546.55 / 2630.28 / 2343.34 | 7.98 | 10.91 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 7.636 | 0.300 / 0.300 / 0.950 |
| Mosque or Community Hall | Solar + battery | 1139.84 / 590.64 / 1080.83 | 5.18 | -82.99 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 13.944 / 6.040 / 2.149 | 1.335 / 1.126 / 0.950 |

Cost wins vs O: 8/24; vs C: 9/24. Comfort-matched comparisons: 24/24.

## eco: all 24 simulated comparisons

All figures are **simulated**. O = original occupancy-only baseline; C = comfort reference (zero lead if O already matches, otherwise fixed six-hour preferred-setpoint pre-start); R = rules. Costs are valuation-adjusted PKR/day (gross bill minus explicit terminal credit). Comfort % and degree-hours must match C before savings versus C are reported. N/A indicates an unmatched/infeasible or nonpositive-cost reference. Peak is peak-tariff grid kWh; cycles use the common internal-storage boundary.

| Preset | Assets | Cost O / C / R | Savings vs O % | Savings vs C % | Comfort % O / C / R | Unmet DH O / C / R | Peak kWh O / C / R | Cycles O / C / R |
| --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| Household | Grid only | 1286.53 / 1732.02 / 1588.03 | -23.44 | 8.31 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 8.254 | N/A / N/A / N/A |
| Household | Solar only | 1097.87 / 1115.63 / 1217.15 | -10.87 | -9.10 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 8.265 | N/A / N/A / N/A |
| Household | Battery only | 1292.12 / 1743.09 / 1514.92 | -17.24 | 13.09 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 5.408 | 0.300 / 0.300 / 0.333 |
| Household | Solar + battery | 662.23 / 701.66 / 834.52 | -26.02 | -18.94 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 5.138 / 5.658 / 0.676 | 1.100 / 1.100 / 0.800 |
| Apartment | Grid only | 1121.89 / 1182.95 / 1049.73 | 6.43 | 11.26 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 4.057 | N/A / N/A / N/A |
| Apartment | Solar only | 1009.96 / 818.34 / 867.01 | 14.15 | -5.95 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 4.057 | N/A / N/A / N/A |
| Apartment | Battery only | 1127.43 / 1188.48 / 1014.12 | 10.05 | 14.67 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 2.634 | 0.300 / 0.300 / 0.384 |
| Apartment | Solar + battery | 808.84 / 758.17 / 677.24 | 16.27 | 10.68 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 7.750 / 5.171 / 0.263 | 1.100 / 0.608 / 0.884 |
| School or Institute | Grid only | 2715.79 / 2715.79 / 2715.79 | 0.00 | 0.00 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 1.581 | N/A / N/A / N/A |
| School or Institute | Solar only | 647.85 / 647.85 / 647.85 | 0.00 | 0.00 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 1.581 | N/A / N/A / N/A |
| School or Institute | Battery only | 2699.09 / 2699.09 / 2653.49 | 1.69 | 1.69 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 0.000 | 0.300 / 0.300 / 0.356 |
| School or Institute | Solar + battery | 143.10 / 143.10 / 158.91 | -11.05 | -11.05 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 | 0.575 / 0.575 / 0.534 |
| Clinic | Grid only | 3178.68 / 3178.68 / 2802.99 | 11.82 | 11.82 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 4.575 | N/A / N/A / N/A |
| Clinic | Solar only | 1546.05 / 1546.05 / 1170.36 | 24.30 | 24.30 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 4.575 | N/A / N/A / N/A |
| Clinic | Battery only | 3166.54 / 3166.54 / 2691.97 | 14.99 | 14.99 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 0.306 | 0.300 / 0.300 / 0.308 |
| Clinic | Solar + battery | 1427.88 / 1427.88 / 960.41 | 32.74 | 32.74 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 0.000 | 0.466 / 0.466 / 0.342 |
| Small Office or Shop | Grid only | 2164.67 / 2204.45 / 2063.79 | 4.66 | 6.38 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 2.303 | N/A / N/A / N/A |
| Small Office or Shop | Solar only | 990.03 / 921.95 / 890.93 | 10.01 | 3.36 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 2.303 | N/A / N/A / N/A |
| Small Office or Shop | Battery only | 2163.93 / 2215.51 / 2004.20 | 7.38 | 9.54 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 0.000 | 0.300 / 0.300 / 0.257 |
| Small Office or Shop | Solar + battery | 864.92 / 905.71 / 712.94 | 17.57 | 21.28 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 0.000 | 0.591 / 0.364 / 0.470 |
| Mosque or Community Hall | Grid only | 2532.17 / 2613.67 / 2226.09 | 12.09 | 14.83 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 12.976 | N/A / N/A / N/A |
| Mosque or Community Hall | Solar only | 1896.07 / 1247.84 / 1004.98 | 47.00 | 19.46 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 8.137 | N/A / N/A / N/A |
| Mosque or Community Hall | Battery only | 2546.55 / 2630.28 / 2114.72 | 16.96 | 19.60 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 8.707 | 0.300 / 0.300 / 0.302 |
| Mosque or Community Hall | Solar + battery | 1139.84 / 590.64 / 516.18 | 54.71 | 12.61 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 13.944 / 6.040 / 0.000 | 1.335 / 1.126 / 0.578 |

Cost wins vs O: 17/24; vs C: 18/24. Comfort-matched comparisons: 24/24.

## outage_ready: all 24 simulated comparisons

All figures are **simulated**. O = original occupancy-only baseline; C = comfort reference (zero lead if O already matches, otherwise fixed six-hour preferred-setpoint pre-start); R = rules. Costs are valuation-adjusted PKR/day (gross bill minus explicit terminal credit). Comfort % and degree-hours must match C before savings versus C are reported. N/A indicates an unmatched/infeasible or nonpositive-cost reference. Peak is peak-tariff grid kWh; cycles use the common internal-storage boundary.

| Preset | Assets | Cost O / C / R | Savings vs O % | Savings vs C % | Comfort % O / C / R | Unmet DH O / C / R | Peak kWh O / C / R | Cycles O / C / R |
| --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| Household | Grid only | 1286.53 / 1732.02 / 1640.88 | -27.54 | 5.26 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 9.553 | N/A / N/A / N/A |
| Household | Solar only | 1097.87 / 1115.63 / 1293.87 | -17.85 | -15.98 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 9.553 | N/A / N/A / N/A |
| Household | Battery only | 1292.12 / 1743.09 / 1557.76 | -20.56 | 10.63 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 10.124 / 9.834 / 5.758 | 0.300 / 0.300 / 0.649 |
| Household | Solar + battery | 662.23 / 701.66 / 1173.85 | -77.26 | -67.30 | 75.00 / 100.00 / 100.00 | 16.712 / 0.000 / 0.000 | 5.138 / 5.658 / 5.758 | 1.100 / 1.100 / 0.649 |
| Apartment | Grid only | 1121.89 / 1182.95 / 1098.30 | 2.10 | 7.16 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 5.286 | N/A / N/A / N/A |
| Apartment | Solar only | 1009.96 / 818.34 / 915.58 | 9.35 | -11.88 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 5.286 | N/A / N/A / N/A |
| Apartment | Battery only | 1127.43 / 1188.48 / 1057.68 | 6.19 | 11.01 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 9.545 / 5.171 / 3.388 | 0.300 / 0.300 / 0.684 |
| Apartment | Solar + battery | 808.84 / 758.17 / 856.51 | -5.89 | -12.97 | 81.25 / 100.00 / 100.00 | 7.358 / 0.000 / 0.000 | 7.750 / 5.171 / 3.388 | 1.100 / 0.608 / 0.684 |
| School or Institute | Grid only | 2715.79 / 2715.79 / 2715.79 | 0.00 | 0.00 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 1.581 | N/A / N/A / N/A |
| School or Institute | Solar only | 647.85 / 647.85 / 647.85 | 0.00 | 0.00 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 1.581 | N/A / N/A / N/A |
| School or Institute | Battery only | 2699.09 / 2699.09 / 2682.88 | 0.60 | 0.60 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 1.581 / 1.581 / 0.000 | 0.300 / 0.300 / 0.544 |
| School or Institute | Solar + battery | 143.10 / 143.10 / 279.16 | -95.08 | -95.08 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 | 0.575 / 0.575 / 0.681 |
| Clinic | Grid only | 3178.68 / 3178.68 / 3053.59 | 3.94 | 3.94 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 8.430 | N/A / N/A / N/A |
| Clinic | Solar only | 1546.05 / 1546.05 / 1420.96 | 8.09 | 8.09 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 8.430 | N/A / N/A / N/A |
| Clinic | Battery only | 3166.54 / 3166.54 / 2927.55 | 7.55 | 7.55 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 2.738 | 0.300 / 0.300 / 0.608 |
| Clinic | Solar + battery | 1427.88 / 1427.88 / 1239.58 | 13.19 | 13.19 | 100.00 / 100.00 / 100.00 | 0.000 / 0.000 / 0.000 | 10.354 / 10.354 / 2.738 | 0.466 / 0.466 / 0.608 |
| Small Office or Shop | Grid only | 2164.67 / 2204.45 / 2133.23 | 1.45 | 3.23 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 3.371 | N/A / N/A / N/A |
| Small Office or Shop | Solar only | 990.03 / 921.95 / 960.37 | 3.00 | -4.17 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 3.371 | N/A / N/A / N/A |
| Small Office or Shop | Battery only | 2163.93 / 2215.51 / 2060.50 | 4.78 | 7.00 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 0.000 | 0.300 / 0.300 / 0.574 |
| Small Office or Shop | Solar + battery | 864.92 / 905.71 / 850.75 | 1.64 | 6.07 | 98.68 / 100.00 / 100.00 | 0.075 / 0.000 / 0.000 | 3.909 / 3.909 / 0.000 | 0.591 / 0.364 / 0.574 |
| Mosque or Community Hall | Grid only | 2532.17 / 2613.67 / 2426.58 | 4.17 | 7.16 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 16.060 | N/A / N/A / N/A |
| Mosque or Community Hall | Solar only | 1896.07 / 1247.84 / 1632.34 | 13.91 | -30.81 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 15.271 | N/A / N/A / N/A |
| Mosque or Community Hall | Battery only | 2546.55 / 2630.28 / 2300.19 | 9.67 | 12.55 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 19.328 / 13.283 / 10.368 | 0.300 / 0.300 / 0.602 |
| Mosque or Community Hall | Solar + battery | 1139.84 / 590.64 / 1450.61 | -27.26 | -145.60 | 89.29 / 100.00 / 100.00 | 0.161 / 0.000 / 0.000 | 13.944 / 6.040 / 9.579 | 1.335 / 1.126 / 0.602 |

Cost wins vs O: 15/24; vs C: 14/24. Comfort-matched comparisons: 24/24.

## Every rule loss versus comfort-matched C: simulated reasons

These are observed accounting differences, not preset-specific branches. Component deltas reconcile exactly: delta import cost - delta export credit + delta demand cost - delta terminal credit = delta adjusted cost. More cooling or reserve is not free even at identical occupied band-comfort scores.

| Mode / preset / assets | Adjusted cost R-C | Import / export / demand / stock-credit deltas | Served kWh R-C | Grid kWh R-C | Reason |
| --- | ---: | --- | ---: | ---: | --- |
| cost_saver / Household / Solar only | +107.712 | +107.712 / +0.000 / +0.000 / +0.000 | -2.526 | +3.460 | more grid energy after PV/storage timing and losses |
| cost_saver / Household / Solar + battery | +158.026 | +158.026 / +0.000 / +0.000 / +0.000 | -2.526 | +6.306 | more grid energy after PV/storage timing and losses |
| cost_saver / Apartment / Solar only | +24.157 | +24.157 / +0.000 / +0.000 / +0.000 | -2.382 | +1.660 | more grid energy after PV/storage timing and losses |
| cost_saver / School or Institute / Solar + battery | +15.810 | +71.145 / +0.000 / +0.000 / +55.335 | +0.000 | +1.581 | more grid energy after PV/storage timing and losses; extra terminal inventory already credited |
| cost_saver / Mosque or Community Hall / Solar only | +100.835 | +100.835 / +0.000 / +0.000 / +0.000 | -9.652 | +3.243 | more grid energy after PV/storage timing and losses |
| cost_saver / Mosque or Community Hall / Solar + battery | +129.916 | +129.916 / +0.000 / +0.000 / +0.000 | -9.726 | +6.332 | more grid energy after PV/storage timing and losses |
| balanced / Household / Solar only | +155.094 | +155.094 / +0.000 / +0.000 / +0.000 | -2.165 | +3.821 | more grid energy after PV/storage timing and losses |
| balanced / Household / Solar + battery | +205.408 | +205.408 / +0.000 / +0.000 / +0.000 | -2.165 | +6.667 | more grid energy after PV/storage timing and losses |
| balanced / Apartment / Solar only | +72.742 | +72.742 / +0.000 / +0.000 / +0.000 | -1.998 | +2.044 | more grid energy after PV/storage timing and losses |
| balanced / School or Institute / Solar + battery | +15.810 | +71.145 / +0.000 / +0.000 / +55.335 | +0.000 | +1.581 | more grid energy after PV/storage timing and losses; extra terminal inventory already credited |
| balanced / Small Office or Shop / Solar only | +4.567 | +4.567 / +0.000 / +0.000 / +0.000 | -2.361 | +0.076 | more grid energy after PV/storage timing and losses |
| balanced / Mosque or Community Hall / Solar only | +72.748 | +72.748 / +0.000 / +0.000 / +0.000 | -6.204 | +2.811 | more grid energy after PV/storage timing and losses |
| balanced / Mosque or Community Hall / Solar + battery | +124.936 | +124.936 / +0.000 / +0.000 / +0.000 | -5.976 | +6.256 | more grid energy after PV/storage timing and losses |
| comfort_first / Household / Solar only | +264.048 | +264.048 / +0.000 / +0.000 / +0.000 | -0.070 | +5.292 | more grid energy after PV/storage timing and losses; more peak-period imports; cooler occupied preference than C |
| comfort_first / Household / Solar + battery | +416.001 | +505.389 / +0.000 / +0.000 / +89.388 | -0.070 | +14.138 | more grid energy after PV/storage timing and losses; cooler occupied preference than C; extra terminal inventory already credited |
| comfort_first / Apartment / Solar only | +186.977 | +186.977 / +0.000 / +0.000 / +0.000 | -0.538 | +3.740 | more grid energy after PV/storage timing and losses; more peak-period imports; cooler occupied preference than C |
| comfort_first / Apartment / Solar + battery | +116.701 | +159.587 / +0.000 / +0.000 / +42.886 | -0.538 | +5.793 | more grid energy after PV/storage timing and losses; cooler occupied preference than C; extra terminal inventory already credited |
| comfort_first / School or Institute / Grid only | +134.668 | +134.668 / +0.000 / +0.000 / +0.000 | +2.993 | +2.993 | More actual electrical service/preparation; more grid energy after PV/storage timing and losses; cooler occupied preference than C |
| comfort_first / School or Institute / Solar only | +124.394 | +124.394 / +0.000 / +0.000 / +0.000 | +2.993 | +2.764 | More actual electrical service/preparation; more grid energy after PV/storage timing and losses; cooler occupied preference than C |
| comfort_first / School or Institute / Battery only | +75.240 | +271.825 / +0.000 / +0.000 / +196.585 | +2.993 | +9.958 | More actual electrical service/preparation; more grid energy after PV/storage timing and losses; cooler occupied preference than C; extra terminal inventory already credited |
| comfort_first / School or Institute / Solar + battery | +116.010 | +298.766 / +0.000 / +0.000 / +182.756 | +2.993 | +9.201 | More actual electrical service/preparation; more grid energy after PV/storage timing and losses; cooler occupied preference than C; extra terminal inventory already credited |
| comfort_first / Clinic / Grid only | +141.167 | +141.167 / +0.000 / +0.000 / +0.000 | +2.998 | +2.998 | More actual electrical service/preparation; more grid energy after PV/storage timing and losses; more peak-period imports; cooler occupied preference than C |
| comfort_first / Clinic / Solar only | +130.168 | +130.168 / +0.000 / +0.000 / +0.000 | +2.998 | +2.754 | More actual electrical service/preparation; more grid energy after PV/storage timing and losses; more peak-period imports; cooler occupied preference than C |
| comfort_first / Small Office or Shop / Grid only | +43.428 | +43.428 / +0.000 / +0.000 / +0.000 | +0.434 | +0.434 | More actual electrical service/preparation; more grid energy after PV/storage timing and losses; more peak-period imports; cooler occupied preference than C |
| comfort_first / Small Office or Shop / Solar only | +151.663 | +151.663 / +0.000 / +0.000 / +0.000 | +0.434 | +2.839 | More actual electrical service/preparation; more grid energy after PV/storage timing and losses; more peak-period imports; cooler occupied preference than C |
| comfort_first / Mosque or Community Hall / Grid only | +10.320 | +10.320 / +0.000 / +0.000 / +0.000 | -2.067 | -2.067 | more peak-period imports; cooler occupied preference than C |
| comfort_first / Mosque or Community Hall / Solar only | +224.316 | +224.316 / +0.000 / +0.000 / +0.000 | -0.204 | +5.127 | more grid energy after PV/storage timing and losses; more peak-period imports; cooler occupied preference than C |
| comfort_first / Mosque or Community Hall / Solar + battery | +490.190 | +639.149 / +0.000 / +0.000 / +148.958 | -0.204 | +19.240 | more grid energy after PV/storage timing and losses; cooler occupied preference than C; extra terminal inventory already credited |
| eco / Household / Solar only | +101.518 | +101.518 / +0.000 / +0.000 / +0.000 | -2.131 | +3.035 | more grid energy after PV/storage timing and losses |
| eco / Household / Solar + battery | +132.859 | +132.859 / +0.000 / +0.000 / +0.000 | -2.131 | +5.881 | more grid energy after PV/storage timing and losses |
| eco / Apartment / Solar only | +48.672 | +48.672 / +0.000 / +0.000 / +0.000 | -2.164 | +1.878 | more grid energy after PV/storage timing and losses |
| eco / School or Institute / Solar + battery | +15.810 | +71.145 / +0.000 / +0.000 / +55.335 | +0.000 | +1.581 | more grid energy after PV/storage timing and losses; extra terminal inventory already credited |
| outage_ready / Household / Solar only | +178.231 | +178.231 / +0.000 / +0.000 / +0.000 | -2.019 | +3.967 | more grid energy after PV/storage timing and losses |
| outage_ready / Household / Solar + battery | +472.192 | +594.156 / +0.000 / +0.000 / +121.963 | -2.019 | +14.548 | more grid energy after PV/storage timing and losses; more peak-period imports; higher on-grid preparedness reserve; extra terminal inventory already credited |
| outage_ready / Apartment / Solar only | +97.239 | +97.239 / +0.000 / +0.000 / +0.000 | -1.829 | +2.213 | more grid energy after PV/storage timing and losses; more peak-period imports |
| outage_ready / Apartment / Solar + battery | +98.340 | +164.748 / +0.000 / +0.000 / +66.408 | -1.829 | +5.351 | more grid energy after PV/storage timing and losses; higher on-grid preparedness reserve; extra terminal inventory already credited |
| outage_ready / School or Institute / Solar + battery | +136.056 | +385.220 / +0.000 / +0.000 / +249.164 | +0.000 | +10.906 | more grid energy after PV/storage timing and losses; higher on-grid preparedness reserve; extra terminal inventory already credited |
| outage_ready / Small Office or Shop / Solar only | +38.422 | +38.422 / +0.000 / +0.000 / +0.000 | -1.840 | +0.596 | more grid energy after PV/storage timing and losses |
| outage_ready / Mosque or Community Hall / Solar only | +384.494 | +384.494 / +0.000 / +0.000 / +0.000 | -5.288 | +7.607 | more grid energy after PV/storage timing and losses; more peak-period imports |
| outage_ready / Mosque or Community Hall / Solar + battery | +859.971 | +1059.195 / +0.000 / +0.000 / +199.223 | -5.288 | +24.266 | more grid energy after PV/storage timing and losses; more peak-period imports; higher on-grid preparedness reserve; extra terminal inventory already credited |

Losses versus C: 40/120. Unmatched references: 0.

## Symmetric gross-bill / terminal-credit audit: all figures simulated

| Mode / preset / assets | Gross bills O / C / R | Credits O / C / R | Final stored kWh O / C / R | C lead minutes |
| --- | --- | --- | --- | ---: |
| cost_saver / Household / Grid only | 1286.53 / 1732.02 / 1570.37 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| cost_saver / Household / Solar only | 1097.87 / 1115.63 / 1223.35 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| cost_saver / Household / Battery only | 1292.12 / 1743.09 / 1405.77 | 0.00 / 0.00 / 5.75 | 5.000 / 5.000 / 5.173 | 360 |
| cost_saver / Household / Solar + battery | 662.23 / 701.66 / 859.68 | 0.00 / 0.00 / 0.00 | 5.000 / 5.000 / 5.000 | 360 |
| cost_saver / Apartment / Grid only | 1121.89 / 1182.95 / 1025.21 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| cost_saver / Apartment / Solar only | 1009.96 / 818.34 / 842.50 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| cost_saver / Apartment / Battery only | 1127.43 / 1188.48 / 949.66 | 0.00 / 0.00 / 8.30 | 2.500 / 2.500 / 2.750 | 360 |
| cost_saver / Apartment / Solar + battery | 808.84 / 758.17 / 681.03 | 0.00 / 0.00 / 8.30 | 2.500 / 2.500 / 2.750 | 360 |
| cost_saver / School or Institute / Grid only | 2715.79 / 2715.79 / 2715.79 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| cost_saver / School or Institute / Solar only | 647.85 / 647.85 / 647.85 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| cost_saver / School or Institute / Battery only | 2699.09 / 2699.09 / 2685.04 | 0.00 / 0.00 / 33.20 | 10.000 / 10.000 / 11.000 | 0 |
| cost_saver / School or Institute / Solar + battery | 159.57 / 159.57 / 230.71 | 16.47 / 16.47 / 71.80 | 10.496 / 10.496 / 12.162 | 0 |
| cost_saver / Clinic / Grid only | 3178.68 / 3178.68 / 2719.66 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| cost_saver / Clinic / Solar only | 1546.05 / 1546.05 / 1087.03 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| cost_saver / Clinic / Battery only | 3166.54 / 3166.54 / 2659.77 | 0.00 / 0.00 / 22.87 | 7.500 / 7.500 / 8.189 | 0 |
| cost_saver / Clinic / Solar + battery | 1427.88 / 1427.88 / 935.74 | 0.00 / 0.00 / 22.87 | 7.500 / 7.500 / 8.189 | 0 |
| cost_saver / Small Office or Shop / Grid only | 2164.67 / 2204.45 / 2037.23 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| cost_saver / Small Office or Shop / Solar only | 990.03 / 921.95 / 864.37 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| cost_saver / Small Office or Shop / Battery only | 2163.93 / 2215.51 / 2004.32 | 0.00 / 0.00 / 14.17 | 5.000 / 5.000 / 5.427 | 360 |
| cost_saver / Small Office or Shop / Solar + battery | 864.92 / 905.71 / 697.04 | 0.00 / 0.00 / 0.00 | 5.000 / 5.000 / 5.000 | 360 |
| cost_saver / Mosque or Community Hall / Grid only | 2532.17 / 2613.67 / 2144.30 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| cost_saver / Mosque or Community Hall / Solar only | 1896.07 / 1247.84 / 1348.68 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| cost_saver / Mosque or Community Hall / Battery only | 2546.55 / 2630.28 / 1911.97 | 0.00 / 0.00 / 24.90 | 7.500 / 7.500 / 8.250 | 360 |
| cost_saver / Mosque or Community Hall / Solar + battery | 1139.84 / 590.64 / 720.55 | 0.00 / 0.00 / 0.00 | 7.500 / 7.500 / 7.500 | 360 |
| balanced / Household / Grid only | 1286.53 / 1732.02 / 1617.00 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| balanced / Household / Solar only | 1097.87 / 1115.63 / 1270.73 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| balanced / Household / Battery only | 1292.12 / 1743.09 / 1488.09 | 0.00 / 0.00 / 38.95 | 5.000 / 5.000 / 6.173 | 360 |
| balanced / Household / Solar + battery | 662.23 / 701.66 / 907.07 | 0.00 / 0.00 / 0.00 | 5.000 / 5.000 / 5.000 | 360 |
| balanced / Apartment / Grid only | 1121.89 / 1182.95 / 1073.80 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| balanced / Apartment / Solar only | 1009.96 / 818.34 / 891.08 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| balanced / Apartment / Battery only | 1127.43 / 1188.48 / 1009.01 | 0.00 / 0.00 / 18.32 | 2.500 / 2.500 / 3.052 | 360 |
| balanced / Apartment / Solar + battery | 808.84 / 758.17 / 758.84 | 0.00 / 0.00 / 18.32 | 2.500 / 2.500 / 3.052 | 360 |
| balanced / School or Institute / Grid only | 2715.79 / 2715.79 / 2715.79 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| balanced / School or Institute / Solar only | 647.85 / 647.85 / 647.85 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| balanced / School or Institute / Battery only | 2699.09 / 2699.09 / 2743.55 | 0.00 / 0.00 / 96.97 | 10.000 / 10.000 / 12.921 | 0 |
| balanced / School or Institute / Solar + battery | 159.57 / 159.57 / 230.71 | 16.47 / 16.47 / 71.80 | 10.496 / 10.496 / 12.162 | 0 |
| balanced / Clinic / Grid only | 3178.68 / 3178.68 / 2929.22 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| balanced / Clinic / Solar only | 1546.05 / 1546.05 / 1296.58 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| balanced / Clinic / Battery only | 3166.54 / 3166.54 / 2840.49 | 0.00 / 0.00 / 72.67 | 7.500 / 7.500 / 9.689 | 0 |
| balanced / Clinic / Solar + battery | 1427.88 / 1427.88 / 1116.22 | 0.00 / 0.00 / 72.67 | 7.500 / 7.500 / 9.689 | 0 |
| balanced / Small Office or Shop / Grid only | 2164.67 / 2204.45 / 2099.38 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| balanced / Small Office or Shop / Solar only | 990.03 / 921.95 / 926.52 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| balanced / Small Office or Shop / Battery only | 2163.93 / 2215.51 / 2081.59 | 0.00 / 0.00 / 49.81 | 5.000 / 5.000 / 6.500 | 360 |
| balanced / Small Office or Shop / Solar + battery | 864.92 / 905.71 / 782.76 | 0.00 / 0.00 / 49.81 | 5.000 / 5.000 / 6.500 | 360 |
| balanced / Mosque or Community Hall / Grid only | 2532.17 / 2613.67 / 2327.45 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| balanced / Mosque or Community Hall / Solar only | 1896.07 / 1247.84 / 1320.59 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| balanced / Mosque or Community Hall / Battery only | 2546.55 / 2630.28 / 2149.95 | 0.00 / 0.00 / 74.25 | 7.500 / 7.500 / 9.736 | 360 |
| balanced / Mosque or Community Hall / Solar + battery | 1139.84 / 590.64 / 715.57 | 0.00 / 0.00 / 0.00 | 7.500 / 7.500 / 7.500 | 360 |
| comfort_first / Household / Grid only | 1286.53 / 1732.02 / 1731.94 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| comfort_first / Household / Solar only | 1097.87 / 1115.63 / 1379.68 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| comfort_first / Household / Battery only | 1292.12 / 1743.09 / 1633.09 | 0.00 / 0.00 / 89.39 | 5.000 / 5.000 / 7.692 | 360 |
| comfort_first / Household / Solar + battery | 662.23 / 701.66 / 1207.05 | 0.00 / 0.00 / 89.39 | 5.000 / 5.000 / 7.692 | 360 |
| comfort_first / Apartment / Grid only | 1121.89 / 1182.95 / 1177.40 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| comfort_first / Apartment / Solar only | 1009.96 / 818.34 / 1005.32 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| comfort_first / Apartment / Battery only | 1127.43 / 1188.48 / 1126.73 | 0.00 / 0.00 / 42.89 | 2.500 / 2.500 / 3.792 | 360 |
| comfort_first / Apartment / Solar + battery | 808.84 / 758.17 / 917.76 | 0.00 / 0.00 / 42.89 | 2.500 / 2.500 / 3.792 | 360 |
| comfort_first / School or Institute / Grid only | 2715.79 / 2715.79 / 2850.46 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| comfort_first / School or Institute / Solar only | 647.85 / 647.85 / 772.25 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| comfort_first / School or Institute / Battery only | 2699.09 / 2699.09 / 2970.92 | 0.00 / 0.00 / 196.59 | 10.000 / 10.000 / 15.921 | 0 |
| comfort_first / School or Institute / Solar + battery | 159.57 / 159.57 / 458.34 | 16.47 / 16.47 / 199.22 | 10.496 / 10.496 / 16.000 | 0 |
| comfort_first / Clinic / Grid only | 3178.68 / 3178.68 / 3319.85 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| comfort_first / Clinic / Solar only | 1546.05 / 1546.05 / 1676.21 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| comfort_first / Clinic / Battery only | 3166.54 / 3166.54 / 3215.50 | 0.00 / 0.00 / 149.42 | 7.500 / 7.500 / 12.000 | 0 |
| comfort_first / Clinic / Solar + battery | 1427.88 / 1427.88 / 1486.84 | 0.00 / 0.00 / 149.42 | 7.500 / 7.500 / 12.000 | 0 |
| comfort_first / Small Office or Shop / Grid only | 2164.67 / 2204.45 / 2247.87 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| comfort_first / Small Office or Shop / Solar only | 990.03 / 921.95 / 1073.61 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| comfort_first / Small Office or Shop / Battery only | 2163.93 / 2215.51 / 2245.85 | 0.00 / 0.00 / 97.18 | 5.000 / 5.000 / 7.927 | 360 |
| comfort_first / Small Office or Shop / Solar + battery | 864.92 / 905.71 / 983.68 | 0.00 / 0.00 / 97.18 | 5.000 / 5.000 / 7.927 | 360 |
| comfort_first / Mosque or Community Hall / Grid only | 2532.17 / 2613.67 / 2623.99 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| comfort_first / Mosque or Community Hall / Solar only | 1896.07 / 1247.84 / 1472.16 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| comfort_first / Mosque or Community Hall / Battery only | 2546.55 / 2630.28 / 2492.30 | 0.00 / 0.00 / 148.96 | 7.500 / 7.500 / 11.986 | 360 |
| comfort_first / Mosque or Community Hall / Solar + battery | 1139.84 / 590.64 / 1229.78 | 0.00 / 0.00 / 148.96 | 7.500 / 7.500 / 11.986 | 360 |
| eco / Household / Grid only | 1286.53 / 1732.02 / 1588.03 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| eco / Household / Solar only | 1097.87 / 1115.63 / 1217.15 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| eco / Household / Battery only | 1292.12 / 1743.09 / 1514.92 | 0.00 / 0.00 / 0.00 | 5.000 / 5.000 / 5.000 | 360 |
| eco / Household / Solar + battery | 662.23 / 701.66 / 834.52 | 0.00 / 0.00 / 0.00 | 5.000 / 5.000 / 5.000 | 360 |
| eco / Apartment / Grid only | 1121.89 / 1182.95 / 1049.73 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| eco / Apartment / Solar only | 1009.96 / 818.34 / 867.01 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| eco / Apartment / Battery only | 1127.43 / 1188.48 / 1014.12 | 0.00 / 0.00 / 0.00 | 2.500 / 2.500 / 2.500 | 360 |
| eco / Apartment / Solar + battery | 808.84 / 758.17 / 677.24 | 0.00 / 0.00 / 0.00 | 2.500 / 2.500 / 2.500 | 360 |
| eco / School or Institute / Grid only | 2715.79 / 2715.79 / 2715.79 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| eco / School or Institute / Solar only | 647.85 / 647.85 / 647.85 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| eco / School or Institute / Battery only | 2699.09 / 2699.09 / 2653.49 | 0.00 / 0.00 / 0.00 | 10.000 / 10.000 / 10.000 | 0 |
| eco / School or Institute / Solar + battery | 159.57 / 159.57 / 230.71 | 16.47 / 16.47 / 71.80 | 10.496 / 10.496 / 12.162 | 0 |
| eco / Clinic / Grid only | 3178.68 / 3178.68 / 2802.99 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| eco / Clinic / Solar only | 1546.05 / 1546.05 / 1170.36 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| eco / Clinic / Battery only | 3166.54 / 3166.54 / 2691.97 | 0.00 / 0.00 / 0.00 | 7.500 / 7.500 / 7.500 | 0 |
| eco / Clinic / Solar + battery | 1427.88 / 1427.88 / 960.41 | 0.00 / 0.00 / 0.00 | 7.500 / 7.500 / 7.500 | 0 |
| eco / Small Office or Shop / Grid only | 2164.67 / 2204.45 / 2063.79 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| eco / Small Office or Shop / Solar only | 990.03 / 921.95 / 890.93 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| eco / Small Office or Shop / Battery only | 2163.93 / 2215.51 / 2004.20 | 0.00 / 0.00 / 0.00 | 5.000 / 5.000 / 5.000 | 360 |
| eco / Small Office or Shop / Solar + battery | 864.92 / 905.71 / 712.94 | 0.00 / 0.00 / 0.00 | 5.000 / 5.000 / 5.000 | 360 |
| eco / Mosque or Community Hall / Grid only | 2532.17 / 2613.67 / 2226.09 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| eco / Mosque or Community Hall / Solar only | 1896.07 / 1247.84 / 1004.98 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| eco / Mosque or Community Hall / Battery only | 2546.55 / 2630.28 / 2114.72 | 0.00 / 0.00 / 0.00 | 7.500 / 7.500 / 7.500 | 360 |
| eco / Mosque or Community Hall / Solar + battery | 1139.84 / 590.64 / 516.18 | 0.00 / 0.00 / 0.00 | 7.500 / 7.500 / 7.500 | 360 |
| outage_ready / Household / Grid only | 1286.53 / 1732.02 / 1640.88 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| outage_ready / Household / Solar only | 1097.87 / 1115.63 / 1293.87 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| outage_ready / Household / Battery only | 1292.12 / 1743.09 / 1679.73 | 0.00 / 0.00 / 121.96 | 5.000 / 5.000 / 8.673 | 360 |
| outage_ready / Household / Solar + battery | 662.23 / 701.66 / 1295.81 | 0.00 / 0.00 / 121.96 | 5.000 / 5.000 / 8.673 | 360 |
| outage_ready / Apartment / Grid only | 1121.89 / 1182.95 / 1098.30 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| outage_ready / Apartment / Solar only | 1009.96 / 818.34 / 915.58 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| outage_ready / Apartment / Battery only | 1127.43 / 1188.48 / 1124.08 | 0.00 / 0.00 / 66.41 | 2.500 / 2.500 / 4.500 | 360 |
| outage_ready / Apartment / Solar + battery | 808.84 / 758.17 / 922.92 | 0.00 / 0.00 / 66.41 | 2.500 / 2.500 / 4.500 | 360 |
| outage_ready / School or Institute / Grid only | 2715.79 / 2715.79 / 2715.79 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| outage_ready / School or Institute / Solar only | 647.85 / 647.85 / 647.85 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| outage_ready / School or Institute / Battery only | 2699.09 / 2699.09 / 2948.51 | 0.00 / 0.00 / 265.63 | 10.000 / 10.000 / 18.000 | 0 |
| outage_ready / School or Institute / Solar + battery | 159.57 / 159.57 / 544.79 | 16.47 / 16.47 / 265.63 | 10.496 / 10.496 / 18.000 | 0 |
| outage_ready / Clinic / Grid only | 3178.68 / 3178.68 / 3053.59 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| outage_ready / Clinic / Solar only | 1546.05 / 1546.05 / 1420.96 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 0 |
| outage_ready / Clinic / Battery only | 3166.54 / 3166.54 / 3126.78 | 0.00 / 0.00 / 199.22 | 7.500 / 7.500 / 13.500 | 0 |
| outage_ready / Clinic / Solar + battery | 1427.88 / 1427.88 / 1438.81 | 0.00 / 0.00 / 199.22 | 7.500 / 7.500 / 13.500 | 0 |
| outage_ready / Small Office or Shop / Grid only | 2164.67 / 2204.45 / 2133.23 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| outage_ready / Small Office or Shop / Solar only | 990.03 / 921.95 / 960.37 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| outage_ready / Small Office or Shop / Battery only | 2163.93 / 2215.51 / 2190.89 | 0.00 / 0.00 / 130.39 | 5.000 / 5.000 / 8.927 | 360 |
| outage_ready / Small Office or Shop / Solar + battery | 864.92 / 905.71 / 981.14 | 0.00 / 0.00 / 130.39 | 5.000 / 5.000 / 8.927 | 360 |
| outage_ready / Mosque or Community Hall / Grid only | 2532.17 / 2613.67 / 2426.58 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| outage_ready / Mosque or Community Hall / Solar only | 1896.07 / 1247.84 / 1632.34 | 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 | 360 |
| outage_ready / Mosque or Community Hall / Battery only | 2546.55 / 2630.28 / 2499.41 | 0.00 / 0.00 / 199.22 | 7.500 / 7.500 / 13.500 | 360 |
| outage_ready / Mosque or Community Hall / Solar + battery | 1139.84 / 590.64 / 1649.83 | 0.00 / 0.00 / 199.22 | 7.500 / 7.500 / 13.500 | 360 |

## Eco versus Cost Saver and the arbitrage fix

The Cost Saver enabled/disabled check below holds every other control constant. If those projected adjusted bills are equal, arbitrage cannot explain Eco's lower household bill; Eco has a longer/deeper pre-cooling window and other declared setpoint/storage controls. No preset retuning was applied.

| Mode / preset / assets | Raw enabled / disabled adjusted cost | Arbitrage rejected |
| --- | --- | --- |
| cost_saver / Household / Solar + battery | 859.684526 / 859.684526 | False |
| cost_saver / Clinic / Battery only | 2643.017956 / 2636.906090 | True |
| cost_saver / Clinic / Solar + battery | 918.754714 / 912.868889 | True |
| cost_saver / Small Office or Shop / Battery only | 1990.417808 / 1990.148017 | True |
| balanced / Household / Solar + battery | 907.066296 / 907.066296 | False |
| comfort_first / Household / Solar + battery | 1117.658852 / 1117.658852 | False |
| outage_ready / Household / Solar + battery | 1173.850448 / 1173.850448 | False |

The optional-arbitrage guard performs two forecast rollouts of the same rule policy with only arbitrage toggled. Reject enabled arbitrage if a feasible disabled rollout has lower inventory-adjusted cost (absolute tolerance 1e-8 currency units) or better comfort. This is a general marginal-profit rule, not a baseline fallback or a preset-specific winner selection. Requested/effective settings, raw check costs and rejections are saved; only the selected physical trajectory is reported. Other controls may still lose against C; every such case is listed above.

## Limits and reproducibility

All jobs, hard bounds, critical service, reserve/outage access and ending SOC >= initial remain enforced; impossible traces are diagnostics ineligible for savings. Comfort means unrounded occupied endpoint band scoring, not humidity or perceived fan benefit. Matching those metrics does not imply identical indoor temperatures or identical occupant preferences. The six-hour reference is deliberately explicit and not an optimal commissioning recommendation. Fixed reference tariffs/geometry remain editable estimates. No M6 optimizer is implemented.

Exact formulas, tolerances, valuations, reference rules and evidence are in [ASSUMPTIONS.md](ASSUMPTIONS.md#m5b-fair-cost-comparison). Negative savings, ties and nonpositive reference-cost denominators are retained or labelled N/A, never forced into wins.
