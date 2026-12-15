# HelioMind: Smart Energy Orchestration Platform

*Project blueprint and module-by-module Codex build guide*

**One-liner:** HelioMind tells a home, school or small business exactly when to use solar, when to charge or drain the battery, and when to pre-cool rooms, so the electricity bill drops without anyone feeling hotter.

This is a fresh implementation with its own architecture and extra features. "HelioMind" is a placeholder name.

---

## 1. Problem statement

Cooling is the largest electricity load for most homes, schools and small commercial buildings in hot climates. Three things make it expensive and hard to manage:

- **Time-of-use pricing.** Electricity during evening peak hours costs far more than off-peak electricity, yet cooling demand is highest exactly then.
- **Unmanaged solar and batteries.** Many sites install solar panels and a battery but run them on factory defaults. Solar is wasted at noon, the battery is drained at the wrong time, and the grid is still used at peak price.
- **Unreliable grid.** Outages force sites to choose between comfort and battery reserve, usually by guesswork.

Owners have no simple tool that understands their appliances, their solar and battery, their tariff and the weather together, and then tells them what to do hour by hour.

**Problem to solve:** Given a site's type, appliances, solar and battery capacity, tariff periods, weather forecast and comfort limits, produce a 24-hour plan that **minimizes cost while preserving comfort**, explains every decision in plain language, and proves the savings against a do-nothing baseline.

---

## 2. Solution overview

HelioMind has four layers:

1. **Setup wizard.** The user picks a site type, appliance counts, solar size (kW) and battery size (kWh), and tariff windows.
2. **Simulation core.** Solar generation, indoor thermal behavior, appliance loads and battery physics are simulated in 15-minute steps (96 steps per day).
3. **Decision engine.** A transparent rule-based engine and a mathematical optimizer both produce plans. Every action carries a reason code and a human-readable explanation.
4. **Experience layer.** A premium dashboard shows savings, a 24-hour timeline, what-if scenarios, outage resilience and exportable reports.

---

## 3. Objectives and success metrics

| Metric | Target for the demo scenarios |
|---|---|
| Electricity cost reduction vs baseline | 25 to 50 percent (reported honestly per scenario, never hard-coded) |
| Peak-hour grid energy reduction | 40 percent or more for sites with battery |
| Solar self-consumption | 80 percent or more |
| Comfort score (share of intervals inside the comfort band) | 95 percent or more |
| Plan generation time | under 2 seconds for a 24-hour plan |
| Explainability | 100 percent of intervals carry a reason code |

---

## 4. Site types and inputs

**Site types (presets):** Household, Apartment, School or Institute, Clinic, Small Office or Shop, Mosque or Community Hall. Each preset loads default zones, appliance counts, occupancy schedule and comfort band, all editable.

**Appliances (count each):** ceiling fans, lights, split ACs (inverter or non-inverter), motors and water pumps, refrigerators, plus optional water heater, washing machine, computers and servers, and EV charger.

**Energy assets:** solar array size in kW, battery capacity in kWh, battery max charge or discharge power, minimum reserve percent, round-trip efficiency, inverter limit, net-metering on or off with export price.

**Tariff:** named periods (off-peak, shoulder, peak) with start and end times, price per kWh each, optional demand charge, weekday and weekend variants. Defaults are editable examples and must be verified against the user's actual bill.

**Comfort:** minimum, preferred and maximum indoor temperature per zone, with an occupancy schedule so empty rooms are not cooled.

**Environment:** location (city), 24-hour or 7-day forecast of temperature, humidity and solar irradiance.

---

## 5. The decision engine (the brain)

For every 15-minute interval the engine knows: solar output, tariff period, indoor temperature per zone, battery state of charge (SOC), grid status, outdoor temperature, occupancy and the forecast for the next hours.

**Rule priorities, highest first:**

1. **Safety and limits.** Respect battery reserve, inverter limit, appliance capacity and comfort ceiling. During a grid outage run critical loads only.
2. **Solar first.** Serve live loads directly from solar.
3. **Surplus solar.** Charge the battery toward a target SOC. The target is higher in the hours before peak. If the battery is full, pre-cool, run shiftable loads (pump, water heater, washing), then export if net metering exists.
4. **Pre-cooling.** Starting 2 to 4 hours before peak, if solar or battery energy is available, lower the setpoint (for example by 1 to 2 degrees C inside the comfort band) so the building's thermal mass stores cold and the AC can idle during peak.
5. **Peak shaving.** During peak, discharge the battery down to the reserve, raise setpoints slightly within the band, cycle non-critical loads, and avoid grid import.
6. **Smart grid charging.** At night, if the battery is low and tomorrow's solar forecast is weak, charge from the cheapest grid slots.
7. **Comfort guard.** If predicted indoor temperature would cross the comfort ceiling, override cost goals and cool.

**Reason codes (examples):** `SOLAR_DIRECT`, `CHARGE_FROM_SURPLUS`, `PRECOOL_ON_SOLAR`, `PEAK_BATTERY_DISCHARGE`, `PEAK_SETPOINT_RELAX`, `GRID_CHARGE_CHEAP`, `COMFORT_OVERRIDE`, `OUTAGE_CRITICAL_ONLY`, `EXPORT_SURPLUS`.

**Optimizer (second strategy):** a linear program minimizes `cost + lambda x discomfort + mu x peak_kW + battery_wear`, subject to energy balance, SOC dynamics, linearized room thermal dynamics, power limits and comfort bounds with slack. The user compares **Baseline vs Rule engine vs Optimizer**.

**Modes:** Cost Saver, Balanced, Comfort First, Eco (low carbon), Outage Ready. Each mode is a weight preset.

---

## 6. Feature map

**Core**

- Multi-step setup wizard with site presets
- Appliance and zone manager with editable power profiles
- Tariff editor with peak, shoulder and off-peak windows
- Solar and battery simulation
- 24-hour smart plan with reason codes
- Baseline comparison and savings KPIs
- CSV and PDF export

**Differentiators (what makes it feel premium)**

- Live weather and irradiance forecast (Open-Meteo, no key needed) with offline synthetic fallback
- Thermal pre-cooling driven by a physics-based room model
- **Decision explainer:** click any interval and read why the system acted
- **What-If Lab:** sliders for battery size, solar size, peak price, setpoints; results update instantly
- **Outage Resilience Simulator:** how many hours can the site run if the grid drops at 7 PM
- **Investment Advisor:** estimates payback for adding more solar or battery
- Carbon tracker (kg CO2 avoided)
- Comfort heatmap (zone by time)
- Appliance-level energy breakdown and top savers
- Alerts: low battery before peak, forecast cloud cover, comfort risk
- 7-day and monthly projection
- Saved scenarios and side-by-side comparison
- Light, polished motion, skeleton loaders and empty states throughout

---

## 7. Architecture and technology

| Layer | Choice |
|---|---|
| Frontend | React 18, Vite, TypeScript, Tailwind CSS, Recharts, Framer Motion, TanStack Query, Zustand, React Router |
| Backend | Python 3.11, FastAPI, Pydantic v2, NumPy, Pandas |
| Optimization | SciPy `linprog` with HiGHS (no heavy extra dependencies) |
| Storage | SQLite via SQLModel, schema kept PostgreSQL-compatible |
| Weather | Open-Meteo API with cached and synthetic fallback |
| Testing | pytest, Vitest, Playwright (smoke) |
| Tooling | ruff, mypy, ESLint, Prettier, GitHub Actions |

```
heliomind/
  AGENTS.md
  PROGRESS.md
  docs/BLUEPRINT.md
  backend/
    app/
      main.py
      api/            # routers
      domain/         # models, appliance catalog, presets
      engine/
        environment/  # tariff, weather, solar
        thermal/      # RC room model
        baseline.py
        rules.py      # rule decision engine
        optimizer.py  # LP optimizer
        battery.py
        metrics.py
      services/       # persistence, export, advisor
    tests/
  frontend/
    src/
      design/         # tokens, primitives
      features/       # wizard, dashboard, timeline, whatif, resilience, reports
      lib/            # api client, formatters
  .github/workflows/
```

**Core data models (summary):** `Site`, `Zone`, `ApplianceGroup`, `SolarArray`, `Battery`, `Tariff`, `ComfortBand`, `WeatherSeries`, `PlanInterval`, `PlanResult`, `Scenario`, `KPIReport`.

---

## 8. Key calculations

- **Interval:** 15 minutes, 96 steps per day, energy = power x 0.25 h.
- **Solar:** clear-sky irradiance curve scaled by forecast cloud cover, times array kW and a derate factor (about 0.8).
- **Room thermal (RC model):** `C dT/dt = (T_out - T_in)/R + Q_internal + Q_solar_gain - Q_cooling`. Pre-cooling works because the thermal mass C stores cold.
- **AC power:** cooling output divided by COP; inverter units modulate, fixed-speed units cycle.
- **Battery:** SOC bounds, charge and discharge limits, efficiency losses, optional wear cost per kWh throughput.
- **Cost:** sum of grid import x tariff minus export x export price, plus optional demand charge on peak kW.

---

## 9. Design system

**Palette (from the supplied Coolors set):** `#0077B6` primary, `#0096C7` secondary, `#00B4D8` accent, `#48CAE4` highlights, `#90E0EF` and `#ADE8F4` soft fills, `#CAF0F8` page tint, `#023E8A` headings and strong emphasis. **`#03045E` is used sparingly:** only for the logo mark, pressed button states and one hero accent (under 5 percent of the interface).

**Text:** headings in `#023E8A`, body text in neutral slate `#334155`, muted text `#64748B`.

**Energy semantics (the only colors outside the palette, needed so charts are readable):** solar amber `#F5A524`, battery green `#2BB673`, grid slate `#64748B`, peak coral `#EF6461`.

**Style:** light theme, background gradient from `#CAF0F8` to white, frosted white cards with 16 px radius and a very soft blue-tinted shadow, generous spacing, tabular numerals for all figures, subtle count-up animations on KPIs, 150 to 250 ms eased transitions, Plus Jakarta Sans for headings and Inter for body. Full keyboard focus rings and WCAG AA contrast.

---

## 10. Screens

1. **Welcome and Setup Wizard:** site type, appliances, solar and battery, tariff, comfort, review
2. **Command Center:** KPI cards, live status strip (solar, battery, grid, indoor temp), today's plan summary
3. **Timeline Explorer:** 96-step stacked power chart, SOC line, indoor temperature, tariff bands, scrubber with decision explainer
4. **Zones and Appliances:** editable cards with energy share
5. **Tariff and Weather:** editor plus forecast view
6. **What-If Lab:** sliders with live comparison
7. **Resilience Simulator:** outage start time and survival hours
8. **Investment Advisor:** payback cards
9. **Reports and Scenarios:** saved runs, compare, export

---

## 11. Build modules and Codex prompts

Each prompt is self-contained.

### M0. Foundation and repo setup

**Prompt:** Create a monorepo named `heliomind` with `backend/` (FastAPI, Pydantic v2, pytest, ruff, mypy) and `frontend/` (Vite, React 18, TypeScript strict, Tailwind, ESLint, Prettier, Vitest). Add a `/api/health` endpoint, a frontend page that calls it, a root `README.md`, keep the existing `AGENTS.md`, `.gitignore`, a Makefile with `dev`, `test`, `lint` targets, and a GitHub Actions workflow running tests and linters on push.

**Done when:** `make dev` starts both apps, `make test` and `make lint` pass, CI is green.

### M1. Domain models and catalogs

**Prompt:** In `backend/app/domain` create Pydantic models: `Site`, `Zone`, `ApplianceGroup`, `SolarArray`, `Battery`, `Tariff` (with periods, weekday and weekend variants, optional demand charge), `ComfortBand`, `Scenario`. Add an appliance catalog with editable typical values (ceiling fan, LED light, inverter split AC, fixed-speed split AC, water pump motor, refrigerator with duty cycle, water heater, washing machine, computer, EV charger), each with rated watts, duty profile, and flexibility class (`critical`, `shiftable`, `thermal`). Add six site presets (Household, Apartment, School, Clinic, Small Office, Community Hall) with zones, occupancy schedules and comfort bands. Validate all inputs (ranges, non-negative counts, SOC bounds).

**Done when:** presets load and validate; tests cover bad inputs.

### M2. Environment engine: tariff, weather, solar

**Prompt:** In `backend/app/engine/environment` implement (a) a tariff resolver returning price and period per 15-minute step, (b) a weather provider that fetches 24h and 7-day temperature, humidity and irradiance from Open-Meteo, caches results, and falls back to a seeded synthetic hot-day generator when offline, (c) a solar generator producing kW per step from a clear-sky curve, cloud cover and array size with a derate factor. Return aligned NumPy arrays of length 96 per day.

**Done when:** tests prove solar is zero at night, peaks near midday, scales with kW, and tariff periods map correctly across midnight.

### M3. Thermal and comfort model

**Prompt:** In `backend/app/engine/thermal` implement a one-node RC thermal model per zone using the equation in blueprint section 8, with parameters for resistance, capacitance, internal gains, solar gain and occupancy. Add an AC model (cooling capacity, COP, inverter modulation vs on/off cycling) and a function that, given a setpoint schedule, returns indoor temperature and electrical power per step. Add comfort scoring (share of occupied steps inside the band) and a `predict_drift` helper estimating how long a zone stays under the ceiling with the AC off after pre-cooling.

**Done when:** tests show pre-cooled rooms stay comfortable longer, and drift is monotonic with outdoor temperature.

### M4. Baseline simulator and battery model

**Prompt:** Implement `battery.py` (SOC dynamics, charge and discharge limits, efficiency, reserve) and `baseline.py`, which simulates a naive operator: fixed setpoints, battery charged whenever solar surplus exists and discharged whenever load exists, no pre-cooling. Output per-step solar use, battery flow, grid import, export, indoor temperature, cost and comfort. Add `metrics.py` computing cost, grid kWh, peak-hour grid kWh, solar self-consumption, battery cycles, CO2 (configurable grid emission factor) and comfort score.

**Done when:** energy balance holds every step (tests assert it), and SOC never leaves bounds.

### M5. Rule-based smart decision engine

**Prompt:** Implement `rules.py` following blueprint section 5: solar-first, surplus charging with a pre-peak SOC target, pre-cooling windows before peak, peak battery discharge with setpoint relaxation, cheap grid charging when tomorrow's solar is weak, comfort override, and outage mode. Produce a `PlanInterval` per step with setpoints, battery action, grid action, shifted loads, a reason code and a plain-language explanation. Support the five modes (Cost Saver, Balanced, Comfort First, Eco, Outage Ready) as parameter presets.

**Done when:** on a household-with-solar-and-battery scenario the plan beats baseline on cost with comfort score of 95 percent or more, and every interval has a reason code.

### M6. LP optimizer

**Prompt:** Implement `optimizer.py` using SciPy `linprog` (HiGHS). Variables per step: grid import, export, battery charge, battery discharge, SOC, per-zone cooling power, per-zone indoor temperature, discomfort slack. Minimize cost plus lambda x discomfort plus mu x peak kW plus battery wear, subject to energy balance, SOC dynamics, linearized RC thermal dynamics, power limits and comfort bounds with slack. Map mode weights to lambda, mu and wear. Return the same `PlanInterval` structure plus reason codes derived from the solution. Fall back to the rule engine if the solver fails.

**Done when:** optimizer cost is less than or equal to rule-engine cost on test scenarios, solves in under 2 seconds, and respects every constraint.

### M7. API and persistence

**Prompt:** Build FastAPI routers: `/api/presets`, `/api/sites` (CRUD), `/api/weather`, `/api/simulate/baseline`, `/api/simulate/rules`, `/api/simulate/optimize`, `/api/compare` (all three strategies side by side), `/api/scenarios` (save, list, load), `/api/export/csv`, `/api/export/pdf`. Persist with SQLModel and SQLite, with Alembic migrations. Add request validation, consistent error responses, OpenAPI docs, and tests with FastAPI TestClient.

**Done when:** a full run from site JSON to comparison result works through the API with tests passing.

### M8. Design system and app shell

**Prompt:** In `frontend/src/design` create tokens from blueprint section 9 (palette with `#03045E` limited to logo, pressed states and one hero accent), typography, spacing, radii and shadows. Build primitives: Button, Card, Stat, Tabs, Slider, Select, Stepper, Tooltip, Badge, Skeleton, EmptyState, Toast. Build the app shell: left sidebar with icons and the nine screens from section 10, top bar with scenario switcher, light gradient background, responsive layout, route transitions with Framer Motion, and a `/design` demo route.

**Done when:** the shell is responsive down to tablet width, passes AA contrast, and uses only token colors.

### M9. Setup wizard

**Prompt:** Build the multi-step Setup Wizard: (1) site type cards, (2) zones and appliance counters with live power estimates, (3) solar kW and battery kWh with a small animated energy-flow diagram, (4) tariff editor with draggable peak window on a 24-hour bar, (5) comfort band and occupancy, (6) review and Run. Persist progress in Zustand, validate each step, load presets, and call the API to create the site and run the first comparison.

**Done when:** a user can go from empty state to a result in under two minutes, and invalid inputs show clear inline errors.

### M10. Dashboard and Timeline Explorer

**Prompt:** Build the Command Center (animated KPI cards for cost saved, peak grid kWh avoided, solar self-consumption, comfort score, CO2 avoided; strategy switcher Baseline, Rules, Optimizer) and the Timeline Explorer: a 96-step stacked area chart of solar, battery and grid power, an SOC line, indoor temperature per zone with the comfort band shaded, tariff periods as colored background bands, and a scrubber. Clicking an interval opens the Decision Explainer panel showing the action, reason code, explanation and the numbers behind it. Add a comfort heatmap and appliance energy breakdown.

**Done when:** charts stay smooth with 96 steps times 3 strategies, and every interval is explainable.

### M11. What-If Lab, Resilience and Investment Advisor

**Prompt:** Backend: add `/api/whatif` (override battery kWh, solar kW, peak price, setpoints and rerun), `/api/resilience` (grid drops at a chosen time; compute survival hours by critical load, then by comfort load), and `/api/advisor` (estimate annual savings and payback for extra solar or battery sizes using a 30-day simulation scaled with documented assumptions). Frontend: build the What-If Lab with sliders and live deltas, the Resilience Simulator with a timeline and survival countdown, and Advisor cards ranking options. All assumptions must be visible in the UI.

**Done when:** moving a slider updates results within about 1 second and advisor numbers trace back to simulation output.

### M12. Reports, alerts, polish and release

**Prompt:** Add scenario saving and side-by-side comparison, CSV and PDF export (branded report with KPIs, charts and the 24-hour plan), an alerts center (low battery before peak, cloudy forecast, comfort risk), 7-day and monthly projections, loading skeletons, empty states, error boundaries and keyboard accessibility. Add Playwright smoke tests for the wizard-to-dashboard flow. Write a professional `README.md` with screenshots, architecture diagram, setup steps, API table, design decisions and a credits section. Add a seeded demo mode so the app opens with a ready scenario.

**Done when:** a fresh clone runs with one command, demo mode works offline, CI is green, README is complete.

---

## 12. Definition of done and portfolio notes

- All three strategies (Baseline, Rules, Optimizer) are comparable on the same scenario.
- No hard-coded results; every figure is computed.
- Tests cover energy balance, SOC bounds, comfort and solar/solver fallback.
- Screenshots and a 60-second demo GIF in the README.
- **Credit honestly.** In the README add a line such as: *Concept originally explored in a university buildathon by Iqra Sajid and team; this repository is a from-scratch reimplementation with an extended architecture by Ubaid Raheem.* This keeps the project defensible in interviews.

**Suggested resume bullet:** Built a full-stack smart energy orchestration platform (React, TypeScript, FastAPI) combining solar, battery and thermal pre-cooling models with an LP optimizer, reducing simulated electricity cost versus a baseline operator while maintaining a 95 percent comfort score.
