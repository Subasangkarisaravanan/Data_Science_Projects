"""Create session-level browsing and RAM/CPU features."""

import os
import numpy as np
import pandas as pd

from src.config.paths import SESSION_HISTORY, MERGED_DATA, SESSION_FEATURES


def safe_divide(numerator, denominator):
    if pd.isna(numerator) or pd.isna(denominator) or denominator == 0:
        return np.nan
    return numerator / denominator


def main():
    print("\\n========== SESSION FEATURE ENGINEERING ==========")

    for path in (SESSION_HISTORY, MERGED_DATA):
        if not os.path.isfile(path):
            raise FileNotFoundError(path)

    history = pd.read_csv(SESSION_HISTORY)
    merged = pd.read_csv(MERGED_DATA)

    if history.empty:
        raise ValueError("Session history is empty.")
    if "session_key" not in history or "session_key" not in merged:
        raise ValueError("Both datasets must contain session_key.")

    session_fields = [
        "session_duration", "pages_visited", "unique_domains",
        "domain_switches", "category_switches", "session_complexity",
        "dominant_category", "start_hour", "browser", "profile",
        "engagement_level",
    ]
    available = [c for c in session_fields if c in history.columns]

    sessions = (
        history.groupby("session_key", sort=False)[available]
        .first()
        .reset_index()
        .rename(columns={
            "session_key": "session_id",
            "session_duration": "session_length",
        })
    )

    numeric_fields = [
        "session_length", "pages_visited", "unique_domains",
        "domain_switches", "category_switches", "session_complexity",
        "start_hour",
    ]
    for col in numeric_fields:
        if col not in sessions:
            sessions[col] = 0
        sessions[col] = pd.to_numeric(sessions[col], errors="coerce").fillna(0)

    metric_cols = ["ram_used_mb", "browser_ram_mb", "cpu_percent"]
    for col in metric_cols:
        if col not in merged:
            merged[col] = np.nan
        merged[col] = pd.to_numeric(merged[col], errors="coerce")

    valid = merged[merged[metric_cols].notna().any(axis=1)].copy()

    if valid.empty:
        ram_features = pd.DataFrame(columns=[
            "session_key", "avg_ram", "peak_ram", "avg_browser_ram",
            "peak_browser_ram", "avg_cpu", "max_cpu", "matched_sample_count",
        ])
    else:
        # Count distinct matched event rows, not timestamp non-null values
        # within a single metric. This preserves sample count semantics.
        ram_features = (
            valid.groupby("session_key")
            .agg(
                avg_ram=("ram_used_mb", "mean"),
                peak_ram=("ram_used_mb", "max"),
                avg_browser_ram=("browser_ram_mb", "mean"),
                peak_browser_ram=("browser_ram_mb", "max"),
                avg_cpu=("cpu_percent", "mean"),
                max_cpu=("cpu_percent", "max"),
                matched_sample_count=("timestamp", "size"),
            )
            .reset_index()
        )

    sessions = sessions.merge(
        ram_features,
        left_on="session_id",
        right_on="session_key",
        how="left",
    )
    sessions.drop(columns=["session_key"], inplace=True, errors="ignore")

    ram_feature_cols = [
        "avg_ram", "peak_ram", "avg_browser_ram", "peak_browser_ram",
        "avg_cpu", "max_cpu",
    ]
    for col in ram_feature_cols:
        if col not in sessions:
            sessions[col] = np.nan

    sessions["matched_sample_count"] = (
        sessions["matched_sample_count"].fillna(0).astype(int)
    )

    sessions["ram_per_page"] = sessions.apply(
        lambda r: safe_divide(r["avg_browser_ram"], r["pages_visited"]), axis=1
    )
    sessions["ram_per_domain"] = sessions.apply(
        lambda r: safe_divide(r["avg_browser_ram"], r["unique_domains"]), axis=1
    )
    sessions["ram_per_switch"] = sessions.apply(
        lambda r: safe_divide(r["avg_browser_ram"], r["domain_switches"]), axis=1
    )
    sessions["session_intensity"] = (
        sessions["pages_visited"]
        + 2 * sessions["domain_switches"]
        + 2 * sessions["category_switches"]
    )
    sessions["efficiency_score"] = sessions.apply(
        lambda r: safe_divide(r["pages_visited"], r["session_length"]), axis=1
    )
    sessions["ram_efficiency"] = sessions.apply(
        lambda r: safe_divide(r["pages_visited"], r["avg_browser_ram"]), axis=1
    )

    # Use a global 75th percentile among sessions with measured browser RAM.
    # Keep unknown sessions as NaN rather than treating them as low RAM.
    sessions["high_ram_usage"] = np.nan
    measured = sessions["avg_browser_ram"].notna()
    if measured.any():
        threshold = sessions.loc[measured, "avg_browser_ram"].quantile(0.75)
        sessions.loc[measured, "high_ram_usage"] = (
            sessions.loc[measured, "avg_browser_ram"] >= threshold
        ).astype(int)

    os.makedirs(os.path.dirname(SESSION_FEATURES), exist_ok=True)
    sessions.to_csv(SESSION_FEATURES, index=False)

    print("Sessions:", len(sessions))
    print("Sessions with RAM matches:", int((sessions.matched_sample_count > 0).sum()))
    print("Sessions without RAM matches:", int((sessions.matched_sample_count == 0).sum()))
    for col in ram_feature_cols:
        print(f"{col} available:", int(sessions[col].notna().sum()))
    print("Saved:", SESSION_FEATURES)


if __name__ == "__main__":
    main()
