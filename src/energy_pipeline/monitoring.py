
"""
Watch the data: is it fresh, is it complete, has it drifted?

python -m energy_pipeline.monitoring writes reports/monitoring.html and .json

python -m energy_pipeline.monitoring --check does the same, and exits with code 1 if a check fails.
"""

import argparse
import json
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset, DataSummaryPreset

from energy_pipeline.config import PROJECT_ROOT, load_config
from energy_pipeline.pipeline import OUTPUT_NAME

import joblib
from sklearn.metrics import precision_score, recall_score

from energy_pipeline import features, kpis

logger = logging.getLogger("energy_pipeline")

REPORTS_DIR = PROJECT_ROOT / "reports"
MAX_AGE_HOURS = 72  # older than this, the table is called stale
MAX_MISSING_HOURS_SHARE = 0.02  # share of hours absent from the last 30 days
CURRENT_DAYS = 30  # the recent period that is examined
MODELS_DIR = PROJECT_ROOT / "models"
CLASSIFIER_NAME = "high-demand-classifier"
CLUSTERING_NAME = "daily-profile-clusters"

MONITORED_COLUMNS = [
    "consumption_mw",
    "temperature_c",
    "wind_kmh",
    "humidity_pct",
    "solar_mw",
]

DRIFT_METHOD = "wasserstein"  # a distance between the two distributions: larger = more drift


def freshness(hourly: pd.DataFrame, now: datetime | None = None) -> dict:
    """Age of the most recent row, in hours."""
    now = now or datetime.now(UTC)
    last = hourly["timestamp"].max()
    age_hours = (pd.Timestamp(now) - last).total_seconds() / 3600

    return {
        "last_timestamp": last.isoformat(),
        "age_hours": round(age_hours, 1),
        "ok": age_hours <= MAX_AGE_HOURS,
    }


def completeness(hourly: pd.DataFrame, days: int = CURRENT_DAYS) -> dict:
    """Share of hours missing from the last `days` days of the table."""
    end = hourly["timestamp"].max()
    expected = pd.date_range(
        end - pd.Timedelta(days=days) + pd.Timedelta(hours=1),
        end,
        freq="1h",
    )

    present = hourly.loc[
        hourly["timestamp"] >= expected[0],
        "timestamp",
    ].nunique()

    missing_share = 1 - present / len(expected)

    return {
        "expected_hours": len(expected),
        "missing_hours": len(expected) - present,
        "missing_share": round(missing_share, 4),
        "ok": missing_share <= MAX_MISSING_HOURS_SHARE,
    }


def split_reference_current(
    hourly: pd.DataFrame, days: int = CURRENT_DAYS
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Current = the last `days` days. Reference = the same calendar days one year
    earlier.

    Comparing December with July would always "drift": the weather has seasons.
    Comparing a period with the same period of the previous year asks a fairer question.
    """
    end = hourly["timestamp"].max()
    start = end - pd.Timedelta(days=days)

    current = hourly[hourly["timestamp"] > start]

    one_year = pd.Timedelta(days=365)

    reference = hourly[
        (hourly["timestamp"] > start - one_year)
        & (hourly["timestamp"] <= end - one_year)
    ]

    return reference, current


def drift_report(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    html_path: Path,
) -> dict:
    """Run Evidently on the monitored columns, save the HTML page, return drift per
    column."""
    # The method is chosen explicitly. Left alone, Evidently picks a test according to
    # the number of rows, and the meaning of the score changes with it (a p-value is
    # "drift when small", a distance is "drift when large").

    report = Report(
        [
            DataDriftPreset(
                columns=MONITORED_COLUMNS,
                method=DRIFT_METHOD,
            ),
            DataSummaryPreset(),
        ]
    )

    snapshot = report.run(
        current[MONITORED_COLUMNS],
        reference[MONITORED_COLUMNS],
    )

    html_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot.save_html(str(html_path))

    drifted = {}

    for metric in snapshot.dict()["metrics"]:
        config = metric.get("config", {})

        if str(config.get("type", "")).endswith("ValueDrift"):
            value, threshold = (
                float(metric["value"]),
                float(config["threshold"]),
            )

            drifted[config["column"]] = {
                "score": round(value, 4),
                "threshold": threshold,
                "drifted": value > threshold,
            }

    return drifted

def load_exported(name: str, models_dir: Path = MODELS_DIR):
    """Return (model, card) from models/, or (None, None) when it has not been exported."""
    model_path, card_path = models_dir / f"{name}.joblib", models_dir / f"{name}.json"
    if not model_path.exists():
        return None, None
    return joblib.load(model_path), json.loads(card_path.read_text(encoding="utf-8"))


def classifier_performance(
    hourly: pd.DataFrame, model, card: dict, days: int = CURRENT_DAYS
) -> dict:
    """Precision and recall of the exported classifier on the last `days` days of the table.

    The true label of a day is known once the day is over: its mean consumption is compared
    with the threshold stored on the model card (the one the model was trained with).
    """
    table = features.build_daily_features(kpis.daily_summary(hourly))
    dates = pd.to_datetime(table["date"])
    recent = table[dates > dates.max() - pd.Timedelta(days=days)]

    threshold = float(card["params"]["threshold_mw"])
    y_true = (recent["mean_mw"] > threshold).astype(int)
    y_pred = model.predict(recent[features.CLASSIFIER_FEATURES])

    # precision is undefined with no predicted positive, recall with no real positive
    precision = precision_score(y_true, y_pred, zero_division=0) if y_pred.sum() else None
    recall = recall_score(y_true, y_pred, zero_division=0) if y_true.sum() else None
    return {
        "days": len(recent),
        "high_demand_days": int(y_true.sum()),
        "predicted_high_demand_days": int(y_pred.sum()),
        "precision": None if precision is None else round(float(precision), 3),
        "recall": None if recall is None else round(float(recall), 3),
        "card_precision": card["metrics"].get("precision"),
        "card_recall": card["metrics"].get("recall"),
    }


def cluster_shares(hourly: pd.DataFrame, model, card: dict, days: int = CURRENT_DAYS) -> dict:
    """Share of each cluster in the last `days` days and in the same days one year earlier."""
    n_clusters = int(card["params"]["n_clusters"])
    reference, current = split_reference_current(hourly, days)

    def shares(part: pd.DataFrame) -> dict:
        profiles = features.daily_profiles(part)
        if profiles.empty:
            return {"days": 0}
        counts = pd.Series(model.predict(profiles)).value_counts(normalize=True)
        result = {str(k): round(float(counts.get(k, 0.0)), 3) for k in range(n_clusters)}
        return {"days": len(profiles), **result}

    return {"reference": shares(reference), "current": shares(current)}

def run(
    reports_dir: Path = REPORTS_DIR,
    now: datetime | None = None,
) -> dict:
    """Compute every check, write reports/monitoring.html and
    reports/monitoring.json."""
    hourly = pd.read_parquet(
        load_config().data_dir / "processed" / OUTPUT_NAME
    )

    reference, current = split_reference_current(hourly)

    summary = {
        "generated_at": (now or datetime.now(UTC)).isoformat(timespec="seconds"),
        "rows": len(hourly),
        "freshness": freshness(hourly, now),
        "completeness": completeness(hourly),
        "reference_period": [
            str(reference["timestamp"].min()),
            str(reference["timestamp"].max()),
        ],
        "current_period": [
            str(current["timestamp"].min()),
            str(current["timestamp"].max()),
        ],
        "drift": drift_report(
            reference,
            current,
            reports_dir / "monitoring.html",
        ),
    }

    classifier, card = load_exported(CLASSIFIER_NAME)
    if classifier is not None:
        summary["classifier"] = classifier_performance(hourly, classifier, card)
    clustering, card = load_exported(CLUSTERING_NAME)
    if clustering is not None:
        summary["clusters"] = cluster_shares(hourly, clustering, card)

    (reports_dir / "monitoring.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    return summary


def failed_checks(summary: dict) -> list[str]:
    """The checks that must stop the scheduled workflow. Drift is reported, not
    blocking."""
    problems = []

    if not summary["freshness"]["ok"]:
        problems.append(
            f"data is stale: last row is {summary['freshness']['age_hours']} h old"
        )

    if not summary["completeness"]["ok"]:
        problems.append(
            f"{summary['completeness']['missing_hours']} hours missing in 30 days"
        )

    return problems


def main() -> None:
    parser = argparse.ArgumentParser(description="Monitor the hourly table.")

    parser.add_argument(
        "--check",
        action="store_true",
        help="exit with code 1 if a check fails",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    summary = run()

    logger.info("freshness: %s", summary["freshness"])
    logger.info("completeness: %s", summary["completeness"])

    for column, result in summary["drift"].items():
        logger.info("drift %s: %s", column, result)

    problems = failed_checks(summary)

    for problem in problems:
        logger.error("CHECK FAILED: %s", problem)

    if args.check and problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
