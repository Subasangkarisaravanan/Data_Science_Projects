
"""
RAM ANALYSER
BROWSING ANALYTICS AND RAM MONITORING VISUALIZATIONS

Features:
1. Category distribution
2. Hourly browsing activity
3. Daily browsing activity
4. Top 10 websites
5. Session duration distribution
6. Pages visited per session
7. RAM usage over time (when available)
8. CPU usage over time (when available)
9. Browser RAM usage (when available)

Every chart is saved first, then displayed until
the user closes the chart window.

Historical browser events are not treated as
RAM measurements unless timestamps are matched.
"""

import os
from urllib.parse import urlparse

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from src.config.paths import SESSION_HISTORY, DATA_DIR


# ============================================================
# CONFIGURATION
# ============================================================

OUTPUT_DIR = os.path.join(
    DATA_DIR,
    "processed"
)

PLOT_DIR = os.path.join(
    OUTPUT_DIR,
    "plots"
)

RAM_LOG_FILE = os.path.join(
    DATA_DIR,
    "ram_log.csv"
)

SESSION_TIMEOUT_MINUTES = 15
TOP_WEBSITES = 10

os.makedirs(PLOT_DIR, exist_ok=True)


# ============================================================
# DISPLAY AND SAVE
# ============================================================

def display_and_save_plot(filename):
    """
    Save each chart first, then display it.
    Saving first ensures the output is retained even if the GUI is unavailable.
    """

    path = os.path.join(PLOT_DIR, filename)
    fig = plt.gcf()
    fig.tight_layout()

    fig.savefig(
        path,
        dpi=160,
        bbox_inches="tight",
        facecolor="white"
    )
    print(f"Chart saved: {path}")
    print(f"Displaying chart: {filename}")

    # Uses the active Matplotlib GUI backend selected by the environment.
    plt.show(block=True)
    plt.close(fig)


# ============================================================
# COLUMN DETECTION
# ============================================================

def find_column(df, possible_names):
    """
    Find a matching column without depending on case.
    """

    columns = {
        str(col).strip().lower(): col
        for col in df.columns
    }

    for name in possible_names:

        if name.lower() in columns:
            return columns[name.lower()]

    return None


# ============================================================
# DOMAIN EXTRACTION
# ============================================================

def extract_domain(url):

    if pd.isna(url):
        return "Unknown"

    try:

        parsed = urlparse(str(url))

        domain = parsed.netloc.lower()

        if domain.startswith("www."):
            domain = domain[4:]

        return domain if domain else "Unknown"

    except Exception:
        return "Unknown"


# ============================================================
# SESSION CREATION
# ============================================================

def create_session_summary(df):
    """
    Use an existing session identifier when available.
    Otherwise derive sessions using a 15-minute inactivity gap.
    """

    session_col = find_column(
        df,
        ["session_key", "session_id"]
    )

    if session_col:

        df["_session_id"] = (
            df[session_col]
            .fillna("Unknown")
            .astype(str)
        )

    else:

        print(
            "\nNo session identifier found."
            "\nDeriving sessions using inactivity timeout."
        )

        df = df.sort_values("timestamp").copy()

        time_gap = (
            df["timestamp"].diff()
            .dt.total_seconds()
            .div(60)
        )

        new_session = (
            time_gap.isna()
            | (time_gap > SESSION_TIMEOUT_MINUTES)
        )

        df["_session_id"] = (
            new_session.cumsum()
            .astype(str)
        )

    summary = df.groupby("_session_id").agg(
        pages_visited=("url", "count"),
        unique_domains=("domain", "nunique"),
        start_time=("timestamp", "min"),
        end_time=("timestamp", "max")
    )

    summary["session_duration_seconds"] = (
        summary["end_time"] - summary["start_time"]
    ).dt.total_seconds().clip(lower=1)

    return df, summary


# ============================================================
# 1. CATEGORY DISTRIBUTION
# ============================================================

def plot_category_distribution(df):

    category_col = find_column(
        df,
        ["category"]
    )

    if not category_col:
        print("Skipping category chart: category column unavailable.")
        return

    counts = (
        df[category_col]
        .fillna("Unknown")
        .value_counts()
        .sort_values(ascending=False)
    )

    plt.figure(figsize=(11, 6))

    counts.plot(
        kind="bar",
        edgecolor="black"
    )

    plt.xlabel("Browsing Category")
    plt.ylabel("Number of Visits")
    plt.title("Browsing Category Distribution")

    plt.xticks(rotation=35, ha="right")
    plt.grid(axis="y", alpha=0.3)

    display_and_save_plot(
        "category_distribution.png"
    )


# ============================================================
# 2. HOURLY ACTIVITY
# ============================================================

def plot_hourly_activity(df):

    hourly = (
        df.groupby(df["timestamp"].dt.hour)
        .size()
        .reindex(range(24), fill_value=0)
    )

    plt.figure(figsize=(12, 6))

    plt.bar(
        hourly.index,
        hourly.values,
        edgecolor="black"
    )

    plt.xlabel("Hour of Day")
    plt.ylabel("Number of Visits")
    plt.title("Browser Activity by Hour")

    plt.xticks(range(24))
    plt.grid(axis="y", alpha=0.3)

    display_and_save_plot(
        "hourly_activity.png"
    )


# ============================================================
# 3. DAILY ACTIVITY
# ============================================================

def plot_daily_activity(df):
    """
    Plot recorded visits per active date.

    A bar chart avoids connecting dates across long periods with no
    recorded history. Missing dates are left blank rather than treated
    as confirmed zero browser activity.
    """

    daily = (
        df.set_index("timestamp")
        .sort_index()
        .resample("D")
        .size()
    )

    # Keep only dates that contain recorded visits.
    daily = daily[daily > 0]

    if daily.empty:
        print("Skipping daily activity chart: no daily visits found.")
        return

    fig, ax = plt.subplots(figsize=(14, 6))

    ax.bar(
        daily.index,
        daily.values,
        width=0.8,
        align="center"
    )

    locator = mdates.AutoDateLocator(minticks=5, maxticks=12)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))

    ax.set_xlabel("Date")
    ax.set_ylabel("Number of Visits")
    ax.set_title("Daily Browsing Activity (Recorded Visits)")
    ax.grid(axis="y", alpha=0.3)

    total_visits = int(daily.sum())
    active_days = int(daily.shape[0])
    ax.text(
        0.99,
        0.97,
        f"Recorded visits: {total_visits:,}\\nActive dates: {active_days:,}",
        transform=ax.transAxes,
        ha="right",
        va="top",
        bbox={"boxstyle": "round,pad=0.35", "facecolor": "white", "alpha": 0.85}
    )

    display_and_save_plot("daily_activity.png")


# ============================================================
# 4. TOP WEBSITES
# ============================================================

def plot_top_websites(df):

    top_sites = (
        df["domain"]
        .fillna("Unknown")
        .value_counts()
        .head(TOP_WEBSITES)
        .sort_values()
    )

    plt.figure(figsize=(11, 7))

    top_sites.plot(
        kind="barh",
        edgecolor="black"
    )

    plt.xlabel("Number of Visits")
    plt.ylabel("Website")
    plt.title(f"Top {TOP_WEBSITES} Most Visited Websites")

    plt.grid(axis="x", alpha=0.3)

    display_and_save_plot(
        "top_websites.png"
    )


# ============================================================
# 5. SESSION DURATION DISTRIBUTION
# ============================================================

def plot_session_duration(summary):

    durations = (
        summary["session_duration_seconds"]
        .dropna()
        .div(60)
    )

    plt.figure(figsize=(10, 6))

    plt.hist(
        durations,
        bins=25,
        edgecolor="black"
    )

    plt.xlabel("Session Duration (Minutes)")
    plt.ylabel("Number of Sessions")
    plt.title("Session Duration Distribution")

    plt.grid(axis="y", alpha=0.3)

    display_and_save_plot(
        "session_duration_distribution.png"
    )


# ============================================================
# 6. PAGES PER SESSION
# ============================================================

def plot_pages_per_session(summary):

    pages = summary["pages_visited"].dropna()

    plt.figure(figsize=(10, 6))

    plt.hist(
        pages,
        bins=25,
        edgecolor="black"
    )

    plt.xlabel("Pages Visited")
    plt.ylabel("Number of Sessions")
    plt.title("Pages Visited per Session")

    plt.grid(axis="y", alpha=0.3)

    display_and_save_plot(
        "pages_per_session.png"
    )


# ============================================================
# MONITORING DATA LOADER
# ============================================================

def load_ram_log():

    if not os.path.exists(RAM_LOG_FILE):

        print(
            "\nRAM log not found. "
            "Skipping RAM and CPU visualizations."
        )

        return None

    ram_df = pd.read_csv(RAM_LOG_FILE)

    if ram_df.empty:

        print("\nRAM log is empty.")

        return None

    timestamp_col = find_column(
        ram_df,
        ["timestamp", "time", "datetime", "date_time"]
    )

    if not timestamp_col:

        print(
            "\nRAM log has no recognized timestamp column."
        )

        return None

    ram_df["timestamp"] = pd.to_datetime(
        ram_df[timestamp_col],
        errors="coerce"
    )

    ram_df = (
        ram_df
        .dropna(subset=["timestamp"])
        .sort_values("timestamp")
        .copy()
    )

    if ram_df.empty:
        print("\nNo valid monitoring timestamps found.")
        return None

    return ram_df


# ============================================================
# MONITORING PLOT HELPER
# ============================================================

def plot_monitoring_metric(
    df,
    column,
    title,
    ylabel,
    filename
):

    values = pd.to_numeric(
        df[column],
        errors="coerce"
    )

    valid = pd.DataFrame({
        "timestamp": df["timestamp"],
        "value": values
    }).dropna()

    if valid.empty:

        print(
            f"Skipping {title}: no valid numeric measurements."
        )

        return

    plt.figure(figsize=(13, 6))

    plt.plot(
        valid["timestamp"],
        valid["value"],
        linewidth=1.5
    )

    plt.xlabel("Time")
    plt.ylabel(ylabel)
    plt.title(title)

    plt.xticks(rotation=30, ha="right")
    plt.grid(alpha=0.3)

    display_and_save_plot(filename)


# ============================================================
# 7. RAM USAGE
# ============================================================

def plot_ram_usage(ram_df):

    if ram_df is None:
        return

    ram_percent_col = find_column(
        ram_df,
        [
            "ram_percent",
            "memory_percent",
            "ram_usage_percent",
            "memory_usage_percent"
        ]
    )

    ram_gb_col = find_column(
        ram_df,
        [
            "ram_used_gb",
            "memory_used_gb",
            "used_ram_gb"
        ]
    )

    ram_mb_col = find_column(
        ram_df,
        [
            "ram_used_mb",
            "memory_used_mb",
            "used_ram_mb"
        ]
    )

    if ram_percent_col:

        plot_monitoring_metric(
            ram_df,
            ram_percent_col,
            "System RAM Usage Over Time",
            "RAM Usage (%)",
            "ram_usage_over_time.png"
        )

    elif ram_gb_col:

        plot_monitoring_metric(
            ram_df,
            ram_gb_col,
            "System RAM Usage Over Time",
            "RAM Used (GB)",
            "ram_usage_over_time.png"
        )

    elif ram_mb_col:

        plot_monitoring_metric(
            ram_df,
            ram_mb_col,
            "System RAM Usage Over Time",
            "RAM Used (MB)",
            "ram_usage_over_time.png"
        )

    else:

        print(
            "\nRAM usage chart skipped: "
            "recognized RAM measurement column not found."
        )


# ============================================================
# 8. CPU USAGE
# ============================================================

def plot_cpu_usage(ram_df):

    if ram_df is None:
        return

    cpu_col = find_column(
        ram_df,
        [
            "cpu_percent",
            "cpu_usage",
            "cpu_usage_percent",
            "cpu"
        ]
    )

    if not cpu_col:

        print(
            "\nCPU chart skipped: "
            "recognized CPU measurement column not found."
        )

        return

    plot_monitoring_metric(
        ram_df,
        cpu_col,
        "CPU Usage Over Time",
        "CPU Usage (%)",
        "cpu_usage_over_time.png"
    )


# ============================================================
# 9. BROWSER RAM USAGE
# ============================================================

def plot_browser_ram_usage(ram_df):

    if ram_df is None:
        return

    browser_ram_col = find_column(
        ram_df,
        [
            "browser_ram_mb",
            "chrome_ram_mb",
            "edge_ram_mb",
            "browser_memory_mb",
            "browser_memory_usage_mb",
            "browser_ram_gb",
            "browser_memory_gb"
        ]
    )

    if not browser_ram_col:

        print(
            "\nBrowser RAM chart skipped: "
            "browser-specific RAM column not found."
        )

        return

    unit = (
        "GB"
        if browser_ram_col.lower().endswith("_gb")
        else "MB"
    )

    plot_monitoring_metric(
        ram_df,
        browser_ram_col,
        "Browser RAM Consumption Over Time",
        f"Browser RAM ({unit})",
        "browser_ram_usage.png"
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("\n================================================")
    print("RAM ANALYSER - BROWSING ANALYTICS")
    print("================================================\n")

    # --------------------------------------------------------
    # LOAD BROWSING HISTORY
    # --------------------------------------------------------

    if not os.path.exists(SESSION_HISTORY):

        raise FileNotFoundError(
            f"Browsing history not found: {SESSION_HISTORY}"
        )

    df = pd.read_csv(SESSION_HISTORY)

    if df.empty:

        raise ValueError(
            "Browsing history is empty."
        )

    timestamp_col = find_column(
        df,
        ["timestamp", "visit_time", "datetime"]
    )

    if not timestamp_col:

        raise ValueError(
            "Browsing history has no recognized timestamp column."
        )

    url_col = find_column(
        df,
        ["url", "website_url"]
    )

    if not url_col:

        raise ValueError(
            "Browsing history has no URL column."
        )

    df["timestamp"] = pd.to_datetime(
        df[timestamp_col],
        errors="coerce"
    )

    df = (
        df
        .dropna(subset=["timestamp"])
        .copy()
    )

    if df.empty:

        raise ValueError(
            "No valid browsing timestamps found."
        )

    # --------------------------------------------------------
    # DOMAIN
    # --------------------------------------------------------

    domain_col = find_column(
        df,
        ["domain", "website", "hostname"]
    )

    if domain_col:

        df["domain"] = (
            df[domain_col]
            .fillna("Unknown")
            .astype(str)
        )

    else:

        df["domain"] = df[url_col].apply(
            extract_domain
        )

    # Standardize URL column for session aggregation.
    df["url"] = df[url_col]

    # --------------------------------------------------------
    # SESSION SUMMARY
    # --------------------------------------------------------

    df, summary = create_session_summary(df)

    summary.to_csv(
        os.path.join(
            OUTPUT_DIR,
            "ram_correlation_summary.csv"
        )
    )

    print("Browsing records:", len(df))
    print("Browsing sessions:", len(summary))

    print(
        "Average session duration:",
        f"{summary['session_duration_seconds'].mean():.1f} seconds"
    )

    # --------------------------------------------------------
    # BROWSING VISUALIZATIONS
    # --------------------------------------------------------

    print("\nGenerating browsing visualizations...")

    plot_category_distribution(df)

    plot_hourly_activity(df)

    plot_daily_activity(df)

    plot_top_websites(df)

    plot_session_duration(summary)

    plot_pages_per_session(summary)

    # --------------------------------------------------------
    # RAM AND CPU VISUALIZATIONS
    # --------------------------------------------------------

    print("\nLoading system monitoring data...")

    ram_df = load_ram_log()

    if ram_df is not None:

        print("Monitoring samples:", len(ram_df))

        plot_ram_usage(ram_df)

        plot_cpu_usage(ram_df)

        plot_browser_ram_usage(ram_df)

    # --------------------------------------------------------
    # COMPLETION
    # --------------------------------------------------------

    print("\n================================================")
    print("BROWSING ANALYTICS COMPLETED")
    print("================================================")

    print("Browsing records:", len(df))
    print("Sessions:", len(summary))

    print(
        "Summary saved:",
        os.path.join(
            OUTPUT_DIR,
            "ram_correlation_summary.csv"
        )
    )

    print("Plots saved:", PLOT_DIR)

    print(
        "\nNote: RAM and browsing correlation "
        "requires time-matched measurements."
    )


if __name__ == "__main__":
    main()
