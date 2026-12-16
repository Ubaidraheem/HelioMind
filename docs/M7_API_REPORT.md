# M7 API and persistence checkpoint

All energy, costs and savings below are **simulated**, with perfect foresight. The engine/defaults are unchanged from accepted M6.

## Real HTTP timing

Windows-10-10.0.19045-SP0, Python 3.11.14. Household/Balanced/solar+battery, two zones, 96 steps, 2026-06-15 seed 42. 5 cold and 5 warm POSTs over a real localhost TCP connection to Uvicorn, sequentially, no competing test run. Times include request, full response transfer and JSON decode. Server startup/Alembic migration and imports are outside the timer. The first sample is retained. No external HTTP or Open-Meteo is called.

| Compare cache | Median seconds | Worst seconds | Samples seconds |
| --- | ---: | ---: | --- |
| Cold (compute all four) | 2.554623 | 3.474003 | 3.378242, 2.554623, 3.474003, 2.509734, 2.384446 |
| Warm (hash hit) | 0.077454 | 0.084231 | 0.076621, 0.076638, 0.077454, 0.084231, 0.080220 |

First cold response: 1,700,088 uncompressed bytes, including resolved inputs, all four 96-interval plans, predictions/audits and full provenance. Caching is a process-local input-hash LRU (16 entries, 300 seconds); concurrent identical misses share one computation. Strategies are not run concurrently. Fallback responses are not cached, so a later request retries the solver. The two-second reference goal is a goal, not a service guarantee.

## Simulated Household/Balanced/solar+battery result

| Strategy | Gross bill PKR | Inventory credit PKR | Adjusted cost PKR | Headline gross savings % | Adjusted savings % | Comfort % | Unmet C h | Peak-tariff grid kWh | Battery cycles |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| baseline | 662.229871 | 0.000000 | 662.229871 | 0.000000 | 0.000000 | 75.000000 | 16.712120 | 5.138387 | 1.100000 |
| comfort_matched_reference | 701.658169 | 0.000000 | 701.658169 | -5.953869 | -5.953869 | 100.000000 | 0.000000 | 5.658135 | 1.100000 |
| rules | 568.483593 | 0.000000 | 568.483593 | 14.156154 | 14.156154 | 100.000000 | 0.000000 | 2.150739 | 1.070515 |
| optimizer | 256.282526 | 0.000000 | 256.282526 | 61.300066 | 61.300066 | 100.000000 | 0.000000 | 0.000000 | 0.778093 |

## Example request

`POST /api/compare` with `Content-Type: application/json`:

```json
{
  "preset": {
    "id": "household",
    "date": "2026-06-15",
    "mode": "balanced",
    "seed": 42,
    "solar_enabled": true,
    "battery_enabled": true
  },
  "offline": true
}
```

## Measured response excerpt (HTTP 200)

This is an actual first-cold-response excerpt. Only `inputs` and each full `plan` are omitted here for size; the API returns them. Raw floating-point values are retained.

```json
{
  "metadata": {
    "simulated": true,
    "perfect_foresight": true,
    "assumptions_version": "M7-v1",
    "weather_source": "synthetic",
    "date": "2026-06-15",
    "seed": 42,
    "strategy": "comparison",
    "mode": "balanced",
    "input_hash": "0a40f3da508bc6a29816297117a337eaec41d83147fd54156c71de93108590a5",
    "fallback": false,
    "actual_strategy": "comparison",
    "context": "simulation",
    "weather_provenance": {
      "source": "synthetic",
      "retrieved_at": "2026-12-16T17:37:16.290184Z",
      "cache_status": "bypass",
      "age_seconds": 0.0,
      "fallback_reason": "offline_requested",
      "cache_warning": null
    }
  },
  "input_hash": "0a40f3da508bc6a29816297117a337eaec41d83147fd54156c71de93108590a5",
  "cache": {
    "hit": false,
    "policy": "input_hash_lru",
    "ttl_seconds": 300.0
  },
  "results": {
    "baseline": {
      "gross_bill": 662.2298709538559,
      "inventory_credit": 0.0,
      "adjusted_cost": 662.2298709538559,
      "currency": "PKR",
      "comfort_percentage": 75.0,
      "unmet_degree_hours": 16.712119738492788,
      "comfort_violation_percentage": 25.0,
      "peak_hour_grid_kwh": 5.138387365421972,
      "battery_cycles": 1.1000000005000001,
      "negative_adjusted_cost_explanation": null,
      "metadata": {
        "simulated": true,
        "perfect_foresight": true,
        "assumptions_version": "M7-v1",
        "weather_source": "synthetic",
        "date": "2026-06-15",
        "seed": 42,
        "strategy": "baseline",
        "mode": "balanced",
        "input_hash": "0a40f3da508bc6a29816297117a337eaec41d83147fd54156c71de93108590a5",
        "fallback": false,
        "actual_strategy": "baseline",
        "context": "simulation",
        "weather_provenance": {
          "source": "synthetic",
          "retrieved_at": "2026-12-16T17:37:16.290184Z",
          "cache_status": "bypass",
          "age_seconds": 0.0,
          "fallback_reason": "offline_requested",
          "cache_warning": null
        }
      },
      "fallback": false,
      "fallback_reason": null,
      "valid_for_comparison": true,
      "headline_savings": {
        "label": "Simulated gross-bill savings",
        "basis": "gross_bill",
        "reference_strategy": "baseline",
        "amount": 0.0,
        "percent": 0.0,
        "reason": null
      },
      "adjusted_cost_savings": {
        "label": "Simulated adjusted-cost savings",
        "basis": "adjusted_cost",
        "reference_strategy": "baseline",
        "amount": 0.0,
        "percent": 0.0,
        "reason": null
      },
      "comfort_reference_gross_bill_savings": {
        "label": "Simulated gross-bill savings",
        "basis": "gross_bill",
        "reference_strategy": "comfort_matched_reference",
        "amount": null,
        "percent": null,
        "reason": "comfort_not_matched"
      },
      "comfort_reference_adjusted_cost_savings": {
        "label": "Simulated adjusted-cost savings",
        "basis": "adjusted_cost",
        "reference_strategy": "comfort_matched_reference",
        "amount": null,
        "percent": null,
        "reason": "comfort_not_matched"
      },
      "comfort_matched_reference": false
    },
    "comfort_matched_reference": {
      "gross_bill": 701.6581691231044,
      "inventory_credit": 0.0,
      "adjusted_cost": 701.6581691231044,
      "currency": "PKR",
      "comfort_percentage": 100.0,
      "unmet_degree_hours": 0.0,
      "comfort_violation_percentage": 0.0,
      "peak_hour_grid_kwh": 5.65813479421936,
      "battery_cycles": 1.1000000005000001,
      "negative_adjusted_cost_explanation": null,
      "metadata": {
        "simulated": true,
        "perfect_foresight": true,
        "assumptions_version": "M7-v1",
        "weather_source": "synthetic",
        "date": "2026-06-15",
        "seed": 42,
        "strategy": "comfort_matched_reference",
        "mode": "balanced",
        "input_hash": "0a40f3da508bc6a29816297117a337eaec41d83147fd54156c71de93108590a5",
        "fallback": false,
        "actual_strategy": "comfort_matched_reference",
        "context": "simulation",
        "weather_provenance": {
          "source": "synthetic",
          "retrieved_at": "2026-12-16T17:37:16.290184Z",
          "cache_status": "bypass",
          "age_seconds": 0.0,
          "fallback_reason": "offline_requested",
          "cache_warning": null
        }
      },
      "fallback": false,
      "fallback_reason": null,
      "valid_for_comparison": true,
      "headline_savings": {
        "label": "Simulated gross-bill savings",
        "basis": "gross_bill",
        "reference_strategy": "baseline",
        "amount": -39.42829816924848,
        "percent": -5.95386887523771,
        "reason": null
      },
      "adjusted_cost_savings": {
        "label": "Simulated adjusted-cost savings",
        "basis": "adjusted_cost",
        "reference_strategy": "baseline",
        "amount": -39.42829816924848,
        "percent": -5.95386887523771,
        "reason": null
      },
      "comfort_reference_gross_bill_savings": {
        "label": "Simulated gross-bill savings",
        "basis": "gross_bill",
        "reference_strategy": "comfort_matched_reference",
        "amount": 0.0,
        "percent": 0.0,
        "reason": null
      },
      "comfort_reference_adjusted_cost_savings": {
        "label": "Simulated adjusted-cost savings",
        "basis": "adjusted_cost",
        "reference_strategy": "comfort_matched_reference",
        "amount": 0.0,
        "percent": 0.0,
        "reason": null
      },
      "comfort_matched_reference": true
    },
    "rules": {
      "gross_bill": 568.4835933779162,
      "inventory_credit": 0.0,
      "adjusted_cost": 568.4835933779162,
      "currency": "PKR",
      "comfort_percentage": 100.0,
      "unmet_degree_hours": 0.0,
      "comfort_violation_percentage": 0.0,
      "peak_hour_grid_kwh": 2.1507393855433143,
      "battery_cycles": 1.0705153298786736,
      "negative_adjusted_cost_explanation": null,
      "metadata": {
        "simulated": true,
        "perfect_foresight": true,
        "assumptions_version": "M7-v1",
        "weather_source": "synthetic",
        "date": "2026-06-15",
        "seed": 42,
        "strategy": "rules",
        "mode": "balanced",
        "input_hash": "0a40f3da508bc6a29816297117a337eaec41d83147fd54156c71de93108590a5",
        "fallback": false,
        "actual_strategy": "rules",
        "context": "simulation",
        "weather_provenance": {
          "source": "synthetic",
          "retrieved_at": "2026-12-16T17:37:16.290184Z",
          "cache_status": "bypass",
          "age_seconds": 0.0,
          "fallback_reason": "offline_requested",
          "cache_warning": null
        }
      },
      "fallback": false,
      "fallback_reason": null,
      "valid_for_comparison": true,
      "headline_savings": {
        "label": "Simulated gross-bill savings",
        "basis": "gross_bill",
        "reference_strategy": "baseline",
        "amount": 93.74627757593964,
        "percent": 14.15615357865243,
        "reason": null
      },
      "adjusted_cost_savings": {
        "label": "Simulated adjusted-cost savings",
        "basis": "adjusted_cost",
        "reference_strategy": "baseline",
        "amount": 93.74627757593964,
        "percent": 14.15615357865243,
        "reason": null
      },
      "comfort_reference_gross_bill_savings": {
        "label": "Simulated gross-bill savings",
        "basis": "gross_bill",
        "reference_strategy": "comfort_matched_reference",
        "amount": 133.17457574518812,
        "percent": 18.979979369672662,
        "reason": null
      },
      "comfort_reference_adjusted_cost_savings": {
        "label": "Simulated adjusted-cost savings",
        "basis": "adjusted_cost",
        "reference_strategy": "comfort_matched_reference",
        "amount": 133.17457574518812,
        "percent": 18.979979369672662,
        "reason": null
      },
      "comfort_matched_reference": true
    },
    "optimizer": {
      "gross_bill": 256.2825261575538,
      "inventory_credit": 0.0,
      "adjusted_cost": 256.2825261575538,
      "currency": "PKR",
      "comfort_percentage": 100.0,
      "unmet_degree_hours": 0.0,
      "comfort_violation_percentage": 0.0,
      "peak_hour_grid_kwh": 1.3877787807814457e-15,
      "battery_cycles": 0.7780925541123903,
      "negative_adjusted_cost_explanation": null,
      "metadata": {
        "simulated": true,
        "perfect_foresight": true,
        "assumptions_version": "M7-v1",
        "weather_source": "synthetic",
        "date": "2026-06-15",
        "seed": 42,
        "strategy": "optimizer",
        "mode": "balanced",
        "input_hash": "0a40f3da508bc6a29816297117a337eaec41d83147fd54156c71de93108590a5",
        "fallback": false,
        "actual_strategy": "optimizer",
        "context": "simulation",
        "weather_provenance": {
          "source": "synthetic",
          "retrieved_at": "2026-12-16T17:37:16.290184Z",
          "cache_status": "bypass",
          "age_seconds": 0.0,
          "fallback_reason": "offline_requested",
          "cache_warning": null
        }
      },
      "fallback": false,
      "fallback_reason": null,
      "valid_for_comparison": true,
      "headline_savings": {
        "label": "Simulated gross-bill savings",
        "basis": "gross_bill",
        "reference_strategy": "baseline",
        "amount": 405.9473447963021,
        "percent": 61.300065521295174,
        "reason": null
      },
      "adjusted_cost_savings": {
        "label": "Simulated adjusted-cost savings",
        "basis": "adjusted_cost",
        "reference_strategy": "baseline",
        "amount": 405.9473447963021,
        "percent": 61.300065521295174,
        "reason": null
      },
      "comfort_reference_gross_bill_savings": {
        "label": "Simulated gross-bill savings",
        "basis": "gross_bill",
        "reference_strategy": "comfort_matched_reference",
        "amount": 445.3756429655506,
        "percent": 63.47473207960476,
        "reason": null
      },
      "comfort_reference_adjusted_cost_savings": {
        "label": "Simulated adjusted-cost savings",
        "basis": "adjusted_cost",
        "reference_strategy": "comfort_matched_reference",
        "amount": 445.3756429655506,
        "percent": 63.47473207960476,
        "reason": null
      },
      "comfort_matched_reference": true
    }
  }
}
```
