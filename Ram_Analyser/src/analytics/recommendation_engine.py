"""Generate recommendations using the actual project category labels and valid outputs."""
import os
import pandas as pd
from src.config.paths import DATA_DIR, SESSION_HISTORY

FEATURES = os.path.join(DATA_DIR, "processed", "session_features.csv")
ANOMALIES = os.path.join(DATA_DIR, "processed", "session_anomalies.csv")
SOCIAL = os.path.join(DATA_DIR, "processed", "social_loops.csv")
OUTPUT = os.path.join(DATA_DIR, "processed", "recommendations.txt")


def read_csv(path):
    return pd.read_csv(path) if os.path.exists(path) else pd.DataFrame()


def main():
    sessions, features = read_csv(SESSION_HISTORY), read_csv(FEATURES)
    anomalies, social = read_csv(ANOMALIES), read_csv(SOCIAL)
    recs = []
    if sessions.empty:
        recs.append("No browsing-session data is available yet.")
    else:
        category_col = "category" if "category" in sessions else "dominant_category"
        if category_col in sessions:
            cats = sessions[category_col].fillna("Unknown").astype(str).str.strip().str.casefold()
            total = len(cats)
            education_pct = cats.isin(["education", "learning"]).mean() * 100
            recs.append(f"Education/learning browsing: {education_pct:.1f}% of recorded page visits.")
            if education_pct < 10:
                recs.append("Consider allocating a regular time block to learning or educational resources.")
            top = cats.value_counts().idxmax()
            recs.append(f"Most frequent category: {top.title()}.")
        if "start_hour" in sessions:
            peak = pd.to_numeric(sessions["start_hour"], errors="coerce").mode()
            if not peak.empty:
                recs.append(f"Peak session start hour: {int(peak.iloc[0])}:00.")

    if not features.empty:
        if "session_length" in features:
            long_n = int((pd.to_numeric(features["session_length"], errors="coerce") > 3600).sum())
            recs.append(f"{long_n} sessions lasted longer than one hour.")
            if long_n:
                recs.append("Consider short breaks during long browsing sessions.")
        if "domain_switches" in features:
            switches = pd.to_numeric(features["domain_switches"], errors="coerce")
            n = int((switches > 10).sum())
            recs.append(f"{n} sessions had more than 10 domain switches.")
        if "avg_ram" in features and pd.to_numeric(features["avg_ram"], errors="coerce").notna().any():
            avg = pd.to_numeric(features["avg_ram"], errors="coerce").mean()
            recs.append(f"Mean measured system RAM during matched browsing sessions: {avg:.0f} MB.")
        else:
            recs.append("RAM correlation is unavailable: no valid time-aligned RAM samples were matched.")
    if not anomalies.empty and "is_anomaly" in anomalies:
        flags = anomalies["is_anomaly"].astype(str).str.lower().isin(["true", "1", "yes"])
        recs.append(f"{int(flags.sum())} anomalous sessions flagged by the anomaly model.")
    if not social.empty:
        recs.append(f"{len(social)} sessions met the configured social-media loop criteria.")
    else:
        recs.append("No sessions met the configured social-media loop criteria; this is not proof that no loops occurred.")
    recs.append("Interpret category and anomaly outputs as behavioral indicators, not definitive judgments about productivity or wellbeing.")

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write("\n".join(f"{i}. {line}" for i, line in enumerate(recs, 1)) + "\n")
    print("\n".join(recs))
    print(f"\nSaved: {OUTPUT}")


if __name__ == "__main__":
    main()
