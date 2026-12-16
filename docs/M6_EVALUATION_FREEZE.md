# M6 held-out evaluation freeze

Implementation SHA256 before held-out evaluation: `a301d42dd0c548209f9581b45e4f2ebc7dae6e7750e29999e2721bacd5f15c1f`.

Reference evaluation: 120 solved/replayed, zero fallbacks; all weighted and Cost Saver checks passed. Full suite: 623 backend and 6 frontend tests passed; all linters/type checks passed.

Held-out inputs fixed before evaluation: 2026-01-19/seed 103, 2026-04-18/seed 211, 2026-07-21/seed 307, 2026-09-23/seed 401, 2026-12-06/seed 503.

Scope: six presets, solar+battery, five modes per date (150 cases). No tuning on these outcomes. The fingerprint covers optimizer.py, optimizer_lp.py, objective.py, domain/optimizer.py, shared simulation.py and dispatch.py. Existing M5c rules, mode weights and presets remain unchanged.
