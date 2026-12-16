# HelioMind

Smart energy orchestration for solar, batteries, and building comfort. The planned platform compares a baseline operator, transparent rules, and a linear-programming optimizer using reproducible simulations.

**Current release: M7 — API and persistence.** FastAPI exposes four-strategy comparisons, explicit cash bills and inventory credits, immutable saved scenarios, site CRUD, offline weather and CSV exports. SQLite uses SQLModel with Alembic migrations. Baseline, the labelled comfort reference, five M5c rule modes and the HiGHS optimizer retain the accepted M6 physical models and shared deterministic appliance schedule. Headline savings use gross bills; adjusted-cost savings are separate. Figures are simulated with perfect foresight, not measured savings. The frontend remains the health connection page; app shell and dashboard work require later checkpoints. PDF returns a labelled `TODO M12`/501, as explicitly authorized for M7.

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) 0.9.6 or newer. It installs Python 3.11 automatically if needed; the backend requires Python 3.11.
- [Node.js](https://nodejs.org/) 24 LTS with npm.
- [GNU Make](https://www.gnu.org/software/make/) for the `make` commands, plus a `python` command on PATH to run the portable task runner (Python 3.11 or newer).
- Windows: use PowerShell, ensure uv/Node/Python/Make are on PATH, and use `npm.cmd` instead of `npm` if your PowerShell execution policy blocks npm.ps1. GNU Make is a separate prerequisite; Git for Windows does not necessarily include it. The Python commands below work without Make.

Run from the repository root:

```sh
make setup
make dev
```

Open [the frontend](http://127.0.0.1:5173). It must display **API connected** after a real request to `/api/health`. Stop both applications with Ctrl+C.

Equivalent commands when Make is unavailable:

```sh
python tools/tasks.py setup
python tools/tasks.py dev
```

`make setup` installs locked backend development dependencies into `backend/.venv` and installs frontend dependencies with `npm ci`. Initial setup requires internet. Subsequent checks use the lockfiles; updating dependencies is an explicit development action.

| Address | Purpose |
| --- | --- |
| `http://127.0.0.1:5173` | React/Vite development page |
| `http://127.0.0.1:8000/api/health` | API liveness: status/service plus metadata |
| `http://127.0.0.1:8000/docs` | FastAPI interactive API documentation |
| `http://127.0.0.1:8000/openapi.json` | API schema |

Vite forwards `/api` requests to the local API, keeping browser requests same-origin. Development servers bind to loopback only. The health route reports API process liveness; it does not assert readiness of future services. A connection check times out after five seconds and can be retried.

## Verification

```sh
make test
make lint
make build
```

Without Make, replace each command with `python tools/tasks.py test`, `python tools/tasks.py lint`, or `python tools/tasks.py build`.

- Tests: pytest domain/environment regressions, exact RC and heat balance, AC power/modulation/cycling, occupied comfort/drift, battery/inverter conservation, complete appliance runs, outage infeasibility, accounting and every preset across four asset configurations; Vitest connection/retry checks. The default real HTTP transport is blocked in pytest, so no test can contact the real Open-Meteo API. Temporary test files stay in `backend/.pytest_cache/tmp`, avoiding shared Windows temp-directory permission conflicts.
- Lint: ruff checks/formatting, strict mypy, strict TypeScript, ESLint (including React hooks), and Prettier. Component tests use accessible roles and names.
- Build: TypeScript project checks and Vite production bundle.
- GitHub Actions: equivalent install/test/lint/build tasks on Ubuntu and Windows for pushes and pull requests. Hosted CI requires a GitHub remote; local success is not represented as a hosted green run.

The production bundle is written to `frontend/dist`. `make build` verifies bundling; production hosting/API routing will be documented as release capabilities are added. `vite preview` alone does not configure an API reverse proxy.

## Structure and decisions

```text
backend/app/          FastAPI entry point and health router
backend/app/domain/   Validated input models, schedules, appliance catalog, presets
backend/app/engine/environment/  Tariff, weather, cache, timebase, and solar functions
backend/app/engine/thermal/      Exact RC, AC control, comfort, drift, and sanity scenarios
backend/tests/        pytest API, domain, catalog, preset, and documentation tests
frontend/src/         React 18 connection page and typed API client
frontend/src/design/  Single source of color tokens
tools/tasks.py        Cross-platform setup/dev/test/lint/build orchestration
docs/                Blueprint and binding assumptions
PROGRESS.md          Approved M0–M12 plan and checkpoint evidence
```

React 18, strict TypeScript, Tailwind, FastAPI, and Pydantic v2 follow the blueprint. The minimal M0 palette lives only in `frontend/src/design/tokens.ts`; the complete design system belongs to M8. Both development servers stop when the runner is interrupted or either server fails.

## M7 API and persistence

Start both apps with `python tools/tasks.py dev`, or only the API from `backend/` with `uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000`. Startup applies Alembic migrations to `backend/data/heliomind.db`. For a different file, set `HELIOMIND_DATABASE_URL` before startup (PowerShell: `$env:HELIOMIND_DATABASE_URL='sqlite:///data/demo.db'`). From `backend/`, `uv run --locked alembic upgrade head` applies the same migration explicitly; `uv run --locked alembic current` shows its revision. No database or external HTTP service is required for tests.

| Method | Endpoint | Operation |
| --- | --- | --- |
| GET | `/api/health` | Liveness with metadata |
| GET | `/api/presets`, `/api/presets/{preset_id}` | Six editable presets / one preset |
| GET, POST | `/api/sites` | List / create validated site JSON |
| GET, PUT, DELETE | `/api/sites/{site_id}` | Get / replace / delete a site |
| POST | `/api/weather` | 1-, 2- or 7-day weather; offline by default |
| POST | `/api/simulate/baseline` | Original occupancy-only operator |
| POST | `/api/simulate/comfort-reference` | Separately labelled naive pre-start reference |
| POST | `/api/simulate/rules` | Five-mode rules plan |
| POST | `/api/simulate/optimize` | Replayed LP plan or labelled Rules fallback |
| POST | `/api/compare` | All four roles on identical resolved inputs |
| GET, POST | `/api/scenarios` | List summaries / save server-computed snapshot |
| GET | `/api/scenarios/{scenario_id}` | Load exact saved inputs, plans and metadata |
| POST | `/api/export/csv` | Full inputs, summaries and explained interval rows |
| POST | `/api/export/pdf` | HTTP 501 `pdf_deferred`, explicitly `TODO M12` |
| GET | `/openapi.json`, `/docs`, `/redoc` | Actual schemas and interactive docs |

All simulations accept exactly one of `preset` or full `scenario` JSON. For a stored site, load its JSON and place it in `scenario.site`; there is no hidden reference to mutable site defaults. Optional `weather`, `load_settings`, `metrics_settings`, `rule_parameters` and `optimizer_settings` are validated and frozen in the result. Unknown fields and nonfinite numbers are rejected. A supplied weather series must cover the aligned 48-hour window. `offline=false` explicitly enables Open-Meteo with the existing synthetic fallback.

Example `POST /api/compare` body, Household with solar+battery in Balanced mode:

```json
{
  "preset": {
    "id": "household",
    "date": "2026-06-15",
    "mode": "balanced",
    "seed": 42,
    "solar_enabled": true,
    "battery_enabled": true
  },
  "offline": true
}
```

Using PowerShell while the API is running:

```powershell
$payload = @{ preset = @{ id='household'; date='2026-06-15'; mode='balanced'; seed=42; solar_enabled=$true; battery_enabled=$true }; offline=$true }
$body = $payload | ConvertTo-Json -Depth 10
$comparison = Invoke-RestMethod http://127.0.0.1:8000/api/compare -Method Post -ContentType 'application/json' -Body $body
$comparison.results.optimizer | Select-Object gross_bill,inventory_credit,adjusted_cost,comfort_percentage,unmet_degree_hours,peak_hour_grid_kwh,battery_cycles,headline_savings,adjusted_cost_savings
$save = @{ name='Balanced household'; request=$payload } | ConvertTo-Json -Depth 10
$saved = Invoke-RestMethod http://127.0.0.1:8000/api/scenarios -Method Post -ContentType 'application/json' -Body $save
Invoke-RestMethod "http://127.0.0.1:8000/api/scenarios/$($saved.id)"
$export = @{ saved_scenario_id=$saved.id } | ConvertTo-Json
Invoke-WebRequest http://127.0.0.1:8000/api/export/csv -Method Post -ContentType 'application/json' -Body $export -OutFile household.csv
```

The [measured M7 report](docs/M7_API_REPORT.md) includes an actual HTTP 200 response excerpt with all four cost/KPI/savings summaries and full per-strategy metadata. For that simulated example, Baseline/comfort reference/Rules/Optimizer gross bills are 662.23/701.66/568.48/256.28 PKR. Credits are zero; comfort is 75%/100%/100%/100%. Rules/Optimizer **gross-bill** headline savings are 14.16%/61.30% versus occupancy-only Baseline. These are measured simulation outputs, not constants used by the API. Gross bill, inventory credit and adjusted cost remain distinct even when the first and third happen to be equal.

`headline_savings` always compares gross bills. `adjusted_cost_savings` compares estimated inventory-adjusted costs separately. Comfort-reference savings have their own explicitly named fields and are suppressed if actual comfort is not matched. Invalid physical plans cannot claim savings. Nonpositive reference bills yield null savings percentages with a reason. No-occupancy comfort and no-battery cycles are null. Every negative adjusted cost includes a short inventory-credit explanation: ending stored energy is not income. See [M7 assumptions](docs/ASSUMPTIONS.md#m7-api-cost-fields-and-persisted-snapshots-assumptions-version-m7-v1) for exact formulas, versioning and tolerances.

Simulation/saved responses include `metadata` with `simulated=true`, `perfect_foresight=true`, actual weather source, date, seed, strategy, mode, `M7-v1` assumptions version, input hash and full weather provenance. All responses also expose `X-HelioMind-Metadata`; standard OpenAPI/Swagger and CSV bodies retain their formats. Configuration/error/list envelopes have null scenario-specific fields instead of invented weather/date; each saved result retains its own metadata. Solver failure returns HTTP 200 with a full Rules plan labelled `fallback=true`, `actual_strategy=rules`, `fallback_reason` and explained `OPTIMIZER_FALLBACK` intervals. It is not an optimizer success.

Saved snapshots contain original requests, resolved weather/settings, all four plans, three costs and metadata. Load never invokes a new simulation; restarting the application or editing/deleting a site does not change saved numbers. To explicitly rerun, submit a loaded scenario's `inputs` to `/api/compare`. Wall-clock solve times can differ, while numeric physical KPIs reproduce exactly under locked dependencies. Clients cannot post replacement results. List endpoints accept `offset>=0` and `limit=1..100` (default 20). Site IDs are unique; duplicate creation returns 409.

Errors consistently return `{ "metadata": {...}, "error": { "code": "validation_error", "message": "Request validation failed.", "details": [{ "location": ["body", "preset", "seed"], "field": "preset.seed", "message": "...", "type": "..." }] } }` with HTTP 422 for invalid inputs. Missing resources are 404; unexpected errors are sanitized 500. The OpenAPI contract documents the error envelope, complete inputs/results and actual costs.

CSV accepts `{ "request": <simulation request> }` or `{ "saved_scenario_id": "<UUID>" }`. Its one inputs row, four summary rows and 384 explained interval rows preserve metadata and real values. Daily KPIs are blank in interval rows to prevent accidental repeated totals. PDF is the explicitly authorized M12 deferral, not a working export.

Real localhost HTTP timing on this machine, five cold and five warm calls: **cold median/worst 2.554623/3.474003 s; cached 0.077454/0.084231 s**, including full response transfer/JSON decode, excluding startup/imports/migration. Cold calls miss the two-second goal. The response is approximately 1.70 MB. The implemented performance path is a process-local input-hash LRU (16 entries/300 seconds), not parallel strategy execution. Identical concurrent misses share a computation; fallback results are not cached, allowing retries. Hashes include all substantive inputs/weather/settings and assumptions version. Cached snapshots retain their original provenance. Different processes have separate caches. Reproduce the benchmark from `backend/`:

```sh
uv run --locked python -m benchmarks.benchmark_api --repeats 5 --output ../docs/M7_API_REPORT.md
```

API tests block real HTTP, use temporary SQLite databases and injected weather, and cover actual four-way runs, forced solver/entrypoint failure, credit semantics, exact snapshot restart/recompute, migration upgrade/downgrade, CRUD/errors/OpenAPI, CSV and cache concurrency/expiry/retry. PostgreSQL table SQL is compiled as a portability check; live PostgreSQL is not tested. This local application API does not yet provide multi-user authentication or production deployment hardening.

## Domain inputs and example presets

M1 supplies Household, Apartment, School or Institute, Clinic, Small Office or Shop, and Mosque or Community Hall presets. The catalog covers the ten blueprint appliance kinds plus server/network and designated medical circuits. Every wattage, duty fraction, thermal parameter, occupancy window, count, asset, and tariff default is an **editable estimate** with a one-line justification in [ASSUMPTIONS.md](docs/ASSUMPTIONS.md#m1-complete-default-reference).

Run a preset check from `backend/`:

```sh
uv run --locked python -c "from app.domain.presets import list_presets; print([site.name for site in list_presets()])"
```

Use validated copies to edit immutable snapshots:

```python
from app.domain.presets import get_preset

site = get_preset("household")
edited = site.with_updates(solar=site.solar.with_updates(capacity_kw=6.0))
```

`Site.model_validate_json(...)` accepts saved JSON and rechecks nested physical limits and references. All input models reject unknown fields and nonfinite numbers. The IANA `tzdata` dependency makes timezone checks consistent on Windows and Linux. M4 computes appliance starts and baseline plans from these editable inputs.

When approved default inputs change, regenerate the reference from `backend/` and review the documentation diff:

```sh
uv run --locked python -m app.domain.defaults
```

The reference lists catalog values once, then every preset's values and explicit appliance overrides. Tests fail if the generated block in ASSUMPTIONS.md differs from the implementation. Custom scenarios remain independent of the example defaults.

## Offline weather, tariffs, and solar

From `backend/`, run a complete environment calculation with **no network access**:

```sh
uv run --locked python -m app.engine.environment --date 2026-06-15 --days 2 --seed 42
```

The command always uses synthetic weather and prints its provenance, array sizes, temperature range, and computed solar energy. Choose `--days 1`, `2`, or `7` for 96, 192, or 672 intervals; dispatch look-ahead defaults to 48 hours. Initial dependency installation needs internet; this offline calculation does not.

Programmatic use from `backend/`:

```python
from datetime import date

from app.domain.presets import get_preset
from app.domain.weather import WeatherRequest
from app.engine.environment.solar import generate_solar
from app.engine.environment.tariff import resolve_tariff
from app.engine.environment.weather import WeatherProvider

site = get_preset("household")
request = WeatherRequest(location=site.location, start_date=date(2026, 6, 15), days=2, seed=42)
weather = WeatherProvider().get_weather(request, offline=True)
arrays = weather.arrays()  # Read-only NumPy arrays, each with 192 values.
solar_kw = generate_solar(site.solar, weather.day(0))  # First 96 intervals.
tariff = resolve_tariff(site.tariff, request.start_date, site.location.timezone)
```

`offline=True` bypasses both HTTP and cache lookup and uses only the explicit date, seed, location timezone, and editable synthetic parameters. Matching date/seed inputs reproduce identical numeric values across horizons; retrieval metadata records when the adapter served them. The illustrative hot-day model is not calibrated to city climate or actual sunrise/sunset.

With `offline=False`, the provider uses a fresh in-memory forecast cache, tries Open-Meteo on a miss/expiry, and returns seeded synthetic data if transport or response validation fails. Expired forecasts are not silently served as fresh; synthetic fallbacks are not cached as forecasts. Optional persistent caching is available through `JsonWeatherCache(Path(".weather-cache"))`. Cache I/O failures remain visible in metadata and do not prevent weather availability.

Solar conversion uses the weather's cloud-adjusted irradiance once, the array kW, and its derate factor. Tariffs use actual local weekday/weekend dates, start-inclusive/end-exclusive windows, and support midnight crossings. See [M2 assumptions](docs/ASSUMPTIONS.md#m2-environment-conventions-and-editable-estimates) for formulas, units, hourly radiation semantics, DST conventions, defaults, and limitations. Weather HTTP routes are part of M7; M2 exposes Python functions and the offline command.

## Thermal and comfort checks

From `backend/`, reproduce all three controlled sanity scenarios offline:

```sh
uv run --locked python -m app.engine.thermal
```

The command computes AC-off hot-day warming at two thermal capacitances, an actual pre-cooling phase followed by AC-off coasting, and an undersized-AC run with exposed discomfort. Its assertions fail if the expected physical relationships break. Results are simulation outputs, not hard-coded claims.

`simulate_zone` and `simulate_site` accept complete setpoint schedules (one value per weather interval); `None` entries disable cooling. New scenarios always start at the zone's preferred temperature. AC follows occupancy by default; explicit `allow_unoccupied_cooling=True` permits intentional pre-cooling without changing which intervals count as occupied. Availability caps further limit AC duty. Each thermal interval contains start/end/mean temperature, actual cooling/electrical power, equipment duty, a reason code and an explanation.

```python
from app.engine.thermal.simulation import simulate_site

day = weather.day(0)
targets = {zone.id: (zone.comfort.preferred_c,) * 96 for zone in site.zones}
thermal = simulate_site(site, day, targets)
print(thermal.comfort.model_dump())
```

The RC solver uses an exact exponential step for constant quarter-hour forcing, and the drift helper solves the same equation analytically. Comfort uses unrounded end-of-interval temperature samples; reports include degree-hours and occupied violation percentage. Capacity limits can leave temperatures outside the comfort band; no temperatures are clipped to make a score pass. Cycling is represented as interval-average cooling and power, with explicit on-output/duty, rather than a sub-minute thermostat simulation. Identical COP means identical average electrical energy for the same delivered cooling; no extra inverter savings are invented.

Background heat, occupancy heat, and solar gain come from the approved zone parameters. Additional appliance heat is an explicit per-zone input, default zero in the standalone thermal API; the M4 baseline supplies heat from actual served appliances using documented editable estimates. No inter-zone coupling, active heating or latent/dehumidification dynamics are claimed. The original poor-comfort diagnostic remains labelled as historical; current M4b presets use the approved capacity/envelope changes. Exact formulas, assumptions and computed sanity numbers are in [M3 assumptions](docs/ASSUMPTIONS.md#m3-thermal-comfort-and-drift-formulas).

## Baseline simulation and preset comparison

From `backend/`, generate all 24 comparisons fully offline:

```sh
uv run --locked python -m app.engine.baseline_report
```

[Current M4b baseline report](docs/M4_BASELINE_REPORT.md) contains cost, comfort, unmet degree-hours and PV self-consumption for every preset with grid only, solar only, battery only, and solar plus battery. Against the roughly 85–95% baseline comfort target, household/apartment remain below, school/clinic/office are above, and the hall is within range. The exact approved capacities and envelope R values were applied without score-driven retuning. [M4b assumptions](docs/ASSUMPTIONS.md#m4b-approved-preset-calibration) document every old/new value, representative floor areas, insulation/windows and primary references. These remain editable archetype estimates, not measured building calibrations.

Baseline cooling remains occupied-hours-only. **EXPERIMENT_ONLY_PRESTART** labels the separately proposed 60–90-minute early-cooling experiment; that original short-lead proposal is not included in the occupancy-only baseline. M5b implements the separately labelled six-hour comfort-reference experiment described below. There are no zero-cost configurations in the current report. School/clinic/office reach 100% PV self-consumption with positive grid imports: every available PV kWh is used or stored, which does not imply solar autonomy or lossless storage. Increased service to previously unmet cooling demand can increase bills despite better insulation.

```python
from app.domain.models import Scenario
from app.engine.baseline import simulate_baseline

scenario = Scenario(id="example", name="Example", site=site, start_date=request.start_date)
result = simulate_baseline(scenario, weather)
print(result.kpis.model_dump())
print(result.issues)  # Explicit critical/terminal/run infeasibility; never disguised as valid savings.
```

Supply 192 aligned weather intervals. The baseline returns 96 explained intervals and per-zone comfort. AC operates only during occupied hours at the preferred setpoint; PV serves load, surplus charges storage, and the battery covers deficits without tariff awareness. Costed grid charging preserves terminal SOC inside the same day. During outages only critical loads operate; reserve is usable, physical bounds remain hard, and insufficient critical supply makes the result ineligible for comparison.

Appliance start times are scheduled by deterministic rules, **not optimized by the LP**. `build_shared_schedule` is the common scheduler for Baseline, Rules and the future Optimizer; supplied schedules must exactly match its deterministic output. [M4 assumptions](docs/ASSUMPTIONS.md#m4-baseline-storage-loads-and-accounting) define scheduling, battery/inverter boundaries, numerical tolerances and every metric. Results retain the editable load-heat and emissions estimates used to compute them. All reported savings are **simulated**; zero/nonpositive reference bills and infeasible runs yield no savings percentage.

## Rule engine and five-mode comparison

From `backend/`, reproduce all 120 preset/asset/mode comparisons offline:

```sh
uv run --locked python -m app.engine.rules_report
```

[Current simulated comparison report](docs/M5_RULES_REPORT.md) shows O/C/R costs, both savings columns, comfort, unmet degree-hours, peak grid kWh and battery cycles in all 120 cases. Every strategy's gross bill, terminal credit and final inventory are audited separately. Balanced wins against O in 20 of 24 cases and against C in 22 of 24 cases, with two C ties and no C losses. Across all modes there are 16 C losses, all in the exempt Comfort First/Outage Ready modes, each with cost-component deltas and reasons. No baseline substitution or preset tuning forces a win.

`comparison_cost = electricity_cost - terminal_energy_credit`. By default a surplus stored kWh is valued at the lowest dated off-peak import price times discharge efficiency (33.203915 PKR with the example inputs); a 1e-6 kWh threshold ignores only numeric residue. This is unrealized stock value, not cash export revenue. The same editable accounting settings apply to O, C and all modes. Nonpositive adjusted reference costs and invalid comparisons yield N/A savings.

C is the separately labelled `simulate_prestart_baseline`: zero lead if O already comfort-matches R, otherwise preferred-setpoint cooling during occupancy and six hours beforehand. The choice uses comfort only; the preparation lead is one editable value shared by all sites/modes. It uses the original naive battery routing and no price-aware control. Only today's scored occupancy triggers pre-start. The original occupancy-only baseline is unchanged. Savings versus C are gated by matching per-zone occupied violation counts and degree-hours; this warm reference matches all 120 cases at 100%, but adverse scenarios can be explicitly unmatched. The commissioning example is not an optimal baseline or real-world recommendation.

```python
from app.domain.models import Mode
from app.engine.rules import simulate_rules
from app.engine.modes import get_mode

scenario = scenario.with_updates(mode=Mode.BALANCED)
parameters = get_mode(scenario.mode)  # Validated, editable estimate snapshot.
result = simulate_rules(scenario, weather, parameters=parameters)
print(result.kpis.model_dump())
print(result.kpis.comparison_cost)  # Gross bill less explicitly estimated terminal stock credit.
print(result.rule_metadata.model_dump())
```

Cost Saver, Balanced, Comfort First, Eco and Outage Ready differ in pre-cooling, relaxation, storage targets, fan cycling and declared future objective weights. The full 48-hour forecast makes following-day solar visible to night charging. Economic pre-cooling uses available solar/unprotected battery energy; forecast comfort preparation may import grid power. Peak relaxation remains in band. Critical-only outage operation, reserve access and terminal restoration share the baseline's physical constraints. Actual mode settings, comfort-guard zones and every interval's reasons are saved with results.

The comfort guard reruns any worsened zone with baseline thermal control through the shared simulator; it never selects a plan because baseline costs less. M5b additionally checks the optional arbitrage branch against the same rule policy with arbitrage off, rejecting a forecast cost increase or comfort regression. Requested and effective flags plus both forecast costs are saved. At the historical M5b checkpoint, household Eco versus Cost Saver was not an arbitrage defect: toggling Cost Saver's flag left its household result unchanged; Eco's other controls captured more PV. M5c changes those results: Cost Saver now costs 522.65 versus Eco 540.32 PKR for household solar+battery, both at 100% comfort. The wider check did find and reject real clinic/office arbitrage losses.

No unmet temperature is clipped or hidden. The simulator remains temperature-only: humidity, perceived fan benefit, hourly marginal carbon and detailed HVAC design are not claimed. [M5 assumptions](docs/ASSUMPTIONS.md#m5-rule-engine-policy-and-fairness) retain original policy conventions; [M5b assumptions](docs/ASSUMPTIONS.md#m5b-fair-cost-comparison) document inventory-adjusted comparison, the credit, fixed pre-start, marginal guard and historical remaining losses. M7 additionally exposes gross-bill headline savings separately from adjusted savings. M4b stands without further tuning; the original baseline still has no early cooling.

## Solar-aware rule evidence

The solar opportunity lead is `min(24, -R*C*ln(retention))` hours before useful occupied intervals inside today's plan, with editable retention 0.5. It does not wait for full SOC or a fixed evening window. A shared forecast PV budget supplies optional cooling; later forecast recharge can reduce the optional peak hold while all hard reserve/outage/terminal limits remain. Existing mode depths and all M4b defaults are unchanged. Complete marginal rollouts check thermal actions and their storage interaction; the controller never uses baseline costs or historical snapshot values to select a plan.

[The interval and acceptance report](docs/M5C_SOLAR_REPORT.md) includes all 96 Household/Both before/after/reference intervals, every solar acceptance case, every previous winner and optional-rule decisions. [ASSUMPTIONS.md](docs/ASSUMPTIONS.md#m5c-solar-aware-pre-cooling) documents formulas, editable controls and boundaries. Reproduce both reports from `backend`:

```sh
uv run --locked python -m app.engine.rules_report --output ../docs/M5_RULES_REPORT.md --solar-audit-output ../docs/M5C_SOLAR_REPORT.md --previous-costs tests/fixtures/m5b_costs.json --previous-trace tests/fixtures/m5b_household_trace.json
```

Historical snapshot JSON is test/report evidence from `0e651e4`; simulation controllers never read it. Solar acceptance and regression ceilings are tested independently of report rendering. Original occupancy-only O and separately labelled naive C remain unchanged.

## LP optimizer and four-strategy evaluation

`simulate_optimizer` uses SciPy `linprog(method="highs")` with exact shared RC coefficients and AC COPs. The LP chooses cooling, storage and grid flows. **Appliance start times stay scheduled by deterministic rules, not optimized by the LP.** Rules' normal-load service, including fan cycling, is retained for this comparison. O and C keep their naive controls. Cost, comfort, occupied degree-hours, peak grid energy, cycling, objective components, predictions and actual solve times remain visible.

The common objective is inventory-adjusted cost plus weighted occupied degree-hours, daily maximum grid kW and battery wear. Mode weights are identical for Rules and Optimizer. Cost Saver additionally caps cost and preserves per-zone comfort. Acceptance is evaluated on full simulated output, not on the solver's objective alone; fallback is never counted as optimizer success. Raw comparisons and interval evidence for failures are retained.

[Reference report](docs/M6_OPTIMIZER_REPORT.md) covers all 120 preset/asset/mode combinations. [Held-out evaluation](docs/M6_HOLDOUT_REPORT.md) covers five predeclared other dates/seeds, six solar+battery presets and all modes (150 cases), without tuning on their outcomes. [Trade-off evidence](docs/M6_TRADEOFF_EVIDENCE.md) records soft-comfort intervals and held-out cost losses against the other references. [Freeze protocol](docs/M6_EVALUATION_FREEZE.md) records the implementation fingerprint and evaluation order. [Measured benchmark](docs/M6_BENCHMARK.md) gives median/worst solve and total fresh-call times. Full derivations and limits are in [M6 assumptions](docs/ASSUMPTIONS.md#m6-lp-optimizer).

From `backend`, reproduce:

```sh
uv run --locked python -m app.engine.optimizer_report --output ../docs/M6_OPTIMIZER_REPORT.md
uv run --locked python -m app.engine.optimizer_report --holdouts --output ../docs/M6_HOLDOUT_REPORT.md
uv run --locked python -m benchmarks.benchmark_optimizer --repeats 5 --output ../docs/M6_BENCHMARK.md
```

Reports' timing columns vary because they are actual measurements. The benchmark includes a fresh Rules run and full replay; comparison-table elapsed times reuse the already computed Rules reference. Dispatch is deterministic for fixed inputs and locked dependencies. The two-second solve target is a measured goal, not a guarantee.

All strategies assume forecasts equal actual weather (**perfect foresight**). The synthetic weather is a hot-day example without seasonal climate calibration, so held-out dates/seeds are not a real-world seasonal validation. The LP has a 24-hour dispatch/objective and shares the 48-hour input window; its terminal stock estimate is not a full next-day value function. Comfort measures band compliance, not humidity or exact preferred-temperature fidelity. Continuous-flow direction refinement and conservative reserve operating regions limit global-optimality claims. Negative inventory-adjusted cost, where present, is unrealized stock value; actual gross bills and credits are reported separately. No baseline/preset values were retuned.

## Simulation specification for later modules

These are binding design requirements for the later engine modules. See [ASSUMPTIONS.md](docs/ASSUMPTIONS.md) for the exact formulas, defaults, and precedence over explicitly amended blueprint checks.

- A day contains 96 fifteen-minute steps; dispatch sees 48 hours of weather, with default timezone Asia/Karachi. Units are kW, kWh, degrees C, and configurable currency (default PKR).
- Appliance start times are scheduled by deterministic rules, **not optimized by the LP**. The shared appliance scheduler runs identically for Baseline, Rules, and Optimizer, giving each the same uninterrupted run schedule. LP optimality is limited to energy and cooling decisions around that schedule.
- Initial battery SOC defaults to 50%; every strategy must end at or above its starting SOC. Baseline restoration is naive grid charging at whatever tariff applies, with energy, efficiency losses, power limits, and cost counted inside the simulated day. No free, out-of-horizon, or artificial SOC refill is allowed.
- Safety and critical-load service are hard constraints. Comfort is soft and always reported as occupied violation percentage and degree-hours beside electricity cost. Physically impossible scenarios are reported as infeasible.
- Savings are always labelled **simulated**, computed from outputs, and compared under identical assumptions. Equipment prices, emission factors, and annualization are editable estimates.
- Optimizer acceptance compares weighted objectives under the same weights. Cost Saver also checks electricity cost against rules within the documented tolerance.

The approved plan is in [PROGRESS.md](PROGRESS.md). Each module ends with tests, linters, a progress update, a named commit, and an explicit proceed gate. M8 requires a separate user proceed.

## Credits

Concept originally explored in a university buildathon by Iqra Sajid and team; this repository is a from-scratch reimplementation with an extended architecture by Ubaid Raheem.

Forecast integration follows the [Open-Meteo forecast API documentation](https://open-meteo.com/en/docs). Tests use an authored contract fixture, not downloaded weather data.
