from decimal import Decimal

import pytest

from solar_pipeline.metrics import summarise


def payload(radiation=16.58, sunshine=24365.65):
    return {
        "daily": {
            "time": ["2026-09-23"],
            "shortwave_radiation_sum": [radiation],
            "sunshine_duration": [sunshine],
            "temperature_2m_max": [32.0],
            "precipitation_sum": [5.3],
        }
    }


def test_converts_mj_to_peak_sun_hours():
    result = summarise(payload(radiation=18.0))
    assert result["peak_sun_hours"] == Decimal("5.0")
    assert result["est_yield_kwh_per_kwp"] == Decimal("4.0")  # 5.0 * 0.8


def test_sunshine_seconds_to_hours():
    result = summarise(payload(sunshine=36000))
    assert result["sunshine_hours"] == Decimal("10.0")


def test_custom_performance_ratio():
    result = summarise(payload(radiation=18.0), performance_ratio=0.75)
    assert result["est_yield_kwh_per_kwp"] == Decimal("3.75")


def test_missing_radiation_raises():
    with pytest.raises(ValueError):
        summarise({"daily": {"time": ["2026-09-23"]}})


def test_optional_fields_can_be_missing():
    data = {"daily": {"time": ["2026-09-23"], "shortwave_radiation_sum": [10.8]}}
    result = summarise(data)
    assert result["peak_sun_hours"] == Decimal("3.0")
    assert result["sunshine_hours"] is None
