import os

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )
)

DATA_DIR = os.path.join(BASE_DIR, "data")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
PLOTS_DIR = os.path.join(PROCESSED_DIR, "plots")
REPORTS_DIR = BASE_DIR

for folder in (DATA_DIR, PROCESSED_DIR, PLOTS_DIR):
    os.makedirs(folder, exist_ok=True)

RAW_HISTORY = os.path.join(DATA_DIR, "browsing_history_raw.csv")
RAM_LOG = os.path.join(DATA_DIR, "ram_log.csv")
ACTIVE_TAB_LOG = os.path.join(DATA_DIR, "active_tabs.csv")

CLEAN_HISTORY = os.path.join(PROCESSED_DIR, "cleaned_history.csv")
SESSION_HISTORY = os.path.join(PROCESSED_DIR, "browsing_sessions.csv")
SESSION_FEATURES = os.path.join(PROCESSED_DIR, "session_features.csv")
MERGED_DATA = os.path.join(DATA_DIR, "ram_browsing_merged.csv")
CLASSIFICATION_REVIEW = os.path.join(PROCESSED_DIR, "classification_review.csv")

SOCIAL_LOOPS = os.path.join(PROCESSED_DIR, "social_loops.csv")
INSIGHTS_FILE = os.path.join(PROCESSED_DIR, "behavior_insights.txt")
REPORT_FILE = os.path.join(REPORTS_DIR, "RAM_Analysis_Report.pdf")
