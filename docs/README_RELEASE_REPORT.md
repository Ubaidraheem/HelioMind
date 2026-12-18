# README and local release preparation

The new README links the actual browser gallery, the release simulation matrix, instructions for offline use, the module reports, and the sample export.

## Verification record

- [Simulation evidence](README_SIMULATION_RESULTS.md) contains every figure in the README results tables, the API input hashes, optimizer status where applicable, and a separate inventory-credit table.
- The Playwright gallery uses the real local API, the seeded synthetic Household scenario, a light color scheme, reduced motion, and 2× pixel density. The regular viewport is 1440 × 900. The tablet uses 768 × 900. Dedicated detail captures frame their corresponding application sections. Network requests outside the local app origin are blocked.
- The source PNGs are quantized and optimized after capture. The social image is derived from the real dashboard capture at 1280 × 640 px.

## Screenshot review

All fourteen PNGs were inspected. The desktop and tablet dashboards, Timeline Explorer, What-If Lab, Resilience Simulator, site step, and tariff step were reframed to show complete panels. The Investment Advisor and Result Summary were retaken with the sticky top bar moved out of the capture. The social preview was regenerated with the complete dashboard composition.

| Image | Bytes |
| --- | ---: |
| [Alerts.png](../screenshots/Alerts.png) | 16,665 |
| [ApplianceBreakdown.png](../screenshots/ApplianceBreakdown.png) | 55,454 |
| [ComfortHeatmap.png](../screenshots/ComfortHeatmap.png) | 22,045 |
| [ControlCenter.png](../screenshots/ControlCenter.png) | 190,302 |
| [ControlCenterTablet.png](../screenshots/ControlCenterTablet.png) | 129,933 |
| [InvestmentAdvisor.png](../screenshots/InvestmentAdvisor.png) | 245,903 |
| [ResilienceSimulator.png](../screenshots/ResilienceSimulator.png) | 244,725 |
| [ResultSummary.png](../screenshots/ResultSummary.png) | 133,414 |
| [ScenarioComparison.png](../screenshots/ScenarioComparison.png) | 63,804 |
| [SetupSiteType.png](../screenshots/SetupSiteType.png) | 212,433 |
| [SetupTariff.png](../screenshots/SetupTariff.png) | 253,783 |
| [social-preview.png](../screenshots/social-preview.png) | 93,010 |
| [TimelineExplorer.png](../screenshots/TimelineExplorer.png) | 332,281 |
| [WhatIfLab.png](../screenshots/WhatIfLab.png) | 259,781 |

## Workflow review

The checked-in workflow has Ubuntu and Windows jobs. The install, test, lint, and build steps use the portable Python task runner. Node 24 and Python 3.11 are specified. Dependency lockfiles are checked in. The Windows-specific executable and process handling is guarded by the platform, and the Ubuntu branch uses standard POSIX process handling. Browser screenshots are a separate local command and do not require Chrome in the hosted jobs.

Hosted execution and action resolution on a fresh GitHub Ubuntu runner remain unverified. This workstation has a Windows checkout, a Docker WSL distribution, and no running Linux Docker engine. No GitHub operation was used for this review.

## License recommendation

MIT is a concise permissive option if the project owners agree to grant reuse and preserve attribution. Confirm that the repository owner can license the included material before adding a license.

## Pre-push checks

### History and working-tree scan

Scanned reachable history and the local reflogs, tracked and unignored working-tree files, and ignored local database/artifact paths. Checks covered private-key headers, recognized token patterns, quoted credential assignments, credentials embedded in URLs, environment and key filenames, SQLite signatures and extensions, absolute workspace or home paths, and patterns for email, Pakistani phone numbers and national identity numbers. No credential or database signature was found in tracked content. The historical M12 report contained an absolute workspace path. The current report uses a path resolved at run time, and current first-party code and documentation passed the path scan. Git keeps one author identity in commit metadata, and the intentional project credits remain in the README. The audit is pattern-based and ignored dependency caches were checked as exclusions from the publication set.

### Ignore rules

Confirmed ignore behavior for environment files, installed dependencies, virtual environments, SQLite and its sidecar files, build output, Python bytecode, and test, lint, and weather caches. Neither the existing local application database nor the gallery's temporary database is tracked. The tracked-path check returned no matches.

### Local build and tests

- `python tools/tasks.py test` passed 681 pytest tests and 160 Vitest tests.
- `python tools/tasks.py lint` passed Ruff lint and formatting, mypy, TypeScript checks, ESLint, and Prettier.
- `python tools/tasks.py build` passed the Vite production build.
- `npm --prefix frontend run capture:readme` used the live local app and produced all gallery files.

### Tracked size

The release candidate tracked 25.68 MB of checkout contents. Git's loose and packed objects occupied about 22.19 MiB, measured separately. No tracked file exceeded 5 MB. The scan checked 20 historical revisions, 521 distinct historical blobs, and 342 tracked or unignored working-tree files before appending the final verification notes.

| Ten largest tracked files | Bytes |
| --- | ---: |
| [docs/assets/m10-timeline-desktop.png](../docs/assets/m10-timeline-desktop.png) | 899,560 |
| [docs/assets/m12-demo.gif](../docs/assets/m12-demo.gif) | 882,241 |
| [docs/assets/m8b-design.png](../docs/assets/m8b-design.png) | 827,125 |
| [docs/assets/m8-design.png](../docs/assets/m8-design.png) | 787,594 |
| [docs/assets/m12-timeline-desktop.png](../docs/assets/m12-timeline-desktop.png) | 716,469 |
| [docs/assets/m9-step-2-desktop.png](../docs/assets/m9-step-2-desktop.png) | 688,972 |
| [docs/assets/m10-timeline-tablet.png](../docs/assets/m10-timeline-tablet.png) | 640,337 |
| [docs/assets/m12-dashboard-desktop.png](../docs/assets/m12-dashboard-desktop.png) | 575,654 |
| [docs/assets/m12-advisor-desktop.png](../docs/assets/m12-advisor-desktop.png) | 571,484 |
| [docs/assets/m11-advisor-desktop.png](../docs/assets/m11-advisor-desktop.png) | 533,981 |

### Fresh-clone startup

Cloned the local release candidate into a new temporary directory and started it with the documented task runner.

```powershell
$source = (Get-Location).Path
$clone = Join-Path $env:TEMP ('heliomind-readme-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
git -c "safe.directory=$source" clone --no-local $source $clone
Set-Location $clone
python tools/tasks.py setup
$env:HELIOMIND_API_PORT = '8135'
$env:HELIOMIND_WEB_PORT = '5185'
python tools/tasks.py dev
```

Both servers started from that one `dev` command. After API health was ready, Chromium opened the seeded Household dashboard in **11.15 s**, including the fresh frontend page load. The database had zero saved scenarios. The API returned four real 96-interval plans with seed 42 and synthetic weather. The browser opened the demo with external requests blocked and made zero external requests. Only release documentation changed after the fresh-clone verification.

The project checkout has no configured remote. The planned publication remains at the approval checkpoint.
