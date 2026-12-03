"""Build browsing sessions independently for each browser/profile."""

import os
import pandas as pd
from urllib.parse import urlparse

from src.config.paths import CLEAN_HISTORY, SESSION_HISTORY

SESSION_TIMEOUT_SECONDS = 900


def get_domain(url):
    try:
        return (urlparse(str(url)).hostname or "").lower().removeprefix("www.")
    except (TypeError, ValueError):
        return ""


def main():
    print("\\n========== SESSION BUILDING ==========")
    if not os.path.isfile(CLEAN_HISTORY):
        raise FileNotFoundError(CLEAN_HISTORY)

    df = pd.read_csv(CLEAN_HISTORY)
    required = {"timestamp", "url"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if df.empty:
        raise ValueError("Cleaned history is empty.")

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp", "url"]).copy()
    if df.empty:
        raise ValueError("No valid timestamp/URL rows remain.")

    df["url"] = df["url"].astype(str)
    df["domain"] = df["url"].map(get_domain)

    for col in ("browser", "profile"):
        if col not in df.columns:
            df[col] = "unknown"
        df[col] = (
            df[col].fillna("unknown").astype(str).str.strip()
            .replace("", "unknown")
        )

    if "category" not in df.columns:
        df["category"] = "Unknown"
    df["category"] = df["category"].fillna("Unknown").astype(str)

    df = df.sort_values(
        ["browser", "profile", "timestamp"]
    ).reset_index(drop=True)

    group_cols = ["browser", "profile"]
    gaps = df.groupby(group_cols, sort=False)["timestamp"].diff().dt.total_seconds()
    df["new_session"] = gaps.isna() | (gaps > SESSION_TIMEOUT_SECONDS)

    df["session_id"] = (
        df["new_session"]
        .groupby([df[col] for col in group_cols], sort=False)
        .cumsum()
        .astype(int)
    )

    profile_keys = df[group_cols].astype(str).agg("|".join, axis=1)
    df["session_key"] = profile_keys + "|S" + df["session_id"].astype(str)

    grouped = df.groupby("session_key", sort=False)
    df["domain_switch"] = (
        df["domain"].ne(grouped["domain"].shift()).astype(int)
    )
    df["category_switch"] = (
        df["category"].ne(grouped["category"].shift()).astype(int)
    )

    first_rows = grouped.cumcount().eq(0)
    df.loc[first_rows, ["domain_switch", "category_switch"]] = 0

    grouped = df.groupby("session_key", sort=False)
    df["pages_visited"] = grouped["url"].transform("count")
    df["unique_domains"] = grouped["domain"].transform(
        lambda s: s[s.ne("")].nunique()
    )
    df["domain_switches"] = grouped["domain_switch"].transform("sum")
    df["category_switches"] = grouped["category_switch"].transform("sum")
    df["session_duration"] = grouped["timestamp"].transform(
        lambda s: max((s.max() - s.min()).total_seconds(), 1.0)
    )

    counts = (
        df.groupby(["session_key", "category"], dropna=False)
        .size().rename("n").reset_index()
        .sort_values(
            ["session_key", "n", "category"],
            ascending=[True, False, True]
        )
        .drop_duplicates("session_key")
    )
    dominant = counts.set_index("session_key")["category"]
    df["dominant_category"] = df["session_key"].map(dominant).fillna("Unknown")

    df["session_complexity"] = (
        df["pages_visited"]
        + 2 * df["domain_switches"]
        + 2 * df["category_switches"]
    )
    df["engagement_level"] = pd.cut(
        df["session_complexity"],
        bins=[-1, 4, 14, float("inf")],
        labels=["low", "medium", "high"]
    ).astype(str)
    df["start_hour"] = grouped["timestamp"].transform("min").dt.hour

    os.makedirs(os.path.dirname(SESSION_HISTORY), exist_ok=True)
    df.to_csv(SESSION_HISTORY, index=False)

    print("Event rows:", len(df))
    print("Sessions:", df["session_key"].nunique())
    print("Browser/profile pairs:", df[group_cols].drop_duplicates().shape[0])
    print("Session timeout:", SESSION_TIMEOUT_SECONDS, "seconds")
    print("Saved:", SESSION_HISTORY)


if __name__ == "__main__":
    main()
