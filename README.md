<div align="center">

# ☀️ HelioMind

**Plan when to cool, charge, and draw from the grid.**

HelioMind compares four ways of operating a building over one day and explains each decision in the context of solar, tariffs, battery charge, and indoor comfort.

[Explore the app](#explore-the-app) · [Results](#verified-simulated-results) · [Run locally](#run-it-locally) · [How it works](#how-it-works) · [Limitations](#limitations-and-scope)

[![HelioMind Command Center for the seeded Household demo](screenshots/ControlCenter.png)](screenshots/ControlCenter.png)

</div>

| Build modules | Strategies compared | Intervals per day | Site presets | Tests passed |
| ---: | ---: | ---: | ---: | --- |
| 13 | 4 | 96 | 6 | 681 pytest + 160 Vitest |

[Module checkpoints](PROGRESS.md) · [Simulation inputs and timebase](docs/ASSUMPTIONS.md) · [Latest verification](docs/README_RELEASE_REPORT.md)

## The decision this app makes tangible

> It’s 2 PM, solar is strong, and peak tariff starts at 6. Should I pre-cool now, charge the battery, or wait?

HelioMind simulates how each strategy would serve the same building and appliance schedule. The Timeline Explorer shows where the power went, how the indoor temperature changed, and why the strategy made that choice.

## Verified simulated results

**Simulated, perfect-foresight weather.** Balanced mode, 15 June 2026, synthetic weather seed 42. Each cell shows **gross bill in PKR / occupied comfort**. The comfort-matched reference is the naive pre-start comparison. Battery inventory credit is accounted for separately and excluded from the gross bills in these tables.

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

[Release API measurements and separate battery inventory credits](docs/README_SIMULATION_RESULTS.md)

## Explore the app

| View | View |
| --- | --- |
| **Command Center**<br>Compare gross bills, comfort and energy flows at a glance.<br>[![Command Center](screenshots/ControlCenter.png)](screenshots/ControlCenter.png) | **Timeline Explorer**<br>Inspect a solar pre-cooling decision and its reason code.<br>[![Timeline Explorer](screenshots/TimelineExplorer.png)](screenshots/TimelineExplorer.png) |
| **What-If Lab**<br>Change solar, storage, prices or comfort and review the impact.<br>[![What-If Lab](screenshots/WhatIfLab.png)](screenshots/WhatIfLab.png) | **Resilience Simulator**<br>Compare outage survival with and without cooling.<br>[![Resilience Simulator](screenshots/ResilienceSimulator.png)](screenshots/ResilienceSimulator.png) |
| **Investment Advisor**<br>Compare estimated upgrade costs and payback.<br>[![Investment Advisor](screenshots/InvestmentAdvisor.png)](screenshots/InvestmentAdvisor.png) | **Scenario comparison**<br>Compare saved solar-only and solar-plus-battery plans.<br>[![Scenario comparison](screenshots/ScenarioComparison.png)](screenshots/ScenarioComparison.png) |

<details>
<summary>Setup, comfort, reports, and tablet views</summary>

| View | View |
| --- | --- |
| **Site setup**<br>Start from an editable Household archetype.<br>[![Site setup](screenshots/SetupSiteType.png)](screenshots/SetupSiteType.png) | **Tariff editor**<br>Set the price and timing of peak and off-peak electricity.<br>[![Tariff editor](screenshots/SetupTariff.png)](screenshots/SetupTariff.png) |
| **Result summary**<br>Review four strategies before opening the dashboard.<br>[![Result summary](screenshots/ResultSummary.png)](screenshots/ResultSummary.png) | **Comfort heatmap**<br>See occupied comfort by zone and interval.<br>[![Comfort heatmap](screenshots/ComfortHeatmap.png)](screenshots/ComfortHeatmap.png) |
| **Appliance breakdown**<br>Trace the energy served to appliance groups.<br>[![Appliance breakdown](screenshots/ApplianceBreakdown.png)](screenshots/ApplianceBreakdown.png) | **Alerts**<br>Review risks flagged from the simulated plan.<br>[![Alerts](screenshots/Alerts.png)](screenshots/Alerts.png) |
| **Tablet dashboard**<br>Use the same workspace at tablet width.<br>[![Tablet dashboard](screenshots/ControlCenterTablet.png)](screenshots/ControlCenterTablet.png) | **Social preview**<br>See the dashboard preview prepared for sharing.<br>[![Social preview](screenshots/social-preview.png)](screenshots/social-preview.png) |

</details>

[One-minute walkthrough](docs/assets/m12-demo.gif) · [Sample PDF report](output/pdf/heliomind-household.pdf)

## How it works

```mermaid
flowchart LR
    Inputs["Site, assets, occupancy, tariff, weather"] --> Environment["Environment engine"]
    Environment --> Models["Solar, thermal, and battery models"]
    Models --> Baseline["Occupancy-only Baseline"]
    Models --> Reference["Comfort-matched reference"]
    Models --> Rules["Rules"]
    Models --> Optimizer["HiGHS LP Optimizer"]
    Baseline --> API["FastAPI comparison and snapshots"]
    Reference --> API
    Rules --> API
    Optimizer --> API
    API --> Dashboard["React dashboard, timeline, and reports"]
```

Rules prioritize physical limits and live solar use, then weigh surplus charging, pre-cooling, peak discharge, and comfort. The optimizer adjusts cooling and power flows around the shared appliance schedule, and the simulator replays the resulting plan. Each interval has a reason code and plain-language explanation. Solver failures return a labelled Rules fallback.

## Run it locally

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), Python 3.11 or newer for the task runner, and Node.js 24 with npm. From the repository root:

```sh
python tools/tasks.py setup
python tools/tasks.py dev
```

Open [the workspace](http://127.0.0.1:5173). A new workspace opens the seeded Household demo. The demo, fonts, and report export work offline after installation. The first installation may need internet access.

```sh
python tools/tasks.py test
python tools/tasks.py lint
python tools/tasks.py build
```

With Chrome and both local servers running, regenerate the screenshot gallery with `npm --prefix frontend run capture:readme`. Use an isolated SQLite database for captures because the script creates scenario snapshots. Set `HELIOMIND_UI_URL` to use a different local frontend address.

## API

| Routes | Purpose |
| --- | --- |
| GET `/api/health`, `/api/demo` | Health and reproducible offline comparison |
| GET `/api/presets`, `/api/presets/{preset_id}`, `/api/catalog/appliances` | Site and appliance defaults |
| GET / POST `/api/sites`, GET / PUT / DELETE `/api/sites/{site_id}` | Editable sites |
| POST `/api/weather` | Forecast or seeded synthetic weather |
| POST `/api/compare`, `/api/simulate/{baseline,comfort-reference,rules,optimize}` | Four-way comparison and individual simulations |
| POST `/api/whatif`, `/api/resilience`, `/api/projections` | Overrides, outages, and multi-day estimates |
| GET `/api/advisor/defaults`, POST `/api/advisor` and `/api/advisor/stream` | Upgrade economics and incremental results |
| GET / POST `/api/scenarios`, GET `/api/scenarios/{scenario_id}` | Save and load comparisons |
| POST `/api/export/{csv,pdf}` | Download a plan from current inputs or a saved snapshot |

[Interactive API documentation](http://127.0.0.1:8000/docs)

## Project structure

- [backend/app](backend/app) contains domain models, simulation engines, API routes, and persistence.
- [frontend/src](frontend/src) contains the setup wizard, analysis screens, and design system.
- [tools](tools) contains the portable task runner and screenshot optimizer.
- [docs](docs/INDEX.md) contains the blueprint, assumptions, and module evidence.

## Limitations and scope

- The strategies use perfect-foresight weather. The offline demo uses seeded synthetic weather by default.
- Each zone uses a one-node thermal model. Site presets are editable archetype estimates rather than measured buildings.
- Appliance start times are scheduled by deterministic rules and held fixed during LP optimization.
- Inventory credit estimates the value of remaining battery energy. Gross bills are reported separately.
- Savings and payback are simulated estimates. Real outcomes depend on equipment, weather, tariffs, occupancy, and forecast quality.

## Credits

Concept originally explored in a university buildathon by Iqra Sajid and team. This repository is a from-scratch reimplementation with an extended architecture by Ubaid Raheem.
