"""Generate concise, data-grounded behavior insights."""
import os
import pandas as pd
from src.config.paths import DATA_DIR, SESSION_HISTORY

FEATURES = os.path.join(DATA_DIR, "processed", "session_features.csv")
ANOMALIES = os.path.join(DATA_DIR, "processed", "session_anomalies.csv")
OUTPUT = os.path.join(DATA_DIR, "processed", "behavior_insights.txt")


def load(path):
    return pd.read_csv(path) if os.path.exists(path) else pd.DataFrame()


def main():
    sessions, features, anomalies = load(SESSION_HISTORY), load(FEATURES), load(ANOMALIES)
    insights = []
    if sessions.empty:
        insights.append("No browsing sessions are available.")
    else:
        category_col = "category" if "category" in sessions else "dominant_category"
        if category_col in sessions:
            cats = sessions[category_col].fillna("Unknown").astype(str).str.casefold()
            counts = cats.value_counts()
            insights.append(f"Most common page category: {counts.index[0].title()} ({counts.iloc[0]} visits).")
            education = cats.isin(["education", "learning"]).mean() * 100
            insights.append(f"Education/learning pages account for {education:.1f}% of page visits.")
        if "session_key" in sessions:
            insights.append(f"Total distinct sessions: {sessions['session_key'].nunique()}.")
        elif "session_id" in sessions:
            insights.append(f"Total distinct sessions: {sessions['session_id'].nunique()}.")
    if not features.empty:
        if "session_length" in features:
            duration = pd.to_numeric(features["session_length"], errors="coerce")
            insights.append(f"Median session duration: {duration.median()/60:.1f} minutes.")
        if "avg_ram" in features and pd.to_numeric(features["avg_ram"], errors="coerce").notna().any():
            insights.append(f"Average RAM during matched sessions: {pd.to_numeric(features['avg_ram'], errors='coerce').mean():.0f} MB.")
        else:
            insights.append("RAM/session correlation cannot currently be interpreted because no contemporaneous RAM samples matched.")
    if not anomalies.empty and "is_anomaly" in anomalies:
        flags = anomalies["is_anomaly"].astype(str).str.lower().isin(["true", "1", "yes"])
        insights.append(f"Autoencoder flagged {int(flags.sum())} sessions for review.")
    insights.append("Anomaly flags indicate unusual feature patterns and should be reviewed in context.")
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write("\n".join(insights) + "\n")
    print("\n".join(insights))
    print(f"Saved: {OUTPUT}")


if __name__ == "__main__":
    main()
