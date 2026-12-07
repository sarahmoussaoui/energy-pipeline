import pandas as pd

from energy_pipeline.transform import clean_consumption, clean_weather


def raw_consumption(rows):
    """rows: list of (date_heure, nature, consommation)."""

    df = pd.DataFrame(
        rows,
        columns=["date_heure", "nature", "consommation"],
    )

    for column in ["thermique", "eolien", "solaire", "hydraulique"]:
        df[column] = 10

    return df


def test_clean_consumption_averages_within_the_hour():
    raw = raw_consumption(
        [
            ("2025-01-01T00:00:00+00:00", "Données définitives", 3000),
            ("2025-01-01T00:30:00+00:00", "Données définitives", 4000),
        ]
    )

    assert clean_consumption(raw).loc[0, "consumption_mw"] == 3500.0


def test_clean_consumption_prefers_consolidated():
    raw = raw_consumption(
        [
            ("2025-01-01T00:00:00+00:00", "Données temps réel", 9999),
            ("2025-01-01T00:00:00+00:00", "Données consolidées", 3000),
        ]
    )

    result = clean_consumption(raw)

    assert len(result) == 1
    assert result.loc[0, "consumption_mw"] == 3000.0


def test_clean_consumption_converts_text_numbers():
    raw = raw_consumption(
        [
            ("2025-01-01T00:00:00+00:00", "Données définitives", "3000"),
        ]
    )

    result = clean_consumption(raw)

    assert result.loc[0, "consumption_mw"] == 3000.0


def test_clean_consumption_handles_dst_transition():
    timestamps = pd.date_range(
        start="2025-03-30T00:00",
        end="2025-03-30T23:30",
        freq="30min",
        tz="UTC",
    )

    raw = raw_consumption(
        [(timestamp.isoformat(), "Données définitives", 3000) for timestamp in timestamps]
    )

    result = clean_consumption(raw)

    assert len(result) == 24
    assert result["timestamp"].nunique() == 24


def test_wind_speed_negative_is_deleted():
    raw = pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=3, freq="H"),
            "wind_speed_10m": [10, -5, 15],
            "temperature_2m": [20, 21, 22],
            "relative_humidity_2m": [50, 55, 60],
        }
    )

    result = clean_weather(raw)

    assert len(result) == 2
    assert (result["wind_kmh"] >= 0).all()
