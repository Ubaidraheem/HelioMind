# M8 gzip transport benchmark

Windows-10-10.0.19045-SP0, Python 3.11.14. Real Uvicorn/localhost TCP, 5 retained samples per cache/encoding pair, alternating identity then gzip. Household, Balanced, solar+battery, two zones, 96 steps, 2026-06-15 seed 42, offline. No competing tests. Startup/imports/Alembic excluded; request, response transfer, gzip decoding and JSON parsing included. Wire bytes are raw HTTP body bytes before decompression, excluding headers/chunk framing. Middleware minimum is 1024 bytes, compression level 6. This is an actual measurement, not a guarantee.

| Cache | Encoding | Median s | Worst s | Body bytes min–max | Decoded bytes min–max |
| --- | --- | ---: | ---: | ---: | ---: |
| cold | identity | 1.502424 | 1.613586 | 1,700,088–1,700,089 | 1,700,088–1,700,089 |
| cold | gzip | 1.540250 | 1.587523 | 128,968–128,981 | 1,700,087–1,700,089 |
| warm | identity | 0.055249 | 0.056365 | 1,700,087–1,700,087 | 1,700,087–1,700,087 |
| warm | gzip | 0.081214 | 0.139455 | 128,967–128,967 | 1,700,087–1,700,087 |

Identical cached JSON: 1,700,087 → 128,967 body bytes (**92.414% smaller**, 13.18× reduction). All decoded warm bodies match byte for byte across encodings. All cold and warm strategy KPIs and all 96 physical intervals also match exactly. Only original cold retrieval/solver timing metadata can differ between new runs. No result changed.

## Raw retained times (seconds)

- cold/identity: 1.613586, 1.481457, 1.502424, 1.500723, 1.537931
- cold/gzip: 1.540250, 1.587523, 1.518449, 1.534090, 1.542545
- warm/identity: 0.054624, 0.055661, 0.055038, 0.055249, 0.056365
- warm/gzip: 0.082676, 0.080520, 0.139455, 0.080255, 0.081214
