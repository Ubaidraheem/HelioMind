"""Optional weather caches; no database dependency or implicit filesystem writes."""

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Protocol

from app.domain.weather import WeatherRequest, WeatherSeries


def cache_key(request: WeatherRequest) -> str:
    # The seed affects synthetic weather only; synthetic fallbacks are never cached.
    data = request.model_dump(mode="json", exclude={"seed"})
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"m2-weather-v1:{encoded}".encode()).hexdigest()


class WeatherCache(Protocol):
    def get(self, key: str) -> WeatherSeries | None: ...
    def put(self, key: str, series: WeatherSeries) -> None: ...


class MemoryWeatherCache:
    def __init__(self) -> None:
        self._entries: dict[str, WeatherSeries] = {}

    def get(self, key: str) -> WeatherSeries | None:
        return self._entries.get(key)

    def put(self, key: str, series: WeatherSeries) -> None:
        self._entries[key] = series


class JsonWeatherCache:
    """Explicit caller-selected directory; atomic replacement avoids partial cache reads."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def _path(self, key: str) -> Path:
        if re.fullmatch(r"[0-9a-f]{64}", key) is None:
            raise ValueError("cache keys must be SHA-256 hex strings")
        return self.directory / f"{key}.json"

    def get(self, key: str) -> WeatherSeries | None:
        path = self._path(key)
        try:
            content = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        return WeatherSeries.model_validate_json(content)

    def put(self, key: str, series: WeatherSeries) -> None:
        destination = self._path(key)
        self.directory.mkdir(parents=True, exist_ok=True)
        temporary: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.directory,
                prefix=f"{key}.",
                suffix=".tmp",
                delete=False,
            ) as stream:
                temporary = Path(stream.name)
                stream.write(series.model_dump_json())
            os.replace(temporary, destination)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
