"""Turn raw weather data into solar metrics."""

from decimal import Decimal

# 1 kWh = 3.6 MJ. Daily irradiation in kWh/m² equals "peak sun hours".
MJ_PER_KWH = 3.6
# Typical performance ratio for a well-maintained rooftop PV system.
DEFAULT_PERFORMANCE_RATIO = 0.80


def summarise(payload: dict, performance_ratio: float = DEFAULT_PERFORMANCE_RATIO) -> dict:
    """Extract one day's values and derive solar metrics.

    Raises ValueError if the payload has no usable irradiation value.
    """
    daily = payload.get("daily") or {}
    radiation_mj = _first(daily, "shortwave_radiation_sum")
    if radiation_mj is None:
        raise ValueError("payload missing shortwave_radiation_sum")

    peak_sun_hours = radiation_mj / MJ_PER_KWH
    sunshine_s = _first(daily, "sunshine_duration")

    return {
        "date": _first(daily, "time"),
        "irradiation_kwh_m2": _dec(peak_sun_hours),
        "peak_sun_hours": _dec(peak_sun_hours),
        "est_yield_kwh_per_kwp": _dec(peak_sun_hours * performance_ratio),
        "sunshine_hours": _dec(sunshine_s / 3600) if sunshine_s is not None else None,
        "temp_max_c": _dec(_first(daily, "temperature_2m_max")),
        "precipitation_mm": _dec(_first(daily, "precipitation_sum")),
    }


def _first(daily: dict, key: str):
    values = daily.get(key) or [None]
    return values[0]


def _dec(value) -> Decimal | None:
    # DynamoDB rejects floats, so store numbers as Decimal.
    return None if value is None else Decimal(str(round(value, 2)))
