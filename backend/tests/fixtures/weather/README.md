# Weather contract fixture

`open_meteo_hourly.json` is a hand-authored, fixed API-shape fixture covering 2026-06-14 through 2026-06-23 UTC. Its numbers are deliberately simple test inputs, not observations or a downloaded forecast. No Open-Meteo request was made to create it.

Temperatures and humidity allow exact midpoint-interpolation checks. Radiation is labelled as the preceding-hour mean, matching the documented API convention. Tests send this fixture through `httpx2.MockTransport`; the global test fixture blocks the default real HTTP transport before it can open a socket.
