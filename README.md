# HelioMind

HelioMind compares how four ways of operating a building use solar, batteries, grid power and cooling over a 24-hour day. Use the offline Household demo, configure a different site, inspect a 15-minute decision, test an outage or investment, and save or export the results.

All energy, comfort, savings and payback figures are **simulated under perfect-foresight weather**. The tariff, equipment and building inputs are editable. The weather provider can retrieve Open-Meteo forecasts or generate reproducible synthetic weather offline. The application runs the models, stores real snapshots in SQLite and exports real files. It has no hardware control or billing integration.

![HelioMind Command Center in the running app](docs/assets/m12-dashboard-desktop.png)

[One-minute demo GIF](docs/assets/m12-demo.gif) · [All nine screens on desktop and tablet](docs/M12_RELEASE_REPORT.md) · [Timeline with the decision explainer](docs/assets/m12-timeline-desktop.png) · [Sample PDF report](output/pdf/heliomind-household.pdf)

## Run locally

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and a recent [Node.js LTS](https://nodejs.org/) with npm. The portable task runner uses Python 3.11 or newer and uv provisions Python 3.11 for the backend.

```sh
python tools/tasks.py setup
python tools/tasks.py dev
```

The first command installs the locked backend and frontend dependencies. Initial installation may need network access. The second starts both applications. Open [HelioMind](http://127.0.0.1:5173) for the seeded offline Household demo and [FastAPI docs](http://127.0.0.1:8000/docs) for the API. The fonts, demo and report generation work locally after installation. Stop both servers with Ctrl+C.

```sh
python tools/tasks.py test
python tools/tasks.py lint
python tools/tasks.py build
```

To run the browser release smoke with Chrome installed, start the app, set `HELIOMIND_UI_URL=http://127.0.0.1:5173`, and run `npm run verify:release` from `frontend/`. The smoke saves test scenarios. Use a disposable local database when running it against an existing workspace. See [release verification](docs/M12_RELEASE_REPORT.md) for the fresh-clone steps and measurements.

## Architecture

```mermaid
flowchart LR
    UI["React · TypeScript · Vite"] --> API["FastAPI · Pydantic"]
    API --> Inputs["Validated site · tariff · weather"]
    Inputs --> Plans["Shared appliance schedule · 96 intervals"]
    Plans --> Sim["Baseline · comfort reference · Rules"]
    Plans --> LP["SciPy HiGHS · Optimizer"]
    LP --> Sim
    Sim --> Accounting["Energy · comfort · gross bill · inventory"]
    Accounting --> SQLite["SQLModel · SQLite · Alembic"]
    Accounting --> Exports["CSV · PDF · projections"]
```

- A deterministic rule-based scheduler fixes appliance start times for all strategies. The LP optimizes cooling and power flows around those starts. Its solution is replayed through common physical models, with a labelled Rules fallback when needed.
- The dashboard and exports lead with gross bills and show inventory credit and adjusted cost separately. Comfort failures remain visible as occupied comfort percentage and unmet degree-hours.
- Local design tokens, offline fonts, labelled chart summaries, keyboard controls and reduced-motion support are shared across the nine workspace screens.
- The advisor scales four weighted seasonal days and streams each completed option. The weekly and monthly estimates use seven independently simulated dates.

## API

| Method and route | Purpose |
| --- | --- |
| GET `/api/health`, `/api/demo` | API status and the pinned offline Household comparison |
| GET `/api/presets`, `/api/presets/{preset_id}`, `/api/catalog/appliances` | Site and appliance defaults |
| GET / POST `/api/sites`; GET / PUT / DELETE `/api/sites/{site_id}` | Editable sites |
| POST `/api/weather` | 48-hour forecast or seeded synthetic weather |
| POST `/api/simulate/{baseline,comfort-reference,rules,optimize}` | Single-strategy simulation |
| POST `/api/compare` | All four strategies on shared inputs |
| POST `/api/whatif`, `/api/resilience` | Scenario override and outage continuation |
| GET `/api/advisor/defaults`; POST `/api/advisor`, `/api/advisor/stream` | Editable economic assumptions and complete or incremental payback estimates |
| POST `/api/projections` | Seven simulated days and a weighted calendar-month estimate |
| GET / POST `/api/scenarios`; GET `/api/scenarios/{scenario_id}` | Store and retrieve reproducible comparisons |
| POST `/api/export/{csv,pdf}` | Report from current inputs or a saved snapshot |

## Example results

Simulated, perfect-foresight weather. Balanced mode, 15 June 2026, seed 42, with solar and storage enabled. Costs are gross bills in PKR. Savings columns compare each strategy with the named reference's gross bill.

| Preset | Strategy | Gross bill | Occupied comfort | Savings vs occupancy-only Baseline | Savings vs comfort-matched reference |
| --- | --- | ---: | ---: | ---: | ---: |
| Household | Occupancy-only Baseline | 662.23 | 75.00% | — | — |
| Household | Comfort-matched reference | 701.66 | 100.00% | — | — |
| Household | Rules | 568.48 | 100.00% | 93.75 (14.16%) | 133.17 (18.98%) |
| Household | Optimizer | 256.28 | 100.00% | 405.95 (61.30%) | 445.38 (63.47%) |
| Apartment | Occupancy-only Baseline | 808.84 | 81.25% | — | — |
| Apartment | Comfort-matched reference | 758.17 | 100.00% | — | — |
| Apartment | Rules | 691.56 | 100.00% | 117.28 (14.50%) | 66.61 (8.79%) |
| Apartment | Optimizer | 412.05 | 100.00% | 396.79 (49.06%) | 346.12 (45.65%) |

## Limitations

The decision engines use perfect foresight. Real weather and load forecasting errors can reduce savings. The building model represents each zone with a single thermal node and fixed equipment efficiencies. Synthetic weather is seeded for reproducibility and does not reproduce observed conditions. Inventory credit estimates leftover stored energy and can make adjusted cost negative. Appliance start times are scheduled by deterministic rules and remain fixed during LP optimization. Monthly projections reuse sampled weekdays, and advisor estimates omit financing, replacement costs and resale value.

See the [specification and module reports](docs/INDEX.md), [assumptions](docs/ASSUMPTIONS.md) and [checkpoint record](PROGRESS.md).

## Credits

Concept originally explored in a university buildathon by Iqra Sajid and team. This repository is a from-scratch reimplementation with an extended architecture by Ubaid Raheem.
