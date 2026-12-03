
"""
RAM ANALYSER - COMPLETE PROJECT PIPELINE

Run from the project root:
    python run_pipeline.py

Optional:
    python run_pipeline.py --skip-collectors

The default run collects RAM and active-window data in parallel,
then executes the complete analysis and report-generation pipeline.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PROCESSED_DIR = DATA_DIR / "processed"

os.chdir(BASE_DIR)


# ============================================================
# PIPELINE STEP RUNNER
# ============================================================

def run_step(step_name, module_name, expected_outputs=None):
    """Run one Python module and validate its expected output files."""

    print("\n" + "=" * 60, flush=True)
    print(step_name, flush=True)
    print("Module:", module_name, flush=True)
    print("=" * 60, flush=True)

    try:
        subprocess.run(
            [sys.executable, "-m", module_name],
            cwd=str(BASE_DIR),
            check=True
        )

    except subprocess.CalledProcessError as error:
        print("\nPIPELINE FAILED", flush=True)
        print("Failed step:", step_name, flush=True)
        print("Exit code:", error.returncode, flush=True)
        raise SystemExit(error.returncode)

    if expected_outputs:
        missing = [
            str(path)
            for path in expected_outputs
            if not Path(path).is_file()
        ]

        if missing:
            print("\nExpected output files were not generated:", flush=True)
            for path in missing:
                print(" -", path, flush=True)

            raise SystemExit(1)

    print("\nCompleted:", step_name, flush=True)


# ============================================================
# PARALLEL DATA COLLECTION
# ============================================================

def run_collectors():
    """Run RAM logger and active-tab tracker concurrently."""

    print("\n" + "=" * 60, flush=True)
    print("STEP 0 - LIVE TELEMETRY COLLECTION", flush=True)
    print("=" * 60, flush=True)

    print(
        "\nThe RAM logger and active-tab tracker will run together."
        "\nCollection takes approximately 10 minutes."
        "\nPlease actively browse using Chrome or Edge during this period."
        "\nKeep the browser open until collection finishes.\n",
        flush=True
    )

    collectors = {
        "RAM Logger": "src.collect.ram_logger",
        "Active Tab Tracker": "src.collect.active_tab_tracker",
    }

    processes = {}

    try:
        # Start both collectors before waiting for either one.
        for name, module in collectors.items():
            print("Starting:", name, flush=True)

            processes[name] = subprocess.Popen(
                [sys.executable, "-m", module],
                cwd=str(BASE_DIR)
            )

        failed = []

        # Both processes are already running concurrently.
        for name, process in processes.items():
            exit_code = process.wait()

            print(
                f"{name} finished with exit code {exit_code}",
                flush=True
            )

            if exit_code != 0:
                failed.append((name, exit_code))

        if failed:
            print("\nTelemetry collection failed:", flush=True)

            for name, code in failed:
                print(f"{name}: exit code {code}", flush=True)

            raise SystemExit(1)

    except KeyboardInterrupt:
        print(
            "\nCollection interrupted. Stopping active collectors...",
            flush=True
        )

        for process in processes.values():
            if process.poll() is None:
                process.terminate()

        for process in processes.values():
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()

        raise SystemExit(1)

    print("\nLive telemetry collection completed.", flush=True)


# ============================================================
# MAIN PIPELINE
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Run the complete RAM Analyser project pipeline."
    )

    parser.add_argument(
        "--skip-collectors",
        action="store_true",
        help=(
            "Skip the 10-minute RAM and active-tab collection. "
            "Use existing data files instead."
        )
    )

    args = parser.parse_args()

    print("\n" + "=" * 60)
    print("RAM ANALYSER - COMPLETE PIPELINE")
    print("=" * 60)

    print("Project directory:", BASE_DIR)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------------
    # STEP 0 - COLLECT TELEMETRY
    # --------------------------------------------------------

    if not args.skip_collectors:
        run_collectors()
    else:
        print(
            "\nSkipping live collectors. Existing RAM and active-tab "
            "data will be reused.",
            flush=True
        )

    # --------------------------------------------------------
    # STEP 1 - BROWSER HISTORY EXTRACTION
    # --------------------------------------------------------

    run_step(
        "STEP 1 - Browser History Extraction",
        "src.collect.history_extractor",
        [
            DATA_DIR / "browsing_history_raw.csv"
        ]
    )

    # --------------------------------------------------------
    # STEP 2 - DATA CLEANING AND CLASSIFICATION
    # --------------------------------------------------------

    run_step(
        "STEP 2 - Data Cleaning and Classification",
        "src.prep.clean_history",
        [
            PROCESSED_DIR / "cleaned_history.csv"
        ]
    )

    # --------------------------------------------------------
    # STEP 3 - SESSION BUILDING
    # --------------------------------------------------------

    run_step(
        "STEP 3 - Browsing Session Building",
        "src.prep.session_builder",
        [
            PROCESSED_DIR / "browsing_sessions.csv"
        ]
    )

    # --------------------------------------------------------
    # STEP 4 - TIME-SAFE RAM / BROWSING MERGE
    # --------------------------------------------------------

    run_step(
        "STEP 4 - Time-Safe RAM and Browsing Merge",
        "src.data_processing.merge_data",
        [
            DATA_DIR / "ram_browsing_merged.csv"
        ]
    )

    # --------------------------------------------------------
    # STEP 5 - SESSION FEATURE ENGINEERING
    # --------------------------------------------------------

    run_step(
        "STEP 5 - Session Feature Engineering",
        "src.models.session_features",
        [
            PROCESSED_DIR / "session_features.csv"
        ]
    )

    # --------------------------------------------------------
    # STEP 6 - BROWSING AND RAM VISUAL ANALYSIS
    # --------------------------------------------------------

    run_step(
        "STEP 6 - Browsing and RAM Analytics",
        "src.analytics.ram_correlation",
        [
            PROCESSED_DIR / "ram_correlation_summary.csv"
        ]
    )

    # --------------------------------------------------------
    # STEP 7 - SESSION CLUSTERING
    # --------------------------------------------------------

    run_step(
        "STEP 7 - Session Clustering",
        "src.models.session_clustering",
        [
            PROCESSED_DIR / "session_clusters.csv",
            PROCESSED_DIR / "cluster_summary.csv"
        ]
    )

    # --------------------------------------------------------
    # STEP 8 - AUTOENCODER ANOMALY DETECTION
    # --------------------------------------------------------

    run_step(
        "STEP 8 - Autoencoder Anomaly Detection",
        "src.models.autoencoder_model",
        [
            PROCESSED_DIR / "session_anomalies.csv"
        ]
    )

    # --------------------------------------------------------
    # STEP 9 - LSTM NEXT-CATEGORY PREDICTION
    # --------------------------------------------------------

    run_step(
        "STEP 9 - LSTM Sequence Prediction",
        "src.models.lstm_model"
    )

    # --------------------------------------------------------
    # STEP 10 - SOCIAL LOOP DETECTION
    # --------------------------------------------------------

    run_step(
        "STEP 10 - Social Loop Detection",
        "src.analytics.social_loop_detection",
        [
            PROCESSED_DIR / "social_loops.csv"
        ]
    )

    # --------------------------------------------------------
    # STEP 11 - RECOMMENDATION ENGINE
    # --------------------------------------------------------

    run_step(
        "STEP 11 - Recommendation Generation",
        "src.analytics.recommendation_engine",
        [
            PROCESSED_DIR / "recommendations.txt"
        ]
    )

    # --------------------------------------------------------
    # STEP 12 - BEHAVIOUR INSIGHTS
    # --------------------------------------------------------

    run_step(
        "STEP 12 - Behaviour Insights",
        "src.analytics.behavior_insights",
        [
            PROCESSED_DIR / "behavior_insights.txt"
        ]
    )

    # --------------------------------------------------------
    # STEP 13 - FINAL PDF REPORT
    # --------------------------------------------------------

    run_step(
        "STEP 13 - Final PDF Report Generation",
        "src.analytics.report_generator",
        [
            BASE_DIR / "RAM_Analysis_Report.pdf"
        ]
    )

    # --------------------------------------------------------
    # PIPELINE COMPLETION
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("RAM ANALYSER PIPELINE COMPLETED SUCCESSFULLY")
    print("=" * 60)

    print("\nGenerated key outputs:")
    print("Browser history:", DATA_DIR / "browsing_history_raw.csv")
    print("Cleaned history:", PROCESSED_DIR / "cleaned_history.csv")
    print("Browsing sessions:", PROCESSED_DIR / "browsing_sessions.csv")
    print("Merged data:", DATA_DIR / "ram_browsing_merged.csv")
    print("Session features:", PROCESSED_DIR / "session_features.csv")
    print("Session clusters:", PROCESSED_DIR / "session_clusters.csv")
    print("Anomaly results:", PROCESSED_DIR / "session_anomalies.csv")
    print("Recommendations:", PROCESSED_DIR / "recommendations.txt")
    print("Behaviour insights:", PROCESSED_DIR / "behavior_insights.txt")
    print("Final PDF:", BASE_DIR / "RAM_Analysis_Report.pdf")

    print("\nNote:")
    print(
        "A successful pipeline run does not guarantee RAM correlation. "
        "Check the merge match percentage and actual correlation results."
    )

    print("\nThe Streamlit dashboard can be started separately using:")
    print("streamlit run src/app.py")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
