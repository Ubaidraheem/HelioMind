# M12 release verification

The browser smoke uses Chromium and the local API. It blocks public browser requests and drives the real offline demo, setup, dashboard, timeline, what-if, resilience, advisor, saved comparison and downloads. The checked-in screenshots are from the running application.

| Main screen | Desktop · 1440 px | Tablet · 768 px |
| --- | --- | --- |
| Command Center, alerts and projections | [Screenshot](assets/m12-dashboard-desktop.png) | [Screenshot](assets/m12-dashboard-tablet.png) |
| Timeline Explorer and decision explainer | [Screenshot](assets/m12-timeline-desktop.png) | [Screenshot](assets/m12-timeline-tablet.png) |
| Welcome and Setup Wizard | [Screenshot](assets/m12-setup-desktop.png) | [Screenshot](assets/m12-setup-tablet.png) |
| Zones and Appliances | [Screenshot](assets/m12-zones-desktop.png) | [Screenshot](assets/m12-zones-tablet.png) |
| Tariff and Weather | [Screenshot](assets/m12-tariff-desktop.png) | [Screenshot](assets/m12-tariff-tablet.png) |
| What-If Lab | [Screenshot](assets/m12-whatif-desktop.png) | [Screenshot](assets/m12-whatif-tablet.png) |
| Resilience Simulator | [Screenshot](assets/m12-resilience-desktop.png) | [Screenshot](assets/m12-resilience-tablet.png) |
| Investment Advisor | [Screenshot](assets/m12-advisor-desktop.png) | [Screenshot](assets/m12-advisor-tablet.png) |
| Reports and Scenarios | [Screenshot](assets/m12-reports-desktop.png) | [Screenshot](assets/m12-reports-tablet.png) |

[Sample four-page PDF](../output/pdf/heliomind-household.pdf) · [Raw browser timings](assets/m12-measurements.json) · [Release assumptions](ASSUMPTIONS.md#m12-release-assumptions)


## Advisor timing and economics

The browser measured arrival of visible cards. The same Household plan and three upgrade sizes were evaluated in both runs. The tablet measurement overlapped with test/build activity. The cache serves identical results for identical input hashes. These times describe this machine.

| Chromium run | First card | All three cards | Repeated request | Server calculation |
| --- | ---: | ---: | ---: | ---: |
| Desktop, cold | 13.43 s | 24.91 s | 0.13 s | 23.99 s |
| Tablet, cold under concurrent checks | 16.76 s | 46.01 s | 0.28 s | 45.47 s |

The cold total remains CPU-bound. All four seasonal days and all three options remain in the calculation. The earlier M11 advisor showed all options together after 24.54–26.99 s. M12 exposes the first result before the cold run finishes and makes exact repeats much faster.

Household, Balanced, 15 June 2026 anchor, seed 42. All figures are simulated estimates with perfect-foresight weather.

| Upgrade | Installed cost (PKR) | Estimated annual gross-bill savings (PKR) | Simple payback | Discounted payback |
| --- | ---: | ---: | ---: | ---: |
| +2 kW solar and +5 kWh storage | 445,000 | 52,685.30 | 8.45 years | 16.42 years |
| +2 kW solar | 170,000 | 17,046.39 | 9.97 years | No payback within 20 years |
| +5 kWh storage | 275,000 | 13,581.79 | 20.25 years | No payback within 20 years |

Editable defaults are PKR 85,000/kW installed solar, PKR 55,000/kWh installed storage, 8% real discount, 1% annual degradation, a 20-year horizon and four seasonal weights of 90, 92, 92 and 91 days. The assumptions include the Pakistani installer and distributor listings and the State Bank comparison. [Release assumptions](ASSUMPTIONS.md#m12-release-assumptions)

## Verification

- `python tools/tasks.py test` runs the complete pytest and Vitest suites.
- `python tools/tasks.py lint` runs Ruff checks and formatting, mypy, strict TypeScript, ESLint and Prettier.
- `python tools/tasks.py build` writes the production bundle. The entry chunk remains below 500 kB.
- `npm run verify:release` from `frontend/` with `HELIOMIND_UI_URL` pointed at the local Vite server runs the desktop and tablet flows. The test checks keyboard scrubbing, the Rules-to-Optimizer handoff, incremental advisor results and cache replay, two named saved snapshots, CSV/PDF downloads and horizontal overflow.
- Render the sample with `pdftoppm -r 95 -png output/pdf/heliomind-household.pdf .tools/m12-pdf/page`. The four pages contain the cost comparison and charts, the two halves of the 96-interval plan and the provenance/assumptions.
- [One-minute screenshot walkthrough](assets/m12-demo.gif)

## Remaining verification and next improvements

The checkout has no configured Git remote, so hosted CI status is unavailable. Local checks use the same locked dependencies as the CI workflow. Future work can compare forecasts against measured weather and load, calibrate the thermal model against measured indoor temperatures, and validate equipment economics with site-specific installation quotes.

## Fresh-clone verification on Windows

Used a new temporary clone at `%TEMP%/heliomind-m12-20261218-181112` with an empty SQLite database. After checking out the release code, the locked installation installed Python 3.11.14 and 46 packages in the backend environment. npm installed 379 packages. The portable runner launched both servers with one command.

```powershell
$source = (Get-Location).Path
$clone = Join-Path $env:TEMP 'heliomind-m12-20261218-181112'
git -c "safe.directory=$source" clone --no-local --no-checkout $source $clone
git -c "safe.directory=$source" -C $clone fetch origin master
git -C $clone switch --detach FETCH_HEAD
Set-Location $clone
python tools/tasks.py setup
$env:HELIOMIND_API_PORT = '8133'
$env:HELIOMIND_WEB_PORT = '5183'
python tools/tasks.py dev
```

The browser waited for health and opened `http://127.0.0.1:5183/` with external browser requests blocked. The first visit displayed the Household offline demo in **16.34 s**, including the new Vite environment's first page load. The snapshots list was empty. The response contained four plans of 96 intervals each, synthetic weather with seed 42, and zero external browser requests. In the simulated comparison, the Baseline gross bill was PKR 662.23 and the Optimizer gross bill was PKR 256.28.

Final verification passed **680 pytest tests, 160 Vitest tests, Ruff, mypy, strict TypeScript, ESLint, Prettier, production build, and both browser smoke viewports**. The built main JavaScript chunk is 457.88 kB. The four-page sample was rendered and visually inspected.
