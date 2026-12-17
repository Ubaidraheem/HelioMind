# M8b browser and accessibility verification

Real headless Chrome against http://127.0.0.1:5173, API live, 158.0.8127.108. Screenshots show the actual shell with available saved-scenario context; no sample KPI results are supplied. Automated checks support, but do not certify, complete WCAG conformance.

- PASS: Desktop shell: zero automated WCAG A/AA violations
- PASS: Desktop: all nine destinations, visible keyboard skip/focus, local font faces and generated favicon
- PASS: Tablet shell: zero automated WCAG A/AA violations
- PASS: Tablet: every unbuilt screen navigates, keeps an honest EmptyState and receives heading focus
- PASS: Design gallery: zero automated WCAG A/AA violations
- PASS: Gallery: native slider keyboard step, Home/End tabs, focus/Escape tooltip and announced dismissible toast
- PASS: Tablet design gallery: zero automated WCAG A/AA violations
- PASS: Mobile navigation: zero automated WCAG A/AA violations
- PASS: Mobile: modal focus containment, Escape/return focus, no background interaction or horizontal overflow
- PASS: Reduced motion: zero route duration, no skeleton/spinner animation or CSS transitions
- PASS: rendered text uses approved slate/inverse roles; bright cyan is >=24px on dark slate; darker-cyan text has a solid white backing
- PASS: no page errors, external HTTP requests, or missing packaged fonts

## Main text pairs

| Pair | Ratio | AA |
| --- | ---: | --- |
| Body / white | 10.35:1 | Pass |
| Body / page tint | 8.55:1 | Pass |
| Heading / white | 14.63:1 | Pass |
| Heading / page tint | 12.07:1 | Pass |
| Muted / white | 4.76:1 | Pass |
| Primary button | 6.37:1 | Pass |
| Primary hover | 7.55:1 | Pass |
| Pressed button | 9.82:1 | Pass |
| Secondary button | 12.07:1 | Pass |
| Secondary hover | 10.89:1 | Pass |
| Accessible cyan text / white | 4.64:1 | Pass |
| Active sidebar / cyan | 6.37:1 | Pass |
| Badge / cyan | 6.37:1 | Pass |
| Large cyan figure / dark slate | 6.37:1 | Pass |
| Inverse unit / dark slate | 14.63:1 | Pass |
| Solar badge | 5.07:1 | Pass |
| Battery badge (dot on white) | 10.35:1 | Pass |
| Peak badge (dot on white) | 10.35:1 | Pass |

## Screenshots

![Desktop shell](assets/m8b-shell-desktop.png)

![Tablet shell](assets/m8b-shell-tablet.png)

![Design gallery](assets/m8b-design.png)
