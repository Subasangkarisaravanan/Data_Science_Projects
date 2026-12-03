"""Heuristic social-media concentration detector (not a clinical/addiction diagnosis)."""
import os
import pandas as pd
from src.config.paths import DATA_DIR, SESSION_HISTORY

OUTPUT = os.path.join(DATA_DIR, "processed", "social_loops.csv")
SOCIAL_LABELS = {"social media", "social", "entertainment"}


def main():
    if not os.path.exists(SESSION_HISTORY):
        raise FileNotFoundError(SESSION_HISTORY)
    df = pd.read_csv(SESSION_HISTORY)
    session_col = "session_key" if "session_key" in df else "session_id"
    if session_col not in df or "category" not in df:
        raise ValueError("Session identifier and category columns are required.")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["category_norm"] = df["category"].fillna("").astype(str).str.strip().str.casefold()
    df["is_social"] = df["category_norm"].isin(SOCIAL_LABELS)
    grouped = df.groupby(session_col, sort=False)
    rows = []
    for sid, g in grouped:
        total = len(g)
        social_n = int(g["is_social"].sum())
        ratio = social_n / total if total else 0
        start = g["timestamp"].min()
        end = g["timestamp"].max()
        duration_min = max((end - start).total_seconds() / 60, 0) if pd.notna(start) and pd.notna(end) else 0
        domains = g["domain"].fillna("").astype(str) if "domain" in g else pd.Series(dtype=str)
        unique_social_domains = g.loc[g["is_social"], "domain"].nunique() if "domain" in g else 0
        # A conservative flag requires both concentration and meaningful session duration.
        flagged = ratio >= 0.70 and (duration_min >= 10 or social_n >= 10)
        rows.append({
            "session_id": sid, "social_pages": social_n, "total_pages": total,
            "social_ratio": ratio, "duration_minutes": duration_min,
            "unique_social_domains": int(unique_social_domains),
            "is_social_concentrated": bool(flagged),
        })
    result = pd.DataFrame(rows)
    if not result.empty:
        result = result[result["is_social_concentrated"]].sort_values(
            ["social_ratio", "duration_minutes"], ascending=False
        )
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    result.to_csv(OUTPUT, index=False)
    print(f"Sessions meeting social-concentration rule: {len(result)}")
    print("This heuristic is not a diagnosis and does not infer intent.")
    print(f"Saved: {OUTPUT}")


if __name__ == "__main__":
    main()
