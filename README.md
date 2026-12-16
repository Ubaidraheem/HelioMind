# HelioMind

Smart energy orchestration for solar, batteries, and building comfort. The planned platform compares a baseline operator, transparent rules, and a linear-programming optimizer using reproducible simulations.

**Current release: M1 — domain models and catalogs.** The FastAPI health endpoint and React connection page work. The backend also provides validated site inputs, an editable appliance catalog, and six site presets. Simulation, scheduling, optimization, and their dashboards arrive in later approved modules. No savings are claimed by this release.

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

- Tests: pytest input validation, schedule integrity, catalog/preset round trips, complete default-reference consistency, and TestClient health checks; Vitest/Testing Library connection, failure, retry, and response validation. Tests do not require live network calls.
- Lint: ruff checks/formatting, strict mypy, strict TypeScript, ESLint (including React hooks), and Prettier. Component tests use accessible roles and names.
- Build: TypeScript project checks and Vite production bundle.
- GitHub Actions: equivalent install/test/lint/build tasks on Ubuntu and Windows for pushes and pull requests. Hosted CI requires a GitHub remote; local success is not represented as a hosted green run.

The production bundle is written to `frontend/dist`. `make build` verifies bundling; production hosting/API routing will be documented as release capabilities are added. `vite preview` alone does not configure an API reverse proxy.

## Structure and decisions

```text
backend/app/          FastAPI entry point and health router
backend/app/domain/   Validated input models, schedules, appliance catalog, presets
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

`Site.model_validate_json(...)` accepts saved JSON and rechecks nested physical limits and references. All input models reject unknown fields and nonfinite numbers. The IANA `tzdata` dependency makes timezone checks consistent on Windows and Linux. Appliance start selection and load/thermal simulation are later modules; these presets do not contain computed savings or decision plans.

When approved default inputs change, regenerate the reference from `backend/` and review the documentation diff:

```sh
uv run --locked python -m app.domain.defaults
```

The reference lists catalog values once, then every preset's values and explicit appliance overrides. Tests fail if the generated block in ASSUMPTIONS.md differs from the implementation. Custom scenarios remain independent of the example defaults.

## Simulation specification for later modules

These are binding design requirements for the later engine modules. See [ASSUMPTIONS.md](docs/ASSUMPTIONS.md) for the exact formulas, defaults, and precedence over explicitly amended blueprint checks.

- A day contains 96 fifteen-minute steps; dispatch sees 48 hours of weather, with default timezone Asia/Karachi. Units are kW, kWh, degrees C, and configurable currency (default PKR).
- Appliance start times are scheduled by deterministic rules, **not optimized by the LP**. The shared appliance scheduler runs identically for Baseline, Rules, and Optimizer, giving each the same uninterrupted run schedule. LP optimality is limited to energy and cooling decisions around that schedule.
- Initial battery SOC defaults to 50%; every strategy must end at or above its starting SOC. Baseline restoration is naive grid charging at whatever tariff applies, with energy, efficiency losses, power limits, and cost counted inside the simulated day. No free, out-of-horizon, or artificial SOC refill is allowed.
- Safety and critical-load service are hard constraints. Comfort is soft and always reported as occupied violation percentage and degree-hours beside electricity cost. Physically impossible scenarios are reported as infeasible.
- Savings are always labelled **simulated**, computed from outputs, and compared under identical assumptions. Equipment prices, emission factors, and annualization are editable estimates.
- Optimizer acceptance compares weighted objectives under the same weights. Cost Saver also checks electricity cost against rules within the documented tolerance.

The approved plan is in [PROGRESS.md](PROGRESS.md). Each module ends with tests, linters, a progress update, a named commit, and an explicit proceed gate. M2 requires a separate user proceed.

## Credits

Concept originally explored in a university buildathon by Iqra Sajid and team; this repository is a from-scratch reimplementation with an extended architecture by Ubaid Raheem.
