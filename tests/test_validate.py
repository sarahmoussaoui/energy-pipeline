import pandas as pd
import pandera.errors
import pytest

from energy_pipeline.validate import validate_hourly


def small_hourly_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=3, freq="h", tz="UTC"),
            "consumption_mw": [3000.0, 3100.0, 3200.0],
            "solar_mw": [0.0, 5.0, None],
            "wind_mw": [10.0, 12.0, 11.0],
            "thermal_mw": [100.0, 110.0, 120.0],
            "hydro_mw": [-20.0, 30.0, None],
            "temperature_c": [8.0, 9.5, 10.0],
            "wind_kmh": [12.0, 15.0, 9.0],
            "humidity_pct": [80.0, 75.0, 70.0],
        }
    )


def test_validate_hourly_accepts_a_correct_table():
    table = small_hourly_table()
    assert len(validate_hourly(table)) == 3


def test_validate_hourly_rejects_negative_consumption():
    table = small_hourly_table()
    table.loc[1, "consumption_mw"] = -40.0
    with pytest.raises(pandera.errors.SchemaErrors):
        validate_hourly(table)
