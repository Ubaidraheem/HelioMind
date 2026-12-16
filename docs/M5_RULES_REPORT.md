# M5 simulated Baseline versus Rules

All figures are **simulated**, including costs, savings, comfort, degree-hours, energy and cycles. Reproduce from `backend/`: `uv run --locked python -m app.engine.rules_report`.

Reference: Monday 2026-06-15, Asia/Karachi, offline synthetic weather seed 42, 48-hour forecast / 96-step plan, no outages. M4b defaults stand without further tuning. Both strategies share physics, appliance jobs, initial conditions, terminal SOC and cost accounting. Baseline has no pre-start. B → R means Baseline → Rules; costs are PKR/day, DH is occupied unmet degree-hours, peak is peak-tariff grid kWh, cycles are nominal-capacity equivalent cycles at the internal storage boundary. N/A means absent battery or undefined/infeasible savings, never a fabricated win.

## Five parameter presets: editable estimates

Weights are saved for the M6 objective: cost + lambda*DH + mu*max_grid_kW + wear_multiplier*wear_cost. M5 applies deterministic rules, not an LP or an objective candidate search. Eco avoids discretionary grid arbitrage and emphasizes renewables; the constant emissions estimate does not claim hourly marginal-carbon forecasts.

| Mode | Pre-peak h / lower °C | Peak relaxation °C | Preferred offset °C | Peak / night SOC % | Weak PV ratio | Grid reserve % | Fan duty | Grid arbitrage | lambda / mu / wear |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | --- | --- |
| cost_saver | 2 / 1 | 1.9 | 0 | 90 / 55 | 0.6 | 0 | 0.5 | yes | 100 / 20 / 1 |
| balanced | 3 / 1.5 | 1 | 0 | 90 / 65 | 0.8 | 0 | 0.75 | yes | 500 / 50 / 1 |
| comfort_first | 4 / 2 | 0 | -0.5 | 100 / 80 | 1 | 0 | 1 | yes | 5000 / 10 / 0.5 |
| eco | 4 / 2 | 1.5 | 0 | 100 / 50 | 0.5 | 0 | 0.5 | no | 500 / 100 / 1 |
| outage_ready | 2 / 1 | 0.5 | 0 | 100 / 90 | 1.2 | 60 | 1 | yes | 1000 / 50 / 1 |

## Reference household, solar + battery: simulated mode effects

| Mode | Cost B → R PKR | Savings % | Comfort % B → R | Peak kWh B → R | Cycles B → R | Final rule SOC % |
| --- | --- | ---: | --- | --- | --- | ---: |
| cost_saver | 662.23 → 859.68 | -29.82 | 75.00 → 100.00 | 5.138 → 1.152 | 1.100 → 0.800 | 50.00 |
| balanced | 662.23 → 907.07 | -36.97 | 75.00 → 100.00 | 5.138 → 2.311 | 1.100 → 0.800 | 50.00 |
| comfort_first | 662.23 → 1207.05 | -82.27 | 75.00 → 100.00 | 5.138 → 3.368 | 1.100 → 0.935 | 76.92 |
| eco | 662.23 → 834.52 | -26.02 | 75.00 → 100.00 | 5.138 → 0.676 | 1.100 → 0.800 | 50.00 |
| outage_ready | 662.23 → 1295.81 | -95.67 | 75.00 → 100.00 | 5.138 → 5.758 | 1.100 → 0.649 | 86.73 |

The blueprint's original household cost-win acceptance is **not met** on this reference: all five modes improve comfort but cost more. The user's M5 requirement explicitly asks for honest reporting of non-wins; no acceptance pass, preset retuning or cost-based baseline substitution is claimed.

## balanced: all figures simulated

| Preset | Configuration | Cost B → R | Savings % | Comfort % B → R | Unmet DH B → R | Peak kWh B → R | Battery cycles B → R |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| Household | Grid only | 1286.53 → 1617.00 | -25.69 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 8.940 | N/A → N/A |
| Household | Solar only | 1097.87 → 1270.73 | -15.75 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 8.952 | N/A → N/A |
| Household | Battery only | 1292.12 → 1488.09 | -15.17 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 2.299 | 0.300 → 0.791 |
| Household | Solar + battery | 662.23 → 907.07 | -36.97 | 75.00 → 100.00 | 16.712 → 0.000 | 5.138 → 2.311 | 1.100 → 0.800 |
| Apartment | Grid only | 1121.89 → 1073.80 | 4.29 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 4.665 | N/A → N/A |
| Apartment | Solar only | 1009.96 → 891.08 | 11.77 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 4.665 | N/A → N/A |
| Apartment | Battery only | 1127.43 → 1009.01 | 10.50 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 1.345 | 0.300 → 0.839 |
| Apartment | Solar + battery | 808.84 → 758.84 | 6.18 | 81.25 → 100.00 | 7.358 → 0.000 | 7.750 → 1.345 | 1.100 → 0.939 |
| School or Institute | Grid only | 2715.79 → 2715.79 | 0.00 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 1.581 | N/A → N/A |
| School or Institute | Solar only | 647.85 → 647.85 | 0.00 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 1.581 | N/A → N/A |
| School or Institute | Battery only | 2699.09 → 2743.55 | -1.65 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 0.000 | 0.300 → 0.575 |
| School or Institute | Solar + battery | 159.57 → 230.71 | -44.59 | 100.00 → 100.00 | 0.000 → 0.000 | 0.000 → 0.000 | 0.575 → 0.534 |
| Clinic | Grid only | 3178.68 → 2929.22 | 7.85 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 6.517 | N/A → N/A |
| Clinic | Solar only | 1546.05 → 1296.58 | 16.14 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 6.517 | N/A → N/A |
| Clinic | Battery only | 3166.54 → 2840.49 | 10.30 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 0.000 | 0.300 → 0.543 |
| Clinic | Solar + battery | 1427.88 → 1116.22 | 21.83 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 0.000 | 0.466 → 0.543 |
| Small Office or Shop | Grid only | 2164.67 → 2099.38 | 3.02 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 2.850 | N/A → N/A |
| Small Office or Shop | Solar only | 990.03 → 926.52 | 6.42 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 2.850 | N/A → N/A |
| Small Office or Shop | Battery only | 2163.93 → 2081.59 | 3.81 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 0.000 | 0.300 → 0.508 |
| Small Office or Shop | Solar + battery | 864.92 → 782.76 | 9.50 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 0.000 | 0.591 → 0.804 |
| Mosque or Community Hall | Grid only | 2532.17 → 2327.45 | 8.09 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 14.535 | N/A → N/A |
| Mosque or Community Hall | Solar only | 1896.07 → 1320.59 | 30.35 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 10.475 | N/A → N/A |
| Mosque or Community Hall | Battery only | 2546.55 → 2149.95 | 15.57 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 4.574 | 0.300 → 0.776 |
| Mosque or Community Hall | Solar + battery | 1139.84 → 715.57 | 37.22 | 89.29 → 100.00 | 0.161 → 0.000 | 13.944 → 0.225 | 1.335 → 0.900 |

Strict cost wins: 16/24. Infeasible comparisons: 0. Ties and cost increases remain visible.

## cost_saver: all figures simulated

| Preset | Configuration | Cost B → R | Savings % | Comfort % B → R | Unmet DH B → R | Peak kWh B → R | Battery cycles B → R |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| Household | Grid only | 1286.53 → 1570.37 | -22.06 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 7.793 | N/A → N/A |
| Household | Solar only | 1097.87 → 1223.35 | -11.43 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 7.793 | N/A → N/A |
| Household | Battery only | 1292.12 → 1405.77 | -8.80 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 1.152 | 0.300 → 0.774 |
| Household | Solar + battery | 662.23 → 859.68 | -29.82 | 75.00 → 100.00 | 16.712 → 0.000 | 5.138 → 1.152 | 1.100 → 0.800 |
| Apartment | Grid only | 1121.89 → 1025.21 | 8.62 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 3.494 | N/A → N/A |
| Apartment | Solar only | 1009.96 → 842.50 | 16.58 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 3.494 | N/A → N/A |
| Apartment | Battery only | 1127.43 → 949.66 | 15.77 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 0.173 | 0.300 → 0.829 |
| Apartment | Solar + battery | 808.84 → 681.03 | 15.80 | 81.25 → 100.00 | 7.358 → 0.000 | 7.750 → 0.173 | 1.100 → 0.929 |
| School or Institute | Grid only | 2715.79 → 2715.79 | 0.00 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 1.581 | N/A → N/A |
| School or Institute | Solar only | 647.85 → 647.85 | 0.00 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 1.581 | N/A → N/A |
| School or Institute | Battery only | 2699.09 → 2685.04 | 0.52 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 0.000 | 0.300 → 0.427 |
| School or Institute | Solar + battery | 159.57 → 230.71 | -44.59 | 100.00 → 100.00 | 0.000 → 0.000 | 0.000 → 0.000 | 0.575 → 0.534 |
| Clinic | Grid only | 3178.68 → 2719.66 | 14.44 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 3.293 | N/A → N/A |
| Clinic | Solar only | 1546.05 → 1087.03 | 29.69 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 3.293 | N/A → N/A |
| Clinic | Battery only | 3166.54 → 2710.72 | 14.39 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 0.000 | 0.300 → 0.332 |
| Clinic | Solar + battery | 1427.88 → 986.46 | 30.91 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 0.000 | 0.466 → 0.332 |
| Small Office or Shop | Grid only | 2164.67 → 2037.23 | 5.89 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 1.894 | N/A → N/A |
| Small Office or Shop | Solar only | 990.03 → 864.37 | 12.69 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 1.894 | N/A → N/A |
| Small Office or Shop | Battery only | 2163.93 → 2007.02 | 7.25 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 0.000 | 0.300 → 0.247 |
| Small Office or Shop | Solar + battery | 864.92 → 697.04 | 19.41 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 0.000 | 0.591 → 0.427 |
| Mosque or Community Hall | Grid only | 2532.17 → 2144.30 | 15.32 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 11.718 | N/A → N/A |
| Mosque or Community Hall | Solar only | 1896.07 → 1348.68 | 28.87 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 10.907 | N/A → N/A |
| Mosque or Community Hall | Battery only | 2546.55 → 1911.97 | 24.92 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 1.756 | 0.300 → 0.727 |
| Mosque or Community Hall | Solar + battery | 1139.84 → 720.55 | 36.79 | 89.29 → 100.00 | 0.161 → 0.000 | 13.944 → 0.000 | 1.335 → 0.866 |

Strict cost wins: 17/24. Infeasible comparisons: 0. Ties and cost increases remain visible.

## comfort_first: all figures simulated

| Preset | Configuration | Cost B → R | Savings % | Comfort % B → R | Unmet DH B → R | Peak kWh B → R | Battery cycles B → R |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| Household | Grid only | 1286.53 → 1731.94 | -34.62 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 10.984 | N/A → N/A |
| Household | Solar only | 1097.87 → 1379.68 | -25.67 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 10.957 | N/A → N/A |
| Household | Battery only | 1292.12 → 1633.09 | -26.39 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 3.395 | 0.300 → 0.935 |
| Household | Solar + battery | 662.23 → 1207.05 | -82.27 | 75.00 → 100.00 | 16.712 → 0.000 | 5.138 → 3.368 | 1.100 → 0.935 |
| Apartment | Grid only | 1121.89 → 1177.40 | -4.95 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 6.492 | N/A → N/A |
| Apartment | Solar only | 1009.96 → 1005.32 | 0.46 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 6.492 | N/A → N/A |
| Apartment | Battery only | 1127.43 → 1126.73 | 0.06 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 2.698 | 0.300 → 0.971 |
| Apartment | Solar + battery | 808.84 → 917.76 | -13.47 | 81.25 → 100.00 | 7.358 → 0.000 | 7.750 → 2.698 | 1.100 → 0.971 |
| School or Institute | Grid only | 2715.79 → 2850.46 | -4.96 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 1.581 | N/A → N/A |
| School or Institute | Solar only | 647.85 → 772.25 | -19.20 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 1.581 | N/A → N/A |
| School or Institute | Battery only | 2699.09 → 2970.92 | -10.07 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 0.000 | 0.300 → 0.792 |
| School or Institute | Solar + battery | 159.57 → 458.34 | -187.23 | 100.00 → 100.00 | 0.000 → 0.000 | 0.000 → 0.000 | 0.575 → 0.906 |
| Clinic | Grid only | 3178.68 → 3319.85 | -4.44 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 10.667 | N/A → N/A |
| Clinic | Solar only | 1546.05 → 1676.21 | -8.42 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 10.667 | N/A → N/A |
| Clinic | Battery only | 3166.54 → 3215.50 | -1.55 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 0.312 | 0.300 → 0.878 |
| Clinic | Solar + battery | 1427.88 → 1486.84 | -4.13 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 0.312 | 0.466 → 0.900 |
| Small Office or Shop | Grid only | 2164.67 → 2247.87 | -3.84 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 3.987 | N/A → N/A |
| Small Office or Shop | Solar only | 990.03 → 1073.61 | -8.44 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 3.987 | N/A → N/A |
| Small Office or Shop | Battery only | 2163.93 → 2245.85 | -3.79 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 0.078 | 0.300 → 0.827 |
| Small Office or Shop | Solar + battery | 864.92 → 983.68 | -13.73 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 0.078 | 0.591 → 1.033 |
| Mosque or Community Hall | Grid only | 2532.17 → 2623.99 | -3.63 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 19.020 | N/A → N/A |
| Mosque or Community Hall | Solar only | 1896.07 → 1472.16 | 22.36 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 13.533 | N/A → N/A |
| Mosque or Community Hall | Battery only | 2546.55 → 2492.30 | 2.13 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 7.636 | 0.300 → 0.950 |
| Mosque or Community Hall | Solar + battery | 1139.84 → 1229.78 | -7.89 | 89.29 → 100.00 | 0.161 → 0.000 | 13.944 → 2.149 | 1.335 → 0.950 |

Strict cost wins: 4/24. Infeasible comparisons: 0. Ties and cost increases remain visible.

## eco: all figures simulated

| Preset | Configuration | Cost B → R | Savings % | Comfort % B → R | Unmet DH B → R | Peak kWh B → R | Battery cycles B → R |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| Household | Grid only | 1286.53 → 1588.03 | -23.44 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 8.254 | N/A → N/A |
| Household | Solar only | 1097.87 → 1217.15 | -10.87 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 8.265 | N/A → N/A |
| Household | Battery only | 1292.12 → 1514.92 | -17.24 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 5.408 | 0.300 → 0.333 |
| Household | Solar + battery | 662.23 → 834.52 | -26.02 | 75.00 → 100.00 | 16.712 → 0.000 | 5.138 → 0.676 | 1.100 → 0.800 |
| Apartment | Grid only | 1121.89 → 1049.73 | 6.43 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 4.057 | N/A → N/A |
| Apartment | Solar only | 1009.96 → 867.01 | 14.15 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 4.057 | N/A → N/A |
| Apartment | Battery only | 1127.43 → 1014.12 | 10.05 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 2.634 | 0.300 → 0.384 |
| Apartment | Solar + battery | 808.84 → 677.24 | 16.27 | 81.25 → 100.00 | 7.358 → 0.000 | 7.750 → 0.263 | 1.100 → 0.884 |
| School or Institute | Grid only | 2715.79 → 2715.79 | 0.00 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 1.581 | N/A → N/A |
| School or Institute | Solar only | 647.85 → 647.85 | 0.00 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 1.581 | N/A → N/A |
| School or Institute | Battery only | 2699.09 → 2653.49 | 1.69 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 0.000 | 0.300 → 0.356 |
| School or Institute | Solar + battery | 159.57 → 230.71 | -44.59 | 100.00 → 100.00 | 0.000 → 0.000 | 0.000 → 0.000 | 0.575 → 0.534 |
| Clinic | Grid only | 3178.68 → 2802.99 | 11.82 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 4.575 | N/A → N/A |
| Clinic | Solar only | 1546.05 → 1170.36 | 24.30 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 4.575 | N/A → N/A |
| Clinic | Battery only | 3166.54 → 2691.97 | 14.99 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 0.306 | 0.300 → 0.308 |
| Clinic | Solar + battery | 1427.88 → 960.41 | 32.74 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 0.000 | 0.466 → 0.342 |
| Small Office or Shop | Grid only | 2164.67 → 2063.79 | 4.66 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 2.303 | N/A → N/A |
| Small Office or Shop | Solar only | 990.03 → 890.93 | 10.01 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 2.303 | N/A → N/A |
| Small Office or Shop | Battery only | 2163.93 → 2004.20 | 7.38 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 0.000 | 0.300 → 0.257 |
| Small Office or Shop | Solar + battery | 864.92 → 712.94 | 17.57 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 0.000 | 0.591 → 0.470 |
| Mosque or Community Hall | Grid only | 2532.17 → 2226.09 | 12.09 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 12.976 | N/A → N/A |
| Mosque or Community Hall | Solar only | 1896.07 → 1004.98 | 47.00 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 8.137 | N/A → N/A |
| Mosque or Community Hall | Battery only | 2546.55 → 2114.72 | 16.96 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 8.707 | 0.300 → 0.302 |
| Mosque or Community Hall | Solar + battery | 1139.84 → 516.18 | 54.71 | 89.29 → 100.00 | 0.161 → 0.000 | 13.944 → 0.000 | 1.335 → 0.578 |

Strict cost wins: 17/24. Infeasible comparisons: 0. Ties and cost increases remain visible.

## outage_ready: all figures simulated

| Preset | Configuration | Cost B → R | Savings % | Comfort % B → R | Unmet DH B → R | Peak kWh B → R | Battery cycles B → R |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| Household | Grid only | 1286.53 → 1640.88 | -27.54 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 9.553 | N/A → N/A |
| Household | Solar only | 1097.87 → 1293.87 | -17.85 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 9.553 | N/A → N/A |
| Household | Battery only | 1292.12 → 1679.73 | -30.00 | 75.00 → 100.00 | 16.712 → 0.000 | 10.124 → 5.758 | 0.300 → 0.649 |
| Household | Solar + battery | 662.23 → 1295.81 | -95.67 | 75.00 → 100.00 | 16.712 → 0.000 | 5.138 → 5.758 | 1.100 → 0.649 |
| Apartment | Grid only | 1121.89 → 1098.30 | 2.10 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 5.286 | N/A → N/A |
| Apartment | Solar only | 1009.96 → 915.58 | 9.35 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 5.286 | N/A → N/A |
| Apartment | Battery only | 1127.43 → 1124.08 | 0.30 | 81.25 → 100.00 | 7.358 → 0.000 | 9.545 → 3.388 | 0.300 → 0.684 |
| Apartment | Solar + battery | 808.84 → 922.92 | -14.10 | 81.25 → 100.00 | 7.358 → 0.000 | 7.750 → 3.388 | 1.100 → 0.684 |
| School or Institute | Grid only | 2715.79 → 2715.79 | 0.00 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 1.581 | N/A → N/A |
| School or Institute | Solar only | 647.85 → 647.85 | 0.00 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 1.581 | N/A → N/A |
| School or Institute | Battery only | 2699.09 → 2948.51 | -9.24 | 100.00 → 100.00 | 0.000 → 0.000 | 1.581 → 0.000 | 0.300 → 0.544 |
| School or Institute | Solar + battery | 159.57 → 544.79 | -241.41 | 100.00 → 100.00 | 0.000 → 0.000 | 0.000 → 0.000 | 0.575 → 0.681 |
| Clinic | Grid only | 3178.68 → 3053.59 | 3.94 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 8.430 | N/A → N/A |
| Clinic | Solar only | 1546.05 → 1420.96 | 8.09 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 8.430 | N/A → N/A |
| Clinic | Battery only | 3166.54 → 3126.78 | 1.26 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 2.738 | 0.300 → 0.608 |
| Clinic | Solar + battery | 1427.88 → 1438.81 | -0.77 | 100.00 → 100.00 | 0.000 → 0.000 | 10.354 → 2.738 | 0.466 → 0.608 |
| Small Office or Shop | Grid only | 2164.67 → 2133.23 | 1.45 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 3.371 | N/A → N/A |
| Small Office or Shop | Solar only | 990.03 → 960.37 | 3.00 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 3.371 | N/A → N/A |
| Small Office or Shop | Battery only | 2163.93 → 2190.89 | -1.25 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 0.000 | 0.300 → 0.574 |
| Small Office or Shop | Solar + battery | 864.92 → 981.14 | -13.44 | 98.68 → 100.00 | 0.075 → 0.000 | 3.909 → 0.000 | 0.591 → 0.574 |
| Mosque or Community Hall | Grid only | 2532.17 → 2426.58 | 4.17 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 16.060 | N/A → N/A |
| Mosque or Community Hall | Solar only | 1896.07 → 1632.34 | 13.91 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 15.271 | N/A → N/A |
| Mosque or Community Hall | Battery only | 2546.55 → 2499.41 | 1.85 | 89.29 → 100.00 | 0.161 → 0.000 | 19.328 → 10.368 | 0.300 → 0.602 |
| Mosque or Community Hall | Solar + battery | 1139.84 → 1649.83 | -44.74 | 89.29 → 100.00 | 0.161 → 0.000 | 13.944 → 9.579 | 1.335 → 0.602 |

Strict cost wins: 11/24. Infeasible comparisons: 0. Ties and cost increases remain visible.

## Every non-winning case: simulated accounting diagnostics

These are observed accounting differences, not preset-specific rules. More cooling service, weak-solar charging targets, storage losses and terminal inventory can increase costs. Rules never switches to baseline because it is cheaper. A separate per-zone guard prevents worse occupied violation counts or degree-hours, and records guarded zones explicitly. Ending inventory receives no artificial cost credit.

| Mode / preset / configuration | Cost change PKR | Served-load change kWh | Grid-import change kWh | Final stored change kWh | Comfort guard zones |
| --- | ---: | ---: | ---: | ---: | --- |
| cost_saver / Household / Grid only | +283.835 | +7.725 | +7.725 | +0.000 | none |
| cost_saver / Household / Solar only | +125.478 | +7.725 | +4.206 | +0.000 | none |
| cost_saver / Household / Battery only | +113.647 | +7.725 | +8.398 | +0.173 | none |
| cost_saver / Household / Solar + battery | +197.455 | +7.725 | +7.052 | +0.000 | none |
| cost_saver / School or Institute / Grid only | +0.000 | +0.000 | +0.000 | +0.000 | none |
| cost_saver / School or Institute / Solar only | +0.000 | +0.000 | +0.000 | +0.000 | none |
| cost_saver / School or Institute / Solar + battery | +71.145 | +0.000 | +1.581 | +1.667 | none |
| balanced / Household / Grid only | +330.467 | +8.074 | +8.074 | +0.000 | none |
| balanced / Household / Solar only | +172.860 | +8.085 | +4.566 | +0.000 | none |
| balanced / Household / Battery only | +195.967 | +8.074 | +9.767 | +1.173 | none |
| balanced / Household / Solar + battery | +244.836 | +8.085 | +7.412 | +0.000 | none |
| balanced / School or Institute / Grid only | +0.000 | +0.000 | +0.000 | +0.000 | none |
| balanced / School or Institute / Solar only | +0.000 | +0.000 | +0.000 | +0.000 | none |
| balanced / School or Institute / Battery only | +44.457 | +0.000 | +3.504 | +2.921 | none |
| balanced / School or Institute / Solar + battery | +71.145 | +0.000 | +1.581 | +1.667 | none |
| comfort_first / Household / Grid only | +445.406 | +9.661 | +9.661 | +0.000 | none |
| comfort_first / Household / Solar only | +281.814 | +10.181 | +6.037 | +0.000 | none |
| comfort_first / Household / Battery only | +340.967 | +9.661 | +13.026 | +2.692 | none |
| comfort_first / Household / Solar + battery | +544.817 | +10.181 | +14.883 | +2.692 | none |
| comfort_first / Apartment / Grid only | +55.507 | +2.763 | +2.763 | +0.000 | none |
| comfort_first / Apartment / Solar + battery | +108.919 | +2.763 | +5.813 | +1.292 | none |
| comfort_first / School or Institute / Grid only | +134.668 | +2.993 | +2.993 | +0.000 | none |
| comfort_first / School or Institute / Solar only | +124.394 | +2.993 | +2.764 | +0.000 | none |
| comfort_first / School or Institute / Battery only | +271.825 | +2.993 | +9.958 | +5.921 | none |
| comfort_first / School or Institute / Solar + battery | +298.766 | +2.993 | +9.201 | +5.504 | none |
| comfort_first / Clinic / Grid only | +141.167 | +2.998 | +2.998 | +0.000 | none |
| comfort_first / Clinic / Solar only | +130.168 | +2.998 | +2.754 | +0.000 | none |
| comfort_first / Clinic / Battery only | +48.958 | +2.998 | +8.418 | +4.500 | none |
| comfort_first / Clinic / Solar + battery | +58.958 | +2.998 | +8.191 | +4.500 | none |
| comfort_first / Small Office or Shop / Grid only | +83.199 | +1.814 | +1.814 | +0.000 | none |
| comfort_first / Small Office or Shop / Solar only | +83.583 | +1.814 | +1.823 | +0.000 | none |
| comfort_first / Small Office or Shop / Battery only | +81.921 | +1.814 | +5.300 | +2.927 | none |
| comfort_first / Small Office or Shop / Solar + battery | +118.762 | +1.814 | +6.119 | +2.927 | none |
| comfort_first / Mosque or Community Hall / Grid only | +91.819 | +2.485 | +2.485 | +0.000 | none |
| comfort_first / Mosque or Community Hall / Solar + battery | +89.941 | +4.348 | +10.553 | +4.486 | none |
| eco / Household / Grid only | +301.501 | +7.834 | +7.834 | +0.000 | none |
| eco / Household / Solar only | +119.284 | +8.119 | +3.780 | +0.000 | none |
| eco / Household / Battery only | +222.804 | +7.834 | +7.869 | +0.000 | none |
| eco / Household / Solar + battery | +172.287 | +8.119 | +6.626 | +0.000 | none |
| eco / School or Institute / Grid only | +0.000 | +0.000 | +0.000 | +0.000 | none |
| eco / School or Institute / Solar only | +0.000 | +0.000 | +0.000 | +0.000 | none |
| eco / School or Institute / Solar + battery | +71.145 | +0.000 | +1.581 | +1.667 | none |
| outage_ready / Household / Grid only | +354.354 | +8.231 | +8.231 | +0.000 | none |
| outage_ready / Household / Solar only | +195.997 | +8.231 | +4.712 | +0.000 | none |
| outage_ready / Household / Battery only | +387.606 | +8.231 | +12.278 | +3.673 | none |
| outage_ready / Household / Solar + battery | +633.584 | +8.231 | +15.294 | +3.673 | none |
| outage_ready / Apartment / Solar + battery | +114.080 | +1.471 | +5.371 | +2.000 | none |
| outage_ready / School or Institute / Grid only | +0.000 | +0.000 | +0.000 | +0.000 | none |
| outage_ready / School or Institute / Solar only | +0.000 | +0.000 | +0.000 | +0.000 | none |
| outage_ready / School or Institute / Battery only | +249.414 | +0.000 | +8.525 | +8.000 | none |
| outage_ready / School or Institute / Solar + battery | +385.220 | +0.000 | +10.906 | +7.504 | none |
| outage_ready / Clinic / Solar + battery | +10.928 | -1.924 | +5.346 | +6.000 | none |
| outage_ready / Small Office or Shop / Battery only | +26.954 | -0.460 | +3.761 | +3.927 | none |
| outage_ready / Small Office or Shop / Solar + battery | +116.217 | -0.460 | +5.510 | +3.927 | none |
| outage_ready / Mosque or Community Hall / Solar + battery | +509.987 | -0.737 | +15.579 | +6.000 | none |

## Interpretation and limits

The baseline can have a low bill partly because it leaves occupied cooling unmet. Preparing thermal mass supplies additional real cooling; all its cost is counted. A strict cost win is not guaranteed. Little occupied evening cooling can leave grid-only/solar-only cases tied, while weak-following-day storage targets can retain more energy and increase a one-day bill. The mode tables expose these effects.

Only non-critical fans may cycle, after their zone's cooling coasts off and with no active shared appliance run. Critical loads and uninterrupted jobs are protected. Perceived fan comfort, humidity, temperature-dependent COP and degradation are not modeled. A 100% temperature score is calculated from occupied endpoints, not a real-world comfort guarantee. Infeasible plans are diagnostic and not savings wins.

Actual mode parameters, comfort guard IDs and 96 explained intervals are serialized in each result. Exact equations/defaults are in [ASSUMPTIONS.md](ASSUMPTIONS.md#m5-rule-engine-policy-and-fairness). The reference performance goal is not a guarantee. M6 remains unimplemented.
