# M6 measured optimizer benchmark

Windows-10-10.0.19045-SP0, Python 3.11.14; 5 fresh calls per mode. Household solar+battery, 96 steps, two zones, 2026-06-15 seed 42. Solve includes HiGHS, sparse assembly and refinements. Total also includes Rules, LP construction, full replay and audits. The first sample is retained; no sample is dropped. Reference data generation/import time is outside the calls. Under two seconds is a goal on this machine, not a universal guarantee.

| Mode | Median solve s | Worst solve s | Median total s | Worst total s |
| --- | ---: | ---: | ---: | ---: |
| cost_saver | 0.027541 | 0.031428 | 1.131907 | 1.158515 |
| balanced | 0.027828 | 0.028188 | 1.180099 | 1.227331 |
| comfort_first | 0.027393 | 0.051277 | 1.171451 | 1.511196 |
| eco | 0.029413 | 0.029594 | 0.707361 | 0.735236 |
| outage_ready | 0.027898 | 0.028116 | 1.132764 | 1.191165 |

Overall median/worst solve: 0.027881/0.051277 s. Overall median/worst total: 1.140028/1.511196 s.
