from datetime import UTC, datetime

import pandas as pd

from energy_pipeline.monitoring import completeness, freshness
from energy_pipeline.monitoring import completeness, failed_checks, freshness

def hourly(start: str, hours: int) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "timestamp": pd.date_range(
                start, periods=hours, freq="1h", tz="UTC"
            )
        }
    )


def test_freshness_ok_when_recent():
    table = hourly("2026-01-01", 24)  # last row: 1 January, 23:00
    result = freshness(
        table,
        now=datetime(2026, 1, 2, 11, 0, tzinfo=UTC),
    )

    assert result["age_hours"] == 12.0
    assert result["ok"]

def test_freshness_fails_when_nine_days_old():
    table = hourly("2026-01-01", 24)  # last row: 1 January, 23:00
    result = freshness(
        table,
        now=datetime(2026, 1, 10, 23, 0, tzinfo=UTC),  # nine days later
    )

    assert result["age_hours"] == 216.0  # 9 * 24, above the limit of 72
    assert not result["ok"]


def test_completeness_counts_two_missing_days():
    table = hourly("2026-01-01", 40 * 24)  # 40 days, last row: 9 February, 23:00
    removed = table["timestamp"].dt.strftime("%Y-%m-%d").isin(["2026-02-05", "2026-02-06"])
    result = completeness(table[~removed])

    assert result["expected_hours"] == 720
    assert result["missing_hours"] == 48
    assert not result["ok"]  # 48 / 720 = 6.7 %, above the limit of 2 %


def test_failed_checks_blocks_on_freshness_but_not_on_drift():
    def summary(fresh_ok: bool, drifted: bool) -> dict:
        return {
            "freshness": {"ok": fresh_ok, "age_hours": 12.0 if fresh_ok else 216.0},
            "completeness": {"ok": True, "missing_hours": 0},
            "drift": {"temperature_c": {"score": 0.4, "threshold": 0.1, "drifted": drifted}},
        }

    problems = failed_checks(summary(fresh_ok=False, drifted=False))
    assert len(problems) == 1
    assert "stale" in problems[0]

    assert failed_checks(summary(fresh_ok=True, drifted=True)) == []