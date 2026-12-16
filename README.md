# HelioMind

Smart energy orchestration for solar, batteries, and building comfort. The planned platform compares a baseline operator, transparent rules, and a linear-programming optimizer using reproducible simulations.

**Current release: M5 — rule-based smart decision engine.** Baseline and five rule modes share validated M4b presets, offline weather, exact thermal/battery/inverter physics, deterministic appliance jobs and computed KPIs. Rules use forecast preparation/pre-cooling, peak relaxation/discharge, cheap charging and outage readiness, with a per-zone baseline comfort guard. All reference modes preserve or improve baseline comfort; cost wins are not universal and the original household cost-win target is missed. The health API and React connection page remain available; simulation API routes, optimizer and dashboards belong to later approved modules. All savings are simulated.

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
| `http://127.0.0.1:8000/api/health` | API liveness: `{"status":"ok","service":"heliomind-api"}` |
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

Baseline cooling remains occupied-hours-only. **EXPERIMENT_ONLY_PRESTART** labels the separately proposed 60–90-minute early-cooling experiment; it is not implemented or included in baseline results. There are no zero-cost configurations in the current report. School/clinic/office reach 100% PV self-consumption with positive grid imports: every available PV kWh is used or stored, which does not imply solar autonomy or lossless storage. Increased service to previously unmet cooling demand can increase bills despite better insulation.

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

[M5 simulated comparison report](docs/M5_RULES_REPORT.md) gives baseline versus rule cost, savings, comfort, unmet degree-hours, peak grid kWh and battery cycles for every preset and configuration in all five modes. It also shows the actual parameter presets, reference mode effects and every non-winning case. Balanced reduces cost in 16 of 24 reference cases; all modes improve or preserve occupied comfort. Household costs more while moving from 75% to 100% temperature comfort. School storage cases can cost more because of following-day inventory targets and losses. Negative savings and ties remain visible; no cost-based fallback or preset-specific tuning forces a win.

```python
from app.domain.models import Mode
from app.engine.rules import simulate_rules
from app.engine.modes import get_mode

scenario = scenario.with_updates(mode=Mode.BALANCED)
parameters = get_mode(scenario.mode)  # Validated, editable estimate snapshot.
result = simulate_rules(scenario, weather, parameters=parameters)
print(result.kpis.model_dump())
print(result.rule_metadata.model_dump())
```

Cost Saver, Balanced, Comfort First, Eco and Outage Ready differ in pre-cooling, relaxation, storage targets, fan cycling and declared future objective weights. The full 48-hour forecast makes following-day solar visible to night charging. Economic pre-cooling uses available solar/unprotected battery energy; forecast comfort preparation may import grid power. Peak relaxation remains in band. Critical-only outage operation, reserve access and terminal restoration share the baseline's physical constraints. Actual mode settings, comfort-guard zones and every interval's reasons are saved with results.

The comfort guard reruns any worsened zone with baseline thermal control through the shared simulator; it never selects a plan because baseline costs less. No unmet temperature is clipped or hidden. The simulator remains temperature-only: humidity, perceived fan benefit, hourly marginal carbon and detailed HVAC design are not claimed. [M5 assumptions](docs/ASSUMPTIONS.md#m5-rule-engine-policy-and-fairness) document all control equations, numerical conventions, editable defaults and the missed household cost acceptance. The M4b calibration stands without further tuning; baseline still has no early cooling. The optimizer is M6 work and has not started.

## Simulation specification for later modules

These are binding design requirements for the later engine modules. See [ASSUMPTIONS.md](docs/ASSUMPTIONS.md) for the exact formulas, defaults, and precedence over explicitly amended blueprint checks.

- A day contains 96 fifteen-minute steps; dispatch sees 48 hours of weather, with default timezone Asia/Karachi. Units are kW, kWh, degrees C, and configurable currency (default PKR).
- Appliance start times are scheduled by deterministic rules, **not optimized by the LP**. The shared appliance scheduler runs identically for Baseline, Rules, and Optimizer, giving each the same uninterrupted run schedule. LP optimality is limited to energy and cooling decisions around that schedule.
- Initial battery SOC defaults to 50%; every strategy must end at or above its starting SOC. Baseline restoration is naive grid charging at whatever tariff applies, with energy, efficiency losses, power limits, and cost counted inside the simulated day. No free, out-of-horizon, or artificial SOC refill is allowed.
- Safety and critical-load service are hard constraints. Comfort is soft and always reported as occupied violation percentage and degree-hours beside electricity cost. Physically impossible scenarios are reported as infeasible.
- Savings are always labelled **simulated**, computed from outputs, and compared under identical assumptions. Equipment prices, emission factors, and annualization are editable estimates.
- Optimizer acceptance compares weighted objectives under the same weights. Cost Saver also checks electricity cost against rules within the documented tolerance.

The approved plan is in [PROGRESS.md](PROGRESS.md). Each module ends with tests, linters, a progress update, a named commit, and an explicit proceed gate. M6 requires a separate user proceed.

## Credits

Concept originally explored in a university buildathon by Iqra Sajid and team; this repository is a from-scratch reimplementation with an extended architecture by Ubaid Raheem.

Forecast integration follows the [Open-Meteo forecast API documentation](https://open-meteo.com/en/docs). Tests use an authored contract fixture, not downloaded weather data.
