# M9 Setup wizard checkpoint

All figures are **simulated**, using perfect-foresight weather. Real Chrome flows use Household/Balanced/solar+battery, 2026-06-15, seed 42. No browser API mocking or state injection. Each starts with empty browser storage and a new API site; comparisons are cold. The UI renames the first room without changing physics. Tablet respects reduced motion. Timings include UI traversal, reload, step screenshots and accessibility scans (7 per viewport), not a human usability study.

## Browser flow checks

Six-step navigation, draft persistence through refresh, keyboard and actual pointer peak-window edits, API create before compare, visible progress, four returned strategies, figures matching API responses, persisted result summary, shared Zones editor, real offline weather preview, no horizontal overflow, and WCAG A/AA scans on every captured state pass. No page errors or external HTTP. Test-created sites are deleted after verification.

| Viewport | Empty-to-result seconds | Save + compare + render seconds | Compare cache |
| --- | ---: | ---: | --- |
| desktop | 15.169 | 2.406 | Cold |
| tablet | 11.611 | 1.764 | Cold |

## Simulated Household comparison

| Strategy | Gross bill PKR | Inventory credit PKR | Adjusted cost PKR | Comfort % | Unmet °C·h | Gross savings vs Baseline % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| baseline | 662.23 | 0.00 | 662.23 | 75.00 | 16.712 | 0.00 |
| comfort_matched_reference | 701.66 | 0.00 | 701.66 | 100.00 | 0.000 | -5.95 |
| rules | 568.48 | 0.00 | 568.48 | 100.00 | 0.000 | 14.16 |
| optimizer | 256.28 | 0.00 | 256.28 | 100.00 | 0.000 | 61.30 |

## Screenshots

| State | Desktop 1440 × 1000 | Tablet 768 × 1024 |
| --- | --- | --- |
| Site | ![Desktop](assets/m9-step-1-desktop.png) | ![Tablet](assets/m9-step-1-tablet.png) |
| Rooms and loads | ![Desktop](assets/m9-step-2-desktop.png) | ![Tablet](assets/m9-step-2-tablet.png) |
| Solar and storage | ![Desktop](assets/m9-step-3-desktop.png) | ![Tablet](assets/m9-step-3-tablet.png) |
| Tariff | ![Desktop](assets/m9-step-4-desktop.png) | ![Tablet](assets/m9-step-4-tablet.png) |
| Comfort and occupancy | ![Desktop](assets/m9-step-5-desktop.png) | ![Tablet](assets/m9-step-5-tablet.png) |
| Review and Run | ![Desktop](assets/m9-step-6-desktop.png) | ![Tablet](assets/m9-step-6-tablet.png) |
| Result summary | ![Desktop](assets/m9-result-desktop.png) | ![Tablet](assets/m9-result-tablet.png) |

## Backend changes

Added only GET `/api/catalog/appliances`, its response schema and API tests. It exposes the existing 12 canonical entries and their editable-estimate justifications. No engine, preset, tariff, solver, economics or numerical-result changes. Fixtures are regenerated with `uv run --locked python -m benchmarks.export_wizard_fixtures` from backend models and a real offline API comparison.

## Scope and limitations

The dashboard link points to the existing Command Center route; dashboard and timeline remain M10. Drafts and compact results persist in local browser storage; full plans stay in memory. Run saves the site, not an M12 scenario snapshot. The four-strategy API still computes synchronously and may take longer on other hardware or custom inputs. Automated contrast/accessibility checks do not claim independent accessibility certification.

## Tests and linters

668 backend tests and 149 frontend tests pass, with no skips. Ruff/format, strict mypy, strict
TypeScript, ESLint and Prettier pass. The production bundle passes (536.13 kB JS / 170.02 kB gzip,
41.63 kB CSS / 11.05 kB gzip). Vite emits an advisory >500 kB chunk warning and removes two
unrecognized third-party Zod comment annotations; code splitting remains a future improvement.
The accepted simulation fingerprint is unchanged. Hosted CI was not observed.

The result retains the API's comfort-match gate: the original Baseline cannot claim savings
against the higher-comfort reference when comfort is not matched. Online weather fallback,
optimizer Rules fallback, inventory credit, negative adjusted cost, API errors and no-occupancy
comfort have explicit component tests. See PROGRESS.md for commands and coverage.
