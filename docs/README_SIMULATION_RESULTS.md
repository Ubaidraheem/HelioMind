# README simulation evidence

Simulated, perfect-foresight weather. Fresh POST requests to the local `/api/compare` endpoint. All eight runs used Balanced mode, 15 June 2026, seed 42, and `offline: true`. Each cell is gross bill in PKR / occupied comfort. Asset flags are the only changes within each preset.

### Household

| Assets | Occupancy-only Baseline | Comfort-matched reference | Rules | Optimizer |
| --- | ---: | ---: | ---: | ---: |
| Grid only | 1,286.53 / 75.00% | 1,732.02 / 100.00% | 1,617.00 / 100.00% | 1,375.42 / 100.00% |
| Solar only | 1,097.87 / 75.00% | 1,115.63 / 100.00% | 1,020.95 / 100.00% | 494.97 / 100.00% |
| Battery only | 1,292.12 / 75.00% | 1,743.09 / 100.00% | 1,488.09 / 100.00% | 1,181.56 / 100.00% |
| Solar + battery | 662.23 / 75.00% | 701.66 / 100.00% | 568.48 / 100.00% | 256.28 / 100.00% |

### Apartment

| Assets | Occupancy-only Baseline | Comfort-matched reference | Rules | Optimizer |
| --- | ---: | ---: | ---: | ---: |
| Grid only | 1,121.89 / 81.25% | 1,182.95 / 100.00% | 1,073.80 / 100.00% | 921.86 / 100.00% |
| Solar only | 1,009.96 / 81.25% | 818.34 / 100.00% | 701.12 / 100.00% | 532.24 / 100.00% |
| Battery only | 1,127.43 / 81.25% | 1,188.48 / 100.00% | 1,009.01 / 100.00% | 822.76 / 100.00% |
| Solar + battery | 808.84 / 81.25% | 758.17 / 100.00% | 691.56 / 100.00% | 412.05 / 100.00% |

## Battery inventory credit and traceability

Inventory credit (PKR) is separate from the gross bill, in Baseline / Reference / Rules / Optimizer order.

| Preset / assets | Inventory credit | Comparison input hash |
| --- | --- | --- |
| Household / Grid only | 0.00 / 0.00 / 0.00 / 0.00 | `a90a19b233cb00cbbced54d7162d9e76567d05d16121db10c9b6b3f7f35a778b` |
| Household / Solar only | 0.00 / 0.00 / 0.00 / 0.00 | `8a900305621ed98c459e62cbc720d3be5ac45d1a993b5a6d28a61039ed169245` |
| Household / Battery only | 0.00 / 0.00 / 38.95 / 0.00 | `6543efc62dc35dd0d12b59cb19d38456c6f8485110392b2ffd50cf23605789b1` |
| Household / Solar + battery | 0.00 / 0.00 / 0.00 / 0.00 | `0a40f3da508bc6a29816297117a337eaec41d83147fd54156c71de93108590a5` |
| Apartment / Grid only | 0.00 / 0.00 / 0.00 / 0.00 | `279670322474ed1c9c81c638f96bac99f33e3a3c7c9ee706fde2302d13ba8b52` |
| Apartment / Solar only | 0.00 / 0.00 / 0.00 / 0.00 | `8c2077e7fbe89596a033439241a2dbd512a615b15269ae86d6bc09a74cf9ff0e` |
| Apartment / Battery only | 0.00 / 0.00 / 18.32 / 0.00 | `84eb55b29afd4a32b02576843636f9165b3a1f3654d3adc27ed3951836c85a40` |
| Apartment / Solar + battery | 0.00 / 0.00 / 18.32 / 0.00 | `8d0cd14179eeb3c7697c9391149826d940fedb79c6802c0ec1863fb0876bfc4e` |

See the [historical Balanced matrix](M6_OPTIMIZER_REPORT.md#balanced-all-24-simulated-comparisons) for the M6 checkpoint. The live release rerun is the source for the README figures.
