"""
Build Training Dataset for SafeEdge AI

Author: Dev Bansal

This script:
1. Reads all required CSV files
2. Performs feature engineering
3. Merges features
4. Generates training_dataset.csv
"""

from pathlib import Path
import pandas as pd

# ======================================================
# Paths
# ======================================================

BASE_DIR = Path(__file__).resolve().parents[3]

DATA_DIR = BASE_DIR / "data_simulation" / "db" / "seed"

OUTPUT_FILE = BASE_DIR / "training_dataset.csv"


# ======================================================
# Helper
# ======================================================

def load_csv(filename):
    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(path)

    print(f"Loading {filename}")

    return pd.read_csv(path)


# ======================================================
# Feature Engineering
# ======================================================

def build_sensor_features(sensor_df):

    sensor_features = (
        sensor_df
        .groupby("zone_id")
        .agg(
            lel_pct=("value", "mean")
        )
        .reset_index()
    )

    return sensor_features


def build_worker_features(worker_df):

    worker_features = (
        worker_df
        .groupby("zone_id")
        .agg(worker_count=("worker_id", "count"))
        .reset_index()
    )

    return worker_features


def build_alarm_features(alarm_df):

    alarm_df["critical_alarm"] = (
        alarm_df["severity"]
        .astype(str)
        .str.upper()
        .eq("CRITICAL")
        .astype(int)
    )

    alarm_features = (
        alarm_df
        .groupby("zone_id")
        .agg(
            alarm_count=("alarm_id", "count"),
            critical_alarm_count=("critical_alarm", "sum")
        )
        .reset_index()
    )

    return alarm_features


def build_maintenance_features(maintenance_df):

    maintenance_features = (
        maintenance_df
        .groupby("zone_id")
        .agg(
            maintenance_count=("maintenance_id", "count")
        )
        .reset_index()
    )

    return maintenance_features


def build_cctv_features(cctv_df):

    cctv_df["event_type"] = (
        cctv_df["event_type"]
        .astype(str)
        .str.lower()
    )

    cctv_df["count"] = 1

    cctv_features = (
        cctv_df
        .pivot_table(
            index="zone_id",
            columns="event_type",
            values="count",
            aggfunc="sum",
            fill_value=0
        )
        .reset_index()
    )

    cctv_features.columns.name = None

    return cctv_features

def build_scada_features(scada_df):

    scada_df["metric"] = (
        scada_df["sensor_id"]
        .str.split("-")
        .str[0]
        .str.lower()
    )

    scada_features = (
        scada_df
        .pivot_table(
            index="zone_id",
            columns="metric",
            values="value",
            aggfunc="mean"
        )
        .reset_index()
    )

    scada_features.columns.name = None

    return scada_features


# ======================================================
# Merge
# ======================================================

def merge_features(
        risk_df,
        sensor,
        scada,
        worker,
        alarm,
        maintenance,
        cctv
):

    df = risk_df.copy()

    dfs = [
        sensor,
        scada,
        worker,
        alarm,
        maintenance,
        cctv
    ]

    for feature_df in dfs:

        df = df.merge(
            feature_df,
            on="zone_id",
            how="left"
        )

    df.fillna(0, inplace=True)

    return df


# ======================================================
# Main
# ======================================================

def main():

    sensor_df = load_csv("sensor_reading.csv")

    cctv_df = load_csv("cctv_event.csv")

    worker_df = load_csv("worker_location.csv")

    alarm_df = load_csv("plc_alarm_event.csv")

    maintenance_df = load_csv("maintenance_record.csv")

    risk_df = load_csv("compound_risk_event.csv")

    scada_df = load_csv("scada_tag_reading.csv")

    print("\nBuilding Features...")

    sensor_features = build_sensor_features(sensor_df)

    worker_features = build_worker_features(worker_df)

    alarm_features = build_alarm_features(alarm_df)

    maintenance_features = build_maintenance_features(
        maintenance_df
    )

    cctv_features = build_cctv_features(cctv_df)

    scada_features = build_scada_features(scada_df)

    print("Merging datasets...")

    training_df = merge_features(
        risk_df,
        sensor_features,
        scada_features,
        worker_features,
        alarm_features,
        maintenance_features,
        cctv_features
    )

    training_df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\nTraining Dataset Generated Successfully")

    print(training_df.head())

    print("\nShape :", training_df.shape)

    print("\nSaved To")

    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()