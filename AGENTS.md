# HelioMind rules for Codex
- Read docs/BLUEPRINT.md before any task. Build only the module requested.
- Backend: Python 3.11, FastAPI, Pydantic v2, type hints everywhere, ruff and mypy clean.
- Frontend: React 18 + TypeScript strict, Tailwind, design tokens from src/design/tokens.ts only. No hard-coded colors outside tokens.
- Simulation step is 15 minutes (96 steps/day). Units: kW, kWh, degrees C, PKR (currency configurable).
- Never hard-code savings numbers. Every KPI is computed from simulation output.
- Every decision interval must carry a reason code and a plain-language explanation.
- Write pytest tests for engine code; keep functions pure and deterministic (seeded randomness).
- After each module: run tests and linters, update PROGRESS.md, commit as "M<number>: <name>", then stop and report. Do not start the next module until the user says proceed.
