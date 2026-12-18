# M11 What-If Lab, Resilience and Investment Advisor

All results are **simulated**, with perfect-foresight weather. The production browser verification used Household with solar and battery, Balanced mode, 2026-06-15, synthetic seed 42. Each viewport started with fresh browser storage and a unique site. Both followed the wizard result into the dashboard and then through the three exploration screens. The browser verifier cleans up its created sites.

## Measured performance

| Operation | Desktop HTTP / UI | Tablet HTTP / UI |
| --- | ---: | ---: |
| What-If Optimizer, cold edit | 2.903 s / 3.221 s | 1.593 s / 1.902 s |
| What-If Rules, cold edit | 2.159 s / 2.465 s | 1.469 s / 1.757 s |
| What-If Optimizer, cached repeat | 0.031 s / 0.324 s | 0.026 s / 0.328 s |
| Resilience, both load levels | 0.036 s / 0.600 s | 0.033 s / 0.564 s |
| Advisor, four days × current and three options | 26.994 s / 27.193 s | 24.538 s / 24.635 s |

HTTP is measured from the browser's request timings. UI includes the input interaction, debounce or route load as applicable, request, and display. What-If added 0.5 kW of solar. Its cold edits missed the approximately one-second goal at both widths. The browser keeps controls enabled, cancels obsolete waits and dims the previous result during a rerun. Advisor service computation took 26.974 s and 24.516 s. These are local measurements, and the advisor shows progress throughout.

## Reference outage

The 19:00 outage requested six hours. The test had a five-hour horizon ending at midnight. Critical loads survived the full horizon and are reported as capped. Critical loads plus cooling had three hours of continuous service. At 22:00 an occupied zone exceeded its ceiling and available AC capacity could not keep it within the limit. The two traces use the selected Optimizer plan's starting SOC and room temperatures. The elapsed-time scrubber updates both remaining-service readouts and the timeline cursor.

## Advisor assumptions and results

| Input | Reference value | Basis |
| --- | --- | --- |
| Installed solar price | 175,000 PKR/kW | Illustrative installed system budget, editable |
| Installed storage price | 95,000 PKR/kWh | Illustrative integrated storage budget, editable |
| Discount rate | 8% | Illustrative real hurdle rate, editable |
| Annual savings degradation | 1% | Sensitivity to declining useful asset contribution, editable |
| Analysis horizon | 20 years | Bounded equipment planning horizon, editable |
| Seasonal samples | January, April, July and October 15 | Four synthetic quarter representatives |
| Mean outdoor temperatures | 23, 30, 33, 28 °C | Illustrative seasonal means, editable |
| Annual weights | 90, 92, 92, 91 days | Quarter lengths summing to 365, editable |
| Bills | Current and upgraded Rules | Weighted differences in gross bills, with seasonal comfort shown alongside |
| Equipment and operating scope | Existing inverter and battery power limits retained | Site tariff and scheduling applied to each representative date |

| Upgrade | Simulated installed cost (PKR) | Simulated year-one gross-bill savings (PKR) | Discounted payback |
| --- | ---: | ---: | --- |
| +2 kW solar | 350,000 | 17,046.39 | Outside 20-year horizon |
| +5 kWh storage | 475,000 | 13,581.79 | Outside 20-year horizon |
| Both | 825,000 | 52,685.30 | Outside 20-year horizon |

Seasonal cases use the tariff variant on the sample's calendar date. Specific climate records, separate equipment replacement and maintenance, and detailed financing are outside this projection. Perfect foresight and the sample design can overstate real-world savings. See [ASSUMPTIONS.md](ASSUMPTIONS.md#m11-what-if-lab-resilience-and-investment-advisor) for the exact formulas, inputs and outage boundary conventions.

## Screenshots

| Screen | Desktop, 1440 px | Tablet, 768 px |
| --- | --- | --- |
| What-If Lab | ![Desktop What-If Lab](assets/m11-whatif-desktop.png) | ![Tablet What-If Lab](assets/m11-whatif-tablet.png) |
| Resilience Simulator | ![Desktop Resilience Simulator](assets/m11-resilience-desktop.png) | ![Tablet Resilience Simulator](assets/m11-resilience-tablet.png) |
| Investment Advisor | ![Desktop Investment Advisor](assets/m11-advisor-desktop.png) | ![Tablet Investment Advisor](assets/m11-advisor-tablet.png) |

## Verification

677 backend tests and 160 frontend tests passed. Backend coverage includes exact cold no-override reproduction of the existing comparison's numbers, repeated input hash caching, forced optimizer failure, selected-plan outage state, horizon and no-storage failure, annual gross-bill reconstruction, no-payback math and field errors. Frontend coverage includes debounce and cancellation, real response shapes, finite outage states and price editing. All linters, strict type checks and the production build passed. The live browser checks passed at both widths, including keyboard controls, countdown, gross delta reconciliation, adjustable advisor inputs in component tests, and automated WCAG A/AA checks on each captured screen.

Start `python tools/tasks.py dev`, then run `npm run verify:explore` from `frontend`. To repeat production measurements, build, start `npm run preview`, and set `HELIOMIND_UI_URL=http://127.0.0.1:4173` for the verifier while the API is running. See [raw timings](assets/m11-measurements.json).
