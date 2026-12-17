"""Compare identity/gzip wire bytes and end-to-end time on the same local API."""

import argparse
import gzip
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
        raise ValueError("benchmark requires a positive repeat count")
    db = Path(".pytest_cache") / f"m8-gzip-{uuid4()}.db"
    app = create_app(database_url=f"sqlite:///{db.resolve().as_posix()}")
    state = app.state.services
    assert isinstance(state, Services)
    payload = {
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
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    worker.start()
    samples: dict[tuple[str, str], list[tuple[float, int, int]]] = {}
    reference: dict[str, Any] | None = None
    identical_warm: bytes | None = None
    try:
        deadline = monotonic() + 10
        while not server.started and worker.is_alive() and monotonic() < deadline:
            sleep(0.01)
        if not server.started:
            raise RuntimeError("local benchmark server did not start")
        with httpx2.Client(
            base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=30
        ) as client:
            for cache in ("cold", "warm"):
                for _ in range(repeats):
                    for encoding in ("identity", "gzip"):
                        if cache == "cold":
                            state.simulation.clear_cache()
                        start = perf_counter()
                        with client.stream(
                            "POST",
                            "/api/compare",
                            json=payload,
                            headers={"Accept-Encoding": encoding},
                        ) as response:
                            response.raise_for_status()
                            wire = b"".join(response.iter_raw())
                            actual = response.headers.get("content-encoding", "identity")
                        assert actual == encoding
                        decoded = gzip.decompress(wire) if encoding == "gzip" else wire
                        body = json.loads(decoded)
                        elapsed = perf_counter() - start
                        assert body["cache"]["hit"] == (cache == "warm")
                        assert not body["metadata"]["fallback"]
                        if reference is None:
                            reference = body
                        for strategy, result in body["results"].items():
                            previous = reference["results"][strategy]
                            assert result["plan"]["kpis"] == previous["plan"]["kpis"]
                            assert result["plan"]["intervals"] == previous["plan"]["intervals"]
                        if cache == "warm":
                            if identical_warm is None:
                                identical_warm = decoded
                            assert decoded == identical_warm
                        samples.setdefault((cache, encoding), []).append(
                            (elapsed, len(wire), len(decoded))
                        )
    finally:
        server.should_exit = True
        worker.join(timeout=10)
        listener.close()
        if worker.is_alive():
            raise RuntimeError("local benchmark server did not stop")
    lines = [
        "# M8 gzip transport benchmark",
        "",
        f"{platform.platform()}, Python {platform.python_version()}. Real Uvicorn/localhost TCP, "
        f"{repeats} retained samples per cache/encoding pair, alternating identity then gzip. "
        "Household, Balanced, solar+battery, two zones, 96 steps, 2026-06-15 seed 42, offline. "
        "No competing tests. Startup/imports/Alembic excluded; request, response transfer, "
        "gzip decoding and JSON parsing included. Wire bytes are raw HTTP body bytes before "
        "decompression, excluding headers/chunk framing. Middleware minimum is 1024 bytes, "
        "compression level 6. This is an actual measurement, not a guarantee.",
        "",
        "| Cache | Encoding | Median s | Worst s | Body bytes min–max | Decoded bytes min–max |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for (cache, encoding), values in samples.items():
        times = [v[0] for v in values]
        sizes = [v[1] for v in values]
        decoded_sizes = [v[2] for v in values]
        lines.append(
            f"| {cache} | {encoding} | {median(times):.6f} | {max(times):.6f} | "
            f"{min(sizes):,}–{max(sizes):,} | {min(decoded_sizes):,}–{max(decoded_sizes):,} |"
        )
    identity = samples[("warm", "identity")][0][1]
    zipped = samples[("warm", "gzip")][0][1]
    lines += [
        "",
        f"Identical cached JSON: {identity:,} → {zipped:,} body bytes "
        f"(**{100 * (1 - zipped / identity):.3f}% smaller**, {identity / zipped:.2f}× reduction). "
        "All decoded warm bodies match byte for byte across encodings. All cold and warm "
        "strategy KPIs and all 96 physical intervals also match exactly. Only original cold "
        "retrieval/solver timing metadata can differ between new runs. No result changed.",
        "",
        "## Raw retained times (seconds)",
        "",
    ]
    for (cache, encoding), values in samples.items():
        lines.append(f"- {cache}/{encoding}: " + ", ".join(f"{v[0]:.6f}" for v in values))
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = benchmark(args.repeats)
    if args.output is None:
        print(result)
    else:
        args.output.write_text(result, encoding="utf-8")
        print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
