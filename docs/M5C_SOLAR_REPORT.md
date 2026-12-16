# M5c solar-aware pre-cooling: all figures simulated

Before: recorded simulations from `0e651e4`, seed 42, 2026-06-15. After: current code with the same weather, presets, models, appliance jobs, original and comfort references, and inventory valuation. The historical JSON fixtures are evidence and test inputs only; the controller never reads them. No preset calibration, LP or baseline cost selection is used.

## Diagnosis and general correction

M5b's fixed peak-only window ignored earlier solar even after storage filled. Household Balanced opened its window at 15:00 for the 18:00 peak; C started the living room at 11:00 for 17:00 occupancy. A full-SOC gate and protected peak floor then competed with late thermal pull-down. Lowering the target more deeply did not compensate for insufficient cooling time. The forecast peak hold also ignored replenishment from later solar, causing avoidable current imports.

The new solar opportunity window is min(24, -R*C*ln(retention)) hours before the next occupied interval inside today's plan, default retention 0.5. It can start before the fixed peak window and does not require full SOC. The shared forecast-surplus budget is allocated across zones and never includes protected battery power in a solar opportunity. Setpoint depth stays in the existing mode and comfort band. Future recharge reduces only the optional peak hold; configured reserve, outage protection and physical terminal floors remain intact.

Optional thermal actions receive a forecast cost/comfort check with those actions disabled. The combined new thermal/recharge policy also receives the same check against the existing rule controller with both options disabled, preventing harmful interactions. The M5b arbitrage check still applies. These are bounded deterministic rule rollouts, sharing all models and jobs; neither reference's cost nor any preset identifier chooses the result. Ties retain requested settings. Only one complete physical trajectory is selected. Flags, both costs and rejection reasons are saved with results.

## Acceptance and previous-win checks

Solar cases inside the 2% cost ceiling with 100% comfort: 36/36. Previous wins protected within 1%: 86/86. A previous win means lower adjusted cost than either O or C in M5b. Absolute classification/roundoff tolerance is 1e-8 currency units.

| Mode / preset / assets | Reference C cost | Rule cost | Cost gap % | Comfort % |
| --- | ---: | ---: | ---: | ---: |
| cost_saver / Household / Solar only | 1115.634411 | 990.687133 | -11.1997 | 100.0 |
| cost_saver / Household / Solar + battery | 701.658169 | 522.653628 | -25.5116 | 100.0 |
| cost_saver / Apartment / Solar only | 818.340567 | 654.300860 | -20.0454 | 100.0 |
| cost_saver / Apartment / Solar + battery | 758.172945 | 620.213380 | -18.1963 | 100.0 |
| cost_saver / School or Institute / Solar only | 647.850622 | 525.823535 | -18.8357 | 100.0 |
| cost_saver / School or Institute / Solar + battery | 143.101378 | 143.101378 | +0.0000 | 100.0 |
| cost_saver / Clinic / Solar only | 1546.046756 | 1008.813527 | -34.7488 | 100.0 |
| cost_saver / Clinic / Solar + battery | 1427.877689 | 899.049204 | -37.0360 | 100.0 |
| cost_saver / Small Office or Shop / Solar only | 921.950961 | 768.855968 | -16.6055 | 100.0 |
| cost_saver / Small Office or Shop / Solar + battery | 905.714309 | 697.044519 | -23.0393 | 100.0 |
| cost_saver / Mosque or Community Hall / Solar only | 1247.842324 | 701.920207 | -43.7493 | 100.0 |
| cost_saver / Mosque or Community Hall / Solar + battery | 590.635841 | 82.652565 | -86.0062 | 100.0 |
| balanced / Household / Solar only | 1115.634411 | 1020.950420 | -8.4870 | 100.0 |
| balanced / Household / Solar + battery | 701.658169 | 568.483593 | -18.9800 | 100.0 |
| balanced / Apartment / Solar only | 818.340567 | 701.121176 | -14.3240 | 100.0 |
| balanced / Apartment / Solar + battery | 758.172945 | 673.235422 | -11.2029 | 100.0 |
| balanced / School or Institute / Solar only | 647.850622 | 525.824870 | -18.8355 | 100.0 |
| balanced / School or Institute / Solar + battery | 143.101378 | 143.101378 | +0.0000 | 100.0 |
| balanced / Clinic / Solar only | 1546.046756 | 1218.367337 | -21.1947 | 100.0 |
| balanced / Clinic / Solar + battery | 1427.877689 | 1029.731018 | -27.8838 | 100.0 |
| balanced / Small Office or Shop / Solar only | 921.950961 | 831.004199 | -9.8646 | 100.0 |
| balanced / Small Office or Shop / Solar + battery | 905.714309 | 732.953207 | -19.0746 | 100.0 |
| balanced / Mosque or Community Hall / Solar only | 1247.842324 | 901.276226 | -27.7732 | 100.0 |
| balanced / Mosque or Community Hall / Solar + battery | 590.635841 | 206.695932 | -65.0045 | 100.0 |
| eco / Household / Solar only | 1115.634411 | 968.248492 | -13.2110 | 100.0 |
| eco / Household / Solar + battery | 701.658169 | 540.322037 | -22.9936 | 100.0 |
| eco / Apartment / Solar only | 818.340567 | 672.050165 | -17.8765 | 100.0 |
| eco / Apartment / Solar + battery | 758.172945 | 621.602057 | -18.0132 | 100.0 |
| eco / School or Institute / Solar only | 647.850622 | 525.823410 | -18.8357 | 100.0 |
| eco / School or Institute / Solar + battery | 143.101378 | 143.101378 | +0.0000 | 100.0 |
| eco / Clinic / Solar only | 1546.046756 | 1092.143486 | -29.3590 | 100.0 |
| eco / Clinic / Solar + battery | 1427.877689 | 946.589085 | -33.7066 | 100.0 |
| eco / Small Office or Shop / Solar only | 921.950961 | 795.419967 | -13.7243 | 100.0 |
| eco / Small Office or Shop / Solar + battery | 905.714309 | 712.937303 | -21.2845 | 100.0 |
| eco / Mosque or Community Hall / Solar only | 1247.842324 | 768.042615 | -38.4503 | 100.0 |
| eco / Mosque or Community Hall / Solar + battery | 590.635841 | 129.735177 | -78.0347 | 100.0 |

| Previous winning mode / preset / assets | M5b cost | M5c cost | Change % |
| --- | ---: | ---: | ---: |
| cost_saver / household / Grid only | 1570.365315 | 1570.365315 | +0.0000 |
| cost_saver / household / Battery only | 1400.017551 | 1400.017551 | +0.0000 |
| cost_saver / apartment / Grid only | 1025.213521 | 1025.213521 | +0.0000 |
| cost_saver / apartment / Solar only | 842.497161 | 654.300860 | -22.3379 |
| cost_saver / apartment / Battery only | 941.354490 | 941.354490 | +0.0000 |
| cost_saver / apartment / Solar + battery | 672.729587 | 620.213380 | -7.8064 |
| cost_saver / school / Battery only | 2651.840171 | 2651.840171 | +0.0000 |
| cost_saver / clinic / Grid only | 2719.663452 | 2719.663452 | +0.0000 |
| cost_saver / clinic / Solar only | 1087.031313 | 1008.813527 | -7.1955 |
| cost_saver / clinic / Battery only | 2636.906090 | 2636.906090 | +0.0000 |
| cost_saver / clinic / Solar + battery | 912.868889 | 899.049204 | -1.5139 |
| cost_saver / small_office / Grid only | 2037.227363 | 2037.227363 | +0.0000 |
| cost_saver / small_office / Solar only | 864.369703 | 768.855968 | -11.0501 |
| cost_saver / small_office / Battery only | 1990.148017 | 1990.148017 | +0.0000 |
| cost_saver / small_office / Solar + battery | 697.044519 | 697.044519 | +0.0000 |
| cost_saver / community_hall / Grid only | 2144.298389 | 2144.298389 | +0.0000 |
| cost_saver / community_hall / Solar only | 1348.677501 | 701.920207 | -47.9549 |
| cost_saver / community_hall / Battery only | 1887.070128 | 1887.070128 | +0.0000 |
| cost_saver / community_hall / Solar + battery | 720.551378 | 82.652565 | -88.5293 |
| balanced / household / Grid only | 1616.997964 | 1616.997964 | +0.0000 |
| balanced / household / Battery only | 1449.133725 | 1449.133725 | +0.0000 |
| balanced / apartment / Grid only | 1073.798850 | 1073.798850 | +0.0000 |
| balanced / apartment / Solar only | 891.082489 | 701.121176 | -21.3180 |
| balanced / apartment / Battery only | 990.690043 | 990.690043 | +0.0000 |
| balanced / apartment / Solar + battery | 740.511759 | 673.235422 | -9.0851 |
| balanced / school / Battery only | 2646.576926 | 2646.576926 | +0.0000 |
| balanced / clinic / Grid only | 2929.216576 | 2929.216576 | +0.0000 |
| balanced / clinic / Solar only | 1296.584437 | 1218.367337 | -6.0325 |
| balanced / clinic / Battery only | 2767.813740 | 2767.813740 | +0.0000 |
| balanced / clinic / Solar + battery | 1043.550497 | 1029.731018 | -1.3243 |
| balanced / small_office / Grid only | 2099.375130 | 2099.375130 | +0.0000 |
| balanced / small_office / Solar only | 926.517469 | 831.004199 | -10.3088 |
| balanced / small_office / Battery only | 2031.788374 | 2031.788374 | +0.0000 |
| balanced / small_office / Solar + battery | 732.953207 | 732.953207 | +0.0000 |
| balanced / community_hall / Grid only | 2327.446677 | 2327.446677 | +0.0000 |
| balanced / community_hall / Solar only | 1320.589977 | 901.276226 | -31.7520 |
| balanced / community_hall / Battery only | 2075.701360 | 2075.701360 | +0.0000 |
| balanced / community_hall / Solar + battery | 715.572264 | 206.695932 | -71.1146 |
| comfort_first / household / Grid only | 1731.936132 | 1731.936132 | +0.0000 |
| comfort_first / household / Battery only | 1543.698760 | 1543.698760 | +0.0000 |
| comfort_first / apartment / Grid only | 1177.399655 | 1177.399655 | +0.0000 |
| comfort_first / apartment / Solar only | 1005.317714 | 807.190689 | -19.7079 |
| comfort_first / apartment / Battery only | 1083.848941 | 1083.848941 | +0.0000 |
| comfort_first / clinic / Battery only | 3066.080142 | 3066.080142 | +0.0000 |
| comfort_first / clinic / Solar + battery | 1337.417735 | 1337.417735 | +0.0000 |
| comfort_first / small_office / Battery only | 2148.669614 | 2148.669614 | +0.0000 |
| comfort_first / small_office / Solar + battery | 886.496830 | 851.846455 | -3.9087 |
| comfort_first / community_hall / Solar only | 1472.158158 | 1181.705157 | -19.7297 |
| comfort_first / community_hall / Battery only | 2343.340981 | 2343.340981 | +0.0000 |
| comfort_first / community_hall / Solar + battery | 1080.826298 | 764.312734 | -29.2844 |
| eco / household / Grid only | 1588.031856 | 1588.031856 | +0.0000 |
| eco / household / Battery only | 1514.924130 | 1514.924130 | +0.0000 |
| eco / apartment / Grid only | 1049.728536 | 1049.728536 | +0.0000 |
| eco / apartment / Solar only | 867.012175 | 672.050165 | -22.4867 |
| eco / apartment / Battery only | 1014.115007 | 1014.115007 | +0.0000 |
| eco / apartment / Solar + battery | 677.237611 | 621.602057 | -8.2151 |
| eco / school / Battery only | 2653.487731 | 2653.487731 | +0.0000 |
| eco / clinic / Grid only | 2802.991591 | 2802.991591 | +0.0000 |
| eco / clinic / Solar only | 1170.359452 | 1092.143486 | -6.6831 |
| eco / clinic / Battery only | 2691.973388 | 2691.973388 | +0.0000 |
| eco / clinic / Solar + battery | 960.408422 | 946.589085 | -1.4389 |
| eco / small_office / Grid only | 2063.791017 | 2063.791017 | +0.0000 |
| eco / small_office / Solar only | 890.933357 | 795.419967 | -10.7206 |
| eco / small_office / Battery only | 2004.196140 | 2004.196140 | +0.0000 |
| eco / small_office / Solar + battery | 712.937303 | 712.937303 | +0.0000 |
| eco / community_hall / Grid only | 2226.091466 | 2226.091466 | +0.0000 |
| eco / community_hall / Solar only | 1004.983261 | 768.042615 | -23.5766 |
| eco / community_hall / Battery only | 2114.723262 | 2114.723262 | +0.0000 |
| eco / community_hall / Solar + battery | 516.180400 | 129.735177 | -74.8663 |
| outage_ready / household / Grid only | 1640.884152 | 1640.884152 | +0.0000 |
| outage_ready / household / Battery only | 1557.762546 | 1557.762546 | +0.0000 |
| outage_ready / apartment / Grid only | 1098.296289 | 1098.296289 | +0.0000 |
| outage_ready / apartment / Solar only | 915.579929 | 725.110298 | -20.8032 |
| outage_ready / apartment / Battery only | 1057.675820 | 1057.675820 | +0.0000 |
| outage_ready / school / Battery only | 2682.876697 | 2682.876697 | +0.0000 |
| outage_ready / clinic / Grid only | 3053.592982 | 3053.592982 | +0.0000 |
| outage_ready / clinic / Solar only | 1420.960843 | 1342.743056 | -5.5046 |
| outage_ready / clinic / Battery only | 2927.553959 | 2927.553959 | +0.0000 |
| outage_ready / clinic / Solar + battery | 1239.581960 | 1202.199269 | -3.0157 |
| outage_ready / small_office / Grid only | 2133.230544 | 2133.230544 | +0.0000 |
| outage_ready / small_office / Solar only | 960.372884 | 864.859149 | -9.9455 |
| outage_ready / small_office / Battery only | 2060.498451 | 2060.498451 | +0.0000 |
| outage_ready / small_office / Solar + battery | 850.747551 | 769.232983 | -9.5815 |
| outage_ready / community_hall / Grid only | 2426.576493 | 2426.576493 | +0.0000 |
| outage_ready / community_hall / Solar only | 1632.336120 | 1010.434720 | -38.0989 |
| outage_ready / community_hall / Battery only | 2300.187470 | 2300.187470 | +0.0000 |

## Household/Both interval evidence: Balanced, before / after / reference C

All 96 intervals are shown. Costs are actual import power times 0.25 hours times the dated tariff; the main report separately audits terminal credits. Temperatures are physical interval endpoints. SOC is interval-end percent. Setpoints are living room, bedroom; `off` means no thermostat request. PV curtailment and grid columns show why a colder target at a later time does not recover lost solar.

| Time | PV kW | Grid kW before / after / C | SOC % before / after / C | Curtailed kW before / after / C | Living C before / after / C | Bedroom C before / after / C | Setpoints before -> after | New actions |
| --- | ---: | --- | --- | --- | --- | --- | --- | --- |
| 00:00 | 0.000 | 0.451 / 0.000 / 0.000 | 50.00 / 48.81 / 48.20 | 0.000 / 0.000 / 0.000 | 25.06 / 25.06 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 00:15 | 0.000 | 0.446 / 0.000 / 0.000 | 50.00 / 47.64 / 46.42 | 0.000 / 0.000 / 0.000 | 25.12 / 25.12 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 00:30 | 0.000 | 0.441 / 0.000 / 0.000 | 50.00 / 46.48 / 44.66 | 0.000 / 0.000 / 0.000 | 25.18 / 25.18 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 00:45 | 0.000 | 0.403 / 0.000 / 0.000 | 50.00 / 45.41 / 43.11 | 0.000 / 0.000 / 0.000 | 25.22 / 25.22 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 01:00 | 0.000 | 0.358 / 0.000 / 0.000 | 50.00 / 44.47 / 41.79 | 0.000 / 0.000 / 0.000 | 25.26 / 25.26 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 01:15 | 0.000 | 0.407 / 0.000 / 0.000 | 50.00 / 43.40 / 40.22 | 0.000 / 0.000 / 0.000 | 25.30 / 25.30 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 01:30 | 0.000 | 0.393 / 0.000 / 0.000 | 50.00 / 42.36 / 38.72 | 0.000 / 0.000 / 0.000 | 25.34 / 25.34 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 01:45 | 0.000 | 0.363 / 0.000 / 0.000 | 50.00 / 41.40 / 37.37 | 0.000 / 0.000 / 0.000 | 25.37 / 25.37 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 02:00 | 0.000 | 0.359 / 0.000 / 0.000 | 50.00 / 40.46 / 36.05 | 0.000 / 0.000 / 0.000 | 25.40 / 25.40 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 02:15 | 0.000 | 0.361 / 0.000 / 0.000 | 50.00 / 39.50 / 34.71 | 0.000 / 0.000 / 0.000 | 25.43 / 25.43 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 02:30 | 0.000 | 0.320 / 0.000 / 0.000 | 50.00 / 38.66 / 33.60 | 0.000 / 0.000 / 0.000 | 25.45 / 25.45 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 02:45 | 0.000 | 0.346 / 0.000 / 0.000 | 50.00 / 37.75 / 32.34 | 0.000 / 0.000 / 0.000 | 25.48 / 25.48 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 03:00 | 0.000 | 0.328 / 0.000 / 0.000 | 50.00 / 36.88 / 31.18 | 0.000 / 0.000 / 0.000 | 25.50 / 25.50 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 03:15 | 0.000 | 0.306 / 0.000 / 0.000 | 50.00 / 36.08 / 30.14 | 0.000 / 0.000 / 0.000 | 25.51 / 25.51 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 03:30 | 0.000 | 0.347 / 0.000 / 0.000 | 50.00 / 35.16 / 28.88 | 0.000 / 0.000 / 0.000 | 25.53 / 25.53 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 03:45 | 0.000 | 0.378 / 0.000 / 0.000 | 50.00 / 34.16 / 27.46 | 0.000 / 0.000 / 0.000 | 25.57 / 25.57 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 04:00 | 0.000 | 0.327 / 0.000 / 0.000 | 50.00 / 33.30 / 26.30 | 0.000 / 0.000 / 0.000 | 25.58 / 25.58 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 04:15 | 0.000 | 0.371 / 0.000 / 0.000 | 50.00 / 32.33 / 24.92 | 0.000 / 0.000 / 0.000 | 25.61 / 25.61 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 04:30 | 0.000 | 0.373 / 0.000 / 0.000 | 50.00 / 31.34 / 23.53 | 0.000 / 0.000 / 0.000 | 25.64 / 25.64 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 04:45 | 0.000 | 0.389 / 0.000 / 0.000 | 50.00 / 30.32 / 22.05 | 0.000 / 0.000 / 0.000 | 25.67 / 25.67 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 05:00 | 0.000 | 0.400 / 0.000 / 0.000 | 50.00 / 29.27 / 20.51 | 0.000 / 0.000 / 0.000 | 25.71 / 25.71 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 05:15 | 0.000 | 0.416 / 0.000 / 0.420 | 50.00 / 28.17 / 20.00 | 0.000 / 0.000 / 0.000 | 25.74 / 25.74 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 05:30 | 0.000 | 0.424 / 0.000 / 0.631 | 50.00 / 27.05 / 20.00 | 0.000 / 0.000 / 0.000 | 25.78 / 25.78 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 05:45 | 0.000 | 0.485 / 0.000 / 0.754 | 50.00 / 25.77 / 20.00 | 0.000 / 0.000 / 0.000 | 25.84 / 25.84 / 25.00 | 25.00 / 25.00 / 25.00 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT |
| 06:00 | 0.104 | 3.332 / 1.141 / 1.171 | 50.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 25.25 / 25.25 / 25.00 | 25.00 / 25.00 / 25.00 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, BATTERY_LOAD_SUPPORT, SOLAR_DIRECT, AC_CAPACITY_LIMIT |
| 06:15 | 0.316 | 1.924 / 1.924 / 0.992 | 50.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 25.00 / 25.00 / 25.00 | 25.00 / 25.00 / 25.00 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, SOLAR_DIRECT |
| 06:30 | 0.494 | 0.970 / 0.970 / 0.970 | 50.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 25.00 / 25.00 / 25.00 | 25.00 / 25.00 / 25.00 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, SOLAR_DIRECT |
| 06:45 | 0.698 | 0.847 / 0.847 / 0.847 | 50.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 25.00 / 25.00 / 25.00 | 25.00 / 25.00 / 25.00 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, SOLAR_DIRECT |
| 07:00 | 0.889 | 1.421 / 1.421 / 1.421 | 50.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 25.00 / 25.00 / 25.00 | 25.00 / 25.00 / 25.00 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, SOLAR_DIRECT |
| 07:15 | 1.107 | 1.371 / 1.371 / 1.371 | 50.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 25.00 / 25.00 / 25.00 | 25.00 / 25.00 / 25.00 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, SOLAR_DIRECT |
| 07:30 | 1.278 | 0.575 / 0.575 / 0.575 | 50.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 25.00 / 25.00 / 25.00 | 25.00 / 25.00 / 25.00 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, SOLAR_DIRECT |
| 07:45 | 1.330 | 0.510 / 0.510 / 0.510 | 50.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 25.00 / 25.00 / 25.00 | 25.00 / 25.00 / 25.00 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, SOLAR_DIRECT |
| 08:00 | 1.528 | 0.000 / 0.000 / 0.000 | 50.69 / 20.00 / 20.69 | 0.000 / 0.000 / 0.000 | 25.00 / 24.92 / 25.00 | 25.18 / 25.18 / 25.18 | 25.00, off -> 24.92, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 08:15 | 2.005 | 0.000 / 0.000 / 0.000 | 52.37 / 20.67 / 22.37 | 0.000 / 0.000 / 0.000 | 25.00 / 24.81 / 25.00 | 25.37 / 25.37 / 25.37 | 25.00, off -> 24.81, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 08:30 | 2.166 | 0.000 / 0.000 / 0.000 | 54.33 / 22.32 / 24.33 | 0.000 / 0.000 / 0.000 | 25.00 / 24.78 / 25.00 | 25.56 / 25.56 / 25.56 | 25.00, off -> 24.78, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 08:45 | 2.180 | 0.000 / 0.000 / 0.000 | 56.13 / 24.24 / 26.13 | 0.000 / 0.000 / 0.000 | 25.00 / 24.80 / 25.00 | 25.78 / 25.78 / 25.78 | 25.00, off -> 24.80, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 09:00 | 2.313 | 0.000 / 0.000 / 0.000 | 60.30 / 24.24 / 30.30 | 0.000 / 0.000 / 0.000 | 25.23 / 24.57 / 25.23 | 25.99 / 25.99 / 25.99 | off, off -> 24.57, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 09:15 | 2.033 | 0.000 / 0.000 / 0.000 | 63.81 / 24.24 / 33.81 | 0.000 / 0.000 / 0.000 | 25.46 / 24.42 / 25.46 | 26.20 / 26.20 / 26.20 | off, off -> 24.42, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 09:30 | 2.620 | 0.000 / 0.000 / 0.000 | 68.72 / 24.24 / 38.72 | 0.000 / 0.000 / 0.000 | 25.71 / 24.15 / 25.71 | 26.43 / 26.43 / 26.43 | off, off -> 24.15, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 09:45 | 2.805 | 0.000 / 0.000 / 0.000 | 74.06 / 24.24 / 44.06 | 0.000 / 0.000 / 0.000 | 25.97 / 23.85 / 25.97 | 26.67 / 26.67 / 26.67 | off, off -> 23.85, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 10:00 | 2.937 | 0.000 / 0.000 / 0.000 | 80.90 / 25.21 / 50.90 | 0.000 / 0.000 / 0.000 | 26.23 / 23.50 / 26.23 | 26.91 / 26.91 / 26.91 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 10:15 | 2.681 | 0.000 / 0.000 / 0.000 | 87.13 / 28.63 / 57.13 | 0.000 / 0.000 / 0.000 | 26.49 / 23.50 / 26.49 | 27.15 / 27.15 / 27.15 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 10:30 | 3.201 | 0.000 / 0.000 / 0.000 | 94.25 / 33.08 / 64.25 | 0.148 / 0.000 / 0.148 | 26.76 / 23.50 / 26.76 | 27.40 / 27.40 / 27.40 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 10:45 | 3.323 | 0.000 / 0.000 / 0.000 | 100.00 / 37.77 / 71.37 | 0.846 / 0.000 / 0.270 | 27.04 / 23.50 / 27.04 | 27.64 / 27.64 / 27.64 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 11:00 | 3.236 | 0.000 / 0.000 / 0.000 | 100.00 / 42.10 / 72.62 | 3.183 / 0.000 / 0.000 | 27.32 / 23.50 / 26.62 | 27.91 / 27.91 / 27.91 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 11:15 | 3.516 | 0.000 / 0.000 / 0.000 | 100.00 / 47.03 / 74.53 | 3.464 / 0.000 / 0.000 | 27.61 / 23.50 / 26.22 | 28.17 / 28.17 / 28.17 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 11:30 | 3.262 | 0.000 / 0.000 / 0.000 | 100.00 / 51.38 / 75.84 | 3.210 / 0.000 / 0.000 | 27.89 / 23.50 / 25.83 | 28.42 / 28.42 / 28.42 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 11:45 | 3.311 | 0.000 / 0.000 / 0.000 | 100.00 / 55.80 / 77.27 | 3.258 / 0.000 / 0.000 | 28.17 / 23.50 / 25.45 | 28.68 / 28.68 / 28.68 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 12:00 | 2.942 | 0.000 / 0.000 / 0.000 | 100.00 / 59.30 / 77.83 | 2.889 / 0.000 / 0.000 | 28.44 / 23.50 / 25.08 | 28.94 / 28.94 / 28.94 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 12:15 | 3.412 | 0.000 / 0.000 / 0.000 | 100.00 / 63.72 / 81.82 | 3.360 / 0.000 / 0.000 | 28.74 / 23.50 / 25.00 | 29.21 / 29.21 / 29.21 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 12:30 | 3.121 | 0.000 / 0.000 / 0.000 | 100.00 / 67.60 / 85.98 | 3.069 / 0.000 / 0.000 | 29.01 / 23.50 / 25.00 | 29.47 / 29.47 / 29.47 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 12:45 | 3.700 | 0.000 / 0.000 / 0.000 | 100.00 / 72.56 / 91.22 | 3.648 / 0.000 / 0.000 | 29.30 / 23.50 / 25.00 | 29.74 / 29.74 / 29.74 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 13:00 | 3.116 | 0.000 / 0.000 / 0.000 | 100.00 / 76.26 / 95.19 | 3.064 / 0.000 / 0.000 | 29.58 / 23.50 / 25.00 | 30.00 / 30.00 / 30.00 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 13:15 | 2.828 | 0.000 / 0.000 / 0.000 | 100.00 / 79.41 / 98.63 | 2.775 / 0.000 / 0.000 | 29.84 / 23.50 / 25.00 | 30.24 / 30.24 / 30.24 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 13:30 | 2.152 | 0.000 / 0.000 / 0.000 | 100.00 / 81.10 / 100.00 | 2.100 / 0.000 / 0.247 | 30.07 / 23.50 / 25.00 | 30.47 / 30.47 / 30.47 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 13:45 | 2.977 | 0.000 / 0.000 / 0.000 | 100.00 / 84.46 / 100.00 | 2.924 / 0.000 / 1.536 | 30.33 / 23.50 / 25.00 | 30.71 / 30.71 / 30.71 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 14:00 | 2.510 | 0.000 / 0.000 / 0.000 | 100.00 / 86.85 / 100.00 | 2.458 / 0.000 / 1.127 | 30.58 / 23.50 / 25.00 | 30.94 / 30.94 / 30.94 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 14:15 | 2.533 | 0.000 / 0.000 / 0.000 | 100.00 / 89.31 / 100.00 | 2.481 / 0.000 / 1.152 | 30.81 / 23.50 / 25.00 | 31.17 / 31.17 / 31.17 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 14:30 | 2.494 | 0.000 / 0.000 / 0.000 | 100.00 / 91.61 / 100.00 | 2.442 / 0.000 / 1.086 | 31.05 / 23.50 / 25.00 | 31.39 / 31.39 / 31.39 | off, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 14:45 | 2.085 | 0.000 / 0.000 / 0.000 | 98.36 / 93.04 / 100.00 | 0.000 / 0.000 / 0.723 | 30.57 / 23.50 / 25.00 | 31.61 / 31.61 / 31.61 | 27.00, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 15:00 | 2.113 | 0.000 / 0.000 / 0.000 | 93.90 / 94.52 / 100.00 | 0.000 / 0.000 / 0.740 | 30.10 / 23.50 / 25.00 | 31.47 / 31.82 / 31.82 | 23.50, 23.50 -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 15:15 | 2.145 | 0.000 / 0.000 / 0.000 | 92.42 / 96.01 / 100.00 | 0.000 / 0.000 / 0.744 | 29.65 / 23.50 / 25.00 | 31.69 / 32.03 / 32.03 | 23.50, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 15:30 | 1.911 | 0.000 / 0.000 / 0.000 | 90.32 / 97.05 / 100.00 | 0.000 / 0.000 / 0.557 | 29.20 / 23.50 / 25.00 | 31.90 / 32.23 / 32.23 | 23.50, off -> 23.50, off | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, SOLAR_DIRECT, CHARGE_FROM_SURPLUS |
| 15:45 | 1.697 | 1.985 / 0.000 / 0.000 | 90.00 / 94.90 / 100.00 | 0.000 / 0.000 / 0.395 | 28.74 / 23.50 / 25.00 | 31.74 / 32.06 / 32.41 | 27.00, 23.50 -> 23.50, 27.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, BATTERY_LOAD_SUPPORT, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, COMFORT_OVERRIDE, SOLAR_DIRECT, AC_CAPACITY_LIMIT |
| 16:00 | 1.445 | 2.357 / 0.000 / 0.000 | 90.00 / 92.23 / 97.64 | 0.000 / 0.000 / 0.000 | 28.28 / 23.50 / 25.00 | 31.58 / 31.89 / 32.23 | 27.00, 23.50 -> 23.50, 27.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, BATTERY_LOAD_SUPPORT, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, COMFORT_OVERRIDE, SOLAR_DIRECT, AC_CAPACITY_LIMIT |
| 16:15 | 1.213 | 2.590 / 0.000 / 0.000 | 90.00 / 89.35 / 94.71 | 0.000 / 0.000 / 0.000 | 27.82 / 23.54 / 25.00 | 31.41 / 31.72 / 32.05 | 27.00, 23.50 -> 23.54, 27.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, BATTERY_LOAD_SUPPORT, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, COMFORT_OVERRIDE, SOLAR_DIRECT, AC_CAPACITY_LIMIT |
| 16:30 | 1.065 | 1.644 / 0.601 / 0.000 | 90.00 / 88.05 / 91.53 | 0.000 / 0.000 / 0.000 | 27.36 / 23.60 / 25.00 | 31.58 / 31.54 / 31.86 | 27.00, off -> 23.60, 27.00 | RULE_OCCUPIED_CONTROL, FORECAST_SOLAR_RECHARGE, HOLD_FOR_PEAK, BATTERY_LOAD_SUPPORT, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, COMFORT_OVERRIDE, SOLAR_DIRECT, AC_CAPACITY_LIMIT |
| 16:45 | 0.874 | 2.532 / 1.094 / 0.000 | 90.00 / 88.05 / 87.95 | 0.000 / 0.000 / 0.000 | 27.00 / 23.69 / 25.00 | 31.40 / 31.35 / 31.66 | 27.00, 27.00 -> 23.69, 27.00 | RULE_OCCUPIED_CONTROL, HOLD_FOR_PEAK, PRECOOL_ON_SOLAR, SOLAR_THERMAL_WINDOW, COMFORT_OVERRIDE, SOLAR_DIRECT, AC_CAPACITY_LIMIT |
| 17:00 | 0.724 | 3.368 / 0.712 / 0.000 | 90.00 / 88.05 / 82.61 | 0.000 / 0.000 / 0.000 | 26.60 / 24.07 / 25.00 | 31.22 / 31.17 / 31.48 | 25.00, 27.00 -> 25.00, 27.00 | RULE_OCCUPIED_CONTROL, HOLD_FOR_PEAK, COMFORT_OVERRIDE, SOLAR_DIRECT, AC_CAPACITY_LIMIT |
| 17:15 | 0.469 | 3.623 / 0.967 / 0.000 | 90.00 / 88.05 / 76.79 | 0.000 / 0.000 / 0.000 | 26.20 / 24.42 / 25.00 | 31.03 / 30.99 / 31.28 | 25.00, 27.00 -> 25.00, 27.00 | RULE_OCCUPIED_CONTROL, HOLD_FOR_PEAK, COMFORT_OVERRIDE, SOLAR_DIRECT, AC_CAPACITY_LIMIT |
| 17:30 | 0.278 | 3.815 / 1.159 / 0.000 | 90.00 / 88.05 / 70.57 | 0.000 / 0.000 / 0.000 | 25.79 / 24.74 / 25.00 | 30.84 / 30.79 / 31.08 | 25.00, 27.00 -> 25.00, 27.00 | RULE_OCCUPIED_CONTROL, HOLD_FOR_PEAK, COMFORT_OVERRIDE, SOLAR_DIRECT, AC_CAPACITY_LIMIT |
| 17:45 | 0.107 | 3.986 / 1.537 / 0.000 | 90.00 / 88.05 / 64.02 | 0.000 / 0.000 / 0.000 | 25.38 / 25.00 / 25.00 | 30.64 / 30.59 / 30.88 | 25.00, 27.00 -> 25.00, 27.00 | RULE_OCCUPIED_CONTROL, HOLD_FOR_PEAK, COMFORT_OVERRIDE, SOLAR_DIRECT, AC_CAPACITY_LIMIT |
| 18:00 | 0.000 | 0.000 / 0.000 / 0.313 | 84.24 / 82.29 / 56.11 | 0.000 / 0.000 / 0.000 | 25.67 / 25.30 / 25.00 | 30.43 / 30.39 / 30.67 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 18:15 | 0.000 | 0.000 / 0.000 / 0.289 | 78.48 / 76.53 / 48.21 | 0.000 / 0.000 / 0.000 | 25.94 / 25.58 / 25.00 | 30.23 / 30.18 / 30.45 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 18:30 | 0.000 | 0.000 / 0.000 / 0.000 | 72.42 / 72.74 / 41.40 | 0.000 / 0.000 / 0.000 | 26.00 / 25.87 / 25.00 | 30.04 / 30.00 / 30.26 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 18:45 | 0.000 | 0.000 / 0.000 / 0.000 | 66.04 / 67.60 / 34.81 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 29.83 / 29.79 / 30.05 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 19:00 | 0.000 | 0.000 / 0.000 / 0.000 | 59.73 / 61.29 / 28.29 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 29.62 / 29.58 / 29.83 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 19:15 | 0.000 | 0.000 / 0.000 / 0.000 | 53.46 / 55.03 / 21.82 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 29.40 / 29.37 / 29.61 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 19:30 | 0.000 | 0.000 / 0.000 / 1.695 | 47.38 / 48.94 / 20.00 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 29.17 / 29.14 / 29.38 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 19:45 | 0.000 | 0.000 / 0.000 / 2.353 | 41.38 / 42.95 / 20.00 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 28.94 / 28.91 / 29.14 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 20:00 | 0.000 | 0.000 / 0.000 / 2.315 | 35.49 / 37.05 / 20.00 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 28.70 / 28.67 / 28.89 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 20:15 | 0.000 | 0.000 / 0.000 / 2.322 | 29.57 / 31.14 / 20.00 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 28.47 / 28.44 / 28.66 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 20:30 | 0.000 | 0.000 / 0.000 / 2.278 | 23.78 / 25.34 / 20.00 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 28.23 / 28.20 / 28.41 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 20:45 | 0.000 | 0.750 / 0.156 / 2.262 | 20.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 27.99 / 27.96 / 28.17 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_BATTERY_DISCHARGE, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 21:00 | 0.000 | 2.147 / 2.147 / 2.225 | 20.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 27.74 / 27.71 / 27.92 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 21:15 | 0.000 | 2.133 / 2.133 / 2.212 | 20.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 27.50 / 27.47 / 27.67 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 21:30 | 0.000 | 2.130 / 2.130 / 2.208 | 20.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 27.26 / 27.23 / 27.43 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE, AC_CAPACITY_LIMIT |
| 21:45 | 0.000 | 2.083 / 2.037 / 2.162 | 20.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 26.00 / 26.00 / 25.00 | 27.01 / 27.00 / 27.18 | 26.00, 27.00 -> 26.00, 27.00 | RULE_OCCUPIED_CONTROL, PEAK_SETPOINT_RELAX, COMFORT_OVERRIDE |
| 22:00 | 0.000 | 4.186 / 4.186 / 2.176 | 20.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 25.45 / 25.45 / 25.00 | 26.78 / 26.76 / 26.93 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, AC_CAPACITY_LIMIT |
| 22:15 | 0.000 | 3.852 / 3.852 / 2.186 | 20.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 25.00 / 25.00 / 25.00 | 26.55 / 26.54 / 26.70 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, AC_CAPACITY_LIMIT |
| 22:30 | 0.000 | 2.190 / 2.190 / 2.190 | 20.00 / 20.00 / 20.00 | 0.000 / 0.000 / 0.000 | 25.00 / 25.00 / 25.00 | 26.33 / 26.31 / 26.48 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, AC_CAPACITY_LIMIT |
| 22:45 | 0.000 | 2.736 / 2.736 / 2.736 | 21.54 / 21.54 / 21.54 | 0.000 / 0.000 / 0.000 | 25.00 / 25.00 / 25.00 | 26.08 / 26.07 / 26.22 | 25.00, 25.00 -> 25.00, 25.00 | RULE_OCCUPIED_CONTROL, GRID_CHARGE_CHEAP, TERMINAL_SOC_RESTORATION, AC_CAPACITY_LIMIT |
| 23:00 | 0.000 | 4.240 / 4.240 / 4.240 | 28.65 / 28.65 / 28.65 | 0.000 / 0.000 / 0.000 | 25.09 / 25.09 / 25.09 | 25.83 / 25.82 / 25.97 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, GRID_CHARGE_CHEAP, TERMINAL_SOC_RESTORATION, AC_CAPACITY_LIMIT |
| 23:15 | 0.000 | 4.240 / 4.240 / 4.240 | 35.77 / 35.77 / 35.77 | 0.000 / 0.000 / 0.000 | 25.18 / 25.18 / 25.18 | 25.60 / 25.59 / 25.74 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, GRID_CHARGE_CHEAP, TERMINAL_SOC_RESTORATION, AC_CAPACITY_LIMIT |
| 23:30 | 0.000 | 4.240 / 4.240 / 4.240 | 42.88 / 42.88 / 42.88 | 0.000 / 0.000 / 0.000 | 25.25 / 25.25 / 25.25 | 25.35 / 25.34 / 25.49 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, GRID_CHARGE_CHEAP, TERMINAL_SOC_RESTORATION, AC_CAPACITY_LIMIT |
| 23:45 | 0.000 | 4.240 / 4.240 / 4.240 | 50.00 / 50.00 / 50.00 | 0.000 / 0.000 / 0.000 | 25.32 / 25.32 / 25.32 | 25.11 / 25.09 / 25.24 | off, 25.00 -> off, 25.00 | RULE_OCCUPIED_CONTROL, GRID_CHARGE_CHEAP, TERMINAL_SOC_RESTORATION, AC_CAPACITY_LIMIT |

Conservative PV-to-unoccupied-AC allocation (non-AC and occupied AC first), before / after / C: 3.519041 / 11.925130 / 9.504996 kWh. This is an explicit shared-bus allocation convention, not a measured appliance meter. During this reference day's PV hours non-AC service is identical across strategies.

## Optional-rule audit: all figures simulated

Costs are enabled / disabled. Thermal costs belong to the selected reserve/arbitrage branch; combined-policy costs also include its marginal checks. The final selected trajectory can retain the original hold when releasing it is not economical.

| Mode / preset / assets | Thermal costs | Thermal rejected | Combined-policy costs | Combined policy rejected |
| --- | --- | --- | --- | --- |
| cost_saver / Household / Solar only | 990.6871330918271 / 1223.3464566987468 | False | 990.687133 / 1223.346457 | False |
| cost_saver / Household / Solar + battery | 522.6536280663923 / 768.0692913908442 | False | 522.653628 / 859.684526 | False |
| cost_saver / Apartment / Solar only | 654.300859896448 / 842.4971612624797 | False | 654.300860 / 842.497161 | False |
| cost_saver / Apartment / Solar + battery | 655.825248653192 / 620.2133802690536 | True | 620.213380 / 672.729587 | False |
| cost_saver / School or Institute / Solar only | 525.8235346732449 / 647.8506220893285 | False | 525.823535 / 647.850622 | False |
| cost_saver / School or Institute / Solar + battery | 159.531054648698 / 143.1013776059517 | True | 143.101378 / 158.911378 | False |
| cost_saver / Clinic / Solar only | 1008.8135268457851 / 1087.0313132817512 | False | 1008.813527 / 1087.031313 | False |
| cost_saver / Clinic / Solar + battery | 899.049203947406 / 912.868889357759 | False | 899.049204 / 912.868889 | False |
| cost_saver / Small Office or Shop / Solar only | 768.8559680677329 / 864.3697028458791 | False | 768.855968 / 864.369703 | False |
| cost_saver / Small Office or Shop / Solar + battery | None / None | False | 702.818898 / 697.044519 | True |
| cost_saver / Mosque or Community Hall / Solar only | 701.920207347936 / 1348.6775014429436 | False | 701.920207 / 1348.677501 | False |
| cost_saver / Mosque or Community Hall / Solar + battery | 82.65256462023754 / 483.2833089928615 | False | 82.652565 / 720.551378 | False |
| balanced / Household / Solar only | 1020.9504197472031 / 1270.7282267011017 | False | 1020.950420 / 1270.728227 | False |
| balanced / Household / Solar + battery | 568.4835933779162 / 815.4510613931989 | False | 568.483593 / 907.066296 | False |
| balanced / Apartment / Solar only | 701.1211759723508 / 891.0824894580941 | False | 701.121176 / 891.082489 | False |
| balanced / Apartment / Solar + battery | 694.6799780843822 / 673.2354224336386 | True | 673.235422 / 740.511759 | False |
| balanced / School or Institute / Solar only | 525.8248704117542 / 647.8506220893285 | False | 525.824870 / 647.850622 | False |
| balanced / School or Institute / Solar + battery | 177.29788698476528 / 143.1013776059517 | True | 143.101378 / 158.911378 | False |
| balanced / Clinic / Solar only | 1218.3673366315616 / 1296.5844369614322 | False | 1218.367337 / 1296.584437 | False |
| balanced / Clinic / Solar + battery | 1029.731018191125 / 1043.550497336367 | False | 1029.731018 / 1043.550497 | False |
| balanced / Small Office or Shop / Solar only | 831.0041988417865 / 926.5174694369862 | False | 831.004199 / 926.517469 | False |
| balanced / Small Office or Shop / Solar + battery | 734.0091341856538 / 732.9532067760832 | True | 732.953207 / 732.953207 | False |
| balanced / Mosque or Community Hall / Solar only | 901.2762256053749 / 1320.5899769239113 | False | 901.276226 / 1320.589977 | False |
| balanced / Mosque or Community Hall / Solar + battery | 206.69593183349772 / 485.9123541215191 | False | 206.695932 / 715.572264 | False |
| comfort_first / Household / Solar only | 1123.5207505266928 / 1379.682703017449 | False | 1123.520751 / 1379.682703 | False |
| comfort_first / Household / Solar + battery | 723.8856423970901 / 948.8875722873619 | False | 723.885642 / 1117.658852 | False |
| comfort_first / Apartment / Solar only | 807.1906887232012 / 1005.3177143032269 | False | 807.190689 / 1005.317714 | False |
| comfort_first / Apartment / Solar + battery | 786.1447538038695 / 777.3523614828018 | True | 777.352361 / 874.873761 | False |
| comfort_first / School or Institute / Solar only | 653.4107884283724 / 772.245084958159 | False | 653.410788 / 772.245085 | False |
| comfort_first / School or Institute / Solar + battery | 289.85420276435684 / 259.11155890559905 | True | 259.111559 / 259.111559 | False |
| comfort_first / Clinic / Solar only | 1600.4734898770155 / 1676.2147742788543 | False | 1600.473490 / 1676.214774 | False |
| comfort_first / Clinic / Solar + battery | None / None | False | 1344.077563 / 1337.417735 | True |
| comfort_first / Small Office or Shop / Solar only | 963.9073736742182 / 1073.613880060201 | False | 963.907374 / 1073.613880 | False |
| comfort_first / Small Office or Shop / Solar + battery | 851.8464548079409 / 886.7059412031006 | False | 851.846455 / 886.496830 | False |
| comfort_first / Mosque or Community Hall / Solar only | 1181.7051566699602 / 1472.158157992755 | False | 1181.705157 / 1472.158158 | False |
| comfort_first / Mosque or Community Hall / Solar + battery | 764.3127335577071 / 1145.9023157149452 | False | 764.312734 / 1080.826298 | False |
| eco / Household / Solar only | 968.2484922728524 / 1217.1527432990267 | False | 968.248492 / 1217.152743 | False |
| eco / Household / Solar + battery | 540.3220368744112 / 714.7042416605218 | False | 540.322037 / 834.517147 | False |
| eco / Apartment / Solar only | 672.0501645883298 / 867.0121752801047 | False | 672.050165 / 867.012175 | False |
| eco / Apartment / Solar + battery | 672.4202640930051 / 621.6020573532705 | True | 621.602057 / 677.237611 | False |
| eco / School or Institute / Solar only | 525.8234097026981 / 647.8506220893285 | False | 525.823410 / 647.850622 | False |
| eco / School or Institute / Solar + battery | 194.53534797181499 / 143.1013776059517 | True | 143.101378 / 158.911378 | False |
| eco / Clinic / Solar only | 1092.1434856270205 / 1170.359452206687 | False | 1092.143486 / 1170.359452 | False |
| eco / Clinic / Solar + battery | 946.589085077795 / 960.4084221992194 | False | 946.589085 / 960.408422 | False |
| eco / Small Office or Shop / Solar only | 795.4199673955251 / 890.9333572361455 | False | 795.419967 / 890.933357 | False |
| eco / Small Office or Shop / Solar + battery | None / None | False | 729.382299 / 712.937303 | True |
| eco / Mosque or Community Hall / Solar only | 768.0426152547711 / 1004.9832611443228 | False | 768.042615 / 1004.983261 | False |
| eco / Mosque or Community Hall / Solar + battery | 129.73517657652562 / 411.78975386295775 | False | 129.735177 / 516.180400 | False |
| outage_ready / Household / Solar only | 1061.7090080172502 / 1293.8652929985508 | False | 1061.709008 / 1293.865293 | False |
| outage_ready / Household / Solar + battery | 834.1642603764658 / 1077.3086386104171 | False | 834.164260 / 1173.850448 | False |
| outage_ready / Apartment / Solar only | 725.1102980612003 / 915.579928562934 | False | 725.110298 / 915.579929 | False |
| outage_ready / Apartment / Solar + battery | 732.8164303717389 / 816.9439103558709 | False | 732.816430 / 856.512840 | False |
| outage_ready / School or Institute / Solar only | 525.8235346732449 / 647.8506220893285 | False | 525.823535 / 647.850622 | False |
| outage_ready / School or Institute / Solar + battery | 180.0458333351658 / 208.01212046256694 | False | 180.045833 / 279.157120 | False |
| outage_ready / Clinic / Solar only | 1342.7430561221931 / 1420.9608425581591 | False | 1342.743056 / 1420.960843 | False |
| outage_ready / Clinic / Solar + battery | 1211.0841604412274 / 1202.1992689195272 | True | 1202.199269 / 1239.581960 | False |
| outage_ready / Small Office or Shop / Solar only | 864.8591488070238 / 960.37288358517 | False | 864.859149 / 960.372884 | False |
| outage_ready / Small Office or Shop / Solar + battery | 769.2329825817324 / 848.0908754619081 | False | 769.232983 / 850.747551 | False |
| outage_ready / Mosque or Community Hall / Solar only | 1010.4347196117956 / 1632.3361199623798 | False | 1010.434720 / 1632.336120 | False |
| outage_ready / Mosque or Community Hall / Solar + battery | 794.4862548514806 / 1276.3309108945073 | False | 794.486255 / 1450.607238 | False |

Full mode tables, both savings columns, comfort/DH, peak energy, cycles, every remaining reference loss and gross/credit accounting are in [M5_RULES_REPORT.md](M5_RULES_REPORT.md). Figures are simulated, not a general guarantee for other weather or buildings. Safety/critical loads remain hard constraints and comfort stays soft and explicitly scored. No actual or forecast physics is clipped to pass these checks.
