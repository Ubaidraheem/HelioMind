# M10 Dashboard and Timeline Explorer

The Command Center reads the four-strategy comparison from Setup or a selected API snapshot. The dashboard shows six simulated KPIs and separate gross bill, inventory credit and adjusted cost. The Timeline Explorer uses the same data for its stacked load supply, battery SOC, zone temperatures, tariff shading, interval decisions, occupied comfort and delivered appliance energy.

The API already returned all necessary fields. Appliance energy is the sum of each group's served kW times 0.25 hours. The comfort heatmap compares occupied end-of-interval temperatures with each zone's band. The power chart stacks the components that serve load. The explainer includes charging, total grid import and the original reason and explanation for the selected interval.

Mode switches replay a comparison with the resolved weather, site and existing load, metrics and optimizer settings. They use the requested mode's default rule parameters. Strategy selection and mode are shared across the two routes. Returning to Setup leaves the original wizard result available. If the browser has only a previous Setup summary after refresh, the dashboard reruns the saved draft inputs to recover full plans. For online weather this may retrieve an updated forecast. Selecting a named saved comparison loads its original snapshot.

## Performance

Headless Chrome ran the production Vite preview against the local FastAPI server. Both viewports started from a fresh browser context, ran Household with solar and battery, Balanced mode, 2026-06-15, and synthetic weather seed 42. The timeline timing starts at the dashboard link click and ends after the plot appears and two animation frames complete. All four plans had 96 intervals loaded. The chart displays the selected strategy or pair. Scrub latency includes two animation frames and was measured over 12 consecutive interval changes in overlay mode.

| Viewport | Timeline first render | Scrub median | Scrub worst |
| --- | ---: | ---: | ---: |
| Desktop 1440 × 1000 | 637 ms | 29.6 ms | 38.4 ms |
| Tablet 768 × 1024, reduced motion | 581 ms | 29.8 ms | 33.7 ms |

| Production JavaScript | Minified | Gzip |
| --- | ---: | ---: |
| M9 main | 536.13 kB | 170.02 kB |
| M10 main | 455.54 kB | 147.77 kB |
| M10 shared validation | 92.49 kB | 26.26 kB |
| M10 lazy timeline and charts | 412.60 kB | 118.70 kB |

The dashboard loads with the main workspace. Its charts are on the lazy timeline route. Bundle figures describe individual chunks. The validation chunk is shared at startup. The timeline cursor moves independently of the memoized chart paths.

## Screenshots

| View | Desktop | Tablet |
| --- | --- | --- |
| Command Center | ![Desktop dashboard](assets/m10-dashboard-desktop.png) | ![Tablet dashboard](assets/m10-dashboard-tablet.png) |
| Timeline and open explainer | ![Desktop timeline](assets/m10-timeline-desktop.png) | ![Tablet timeline](assets/m10-timeline-tablet.png) |
| Comfort heatmap | ![Desktop heatmap](assets/m10-heatmap-desktop.png) | ![Tablet heatmap](assets/m10-heatmap-tablet.png) |
| Appliance energy breakdown | ![Desktop breakdown](assets/m10-breakdown-desktop.png) | ![Tablet breakdown](assets/m10-breakdown-tablet.png) |

## Verification

Playwright completes a real wizard run, checks the gross bill delta, navigates to the timeline, inspects the same reason code returned by the API, drives the scrubber by keyboard and chart click, and switches between overlay and side-by-side charts. A real Eco comparison preserves the resolved weather, and the mode persists when returning to the Command Center. Both viewports pass WCAG A/AA automated scans on dashboard and timeline; neither overflows horizontally. The verifier cleans up the sites it creates.

Run `python tools/tasks.py dev` in the repository root, then `npm run verify:analysis` in `frontend`. For production measurements, build first, start `npm run preview`, and set `HELIOMIND_UI_URL=http://127.0.0.1:4173` for the verifier while the local API is running.
