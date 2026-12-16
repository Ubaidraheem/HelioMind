"""Measure actual loopback HTTP /api/compare, including JSON transfer and client decoding."""

import argparse
import json
import platform
import socket
from pathlib import Path
from statistics import median
from threading import Thread
from time import monotonic, perf_counter, sleep
from typing import Any
from uuid import uuid4

import httpx2
import uvicorn

from app.main import create_app
from app.services.container import Services


def benchmark(repeats: int = 5) -> str:
    if repeats < 1:
        raise ValueError("benchmark needs at least one repeat")
    db = Path(".pytest_cache") / f"m7-benchmark-{uuid4()}.db"
    app = create_app(database_url=f"sqlite:///{db.resolve().as_posix()}")
    services = app.state.services
    assert isinstance(services, Services)
    request = {
        "preset": {
            "id": "household",
            "date": "2026-06-15",
            "mode": "balanced",
            "seed": 42,
            "solar_enabled": True,
            "battery_enabled": True,
        },
        "offline": True,
    }
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", log_level="error"))
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    worker.start()
    cold: list[float] = []
    warm: list[float] = []
    example: dict[str, Any] = {}
    payload_bytes = 0
    try:
        deadline = monotonic() + 10
        while not server.started and worker.is_alive() and monotonic() < deadline:
            sleep(0.01)
        if not server.started:
            raise RuntimeError("local benchmark server did not start")
        with httpx2.Client(
            base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=30
        ) as client:
            for label, times in (("cold", cold), ("warm", warm)):
                for _ in range(repeats):
                    if label == "cold":
                        services.simulation.clear_cache()
                    start = perf_counter()
                    response = client.post("/api/compare", json=request)
                    response.raise_for_status()
                    body = response.json()
                    times.append(perf_counter() - start)
                    assert body["cache"]["hit"] == (label == "warm")
                    assert not body["metadata"]["fallback"]
                    if not example:
                        example = body
                        payload_bytes = len(response.content)
                    for strategy, result in body["results"].items():
                        previous = example["results"][strategy]
                        for field in (
                            "gross_bill",
                            "inventory_credit",
                            "adjusted_cost",
                            "comfort_percentage",
                            "unmet_degree_hours",
                            "peak_hour_grid_kwh",
                            "battery_cycles",
                            "headline_savings",
                            "adjusted_cost_savings",
                        ):
                            assert result[field] == previous[field], (strategy, field)
    finally:
        server.should_exit = True
        worker.join(timeout=10)
        listener.close()
        if worker.is_alive():
            raise RuntimeError("local benchmark server did not stop")
    lines = [
        "# M7 API and persistence checkpoint",
        "",
        "All energy, costs and savings below are **simulated**, with perfect foresight. "
        "The engine/defaults are unchanged from accepted M6.",
        "",
        "## Real HTTP timing",
        "",
        f"{platform.platform()}, Python {platform.python_version()}. "
        "Household/Balanced/solar+battery, "
        f"two zones, 96 steps, 2026-06-15 seed 42. {repeats} cold and {repeats} warm POSTs "
        "over a real localhost TCP connection to Uvicorn, sequentially, no competing test run. "
        "Times include request, full response transfer and JSON decode. "
        "Server startup/Alembic migration and imports are outside the timer. "
        "The first sample is retained. No external HTTP or Open-Meteo is called.",
        "",
        "| Compare cache | Median seconds | Worst seconds | Samples seconds |",
        "| --- | ---: | ---: | --- |",
    ]
    for label, times in (("Cold (compute all four)", cold), ("Warm (hash hit)", warm)):
        samples = ", ".join(f"{v:.6f}" for v in times)
        lines.append(f"| {label} | {median(times):.6f} | {max(times):.6f} | {samples} |")
    lines += [
        "",
        f"First cold response: {payload_bytes:,} uncompressed bytes, including resolved inputs, "
        "all four 96-interval plans, predictions/audits and full provenance. "
        "Caching is a process-local input-hash LRU (16 entries, 300 seconds); concurrent identical "
        "misses share one computation. Strategies are not run concurrently. "
        "Fallback responses are not cached, so a later request retries the solver. "
        "The two-second reference goal is a goal, not a service guarantee.",
        "",
        "## Simulated Household/Balanced/solar+battery result",
        "",
        "| Strategy | Gross bill PKR | Inventory credit PKR | Adjusted cost PKR | "
        "Headline gross savings % | Adjusted savings % | Comfort % | Unmet C h | "
        "Peak-tariff grid kWh | Battery cycles |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for strategy, result in example["results"].items():
        values = [
            result["gross_bill"],
            result["inventory_credit"],
            result["adjusted_cost"],
            result["headline_savings"]["percent"],
            result["adjusted_cost_savings"]["percent"],
            result["comfort_percentage"],
            result["unmet_degree_hours"],
            result["peak_hour_grid_kwh"],
            result["battery_cycles"],
        ]
        lines.append(
            f"| {strategy} | "
            + " | ".join("N/A" if v is None else f"{v:.6f}" for v in values)
            + " |"
        )
    excerpt = {
        "metadata": example["metadata"],
        "input_hash": example["input_hash"],
        "cache": example["cache"],
        "results": {
            key: {field: value for field, value in result.items() if field != "plan"}
            for key, result in example["results"].items()
        },
    }
    lines += [
        "",
        "## Example request",
        "",
        "`POST /api/compare` with `Content-Type: application/json`:",
        "",
        "```json",
        json.dumps(request, indent=2),
        "```",
        "",
        "## Measured response excerpt (HTTP 200)",
        "",
        "This is an actual first-cold-response excerpt. Only `inputs` and each full `plan` "
        "are omitted here for size; the API returns them. Raw floating-point values are retained.",
        "",
        "```json",
        json.dumps(excerpt, indent=2),
        "```",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = benchmark(args.repeats)
    if args.output is None:
        print(report)
    else:
        args.output.write_text(report, encoding="utf-8")
        print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
