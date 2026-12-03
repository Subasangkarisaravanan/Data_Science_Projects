"""Time-safe nearest-timestamp merge of browsing events and RAM samples."""

import os
import pandas as pd

from src.config.paths import SESSION_HISTORY, RAM_LOG, MERGED_DATA

RAM_MATCH_TOLERANCE_SECONDS = 15
RAM_COLUMNS = ["ram_used_mb", "browser_ram_mb", "cpu_percent"]


def main():
    print("\\n========== TIME-SAFE RAM / BROWSING MERGE ==========")

    for path in (SESSION_HISTORY, RAM_LOG):
        if not os.path.isfile(path):
            raise FileNotFoundError(path)

    history = pd.read_csv(SESSION_HISTORY)
    ram = pd.read_csv(RAM_LOG)

    if history.empty or ram.empty:
        raise ValueError("History or RAM dataset is empty.")
    if "timestamp" not in history or "timestamp" not in ram:
        raise ValueError("Both datasets must contain timestamp.")
    if "session_key" not in history:
        raise ValueError("Session history must contain session_key.")

    history["timestamp"] = pd.to_datetime(history["timestamp"], errors="coerce")
    ram["timestamp"] = pd.to_datetime(ram["timestamp"], errors="coerce")
    history = history.dropna(subset=["timestamp"]).copy()
    ram = ram.dropna(subset=["timestamp"]).copy()

    for col in RAM_COLUMNS:
        if col not in ram:
            ram[col] = float("nan")
        ram[col] = pd.to_numeric(ram[col], errors="coerce")

    if history.empty or ram.empty:
        raise ValueError("No valid timestamps remain after conversion.")
    if not ram[RAM_COLUMNS].notna().any().any():
        raise ValueError("RAM log has no valid RAM/CPU measurements.")

    history = history.sort_values("timestamp").reset_index(drop=True)
    ram = (
        ram[["timestamp"] + RAM_COLUMNS]
        .sort_values("timestamp")
        .drop_duplicates("timestamp", keep="last")
        .reset_index(drop=True)
    )

    print("History range:", history.timestamp.min(), "to", history.timestamp.max())
    print("RAM range:", ram.timestamp.min(), "to", ram.timestamp.max())

    merged = pd.merge_asof(
        history,
        ram,
        on="timestamp",
        direction="nearest",
        tolerance=pd.Timedelta(seconds=RAM_MATCH_TOLERANCE_SECONDS),
    )

    matched_mask = merged[RAM_COLUMNS].notna().any(axis=1)
    total = len(merged)
    matched = int(matched_mask.sum())

    os.makedirs(os.path.dirname(MERGED_DATA), exist_ok=True)
    merged.to_csv(MERGED_DATA, index=False)

    print("\\nEvents:", total)
    print("RAM samples:", len(ram))
    print(f"Events matched within {RAM_MATCH_TOLERANCE_SECONDS}s:", matched)
    print("Events unmatched:", total - matched)
    print("Match percentage:", round(100 * matched / total, 2) if total else 0)
    for col in RAM_COLUMNS:
        print(f"{col} available:", int(merged[col].notna().sum()))
    if matched == 0:
        print("WARNING: No overlapping browser events and RAM samples.")
    print("Saved:", MERGED_DATA)


if __name__ == "__main__":
    main()
