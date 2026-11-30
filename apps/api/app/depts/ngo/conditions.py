"""Free, keyless weather for event go/no-go: Open-Meteo forecast + marine, Nominatim geocoding.

Weather is fetched on demand and never stored. Callers must not hold a DB transaction
during these calls (commit first). `http_client` is replaceable in tests.
"""

from dataclasses import dataclass
from datetime import date
from typing import Any

import httpx

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"
GEOCODE_URL = "https://nominatim.openstreetmap.org/search"
TIMEOUT_SECONDS = 10.0
MAX_BYTES = 200_000
USER_AGENT = "MySoulAI-NGO/1.0 (personal volunteer planning)"
VIZAG = (17.7, 83.3)  # city centre, used when a place cannot be found
FORECAST_DAYS = 16
ATTRIBUTION = "Weather data by Open-Meteo.com (CC BY 4.0); places by OpenStreetMap (ODbL)"


class ConditionsError(Exception):
    """A source could not be reached or read; the message is safe to show."""


@dataclass(frozen=True)
class Forecast:
    precipitation_probability_max: float | None
    temperature_max: float | None
    uv_index_max: float | None


def http_client() -> httpx.Client:
    """Separate function so tests can swap in a simulated network."""
    return httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT_SECONDS)


def _get_json(url: str, params: dict[str, str]) -> Any:
    try:
        with http_client() as client:
            response = client.get(url, params=params)
    except httpx.HTTPError as error:
        raise ConditionsError("source unreachable") from error
    if response.status_code != 200 or len(response.content) > MAX_BYTES:
        raise ConditionsError(f"source answered {response.status_code}")
    try:
        return response.json()
    except ValueError as error:
        raise ConditionsError("source sent unreadable data") from error


def _first_number(daily: Any, key: str) -> float | None:
    if not isinstance(daily, dict):
        raise ConditionsError("unexpected answer")
    values = daily.get(key)
    if not isinstance(values, list) or not values:
        return None
    value = values[0]
    return float(value) if isinstance(value, int | float) and not isinstance(value, bool) else None


def forecast(lat: float, lon: float, day: date) -> Forecast:
    data = _get_json(
        FORECAST_URL,
        {
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "daily": "precipitation_probability_max,temperature_2m_max,uv_index_max",
            "timezone": "Asia/Kolkata",
            "start_date": day.isoformat(),
            "end_date": day.isoformat(),
        },
    )
    daily = data.get("daily") if isinstance(data, dict) else None
    return Forecast(
        precipitation_probability_max=_first_number(daily, "precipitation_probability_max"),
        temperature_max=_first_number(daily, "temperature_2m_max"),
        uv_index_max=_first_number(daily, "uv_index_max"),
    )


def max_wave_height(lat: float, lon: float, day: date) -> float | None:
    data = _get_json(
        MARINE_URL,
        {
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "daily": "wave_height_max",
            "timezone": "Asia/Kolkata",
            "start_date": day.isoformat(),
            "end_date": day.isoformat(),
        },
    )
    return _first_number(data.get("daily") if isinstance(data, dict) else None, "wave_height_max")


def geocode(place: str) -> tuple[float, float] | None:
    """First Nominatim match for the place in Visakhapatnam; None if not found or down."""
    try:
        data = _get_json(
            GEOCODE_URL,
            {"q": f"{place}, Visakhapatnam, India", "format": "json", "limit": "1"},
        )
    except ConditionsError:
        return None
    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        return None
    try:
        lat, lon = float(data[0]["lat"]), float(data[0]["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon
