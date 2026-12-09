from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow
import pandas as pd

from energy_pipeline import features
from energy_pipeline.train import CLUSTERING_NAME, TRACKING_URI, load_hourly

mlflow.set_tracking_uri(TRACKING_URI)
profiles = features.daily_profiles(load_hourly())

K4_RUN_ID = "11ce878f14d9444ca03815720b6c4273"  # from the MLflow interface

models = {
    "k2": mlflow.sklearn.load_model(f"models:/{CLUSTERING_NAME}/latest"),
    "k4": mlflow.sklearn.load_model(f"runs:/{K4_RUN_ID}/model"),
}

for name, model in models.items():
    labels = pd.Series(
        model.predict(profiles), index=pd.to_datetime(profiles.index), name="cluster"
    )
    print(f"\n===== {name} =====")
    print(pd.crosstab(labels.index.month, labels, rownames=["month"]))
    weekend = pd.Series(labels.index.dayofweek >= 5, index=labels.index, name="weekend")
    print(pd.crosstab(weekend, labels))

    mean_profiles = profiles.groupby(labels.values).mean().T
    mean_profiles.index = range(24)
    ax = mean_profiles.plot(marker="o", figsize=(9, 5))
    ax.set_xlabel("local hour")
    ax.set_ylabel("consumption / daily mean")
    ax.set_title(f"Mean daily profile per cluster ({name})")
    ax.legend(title="cluster")
    Path("reports").mkdir(exist_ok=True)
    plt.savefig(f"reports/cluster_profiles_{name}.png", dpi=120, bbox_inches="tight")
    plt.close()
