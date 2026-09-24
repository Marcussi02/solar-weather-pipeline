"""Client for the free Open-Meteo API (no API key required)."""

import json
import time
import urllib.parse
import urllib.request
from datetime import date

from .sites import Site

BASE_URL = "https://api.open-meteo.com/v1/forecast"
DAILY_FIELDS = (
    "shortwave_radiation_sum",
    "sunshine_duration",
    "temperature_2m_max",
    "precipitation_sum",
)


class WeatherAPIError(RuntimeError):
    """Raised when the weather API cannot return usable data."""


def build_url(site: Site, day: date) -> str:
    params = {
        "latitude": site.latitude,
        "longitude": site.longitude,
        "daily": ",".join(DAILY_FIELDS),
        "timezone": "Asia/Kuala_Lumpur",
        "start_date": day.isoformat(),
        "end_date": day.isoformat(),
    }
    return f"{BASE_URL}?{urllib.parse.urlencode(params)}"


def fetch_daily(site: Site, day: date, retries: int = 3, timeout: int = 10) -> dict:
    """Return the raw JSON payload for one site and one day."""
    url = build_url(site, day)
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                return json.loads(resp.read())
        except Exception as exc:  # network errors, HTTP errors, bad JSON
            last_error = exc
            if attempt < retries:
                time.sleep(2 ** attempt)
    raise WeatherAPIError(f"{site.site_id}: failed after {retries} attempts: {last_error}")
