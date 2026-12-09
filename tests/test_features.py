import pandas as pd
import pytest

from energy_pipeline.features import (
    build_daily_features,
    make_target,
    time_split,
)


@pytest.fixture
def daily_table():
    dates = pd.date_range("2026-01-01", periods=30, freq="D")
    return pd.DataFrame(
        {
            "date": dates,
            "mean_temperature_c": [10.0] * 30,
            "mean_mw": [3000 + 10 * i for i in range(30)],
        }
    )


def test_build_daily_features_lags(daily_table):
    features = build_daily_features(daily_table)

    first_row = features.iloc[0]

    assert first_row["date"] == pd.Timestamp("2026-01-08")
    assert first_row["mean_mw_lag1"] == 3060
    assert first_row["mean_mw_lag7"] == 3000


def test_time_split_preserves_chronological_order(daily_table):
    features = build_daily_features(daily_table)

    train, test = time_split(features, test_days=5)

    assert train["date"].max() < test["date"].min()


def test_make_target_raises_when_test_has_one_class(daily_table):
    features = build_daily_features(daily_table)

    train, test = time_split(features, test_days=5)

    with pytest.raises(ValueError, match="only one class"):
        make_target(train, test)
