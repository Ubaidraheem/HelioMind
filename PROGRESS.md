# HelioMind progress and module plan

## Current checkpoint

- [x] Setup: Git initialized; original files committed as `26c602b` (`Initial commit: project blueprint and instructions`).
- [x] Phase 1: read blueprint and AGENTS.md; reported understanding and risks.
- [x] User confirmed Phase 1 and supplied eight specification decisions.
- [x] Phase 2: record decisions in `docs/ASSUMPTIONS.md` and prepare the M0-M12 checklist below.
- [x] User approves the plan and explicitly proposed conventions, with deterministic shared scheduling, naive costed baseline SOC restoration, exact formulas, and continuous progress updates.
- [ ] Phase 3: M0-M11 implemented and checked. M12 requires separate explicit proceed.
- [ ] Phase 4: after M12, run the complete suite, summarize release, and list improvements.

M10 is complete. The Command Center and Timeline Explorer consume the four-strategy comparisons from Setup and saved API snapshots. M11 adds verified What-If, Resilience and Investment Advisor workflows.

## Rules for every module

- Read blueprint, assumptions, and applicable AGENTS.md instructions; build only the authorized module.
- Implement fully with no placeholders or fabricated results. Keep engine functions pure, typed, and deterministic; use seeded randomness.
- Backend: Python 3.11, FastAPI, Pydantic v2, pytest, ruff, mypy. Frontend: React 18, strict TypeScript, Tailwind, token-only colors, ESLint, Prettier, Vitest.
- Preserve 15-minute alignment and units. Every strategy's decision intervals have reason codes and explanations.
- Strategies share inputs, complete-run obligations, initial conditions, terminal SOC, and metric accounting. Report simulated cost and comfort together.
- Run all tests and linters available at the module, existing regression tests, type checks, and build checks. Fix failures; report unavailable hosted CI honestly.
- Update completion records with actual files, commands/results, deviations, and known issues; commit `M<number>: <module name>`.
- Report what was built, how to run/verify it, results, deviations, and issues. Ask `Proceed to M<next>?` and stop. After M12, perform Phase 4 instead.

File lists include creates and explicit updates. Necessary package `__init__.py` files, lockfiles, configuration, and supporting tests belong to their owning module. No listed path authorizes implementing later features early.

## Module checklist

- [x] M0 Foundation and repo setup
- [x] M1 Domain models and catalogs
- [x] M2 Environment engine: tariff, weather, solar
- [x] M3 Thermal and comfort model
- [x] M4 Baseline simulator and battery model
- [x] M4b Preset calibration (separate checkpoint)
- [x] M5 Rule-based smart decision engine (implemented; household cost acceptance missed and reported)
- [x] M5b Fair cost comparison (separate checkpoint; 40 honest comfort-reference losses)
- [x] M5c Solar-aware pre-cooling (36/36 solar targets; 86/86 previous wins protected)
- [x] M6 LP optimizer
- [x] M7 API and persistence (separate checkpoint; awaiting M8 authorization)
- [x] M8 Design system and app shell (separate checkpoint; awaiting M9 authorization)
- [x] M8b Color refinement (separate checkpoint; awaiting M9 authorization)
- [x] M9 Setup wizard
- [x] M10 Dashboard and Timeline Explorer
- [ ] M11 What-If Lab, Resilience and Investment Advisor
- [ ] M12 Reports, alerts, polish and release

## M0: Foundation and repo setup

**Status:** Complete, 2026-12-15. At that checkpoint only M0 was implemented; the M1 gate was approved on 2026-12-16.

**Actual files changed:** Root `.gitignore`, `.gitattributes`, `Makefile`, `README.md`, `PROGRESS.md`; `.github/workflows/ci.yml`; `docs/ASSUMPTIONS.md`; `tools/tasks.py`. Backend: `pyproject.toml`, `uv.lock`, `.python-version`, application/API package initializers, `app/main.py`, `app/api/health.py`, `tests/conftest.py`, `tests/test_health.py`. Frontend: `package.json`, `package-lock.json`, `index.html`, Vite/Tailwind/PostCSS/ESLint/Prettier configurations, three TypeScript project configs, `src/main.tsx`, `App.tsx`, `App.test.tsx`, `index.css`, `vite-env.d.ts`, `design/tokens.ts`, `lib/api.ts`, `test/setup.ts`. Blueprint and AGENTS.md are unchanged.

**Verification evidence:** Commands used workspace-local GNU Make 4.4.1 (`./.tools/make.exe`) because Make is not installed globally. Every Make target delegates to the same documented portable Python runner.

| Check | Result |
| --- | --- |
| `make setup` | PASS: `uv sync --locked` and clean `npm ci`; npm audit reports zero known vulnerabilities |
| `make test` | PASS: pytest 2/2, Vitest 6/6, no skipped tests |
| `make lint` | PASS: ruff lint/format, strict mypy (7 source files), strict TypeScript, ESLint with zero warnings, Prettier |
| `make build` | PASS: TypeScript and Vite production bundle |
| `make dev` | PASS: both apps start; direct health, Vite-proxied health and frontend HTML return successful responses |
| Browser verification | PASS: local Chrome, real API, check-again action, induced connection failure/recovery, no page errors; desktop 1440x1000 and tablet 768x1024 without horizontal overflow; screenshots visually inspected |
| Shutdown | PASS: Ctrl+C stops the apps and both 8000/5173 listening ports are released |
| Workflow validation | PASS: standalone actionlint 1.7.12 validates the Ubuntu/Windows workflow |
| Repository review | PASS: whitespace check; application colors occur only in tokens; no M1 files; blueprint/rules unchanged |

**Environment:** Windows, backend CPython 3.11.14, Node 24.21.0, npm 11.8.0, uv 0.9.6. Lockfiles retain exact dependency versions. The task runner also ran under the machine's default Python 3.14 while uv correctly selected Python 3.11 for backend commands.

**Decisions and fixes:** Approved scheduler/naive SOC conditions and exact comfort/tolerance formulas recorded in ASSUMPTIONS.md and README. Current Starlette TestClient uses httpx2; no deprecation warnings are suppressed. Restricted hot reload to `backend/app`, fixed cross-platform typing and readonly token adaptation, and selected supported ESLint. These are M0 implementation details; no further blueprint change was made.

**Known issues/verification limits:** No Git remote is configured, so hosted GitHub Actions and the Linux matrix job have not run; do not call CI green. Integrated browser initialization failed due to its sandbox helper, so real browser checks used an ignored local Playwright/Chrome script instead. `.tools` contains only ignored local verification tools/screenshots, not shipped app dependencies. GNU Make remains an external prerequisite; documented Python equivalents work without it. No unresolved local test/lint/build failures.

**Commit:** `e1c64f7` — `M0: Foundation and repo setup`. **Checkpoint:** user approved M1 on 2026-12-16; see its record below.

**Files**

- Create `README.md`, `Makefile`, `tools/tasks.py`, `.github/workflows/ci.yml`.
- Create `backend/pyproject.toml`, dependency lockfile, `backend/app/main.py`, `backend/app/api/health.py`, `backend/tests/conftest.py`, `backend/tests/test_health.py`.
- Create `frontend/package.json`, `package-lock.json`, `index.html`, `vite.config.ts`, strict `tsconfig*.json`, Tailwind/PostCSS and ESLint/Prettier configuration under `frontend/`.
- Create `frontend/src/main.tsx`, `App.tsx`, `index.css`, `vite-env.d.ts`, `design/tokens.ts`, `lib/api.ts`, `test/setup.ts`, `App.test.tsx`.
- Update `.gitignore` and progress; preserve AGENTS.md.

**Key functions/components:** FastAPI app factory, typed real `GET /api/health`, frontend health client/page with loading/success/error states, development proxy. Establish only the tokens needed for this page; expand in M8. Portable task runner behind `make dev`, `make test`, `make lint`, with Windows prerequisites and clean shutdown of both servers. CI installs pinned dependencies and runs tests, linters, type/format checks, and frontend build.

**Tests:** TestClient health response/status; Vitest health page loading/success/failure with mocked transport. Production page always calls the endpoint.

**Done when**

- [x] `make dev` starts both apps and the browser reaches backend health.
- [x] `make test`, `make lint`, mypy, TypeScript checks, and frontend build pass.
- [x] CI workflow defines equivalent checks and passes actionlint. Hosted execution explicitly unverified: no remote exists.
- [x] README setup verified from lockfiles; actual results recorded for `M0: Foundation and repo setup`; stop at this checkpoint.

## M1: Domain models and catalogs

**Status:** Complete, 2026-12-16. At the M1 checkpoint M2 had not started; the user subsequently approved it.

**Actual files created:** `backend/app/domain/__init__.py`, `base.py`, `models.py`, `schedules.py`, `catalog.py`, `presets.py`, `defaults.py`; `backend/tests/test_domain_models.py`, `test_schedules.py`, `test_catalog.py`, `test_presets.py`.

**Actual files updated:** `backend/pyproject.toml`, `backend/uv.lock` (IANA tzdata runtime dependency), `docs/ASSUMPTIONS.md`, `README.md`, `PROGRESS.md`. No frontend, API behavior, blueprint, AGENTS.md, or M2 engine/provider files changed.

**Built:** Typed Pydantic v2 Site, Zone, ApplianceGroup, SolarArray, Battery, Tariff/periods, ComfortBand, Scenario, location, thermal/AC input parameters, occupancy/duty schedules, and uninterrupted run requests. Immutable snapshots support validated copies and JSON round trips. Validators reject unknown fields, malformed/overlapping schedules, tariff gaps, invalid/nonfinite physical values, fractional/negative counts, inconsistent cooling/run descriptions, broken/duplicate references, and downgrading mandatory critical loads. Zero assets and zones without AC are supported.

**Catalog/presets:** Ten required appliance kinds plus server/network and medical circuits; six independent site presets using approved thermal/occupancy tables. Refrigerator, lights and pumps are critical; school adds essential lights/network, clinic adds a designated medical circuit. Normal loads explicitly represent the approved normal shedding tier. AC input profiles represent availability; shiftable run requests specify their complete energy without extra duty demand. This module does not choose appliance starts, simulate trajectories, or compute KPIs.

**Defaults documentation:** Every catalog input, shared location/tariff value, preset input and group override is in ASSUMPTIONS.md's complete reference with an editable-estimate label and a one-line justification. Inherited catalog values are referenced explicitly, unlisted equipment counts are estimated as zero, and starting temperatures derive from preferred setpoints. Standalone model defaults, schedule semantics, units, and exact input-consistency tolerances are documented. A deterministic generator updates the marked reference block, and tests fail on drift, including shared location/tariff override cases.

| Check | Result |
| --- | --- |
| `make test` | PASS: 93 backend tests and 6 frontend tests, no skips |
| `make lint` | PASS: ruff lint/format, strict mypy on 18 files, strict TypeScript, ESLint with zero warnings, Prettier |
| `make build` | PASS: TypeScript and Vite production bundle |
| README preset-load command | PASS: all six names load successfully |
| Default-reference verification | PASS: generated reference exactly matches the committed specification block |
| Scope/whitespace review | PASS: blueprint/rules unchanged; changes confined to M1 and supporting docs/dependency metadata |

**Environment:** Windows, CPython 3.11.14, uv 0.9.6, Node 24.21.0; used ignored local GNU Make 4.4.1 as in M0. `python tools/tasks.py test/lint/build` runs the same commands without Make. Tests are independent of current time, random state, and network.

**Decisions/deviations:** No unapproved blueprint change. Added `normal` flexibility to express the already-approved normal-load tier, retaining all three blueprint classes; added tzdata for portable IANA validation. Safety-critical flags remain constrained by the approved policy even though configuration inputs are editable estimates. Formula and default changes are documented rather than hidden.

**Known issues/limits:** No unresolved local test/lint/type/build failures. Hosted CI remains unverified without a configured Git remote. Presets are uncalibrated editable estimates; no performance or savings claims. Combined-job scheduling, outage feasibility, battery dispatch/terminal restoration, and comfort simulation belong to their later modules.

**Commit:** `c60c80e` — `M1: Domain models and catalogs`. **Checkpoint:** user approved M2; see its record below.

**Files:** Create `backend/app/domain/models.py`, `schedules.py`, `catalog.py`, `presets.py`; create `backend/tests/test_domain_models.py`, `test_catalog.py`, `test_presets.py`. Update assumptions with implemented editable preset/appliance defaults and progress.

**Key functions/components:** Pydantic Site, Zone, ApplianceGroup, SolarArray, Battery, Tariff/periods, ComfortBand, Scenario, occupancy and shiftable-run inputs. Catalog all ten specified appliance categories with watts, duty profiles, flexibility, and explicit criticality/normal-load handling. Six independent editable presets with approved thermal defaults and critical additions. Validate finite ranges, counts, SOC/efficiency, comfort ordering, schedules, references, and run energy/duration/windows. Define zero assets/absent AC explicitly.

**Tests:** All presets/catalog entries validate and round-trip; copied presets cannot leak mutations. Reject negative/nonfinite values, invalid SOC/efficiency, inconsistent comfort bounds, malformed/overlapping schedules, bad references, and impossible run windows. Verify initial SOC 50%, reserve 20%, preferred starting temperatures, timezone, and critical-load protection.

**Done when**

- [x] All six presets load with documented editable defaults and no simulated outputs invented.
- [x] Cross-midnight schedules are representable; invalid input fails clearly.
- [x] Full tests/linters/build pass; record complete for `M1: Domain models and catalogs`; stop at this checkpoint.

## M2: Environment engine: tariff, weather, solar

**Status:** Complete, 2026-12-16. At the M2 checkpoint M3 had not started; the user subsequently approved it.

**Actual files created:** `backend/app/engine/__init__.py`; `backend/app/engine/environment/__init__.py`, `__main__.py`, `timebase.py`, `tariff.py`, `weather.py`, `solar.py`, `cache.py`; `backend/app/domain/weather.py`; `backend/tests/test_timebase.py`, `test_tariff.py`, `test_weather.py`, `test_solar.py`; `backend/tests/fixtures/weather/open_meteo_hourly.json` and its README.

**Actual files updated:** `backend/pyproject.toml`, `backend/uv.lock`, `backend/tests/conftest.py`, `.gitignore`, `README.md`, `docs/ASSUMPTIONS.md`, `PROGRESS.md`. NumPy and httpx2 are locked runtime dependencies; existing HTTP tests still use in-process TestClient. Blueprint, AGENTS.md, frontend source, API routes and M1 preset/catalog defaults are unchanged.

**Built:** Pure dated tariff lookup with weekday/weekend and crossing-midnight windows; fixed 24-hour elapsed horizons returning 96/192/672 timestamps; validated immutable WeatherSeries with aligned read-only float64 NumPy arrays and 96-step day selection. Explicit seed/date-local PCG64 synthetic hot-day generation works without HTTP or cache availability and is reproducible across horizons/overlapping dates without changing global random state. Solar conversion uses cloud-adjusted irradiance exactly once and preserves kW/kWh units.

**Weather adapter:** Open-Meteo HTTP transport plus pure response normalization, midpoint interpolation and correct preceding-hour radiation labels. Default memory cache and opt-in atomic JSON cache record source/retrieval/age/status/fallback/warnings. Expired, future-dated or misaligned entries cannot masquerade as fresh; invalid data and network failures return labelled seeded synthetic weather. Cache errors do not destroy weather availability. The offline CLI always bypasses network/cache and prints computed environment results.

**Test isolation:** An autouse fixture blocks the default real HTTP transport before socket creation; MockTransport and in-process TestClient continue to work. All forecast responses use a fixed hand-authored contract fixture, not downloaded weather. The offline CLI is also tested with the guard active. No real Open-Meteo API calls were made during implementation or verification. Pytest disk tests use a verified repository-owned `.pytest_cache/tmp`, resolving the shared Windows temp ACL error encountered in the initial run; no tests were skipped.

| Check | Result |
| --- | --- |
| `make test` | PASS: 147 backend tests + 6 frontend tests, no skips |
| `make lint` | PASS: ruff lint/format, strict mypy (31 files), strict TypeScript, ESLint with zero warnings, Prettier |
| `make build` | PASS: TypeScript and Vite production bundle |
| Offline CLI, 2026-06-15 / 2 days / seed 42 | PASS: source synthetic, cache bypass, 192 aligned weather/solar/tariff intervals, finite computed outputs |
| Horizon and deterministic overlap checks | PASS: 96/192/672 steps, same day/seed values across horizons, independent global RNG |
| Weather failure/cache checks | PASS: HTTP errors/timeouts/invalid JSON/units/nulls/gaps, cache hit/expiry/corruption/write error/restart, no unlabelled stale data |
| Solar/tariff/time checks | PASS: synthetic nighttime zero, near-noon clear-sky peak, capacity/cloud scaling, no double attenuation, overflow rejection, midnight/weekday/timezone/DST boundaries |
| Scope/whitespace review | PASS: blueprint/rules and M1 default-reference block unchanged; no M3 files |

**Documentation:** README includes an offline command and Python examples. ASSUMPTIONS.md records every new editable synthetic/default setting with a one-line justification, exact RNG/temperature/humidity/cloud/solar formulas, units, cache policy, hourly resampling and fixed elapsed-time/DST conventions. The M1 complete-default documentation test still passes.

**Decisions/deviations:** No unapproved blueprint change. Persistent cache and offline CLI are supporting M2 capabilities. Forecast radiation is already cloud-adjusted and is not attenuated a second time; four quarters inherit the documented preceding-hour mean. The synthetic curve uses editable fixed local daylight hours, rather than claiming calibrated astronomy or climate. All these approximations are explicit in ASSUMPTIONS.md.

**Known issues/verification limits:** No unresolved local test/lint/type/build failures. Hosted CI remains unverified: no Git remote is configured. Live Open-Meteo integration was contract-tested with mocks, not exercised against the real service. Hourly irradiance approximates sunrise/sunset quarters; horizontal radiation is treated as effective panel irradiance. Shared inverter clipping belongs to M4. No thermal/dispatch/optimizer or savings claims are made in M2.

**Environment:** Windows, CPython 3.11.14, uv 0.9.6, NumPy 2.4.6, Node 24.21.0. Verified Make targets with ignored local GNU Make 4.4.1; `python tools/tasks.py test/lint/build` invokes the same tasks without Make.

**Commit:** `eea3585` — `M2: Environment engine: tariff, weather, solar`. **Checkpoint:** user approved M3; see its record below.

**Files:** Create `backend/app/engine/environment/tariff.py`, `weather.py`, `solar.py`, `timebase.py`; `backend/app/domain/weather.py`. Create `backend/tests/test_tariff.py`, `test_weather.py`, `test_solar.py`, `test_timebase.py`, frozen provider fixtures in `backend/tests/fixtures/weather/`. Update dependencies/locks, assumptions, progress as needed.

**Key functions/components:** Dated tariff resolver with weekday/weekend and midnight boundaries; Open-Meteo client/normalizer for temperature, humidity, cloud cover, irradiance; cache with source/freshness; seeded synthetic fallback. Support 24-hour and seven-day weather plus 48-hour dispatch look-ahead. Solar model uses capacity, clear sky/clouds, and derate; document provider-irradiance usage to avoid double cloud attenuation. Pure alignment/normalization separated from network/cache effects.

**Tests:** Solar zero at night, near-midday peak, array-size scaling, bounds, repeatable fallback. Tariff crossings/boundaries/weekday changes and timezone alignment. Mock HTTP and fixed clock for success, timeout, bad payload, cache hit/expiry, fallback, and horizon lengths.

**Done when**

- [x] 96 daily intervals, 192 look-ahead intervals, and seven-day series are consistently aligned.
- [x] Offline environment generation is reproducible and weather provenance visible.
- [x] Full tests/linters/build pass; record complete for `M2: Environment engine: tariff, weather, solar`; stop at this checkpoint.

## M3: Thermal and comfort model

**Status:** Complete, 2026-12-16. M3 only; M4 has not started.

**Actual files created:** `backend/app/engine/thermal/__init__.py`, `rc.py`, `ac.py`, `comfort.py`, `simulation.py`, `sanity.py`, `__main__.py`; `backend/tests/test_thermal_rc.py`, `test_ac.py`, `test_comfort.py`, `test_thermal_simulation.py`.

**Actual files updated:** `README.md`, `docs/ASSUMPTIONS.md`, `PROGRESS.md`. No dependencies, approved domain/catalog/preset defaults, environment functions, API routes, frontend source, blueprint or AGENTS.md changed.

**Built:** Exact constant-forcing exponential RC evolution, integrated mean temperature and heat accounting, shared affine coefficients for the later LP, finite/physical input checks and analytical AC-off drift. AC capacity/count/availability/COP limits, inverter modulation/minimum-output cycling, fixed-speed full-output duty, and actual cooling/electrical energy are explicit. Zone/site setpoint simulation starts at preferred temperature, handles occupancy, explicit extra internal heat and solar gain, and returns explainable intervals plus immutable numeric views. Disabled or unavailable AC cannot prevent drift by clipping temperature; there is no invented heating.

**Comfort:** Unrounded interval-end samples use the approved exact formulas: occupied lower/upper/total degree-hours, violation percentage, comfort fraction/percent and explicit no-occupancy status. Site aggregation weights occupied zone-intervals rather than averaging percentages. Target-reference evaluation is the same affine RC equation and avoids floating-point target residuals; it does not hide real capacity deficits or add a comfort epsilon.

| Required physical check | Computed result |
| --- | --- |
| AC off, outdoor 40 degrees C, initial 25, R=2, zero gains | At 6 h: C=3 gives 34.481808 degrees C; C=6 gives 30.902040. At 24 h: 39.725265 and 37.969971. Both approach 40 monotonically without overshoot. |
| Actual pre-cooling, then both ACs off | Both start at preferred 25. A 1 h preparation at outdoor 25 with the same 8 kW/COP 3.2 unit yields 23 vs 25. Coasting at outdoor 40 reaches the 27 ceiling analytically after 96.575035 vs 51.516304 min, adding 45.058731 min. First sampled violations: 105 vs 60 min. Pre-cooling uses 2.063252 kWh. |
| Undersized AC, 1 kW thermal/COP 3.2, outdoor 40, target 25 | After 24 h: 37.761897 degrees C; 189.739470 unmet degree-hours; 92/96 occupied intervals outside band (95.833333%); comfort 4.166667%; simulated electricity 7.5 kWh. |

**Sanity input meaning:** All controlled runs use C=3 unless doubled, band 23..27, no background/occupant/solar gains, and full occupancy. The first-hour preparation is actually simulated; no free initial cold is assigned. `uv run --locked python -m app.engine.thermal` from backend regenerates every number and checks the physical relationships. Independent tests compare with analytical trajectories/roots and integrated heat/COP identities.

| Check | Result |
| --- | --- |
| `make test` | PASS: 203 backend tests + 6 frontend tests, no skips |
| `make lint` | PASS: ruff lint/format (43 files), strict mypy (42 files), strict TypeScript, ESLint with zero warnings, Prettier |
| `make build` | PASS: TypeScript and Vite production bundle |
| Standalone sanity command, final rerun | PASS: all three requested scenarios; computed numbers match the documented evidence |
| Preset trajectories | PASS: all six validate/round-trip, remain deterministic/finite, preserve inputs, and reconcile group/zone power |
| Scope/whitespace review | PASS: approved presets/catalog/domain/environment/blueprint/rules unchanged; M1 default-reference consistency test passes |

**Physical finding, not hidden:** An additional unchanged-preset hot-day run with occupancy-only preferred-setpoint control, June 15 synthetic seed 42 and no extra appliance heat gives Household 57.894737% comfort / 46.429965 degree-hours and Clinic 7.236842% / 79.657420 degree-hours. The complete six-preset table is in ASSUMPTIONS.md. Some approved estimates imply undersized cooling and occupied warm-up/cool-down delays. The RC equation and heat balance are consistent; no default or test was changed to manufacture a 95% score. Later reference scenarios need sizing/calibration review before that target can be claimed.

**Documentation/decisions:** Exact RC, mean-temperature, energy, thermostat, modulation, occupancy/gain, endpoint comfort and drift formulas are recorded in ASSUMPTIONS.md, together with numerical-reference evaluation and controlled conditions. No unapproved blueprint change. No new preset physical estimates were introduced. Additional appliance heat is explicit and defaults to zero in a thermal-only call; M4 owns the accounted electrical-load heat input.

**Known issues/limits:** No unresolved local test/lint/type/build failures. Hosted CI remains unverified without a Git remote. This is a sensible-only one-node model with independent zones, constant COP and interval-averaged cycling; no sub-minute comfort, startup losses, active heating, latent heat or inter-zone coupling is claimed. Degree-hours use the approved quarter-hour endpoint approximation. Drift prediction assumes constant future forcing. Grid/inverter/battery dispatch belongs to M4; economic rules/optimization are not implemented.

**Environment:** Windows, CPython 3.11.14, NumPy 2.4.6, uv 0.9.6, Node 24.21.0; same locked tooling and ignored local GNU Make as M2. Python task-runner equivalents invoke the same checks. Real HTTP stays blocked in tests; sanity cases are entirely offline and deterministic.

**Commit title:** `M3: Thermal and comfort model` (checkpoint hash reported after committing). **Checkpoint:** awaiting explicit `Proceed to M4?`.

**Files:** Create `backend/app/engine/thermal/rc.py`, `ac.py`, `comfort.py`, `simulation.py`; `backend/tests/test_thermal_rc.py`, `test_ac.py`, `test_comfort.py`, `test_thermal_simulation.py`. Update assumptions with discretization, units, interval semantics and validated preset defaults; update progress.

**Key functions/components:** Pure RC step and zone/setpoint simulation, occupancy/background/appliance/solar gains without double counting, inverter modulation and fixed-speed duty cycling. Start at preferred setpoint. Comfort score, degree-hours, occupied violation percentage, explicit no-occupancy status, and `predict_drift`. Share thermal coefficients/discretization with the future LP.

**Tests:** Pre-cooling prolongs comfort; hotter outdoor conditions worsen drift under otherwise identical inputs. Analytical no-cooling/equilibrium cases, AC saturation/COP conversion, stability at proposed defaults, lower/upper violations, unoccupied/zero-occupancy cases, and multi-zone alignment.

**Done when**

- [x] Thermal energy/units are consistent; undersized AC produces visible violations rather than clipped temperatures.
- [x] Drift/pre-cooling and occupied comfort acceptance tests pass; required scenario numbers recorded.
- [x] Full tests/linters/build pass; record complete for `M3: Thermal and comfort model`; stop at this checkpoint.

## M4: Baseline simulator and battery model

**Status:** Complete, 2026-12-16. Battery/SOC physics, the shared deterministic uninterrupted-run schedule, interval energy routing, realistic tariff-unaware baseline and computed metrics are implemented. The offline report covers all six presets across grid-only, solar-only, battery-only and combined configurations. Poor comfort and proposed sizing/calibration changes are exposed without modifying defaults. No M5 work is authorized.

**Actual files changed:** Created `backend/app/domain/results.py`; `backend/app/engine/{battery,loads,dispatch,baseline,metrics,validation,baseline_report}.py`; `backend/tests/{__init__,m4_fixtures,test_battery,test_loads,test_dispatch,test_baseline,test_metrics,test_validation}.py`; `docs/M4_BASELINE_REPORT.md`. Updated `backend/app/engine/thermal/comfort.py` to re-export the shared comfort contract and `thermal/simulation.py` to expose the same RC/control logic one step at a time, with original M3 regressions intact. Updated README, assumptions and this progress record. No dependencies, frontend code, presets, catalog defaults, BLUEPRINT.md or AGENTS.md changed.

**Verification evidence:** All commands used the existing ignored local GNU Make (`./.tools/make.exe`), delegating to `python tools/tasks.py`.

| Check | Result |
| --- | --- |
| `make test` | PASS: 273 backend tests (203 existing + 70 M4), 6 frontend tests; no skipped tests; actual HTTP blocked |
| `make lint` | PASS: ruff, ruff format (59 files), strict mypy (58 sources), TypeScript, ESLint, Prettier |
| `make build` | PASS: TypeScript and Vite production build (28 modules) |
| All-preset offline comparison | PASS: 24 feasible 96-interval plans, identical appliance obligations, interval energy residual < 1e-12 kW and terminal SOC >= initial |
| Reference/document consistency | PASS: full report equals fresh simulation output; generated M1 default reference remains identical |
| Scope/whitespace review | PASS: `git diff --check`; blueprint, rules, presets and catalog unchanged |

The unchanged reference presets all miss the 95% comfort target; physical/accounting checks passing does not imply comfort acceptance. Adverse tests deliberately produce honest critical/run/terminal infeasibility. Hosted CI was not run because no GitHub remote exists.

**Reproduce:** From `backend/`, `uv run --locked python -m app.engine.baseline_report` computes the complete 24-row cost/comfort/degree-hours/PV-self-use report offline. `--output ../docs/M4_BASELINE_REPORT.md` writes UTF-8 Markdown. The checked-in report is verified against fresh simulation output by pytest.

**Known issues and decisions:** All six unchanged presets miss 95% comfort on the June 15 synthetic reference, ranging from 0% (office) to 57.89% (household). The report exposes each zone's startup temperatures, installed capacity and peak steady cooling requirement, plus specific unapproved capacity/envelope/pre-start proposals. No defaults or baseline operator behavior were retuned. Physical shortfalls and terminal/run infeasibility remain diagnostic output ineligible for savings comparison. Accounting introduces documented editable sensible-heat fractions and an explicitly proposed 0.5 kg/kWh emissions estimate. Single-inverter and costed terminal-restoration conventions follow the approved plan. The thermal helper extraction preserves the existing RC model and all M3 checks; no blueprint deviation was made. Hosted CI remains unavailable without a GitHub remote.

**Commit:** `M4: Baseline simulator and battery model`. **Checkpoint:** stop; ask `Proceed to M5?`. Any preset/operator proposal requires its own explicit approval before changing defaults.

**Files:** Create `backend/app/domain/results.py`; `backend/app/engine/battery.py`, `loads.py`, `dispatch.py`, `baseline.py`, `metrics.py`, `validation.py`. Create `backend/tests/test_battery.py`, `test_loads.py`, `test_dispatch.py`, `test_baseline.py`, `test_metrics.py`, deterministic scenario fixtures. Update assumptions with inverter boundaries, demand/emissions estimates, terminal treatment; update progress.

**Key functions/components:** Common PlanInterval/PlanResult/KPIReport and feasibility diagnostics. Pure split-efficiency SOC transitions, reserve/outage policy, power limits, hybrid-inverter accounting. Proposed deterministic whole-run scheduler, respecting deadlines/known outages and energy; common load obligations and shedding order. Baseline fixed setpoints, surplus charging, load-following discharge, and approved costed terminal guard. Per-step power/energy accounting, curtailment, cost, comfort, and honest critical/terminal infeasibility. Metrics for import/export/demand cost, grid/peak energy, self-consumption, cycles, carbon, comfort and simulated savings with defined zero-denominator behavior.

**Tests:** Per-step energy conservation; SOC/reserve/efficiency/terminal bounds and combined inverter limit. Whole-run timing/energy, impossible schedules, critical protection, shared immutable schedule. No solar/battery, outages, critical shortage, terminal failure, deterministic reruns. Hand-computed costs, actual month lengths/prior peaks, throughput/carbon/comfort, and zero-baseline comparisons.

**Done when**

- [x] Baseline yields 96 explained intervals or explicit infeasibility; it cannot win by net battery depletion.
- [x] All physical constraints and reported metrics reconcile to interval data.
- [x] Full tests/linters/build pass; commit `M4: Baseline simulator and battery model`; stop at this checkpoint.

## M4b: Preset calibration

**Status:** Complete, 2026-12-16. M5 remains explicitly unstarted. This is a separately requested checkpoint, not a change to the M0-M12 blueprint sequence. Only the hall is in the requested baseline target band; five exceptions are reported without further retuning.

**Applied scope:** The exact approved per-zone cooling capacities (thermal kW): household 8.5/3.5; apartment 7; school 14.5/14.5/10; clinic 11/9.5/7.5; office 10.5/10.5; hall 20. Envelope R is 4 C/kW for residential/clinic/office zones including school office, 3 for classrooms and 2 for hall. Dependent AC rated watts follow unchanged COP. C, gains, occupancy, comfort limits, counts/duties, solar, battery, inverter, tariff and weather remain unchanged. No baseline engine/thermal physics or control behavior changed; pre-start is only the separate `EXPERIMENT_ONLY_PRESTART` label, not implemented in baseline.

**Physical basis:** ASSUMPTIONS.md records all 12 zones' old/new R, cooling capacity and derived rated watts, with individual reasons. It documents editable representative floor areas, capacity W/m2, ordinary masonry/roof/glazing assumptions, UA calculations and primary Daikin/ASHRAE/NEECA references. The exact approved capacities were originally conditional on retaining the older leakier envelope. Combined application now creates excess sensible capacity in some zones; it is disclosed, not hidden or tuned away. These are plausible archetype estimates, not empirical calibration or code-compliant HVAC design.

**Actual files changed:** `backend/app/domain/presets.py`, `backend/app/engine/baseline_report.py`, `backend/tests/test_baseline.py`, `backend/tests/test_presets.py`, `docs/ASSUMPTIONS.md`, `docs/M4_BASELINE_REPORT.md`, `README.md`, `PROGRESS.md`. The complete generated default reference was refreshed using `python -m app.domain.defaults`. The report is regenerated from simulation and checked for exact consistency. Original M4 results remain in commit `440c434`; its checkpoint records above are historical.

**Verification evidence:** All full-project checks passed through the existing local GNU Make runner (`./.tools/make.exe`, equivalent to `python tools/tasks.py`).

| Check | Result |
| --- | --- |
| `make test` | PASS: 274 backend tests, 6 frontend tests, no skipped tests; real HTTP remains blocked |
| `make lint` | PASS: ruff/format, strict mypy (58 sources), TypeScript, ESLint and Prettier |
| `make build` | PASS: TypeScript and Vite production build, 28 modules |
| Physical/default/report regression | PASS: all 24 cases conserve interval energy and preserve SOC bounds/terminal requirement; default reference and report match actual inputs/output |
| Independent scope comparison to M4 | PASS: only R, thermal cooling capacity and dependent electrical watts differ across all 12 zones; every other site input is identical |
| Scope/whitespace review | PASS: `git diff --check`; baseline/thermal/battery/scheduler/metrics engine code, catalog and blueprint unchanged |

No physics assertion was relaxed. The prior test that assumed all preset scores were below 95% now checks the exact score formula/asset equivalence; a new all-preset/all-asset regression verifies no baseline pre-start and explicitly exposes the real target misses. Hosted CI has not run.

**Computed outcome:** June 15 2026 synthetic seed 42, no outages: household 75%/16.712120 degree-hours; apartment 81.25%/7.358082; school 100%/0; clinic 100%/0; office 98.684211%/0.075012; hall 89.285714%/0.161004. Only hall is inside the requested 85-95% band. Household/apartment retain evening warm-up due to long AC-off periods and unchanged thermal mass; school/clinic recover promptly from milder morning starts with the larger equipment; office has one shop violation. No defaults were further tuned to force the band. All 24 asset cases are physically feasible; there are no zero-cost cases. School solar+battery now imports 3.545974 kWh and costs simulated PKR 159.568831; 100% PV self-use in school/clinic/office means zero unused PV, not zero grid demand. Full per-preset cost/comfort/PV and storage reconciliation are in the report.

**Reproduce:** `cd backend`; `uv run --locked python -m app.engine.baseline_report`. `--output ../docs/M4_BASELINE_REPORT.md` writes the current report. Root `python tools/tasks.py test`, `lint`, `build` run full checks.

**Commit:** `M4b: Preset calibration`. **Checkpoint:** stop, report target misses and unusual PV/grid outcomes, and ask `Proceed to M5?`. No M5 work has started.

- [x] Apply only approved AC/envelope changes; document every default change and its physical assumptions.
- [x] Retain naive baseline and a separate labelled pre-start experiment.
- [x] Recompute all 24 cases; explain out-of-range comfort, zero-cost and 100% self-use results.
- [x] Full tests/linters/build pass; named M4b commit; stop at this checkpoint.

## M5: Rule-based smart decision engine

**Status:** Implementation complete, 2026-12-16; original household cost-win acceptance missed and explicitly reported. Implemented the shared chronological simulator/routing, preserving baseline outputs; forecast RC reachability for comfort preparation; solar-first/pre-peak storage, peak relaxation/discharge, price-aware night charging with 48-hour weather, outage reserve and five visible mode presets. A per-zone baseline comfort guard reruns worsened zones with baseline thermal controls, never choosing a policy based on cost. Mode/guard metadata is saved with results. No M6 implementation has started.

**Computed findings:** All 120 reference comparisons (six presets, four configurations, five modes) preserve/improve comfort, with physical constraints checked. Balanced has 16 strict cost wins, 2 ties and 6 increases. Household costs more in all four cases while improving temperature comfort 75% -> 100%; original blueprint household cost-win acceptance is not met. School's two no-storage cases tie and two storage cases cost more due to inventory/losses. This is reported under the user's explicit non-win requirement, without M4b retuning or a cost-based fallback. Full report and assumptions retain all outcomes; no cost acceptance pass is claimed.

**Actual files changed:** Added `backend/app/domain/rules.py`; `backend/app/engine/{simulation,rule_forecast,rules,modes,explanations,rules_report}.py`; `backend/tests/{m5_fixtures,test_rules,test_modes,test_explanations}.py`; `docs/M5_RULES_REPORT.md`. Updated `backend/app/domain/results.py` for serialized mode/guard metadata, `backend/app/engine/baseline.py` as the shared-runner wrapper, `dispatch.py` for common target-based physical routing, and test fixtures in `backend/tests/conftest.py`. Updated README, assumptions and this progress record. No preset/catalog/default-reference, thermal physics, scheduler, cost formulas, dependencies, frontend or blueprint changes.

**Implementation/verification scope:** Same exact baseline M4b report after extraction. The 120-comparison regression checks every interval's energy balance, SOC dynamics/bounds, terminal inventory, run energy/completion, critical protection, per-zone comfort dominance and nonempty explained reasons. Branch tests cover tomorrow-only weather changes, cross-midnight cheap charging, non-cheap necessary outage charging, terminal outage preparation, reserve access, infeasible critical/terminal supply, cold-day comfort guard, fan cycling/run protection, out-of-band targets, empty occupancy, custom efficiency/SOC/inverter bounds, zero-retention RC forecasts, deterministic reruns and JSON snapshots. Mode tests validate saved parameters and measured result differences. Report consistency checks include every non-win; no physics test was relaxed.

**Reproduce:** From `backend/`, `uv run --locked python -m app.engine.rules_report`; add `--output ../docs/M5_RULES_REPORT.md` to write UTF-8 Markdown. `simulate_rules` exposes the same scenario/weather/settings/schedule inputs as baseline plus optional validated mode controls. Root `python tools/tasks.py test`, `lint`, `build` run full-project checks.

**Verification evidence:** Used the existing ignored local GNU Make 4.4.1 runner (`./.tools/make.exe`), equivalent to `python tools/tasks.py`.

| Check | Result |
| --- | --- |
| `make test` | PASS: 423 backend tests (274 existing + 149 M5) and 6 frontend tests; no skips; real HTTP blocked |
| `make lint` | PASS: ruff, ruff format (70 files), strict mypy (69 sources), TypeScript, ESLint, Prettier |
| `make build` | PASS: TypeScript and Vite production bundle, 28 modules |
| Baseline/document consistency | PASS: complete M4b baseline report and generated default reference unchanged; M5 report exactly matches all 120 fresh comparisons |
| Reference physics/comfort | PASS: all 120 plans feasible, interval balance within 1e-12 kW, bounded SOC, actual ending energy >= initial; per-zone violation counts/DH no worse than baseline |
| Rule explanations/metadata | PASS: all 11,520 reference decision intervals have nonempty known reasons/explanations and saved mode controls |
| Scope/whitespace | PASS: `git diff --check`; blueprint, AGENTS.md, presets/catalog and thermal/scheduler/metrics formulas unchanged |

Hosted CI has not run. Passing physical/tests checks does not imply the missed household cost objective passed.

**Known limitations/acceptance:** Temperature-only comfort, simplified forecasting/greedy storage targets and inventory carryover remain explicit. No guarantee of cost reduction; negative simulated savings are retained. All reference modes achieve 100% endpoint temperature comfort, which does not claim humidity/clinical/real-world comfort. A warm-process local reference timing was roughly 0.216-0.248 s per mode plan including baseline and forecast; this is limited local evidence, not a performance guarantee or solver benchmark. No M6 work is authorized.

**Commit:** `M5: Rule-based smart decision engine`. **Checkpoint:** stop, report the original cost-target miss and all comparisons; ask `Proceed to M6?`.

**Files:** Create `backend/app/engine/rules.py`, `modes.py`, `explanations.py`; `backend/tests/test_rules.py`, `test_modes.py`, `test_explanations.py`. Update common dispatch/load helpers only as needed, assumptions for mode defaults, and progress.

**Key functions/components:** Forecast-aware SOC targets, solar-first dispatch, surplus allocation, pre-cooling, peak discharge/setpoint relaxation, cheap-grid weak-solar charging, comfort override, critical-only outage mode. Five mode presets with documented weights used by the M6 objective evaluator. Same run obligations, inverter/battery/terminal constraints as baseline. Explain primary and concurrent actions, including terminal restoration and feasibility failures.

**Tests:** Every rule and priority conflict; pre-peak target, tomorrow's weak solar, midnight cheap periods, comfort override/outage shedding. Reference household solar+battery beats baseline cost with occupied comfort at least 95%, without fixed savings. All modes deterministic/physically valid, terminal SOC preserved, all intervals truthfully explained.

**Done when**

- [ ] Original household strict cost-win acceptance: **NOT MET**. Comfort improves and all constraints pass; cost rises. Reported honestly as explicitly required by the user, without retuning or faking a pass.
- [x] All reference comfort-dominance/physical checks pass; adverse scenarios report actual comfort and infeasibility.
- [x] Every interval has a reason and explanation; mode parameters are auditable.
- [x] Full tests/linters/build pass; commit `M5: Rule-based smart decision engine`; stop at this checkpoint.

## M5b: Fair cost comparison

**Status:** Complete, 2026-12-16. The user explicitly requested this separate checkpoint before M6. Original occupancy-only baseline controls and all M4b inputs remain unchanged.

**Changes:** Added symmetric surplus-SOC inventory credit for O, C and all five modes: stored surplus above 1e-6 kWh at lowest dated off-peak price times discharge efficiency, with shared editable overrides/multiplier. Gross bills stay intact; savings use derived comparison cost. Added a separate naive reference: zero lead when O already comfort-matches R, otherwise a fixed six-hour preferred-setpoint pre-start and strict per-zone comfort matching. Both current report commands show savings versus original O and comfort-matched C, plus gross bill/credit audits. Generic optional-arbitrage on/off rollouts reject marginal adjusted-cost/comfort regressions and record requested/effective flags and raw comparison costs. No preset-specific rule, free refill, baseline substitution or M6 optimizer was added.

**Investigation:** Household Cost Saver arbitrage enabled/disabled costs are identical; Eco's advantage comes from other controls and higher PV capture. The broader check found real Cost Saver arbitrage losses in clinic battery-only, clinic solar+battery and office battery-only and rejects them generically. All 120 warm comparisons match C at 100% temperature comfort/zero degree-hours. Wins versus O/C: Balanced 17/15, Cost Saver 17/16, Comfort First 8/9, Eco 17/18, Outage Ready 15/14 (each out of 24). There remain 40 losses versus C; every case is listed with cost-component deltas and reasons. Earlier naive pre-start can capture PV better even when Rules uses less electricity. Extra preferred cooling/reserve and timing/losses remain real costs after inventory credit. These are outcomes, not forced acceptance values.

**Actual files changed:** `backend/app/domain/{results,rules}.py`; `backend/app/engine/{metrics,rules,simulation,explanations,baseline_report,rules_report}.py`; new `backend/app/engine/{prestart,fair_comparison}.py`; new `backend/tests/test_fair_comparison.py`; updated `backend/tests/test_rules.py` to use adjusted-cost non-wins. Updated README, ASSUMPTIONS, PROGRESS and both current report artifacts. Baseline wrapper/routing, physics, scheduler, preset/catalog/default reference, dependencies and frontend code are unchanged.

**Verification:** `python tools/tasks.py test` passed: 438 backend tests (87.56 seconds on the final run), 6 frontend tests; no skips. The 15 fairness test cases cover hand-calculated symmetric credits, tolerances/overrides, no-off-peak fallback, JSON reconstruction, zero-lead physical equivalence, pre-start boundaries, zero preparation for already matched O, all 120 matched O/C/R physics/comfort/accounting comparisons, unmatched-reference rejection and controlled arbitrage ablations. Existing tests verify both generated reports are fresh, all interval explanations, energy balances, SOC bounds, critical service and terminal restoration. Real HTTP remains forbidden in tests. `python tools/tasks.py lint` passed: ruff, format (73 files), mypy (72 source files), TypeScript, ESLint and Prettier. `python tools/tasks.py build` passed (Vite production build, 28 modules). Both offline report commands completed. An independent Markdown audit checked 24 rows per mode, both savings columns within display rounding and all 40 individual loss explanations. `git diff --check` passed. Hosted CI was not observed; local equivalents passed. No test was skipped or weakened to manufacture a win.

**Reproduce:** From backend, `uv run --locked python -m app.engine.rules_report` (all 120), or `python -m app.engine.baseline_report` through uv for the original gross baseline diagnostics plus Balanced dual-reference comparison. Each accepts `--output` for the checked-in UTF-8 report. Root `python tools/tasks.py test`, `lint`, `build` run full checks.

**Commit:** `M5b: Fair cost comparison` (exact hash supplied in the checkpoint report and Git log).

**Known issues:** Rules still loses in 40/120 comfort-matched cases; Balanced wins 15/24 with 7 losses and 2 ties. The reference is a labelled commissioning experiment, not a globally optimal naive controller. Inventory credit is an editable unrealized estimate, not cash bill savings. No M4b defaults were retuned.

**User checkpoint:** Stop and report Balanced and five-mode tables, valuation choice, controlled arbitrage explanation and all C losses; awaiting `Proceed to M6?`. M6 has not started.

- [x] Same documented terminal treatment for all strategies; original baseline dispatch unchanged.
- [x] Labelled C reference and both savings columns, guarded by actual comfort matching.
- [x] Controlled arbitrage investigation and generic rejection of marginal losses.
- [x] All 120 comparisons recomputed; every remaining C loss disclosed.
- [ ] Full checks pass; named commit; stop.

## M5c: Solar-aware pre-cooling

**Status:** Complete, 2026-12-16. Only the explicitly authorized targeted correction; M6 remains unstarted. No M4b preset, baseline/reference controller, physical model, tariff, appliance job or inventory value changed.

**Diagnosis and implementation:** Preserved computed M5b cost/household interval snapshots from `0e651e4`. The fixed peak-only start discarded midday PV even with full SOC; the full-SOC gate/peak hold then competed with late AC pull-down. Added a per-zone thermal half-life window for forecast solar surplus before useful occupancy, without waiting for full SOC. Peak holds account for replenishment from later solar while all reserve/outage/terminal floors remain. Shared optional power remains bounded across zones and setpoints stay in band. General coherent forecast rollouts reject harmful optional thermal actions and their combined storage interaction, while retaining M5b's arbitrage/comfort guards. No baseline-cost selection, preset lookup or snapshot input exists in the controller. New actions and all rejections carry explanations plus requested/effective metadata.

**Actual files:** Updated `backend/app/domain/rules.py`, `backend/app/engine/{rules,explanations,rules_report}.py`; created `backend/app/engine/solar_report.py`, `backend/tests/test_solar_precooling.py`, historical JSON snapshots in `backend/tests/fixtures/m5b_*` and `docs/M5C_SOLAR_REPORT.md`; updated historical M5b ablation tests to explicitly disable new options, both current reports, README, ASSUMPTIONS and this record. No dependencies or frontend source changed.

**Computed results:** All 36 required solar cases meet the 2% adjusted-cost ceiling at 100% comfort (33 strict wins, 3 ties; no solar target miss). All 86 previous winners versus either reference remain within 1%; none increases at displayed precision. All 120 Rules/C cases have 100% occupied comfort and zero unmet degree-hours. Per-mode wins/ties/losses versus O: Cost Saver 20/2/2, Balanced 20/2/2, Comfort First 11/0/13, Eco 20/2/2, Outage Ready 19/1/4; versus C: 22/2/0, 22/2/0, 11/0/13, 22/2/0, 20/1/3 respectively. All 16 remaining C losses are in exempt modes and retain accounting reasons. Household/Both Balanced 907.066296 -> 568.483593 versus C 701.658169 PKR; Hall/Both 715.572264 -> 206.695932 versus C 590.635841. The full reports contain exact recomputed/rounded values and all 96 household interval comparisons; historical JSON is regression evidence only.

**Validation:** `python tools/tasks.py test`: 484 backend tests passed in 166.26 seconds and 6 frontend tests passed; no skips. The 46 new cases cover all 36 solar mode/site/asset acceptances, all previous winners and unchanged reference costs, real marginal guard rejections, thermal retention, preparation below peak SOC, daylight refill/reserve behavior, invalid retention inputs and exact evidence-report freshness. Existing full-suite tests still assert every interval's balance/SOC/ending SOC/critical service/reasons and both baseline/rule report freshness. A new reserve test initially supplied irradiance all night and thus had no evening deficit; its fixture was corrected to daylight-only irradiance without changing engine physics or an acceptance threshold. Historical M5b causal tests replay the original controls explicitly; their physical/cost assertions are retained.

`python tools/tasks.py lint` passed: ruff/check/format (75 files), mypy (74 source files), TypeScript, ESLint and Prettier. `python tools/tasks.py build` passed (Vite production build, 28 modules). Both report generators completed offline. An independent audit verified 24 rows per mode, both savings columns within rounding, per-mode counts and 86 previous-winner deltas. `git diff --check` passed. Hosted CI was not observed; local equivalents passed.

**Timing:** Three warm-process household/two-zone/96-step runs per mode, Windows/Python 3.11, including the forecast/guards/baseline: observed 0.818-1.763 seconds while tests were also running. This is limited local evidence, not a controlled or universal performance guarantee. More forecast rollouts increase test/report runtime and remain bounded.

**Reproduce:** From root run `python tools/tasks.py test`, `python tools/tasks.py lint`, `python tools/tasks.py build`. From backend run `uv run --locked python -m app.engine.rules_report --output ../docs/M5_RULES_REPORT.md --solar-audit-output ../docs/M5C_SOLAR_REPORT.md --previous-costs tests/fixtures/m5b_costs.json --previous-trace tests/fixtures/m5b_household_trace.json`. Regenerate baseline diagnostics with `uv run --locked python -m app.engine.baseline_report --output ../docs/M4_BASELINE_REPORT.md`.

**Known limits:** Acceptance covers the documented seeded reference scenarios; other weather/buildings can remain physically infeasible. Exempt modes deliberately buy cooler comfort/reserve and still lose in some cases. Inventory valuation is estimated stock value, not cash revenue. No LP/global optimality claim is made.

**Commit:** `M5c: Solar-aware pre-cooling` (exact hash supplied in checkpoint report/Git log).

**User checkpoint:** Stop and report interval evidence, Balanced/five-mode tables and counts; awaiting `Proceed to M6?`. M6 has not started.

## M6: LP optimizer

**Status:** Complete, 2026-12-16. Only M6; M7 remains unstarted. SciPy 1.17.1/HiGHS LP, shared objective, physical replay and explicit failure fallback are implemented. Baseline/C/M5c policy, presets, scheduler and mode weights are unchanged. Starts stay scheduled by rules; LP chooses cooling/storage/grid around fixed jobs and Rules normal-load service.

**Actual files:** New `backend/app/domain/optimizer.py`, `backend/app/engine/{objective,optimizer_lp,optimizer,optimizer_report}.py`, `backend/tests/{test_objective,test_optimizer}.py`, `backend/benchmarks/{__init__,benchmark_optimizer}.py`. Updated result metadata, optional shared simulation/routing command interfaces with unchanged defaults, reasons, test fixtures and symmetric-credit test, dependencies/lock, targeted SciPy mypy boundaries and root benchmark lint coverage. README/ASSUMPTIONS/progress updated. Added `docs/M6_{OPTIMIZER_REPORT,HOLDOUT_REPORT,EVALUATION_FREEZE,BENCHMARK,TRADEOFF_EVIDENCE}.md`.

**Implementation:** Shared exact RC/COP equations, fixed normal-load heat, PV/load balance, battery dynamics/ratings/reserve/terminal floors, inverter/export/outage/critical limits, soft occupied comfort and peak/demand epigraphs. Shared J uses adjusted cost, degree-hours, daily maximum grid kW and wear with identical weights. Cost Saver has a rule-cost cap and no-worse per-sample comfort constraints. Conservative reserve regions and bounded continuous direction refinement are documented without a global nonconvex-optimality claim. Solver certificates are checked, then controls run through the full common simulator/audits; only actual metrics become KPIs. Every interval is explained. Failed status/exception/vector/certificate/physical replay returns labelled Rules fallback and is not counted as optimizer success.

**Reference:** 120/120 solved/replayed, zero fallbacks, all weighted checks pass; 24/24 Cost Saver cost/comfort checks pass. No raw Optimizer cost losses against Rules. Balanced Household/Both P/R/C/O adjusted cost 256.28/568.48/701.66/662.23 PKR; P/R/C comfort 100%, O 75%. Full reports include cost, comfort, DH, peak kWh, cycles, objective, predicted/replayed cost and measured solve time. Maximum reported cost gap 0.000000332 PKR comes from the shared terminal-credit threshold.

**Held-out protocol/results:** Dates/seeds fixed before evaluation: 2026-01-19/103, 2026-04-18/211, 2026-07-21/307, 2026-09-23/401, 2026-12-06/503. All six solar+battery presets and five modes yield 150 cases. Reference tests passed before source freeze SHA256 `a301d42dd0c548209f9581b45e4f2ebc7dae6e7750e29999e2721bacd5f15c1f`. All 150 solves/replays and weighted checks pass, zero fallbacks; all 30 Cost Saver checks pass. No policy/weight changes followed these outcomes; fingerprints match freeze/reference/held-out/evidence. Rules loses to C in 18 Comfort First and 17 Outage Ready cases. Optimizer loses to C in two closed-school Outage Ready cases due to higher reserve/safe-region paid imports, with interval evidence. Household weekend Balanced/Eco/Outage Ready can exceed O cost at 100% versus 92% comfort. All losses remain visible.

**Trade-offs/limits:** Reference Balanced/Eco hall grid-only and battery-only have 96.43% comfort/0.049851409 degree-hours versus Rules 100%/zero; the 20:45 temperature and objective deltas are recorded. Some adjusted costs are negative inventory credits, not cash income; gross bills stay separate. Perfect-foresight seeded hot days are not seasonal/real forecast validation. Today's LP has 96 dispatch intervals with terminal stock estimation, not a full next-day value function. No preset tuning, constraint loosening or M7 work is included.

**Tests:** `python tools/tasks.py test`: 623 backend tests passed in 246.37 seconds and 6 frontend tests passed, no skips. The 139 new cases cover 120 full replay acceptances; objective/tolerance calculations; forced solver status, exception, nonfinite and bad-certificate fallback; tampered incumbent rejection; no-AC soft comfort, no load/N/A comfort, mixed COPs, exports/opposing flows, critical outage/terminal service, invalid settings. The shared credit test includes Optimizer. Existing physical/report/M5c regressions still pass. Tests forbid real HTTP.

**Linters/build:** Root lint passes ruff/check/format (84 files), mypy (83 source files), TypeScript, ESLint and Prettier, including benchmarks. Production build passes, 28 modules. All report commands and benchmark run offline. Independent 270-row audit verifies solved/accepted flags, prediction gaps, bill/credit reconciliation and identical source fingerprints. `git diff --check` passes. Hosted CI was not observed; local equivalents pass.

**Measured timing:** Five fresh household/two-zone/96-step calls per mode, retaining first samples: median/worst solve 0.027881/0.051277 s; total including Rules, LP construction, replay/audits 1.140028/1.511196 s. Both meet the local two-second goal, not a guarantee. Comparison-table elapsed times reuse Rules; benchmark totals do not. The initial direct-file benchmark launch failed package import; module invocation fixed developer tooling only, without changing frozen policy.

**Reproduce:** Root `python tools/tasks.py test`, `python tools/tasks.py lint`, `python tools/tasks.py build`. From backend `uv run --locked python -m app.engine.optimizer_report --output ../docs/M6_OPTIMIZER_REPORT.md`; use `--holdouts --output ../docs/M6_HOLDOUT_REPORT.md` for untouched inputs. Benchmark `uv run --locked python -m benchmarks.benchmark_optimizer --repeats 5 --output ../docs/M6_BENCHMARK.md`.

**Commit:** `M6: LP optimizer` (exact hash supplied in checkpoint report/Git log).

**User checkpoint:** Stop, report full results/limitations/timing and ask `Proceed to M7?`. M7 has not started.

## M7: API and persistence

**Status:** Complete, 2026-12-16. M7 only. Implemented explicit gross_bill/inventory_credit/adjusted_cost, gross-bill headline savings, separate adjusted and comfort-reference savings, shared four-strategy comparison, input-hash cache, provenance/assumptions metadata, SQLModel/SQLite snapshots with Alembic, consistent field-level errors, OpenAPI and offline API tests. Every simulated/saved strategy retains comfort, degree-hours, peak-tariff grid energy, cycles and all explained intervals. Original Baseline and M6 physical engines/defaults remain unchanged. M8 remains unstarted.

**Files created:** API `schemas.py`, `dependencies.py`, `presets.py`, `sites.py`, `weather.py`, `simulate.py`, `compare.py`, `scenarios.py`, `export.py`, `errors.py`; services `container.py`, `database.py`, `sites.py`, `simulation.py`, `scenarios.py`, `exports.py` and package marker; persistence models/package; `backend/alembic.ini`, `backend/migrations/env.py`, `versions/0001_initial.py`; API test package/helpers plus six test files (contract, errors/site inputs, cache, persistence/CSV, weather, migrations); `backend/benchmarks/benchmark_api.py`; `docs/M7_API_REPORT.md`.

**Files updated:** `.gitignore`, app `main.py`/health router, backend dependency manifest/lock, test fixtures/health contract, `tools/tasks.py` (migrations included in all backend lint/type checks), README, ASSUMPTIONS and PROGRESS. No frontend, preset, engine or objective changes.

**Key functions/components:** Real preset/site CRUD/weather APIs, four simulation roles including the labelled comfort reference, four-way comparison, scenario save/list/load and CSV export. User-authorized PDF endpoint returns 501 `pdf_deferred` with `TODO M12`. SQLModel/SQLite snapshots use real Alembic migrations and portable JSON tables. Responses retain gross bill, inventory credit, adjusted cost, gross-bill headline savings and separately named adjusted savings; all plans retain physical KPIs/reasons/provenance. A bounded 300-second input-hash LRU coalesces concurrent identical requests and never caches optimizer fallback. No engine, preset or weight changes.

**Tests:** `python tools/tasks.py test` passes **665 backend tests in 220.22 s and 6 frontend tests**, no skips. The 42 new API/service tests cover TestClient four-way comparison and individual endpoints, full edited-site JSON flow, three money fields and both savings bases, negative adjusted-cost explanation, nonzero credit, all-interval reasons/shared schedules, nested validation/malformed JSON/mode conflict/not-found/conflict/sanitized-500 schemas/OpenAPI, forced solver and entrypoint fallback with retry, infeasible-plan savings suppression, isolated snapshot restart/exact full JSON load/exact numeric KPI recomputation without network, real Alembic upgrade/downgrade/reupgrade, PostgreSQL DDL compilation, offline/injected-source weather, CSV reconciliation and explicit PDF 501. Cache tests prove substantive hash coverage, volatile-provenance exclusion, TTL, LRU, concurrent identical computation sharing and failure recovery. Existing 120-reference-comparison/physical regressions still pass. Real HTTP transport is blocked in pytest. Initial tests caught nominal-zero solver roundoff and test-fixture field-name mistakes; these were corrected without changing physical output or acceptance tolerances.

**Linters/build:** `python tools/tasks.py lint` passes ruff/check/format (114 files), strict mypy (113 source files), TypeScript, ESLint and Prettier. `python tools/tasks.py build` passes TypeScript/Vite production build (28 modules). `git diff --check` passes. Hosted CI has not been observed; local equivalents pass.

**Measured real HTTP response time:** Separate Uvicorn/localhost TCP benchmark with five cold and five cached requests, full response transfer and JSON decode, retaining first samples: **cold median/worst 2.554623/3.474003 s; cached 0.077454/0.084231 s**. Cold requests miss the two-second goal. First complete response is 1,700,088 uncompressed bytes. Imports/startup/migration are excluded. The selected remedy is a process-local SHA256-input LRU (16 entries, 300 seconds), with shared computation for simultaneous identical misses. Strategies do not run concurrently. Fallbacks are never cached; weather values/settings/version changes invalidate entries. Full samples and actual response excerpt are in `docs/M7_API_REPORT.md`. Not a performance guarantee.

**Simulated reference output:** Household/Balanced/solar+battery, 2026-06-15 seed 42: O/C/Rules/Optimizer gross bills 662.229871/701.658169/568.483593/256.282526 PKR; inventory credits zero, so adjusted costs equal bills. Comfort 75/100/100/100%, unmet degree-hours 16.712120/0/0/0. Rules/Optimizer gross headline savings 14.156154/61.300066%. This preserves accepted engine outputs; it does not hide the naive baseline's 75% comfort.

**Persistence/provenance:** `M7-v1` records the unchanged M6 accounting plus the public API contract. All simulation/saved strategies include actual source, date, seed, role/mode, simulated/perfect-foresight flags and assumptions version. Configuration/error/bulk envelopes expose null scenario-specific fields; saved rows retain their own metadata. CSV carries metadata per row and all application responses include the metadata header. Loading snapshots never re-simulates. Tables use portable JSON/string types, but live PostgreSQL is not tested.

**Authorized deviation/known issues:** User explicitly permits PDF stub, so its endpoint honestly returns 501 `pdf_deferred`/`TODO M12`; no PDF output or rendering is claimed. Cold compare latency and the 1.70 MB response are visible limits; cache is per-process, not durable or distributed. The frontend remains the existing health page. Authentication/multi-host deployment is not claimed. Perfect foresight, synthetic hot-day weather, stock estimates and accepted M6 model limits remain. No other blueprint deviation or default tuning.

**Reproduce:** Root `python tools/tasks.py dev`, tests/lint/build commands above; API docs `http://127.0.0.1:8000/docs`. From backend `uv run --locked alembic upgrade head`; `uv run --locked python -m benchmarks.benchmark_api --repeats 5 --output ../docs/M7_API_REPORT.md`. README includes complete endpoint list and PowerShell compare/save/load/CSV example. The measured report includes actual Household/Balanced/both-assets request/response and all numeric summary fields.

**Commit:** `M7: API and persistence` (exact hash supplied in checkpoint report/Git log).

**User checkpoint:** Stop and ask `Proceed to M8?`. No M8 implementation.

**Done when**

- [x] Every specified endpoint has documented schemas and actual behavior; user-authorized PDF returns explicit 501/TODO M12.
- [x] Saved scenarios preserve reproducible inputs/metadata; CSV exports reflect real results.
- [x] Full tests/linters/build pass; commit `M7: API and persistence`; stop.

## M8: Design system and app shell

**Status:** Complete, 2026-12-17 (began 2026-12-16). M8 only plus the explicitly requested gzip transport task. Implemented token-based design system, packaged offline fonts, accessible primitives/SimulatedBadge, nine-screen responsive shell, honest EmptyState views, actual recent saved-scenario context, assumptions summary/download, shared SVG logo/favicon and `/design` gallery. No M9 wizard, M10 dashboard or fabricated result values are included.

**Implementation checkpoint:** Gzip level 6/minimum 1024 passes negotiation/small-response/full decoded equality tests. Real five-sample-per-pair localhost benchmark is recorded in `docs/M8_GZIP_REPORT.md`: unchanged cached JSON shrinks 1,700,087 → 128,967 raw body bytes (92.414%); cold identity/gzip median 1.502424/1.540250 s, warm 0.055249/0.081214 s. Compression adds local CPU time; no latency improvement is claimed. Complete KPIs and physical interval output remain identical.

**UI/browser evidence:** Full palette/typography/spacing/radii/shadow/motion tokens, local variable-font packages, tabular numerals, nine routes and actual recent-scenario API context are implemented. Source guards reject raw colors/default palette shortcuts outside tokens; midnight is confined to logo/pressed states. Real headless Chrome 158.0.8127.108 passes desktop shell, tablet shell, desktop/tablet gallery and mobile navigation with zero automated WCAG A/AA violations. Ten browser groups also cover all routes, heading/skip focus, local fonts/favicon, native slider/tabs/tooltip/toast, modal containment/Escape/return focus, normal/reduced motion and no external HTTP/page errors. Browser-discovered label/name and inert-background focus-restoration defects were corrected, not waived. Screenshots at desktop 1440×1000/tablet 768×1024 viewports and full gallery are stored under `docs/assets/m8-*.png` and visually inspected. `docs/M8_UI_REPORT.md` records the evidence. Automated scans support accessibility, not an independent complete certification.

**Files created:** Frontend `src/design/{contrast.ts,contrast.test.ts,color-policy.test.ts,theme.ts,logo.ts,LogoMark.tsx}`, all thirteen requested primitives (including SimulatedBadge) plus toast context and primitive tests; `src/app/{AppShell,Sidebar,TopBar,router,providers}.tsx`, navigation/scenario context; `src/features/{design/DesignPage,workspace/WorkspacePage,assumptions/AssumptionsPage,connection/ConnectionStatus}.tsx` and retained original health tests; `src/lib/scenarios.ts` and validation tests; `scripts/verify-browser.mjs`. Backend `benchmarks/benchmark_gzip.py`, `tests/api/test_gzip.py`. Reports `docs/M8_GZIP_REPORT.md`, `docs/M8_UI_REPORT.md` and three PNG captures.

**Files updated:** Backend app wiring (two-line middleware addition), frontend App/tests, full tokens/styles/main, ESLint/Vite/index/TypeScript configuration, npm manifest/lock, test setup; README/ASSUMPTIONS/PROGRESS. Tailwind continues to derive all colors/fonts from the expanded existing token import. Vite generates the favicon and downloadable assumptions from their original sources. No engine, preset, monetary field or numerical tolerance changes.

**Key functions/components:** Full blueprint tokens/palette/energy semantics, restrained darkest blue, specified fonts/radii/shadows, tabular figures and motion. Accessible reusable controls and real `/design` demonstration. Sidebar navigation for nine screens, top-bar scenario switcher, tablet layout, route transitions, reduced motion. Feature contents arrive in their assigned modules; do not fabricate results to populate navigation.

**Tests:** Root `python tools/tasks.py test` plus final frontend `npm test` verification passes **667 backend tests in 260.85 s and 66 frontend tests**, no skips. All prior physical/optimizer/reference comparisons and six original health/retry cases are retained. The two new backend tests verify gzip negotiation, small-response exclusion and full decoded comparison byte equality. Sixty additional frontend cases cover native/disabled/loading buttons, simulated stats/badge/card/empty/loading states, native select/slider bounds and values, tab roving focus/arrows/Home/End/disabled/unique IDs, progress, hover/focus/click/Escape/blur tooltip, announced/dismissed/limited/pausable toasts, exact palette/source-color policy/midnight constraints, unrounded contrast, navigation/focus/scenario switching/error retry/abort/reduced motion, assumptions/unknown routes and malformed scenario API data. Final empty-list Reports actions are disabled explicitly rather than attempting to focus an unavailable selector. Real external HTTP remains forbidden in pytest. Live browser checks pass separately via `npm run verify:browser`, including explicit Home/End and inert-background assertions.

**Linters/build/dependencies:** Root `python tools/tasks.py lint` and final frontend lint pass ruff/check/format (116 files), strict mypy (115 source files), TypeScript, ESLint (including browser verification script) and Prettier. An initial newly added client-test formatting issue was fixed before the passing final lint. Root `python tools/tasks.py build` and final frontend `npm run build` pass: 2686 modules, final JS 348.38 kB (114.08 kB gzip), CSS 30.66 kB (8.85 kB gzip), local WOFF2 fonts, SVG favicon and full assumptions download. `npm audit --json` reports zero vulnerabilities after choosing a patched React-18-compatible router. `git diff --check` passes. The frozen M6 engine fingerprint remains `a301d42dd0c548209f9581b45e4f2ebc7dae6e7750e29999e2721bacd5f15c1f`. Hosted CI was not observed; local equivalents pass.

**Contrast:** Body/white 10.35:1; body/page 8.55:1; heading/white 10.20:1; heading/page 8.42:1; muted/white 4.76:1; white/primary 4.87:1; white/hover 10.20:1; white/pressed 17.75:1; heading/secondary 8.42:1; secondary hover 7.59:1. Tests use unrounded >=4.5:1 for enabled normal text and >=3:1 for focus/input boundaries, including worst-case frosted-surface text. Solar/body is 5.07:1; battery/peak badges use labelled dots on white because slate on those fills fails normal-text contrast.

**Scope/deviations/issues:** The small backend gzip task is explicitly authorized in M8. No other blueprint/default/model deviation. The selector shows the twenty most recent actual saved scenarios and changes context; it does not implement later dashboard, wizard or report workflows. Unbuilt views and no-data stats are explicit. The synthetic/perfect-foresight and stock-valuation limitations remain visible in the global footer/assumptions. Compression saves bytes but adds measured loopback CPU latency; no network-speed guarantee is claimed. No known blocking implementation issue remains. PDF remains the previously authorized M12 deferral.

**Reproduce:** Root `python tools/tasks.py dev`, then `/`, `/design`, `/assumptions`; root `python tools/tasks.py test`, `lint`, `build`. With servers running, from frontend `npm run verify:browser` (headless installed Chrome; README documents bundled Chromium alternative). From backend `uv run --locked python -m benchmarks.benchmark_gzip --repeats 5 --output ../docs/M8_GZIP_REPORT.md`.

**Commit:** `M8: Design system and app shell` (exact hash supplied in checkpoint report/Git log).

**User checkpoint:** Stop and ask `Proceed to M9?`. No M9 implementation.

**Done when**

- [x] Shell/primitives work at tablet width, meet checked AA contrast, and use token colors only.
- [x] Full tests/linters/type checks/build and real browser verification pass; commit `M8: Design system and app shell`; stop.

## M8b: Color refinement

**Status:** Complete, 2026-12-17. Separately approved design amendment only. Headings use neutral slate, body/muted retain their slate roles, and cyan is the primary fill/accent. Supporting fills/gradients and energy semantics remain. Midnight is confined to the logo; pressed buttons use a supporting light fill with slate text. M9 remains unstarted.

**Changes/files:** Updated frontend tokens/theme/CSS, Stat's presentation-only emphasis variant, `/design` palette/specimens and contrast table; source color-role/contrast/primitive tests; browser verification script; README/ASSUMPTIONS/PROGRESS. Added `docs/M8B_UI_REPORT.md` and three fresh `docs/assets/m8b-*.png` captures. Original M8 report/images are retained as historical evidence. No dependency, backend, simulation, preset, tariff, numerical tolerance or result changes.

**Contrast/decisions:** Brand cyan on white is only 2.296593:1, so bright cyan text is restricted to >=24px on a dark slate background (the demonstrated value is 36px), where it reaches 6.369749:1. Default light-surface values stay slate. Small cyan text uses a solid white backing and the final slightly deeper cyan within the user-approved approximate shade: computed ratio **4.641170905585956:1**. The initial nominal 4.522788:1 reference shade produced a browser observation of 4.46:1 during compositing; adding color margin fixed it without lowering any threshold. Focus has a bright outline and darker outer edge (4.641171:1 white / 3.830250:1 page). Decorative labelled icons use brand cyan; contrast-critical/tablet icon-only strokes use darker cyan. Slider/step/tab boundaries remain visible.

**Main ratios:** Heading/white 14.628718:1, heading/page 12.072739:1; body/white 10.354746:1, body/page 8.545529:1; muted/white 4.758843:1; slate/primary 6.369749:1, hover 7.554021:1, pressed 9.818321:1; secondary 12.072739:1, secondary hover 10.885036:1. The complete table is computed from tokens in the gallery and report.

**Tests:** Root `python tools/tasks.py test` passes **667 backend tests in 231.49 s and 74 frontend tests**, no skips. Eight additional frontend cases cover new contrast pairs, approved brand/text roles, foreground restrictions and the dark value-panel variant; all prior physical/API/front-end behavior remains tested. Real browser checks assert every rendered text color belongs to approved slate/inverse roles, bright cyan text is large/dark-backed and darker-cyan text is white-backed. Exact role scans wait for finite nav/route transitions to settle instead of misclassifying interpolation frames; thresholds are unchanged. All ten existing browser groups and automated WCAG A/AA scans on desktop/tablet shell, desktop/tablet gallery and mobile navigation pass. No external HTTP/page errors. Fresh desktop (1440px), tablet (768px) and full gallery images were inspected visually.

**Linters/build:** Root `python tools/tasks.py lint` passes ruff/format (116 files), strict mypy (115 source files), TypeScript, ESLint and Prettier. Root production build passes (2686 modules; JS 349.22 kB / 114.31 kB gzip; CSS 32.14 kB / 9.10 kB gzip), with packaged fonts, favicon and updated assumptions download. Browser script formatting was fixed before the final passing lint. `git diff --check` passes. Hosted CI was not observed; local equivalents pass.

**Reproduce:** Root `python tools/tasks.py dev`; open `/` and `/design`. Root tests/lint/build as above. From frontend `npm run verify:browser` now saves M8b evidence by default. Full numeric contrast derivation and binding palette table are in `docs/ASSUMPTIONS.md#m8b-color-refinement`.

**Scope/issues:** Only the authorized color refinement and its supporting accessible presentation/tests/documentation. No invented result values and no M9 implementation. No blocking issue remains; automated browser checks support accessibility without claiming independent full certification.

**Commit:** `M8b: Color refinement` (exact hash supplied in checkpoint report/Git log).

**User checkpoint:** Stop, report fresh images/contrast and ask `Proceed to M9?`.

## M9: Setup wizard

**Status:** Complete. M9 only: six editable preset-driven steps, backend-matched field validation, Zustand draft persistence, accessible peak-window dragging/keyboard controls, real site save and four-strategy comparison, progress/error/fallback/result summary, reusable zones/tariff-weather editors, and measured real Household flows/captures at desktop/tablet. A read-only endpoint exposes the existing appliance catalog to avoid duplicated equipment defaults in the client. No physical/default changes or M10 dashboard implementation.

**Files:** Create `frontend/src/features/wizard/{SetupWizard,SiteStep,AppliancesStep,AssetsStep,TariffStep,ComfortStep,ReviewStep}.tsx`, `store.ts`, `validation.ts`, wizard tests. Create reusable editors and actual screen components under `frontend/src/features/zones/` and `frontend/src/features/tariff-weather/`; typed API contracts/hooks under `frontend/src/lib/`. Update routes/providers, locks as needed, progress.

**Key functions/components:** Six-step wizard with real presets, zones/appliance counters/computed power, asset settings/energy-flow animation, draggable tariff windows with keyboard editing, comfort/occupancy, review/Run. Zustand draft persistence, per-step validation, real create-site/comparison requests with recoverable errors. Expose editable SOC/reserve/thermal defaults and run obligations; tariffs labelled examples. Reuse editors for Zones and Appliances and Tariff and Weather screens, with real updates and weather provenance, so all blueprint screens have an owner.

**Tests:** Presets, navigation, restored draft, estimates, inline validation, midnight tariffs, occupancy/asset bounds. API submission success/error/retry, persistent edits, comparison requests and keyboard alternatives.

**Done when**

- [x] Empty state reaches a real result; measure under-two-minute flow goal.
- [x] Invalid values show accessible inline errors; editable inputs match assumptions.
- [x] Full tests/linters/type checks/build pass; commit `M9: Setup wizard`; stop.

**Actual implementation/files:** Six steps, result summary, reusable configuration pages, field/error controls, tariff boundary arithmetic, persistent store and validation live under `frontend/src/features/wizard/`. Shared `ConfigurationPages.tsx` hosts the Zones and Appliances and Tariff and Weather routes (editors are reused rather than duplicated into separate feature folders). Typed API/domain contracts live in `frontend/src/lib/{domain,planning-api}.ts`; routes and Stepper gating are updated. Added Zustand/Zod/Immer to locked frontend dependencies, component/store/API tests, canonical fixtures and their generator, the real Playwright verifier, `docs/M9_WIZARD_REPORT.md`, 14 PNGs and machine-readable browser measurements. README and ASSUMPTIONS describe the shipped controls and limits.

**Backend scope:** Only `GET /api/catalog/appliances`, `CatalogResponse`, router registration and one API contract test; the existing twelve catalog defaults are exposed unchanged. No migrations, schema/engine calibration, mode weights, tariffs, scheduler, optimizer, accounting or numeric tolerances changed. The accepted M6 simulation fingerprint remains `a301d42dd0c548209f9581b45e4f2ebc7dae6e7750e29999e2721bacd5f15c1f`.

**Behavior/decisions:** All six presets fully prefill editable fields; blank numeric buffers and step progress survive refresh. Shared deterministic scheduling stays outside the LP. Count edits scale whole-group run energy/profiles, restore zero-count backups and preserve uninterrupted windows. AC capacity/COP/watts maintain their physical identity. Peak dragging and keyboard edits snap to 15 minutes and preserve full-day tariff coverage, including midnight. Run saves the site before a real four-strategy comparison, exposes progress/cancel/retry and field errors, labels weather and optimizer fallback, and invalidates results on every edit. Compact results persist; full interval plans stay in memory. Gross bills headline savings; inventory credit is separately labelled, negative adjusted cost is not income, missing comfort stays N/A, and the API's existing comfort-match gate prevents lower-comfort baseline savings claims against the comfort-matched reference.

**Tests:** Root `python tools/tasks.py test` passed 668 backend tests (278.30 s) and the full frontend suite. The final frontend-only follow-up after the last presentation/error-path fixes passed 149 tests in 25.00 s (75 new frontend cases over M8b), including all previous tests. No skips. Coverage includes all six step editors, 29 backend-generated mutation parity cases, all six canonical presets, SOC/tariff/comfort/run constraints, storage corruption/quota/refresh, count/profile restoration, API save/PUT/lost acknowledgement, structured errors/timeouts/retries, fallback labels, gross/inventory separation, comfort-match gating and negative/missing-value cases. Real HTTP remains blocked in pytest; component tests mock every request. Three route-focus regressions and a tariff-handle focus/reordering issue were fixed without weakening checks.

**Linters/build:** Root `python tools/tasks.py lint` passed ruff/check/format (119 Python files), strict mypy (118 source files), TypeScript, ESLint and Prettier; the final frontend lint/type checks also pass. Production build passes: JS 536.13 kB / 170.02 kB gzip, CSS 41.63 kB / 11.05 kB gzip, packaged fonts/favicon/assumptions. Vite reports its advisory >500 kB chunk warning and strips two unrecognized third-party Zod PURE comment annotations; these do not fail the build. Code splitting is a future performance improvement, not a lowered check threshold. `git diff --check` passes. Hosted CI is not claimed.

**Real browser evidence:** `npm run verify:wizard` from frontend against both live dev servers passes with no browser API mocks, injected state or external requests. Household/Balanced/Both/2026-06-15/seed 42, fresh browser contexts and unique API sites (cold comparisons): desktop 15.169 s and tablet 11.611 s from empty page through result, including UI interactions, reload, captures and accessibility scans before result. Save + compare + render: 2.406 s and 1.764 s. Pointer and keyboard peak edits, refresh of draft and results, shared configuration routes, real offline weather preview, reduced motion and no horizontal overflow pass. Fourteen WCAG A/AA scans show zero violations; all six steps and result summaries at 1440/768 px are captured and visually inspected. Capture positioning was corrected for fixed navigation. Test-created API sites are deleted. Full measurements and simulated cost/comfort table are in `docs/M9_WIZARD_REPORT.md`.

**Reproduce/limits:** Root `python tools/tasks.py dev`, then `/setup`. Root test/lint/build commands as above; frontend `npm run verify:wizard` reproduces the real flow/screenshots. Browser automation measures the flow goal, not human completion speed or independent accessibility certification. Local storage is device/profile-local; server-side named result snapshots remain M12. Cancelling the browser wait may not cancel computation already running on the server. No physical/default/specification deviation or blocking implementation issue remains. Command Center/Timeline remain M10; the dashboard link targets the existing `/` route.

**Commit:** `M9: Setup wizard` (hash supplied in checkpoint report/Git log).

**User checkpoint:** Stop, report, and ask `Proceed to M10?`. Do not implement M10 without explicit proceed.

## M10: Dashboard and Timeline Explorer

**Status:** Complete, 2026-12-18.

The Command Center presents six animated simulated KPIs, separate bill and inventory figures, and first-interval status. The shared strategy and mode controls use all four API plans. Changing mode reruns the API comparison using the resolved weather and inputs and the chosen mode defaults.

Timeline Explorer uses a lazy Recharts route with 96-step load supply stacks, tariff shading, SOC and temperature plots, synchronized comparison and a keyboard scrubber. The explainer presents the selected action, reason code, explanation and readings, and explicitly handles missing details. The heatmap shows occupied comfort and the breakdown integrates served appliance energy. The API already supplies each field, so M10 has no backend changes.

**Files:** Added frontend analysis pages, context and data adapters under `frontend/src/features/analysis/`, component/data-mapping tests, and `frontend/scripts/verify-analysis.mjs`. Updated routing, scenario selection, wizard handoff, typed API exports, and Vite chunking. The report includes eight real browser screenshots and raw timings under `docs/assets/`.

- [x] All figures trace to the four API plans. Gross bill, inventory credit and adjusted cost stay separate.
- [x] Every selected interval is explainable. The browser verified mouse and keyboard selection, overlay, side-by-side comparison, and a real mode rerun.
- [x] Production timeline reached its first chart in 637 ms at desktop and 581 ms at tablet with all four plans loaded. Overlay scrub median was 29.6/29.8 ms. Main JavaScript fell from 536.13 to 455.54 kB. The timeline loads separately.
- [x] 668 pytest and 156 Vitest tests pass. Ruff, mypy, TypeScript, ESLint, Prettier and the production build pass. Browser checks and automated accessibility scans pass at both widths. Commit `M10: Dashboard and Timeline Explorer`.

See [the M10 report](docs/M10_ANALYSIS_REPORT.md) for verification and reproduction details. With a Setup summary from a prior browser session the app can rerun the draft to recover the full plans. Online weather may refresh on that replay. Named API snapshots retain their original data.

**User checkpoint:** Stop and ask `Proceed to M11?`.

## M11: What-If Lab, Resilience and Investment Advisor

**Status:** Complete, 2026-12-18.

The three routes are registered by `backend/app/api/explore.py` with typed contracts in `explore_schemas.py`. Separate what-if, outage continuation and advisor services share the existing simulation, battery routing and zone physics. The three lazy screens, their API parser, debounce/cancellation hook, component tests and styles are in `frontend/src/features/explore/`. Dashboard scenario selection flows through all three screens. The browser verifier is `frontend/scripts/verify-explore.mjs`.

The advisor uses four weighted seasonal days as authorized for M11. What-If compares the requested strategy against its original result with the Baseline alongside it. The outage continuation uses the selected strategy's pre-outage state and applies its explicit finite horizon. The investment estimates compare Rules gross bills for current and expanded asset mixes. The new defaults route serves editable price and projection defaults. See the M11 assumptions for sizing, failure, projection and payback conventions.

- [x] Real workflows, visible provenance, explicit fallback, and accounting traceable to simulated data.
- [x] Production browser flow and accessibility checks pass on desktop and tablet. Cold What-If edits take 1.76–3.22 s including the UI and miss the approximate 1 s goal. Cached replay takes 0.32–0.33 s. The resilience API takes 0.033–0.036 s and advisor takes 24.54–26.99 s. The report includes six screenshots and raw timings.
- [x] 677 backend and 160 frontend tests, Ruff, mypy, TypeScript, ESLint, Prettier and the production build pass. Commit `M11: What-If Lab, Resilience and Investment Advisor`.
See [the M11 report](docs/M11_EXPLORATION_REPORT.md) for the advisor table, simulation outcomes and reproduction commands.

**User checkpoint:** Stop and ask `Proceed to M12?`.

## M12: Reports, alerts, polish and release

**Status:** Complete, 2026-12-18.

- [x] Advisor streams completed options and caches exact repeats. It keeps all three options and four seasonal days. Installed PKR defaults are sourced, the editable 8% real discount rate is documented, and both payback measures are visible.
- [x] What-If uses Rules during keyboard or pointer adjustment and runs the Optimizer after release when selected. Results identify the strategy.
- [x] New Reports route saves, loads and compares snapshots. CSV and branded four-page PDF downloads work for current and saved runs.
- [x] Command Center includes output-derived alerts and seven-day and calendar-month gross-bill estimates. The seeded offline Household demo uses the same live comparison service as the rest of the app. Route error boundaries cover the workspace.
- [x] Desktop and tablet Chromium smoke passes the requested workflows. Captured all nine screens at each size, rendered the four PDF pages, and added the one-minute walkthrough, documentation index, README and requested credits.
- [x] Fresh clone installed from lockfiles and launched both servers with one command. The offline Household demo rendered from an empty SQLite database in 16.34 s after the health check, with four real 96-interval plans and zero external browser requests.
- [x] Final full checks pass. 680 pytest and 160 Vitest tests, Ruff, mypy, strict TypeScript, ESLint, Prettier, and production build. Final PDF proof inspected. Commit `M12: Reports, alerts, polish and release`. Phase 4 complete.

**Files:** Release and export routers, advisor and PDF services, API verification, Report and Dashboard components, demo selection, route boundary, streamed advisor, What-If controls and Playwright verification. See [the M12 release report](docs/M12_RELEASE_REPORT.md) and [binding assumptions](docs/ASSUMPTIONS.md#m12-release-assumptions).

**Known limits:** Cold advisor computation takes about 25 seconds in the observed desktop run. Concurrent workload increased tablet completion time to 46 seconds. The app progressively shows results and caches full runs. The first card appeared after 13.43 and 16.76 seconds respectively. Local projections and payback are simulated estimates, and this checkout has no remote for verifying hosted CI.

## README redesign and local release preparation

- [x] Rebuilt the README around the live Household demo, the verified Household and Apartment comparisons, and an original application gallery. The links test checks every repository-local image and file target.
- [x] Captured and visually inspected thirteen application views and the social preview. All PNGs are below the 600 KB cap.
- [x] Full verification passed with 681 pytest tests and 160 Vitest tests. ESLint and TypeScript checks, Ruff, mypy, Prettier, and the production build passed.
- [x] Reviewed local history and working-tree content, ignore rules, tracked size, and Ubuntu workflow portability.
- [x] A fresh temporary clone installed locked dependencies and opened the seeded offline demo with an empty database. The local release checkpoint awaits permission to push.

See the [pre-push evidence](docs/README_RELEASE_REPORT.md) and the [verified results](docs/README_SIMULATION_RESULTS.md). Publication awaits explicit approval.

## README author credit

Updated the README at the user's request to credit Ubaid Raheem as the project's designer and developer. Verified the README links before publishing the documentation correction.

## Approved planning decisions

The user approved all marked proposals in `docs/ASSUMPTIONS.md`: identical deterministic scheduling outside LP, naive costed baseline terminal restoration, thermal/occupancy tables and critical additions, comfort aggregation, tolerance, time boundaries, and demand-charge formula. Exact formulas and explicit scheduler limitations are recorded in the spec and README. Keep this file in sync with changes.

Shared fixed scheduling means the optimizer optimizes energy/cooling around complete appliance runs; it does not claim globally optimal appliance starts. If joint start optimization is wanted, obtain approval for a model/solver change before implementation.

Mode weights, economic estimates, and solver settings are documented when their modules introduce them. Ask before any departure from the specification. Physically infeasible scenarios are explicit; hard constraints are never silently relaxed.

## Module completion record template

Replace planned status with actual evidence in the completed module's section:

- Status and completion date:
- Actual files created/changed:
- Test/lint/type-check/build commands and results:
- Performance/manual verification and environment:
- Approved deviations and assumption references:
- Known issues, including unavailable hosted CI:
- Commit hash and exact module title:
- User checkpoint: awaiting `Proceed to M<next>?`, or Phase 4 complete after M12.
