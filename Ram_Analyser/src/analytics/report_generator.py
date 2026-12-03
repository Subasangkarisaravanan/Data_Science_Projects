
"""
RAM ANALYSER
PDF REPORT GENERATOR

Generates a browsing behaviour report with:
1. Browsing history summary
2. Category distribution
3. Session analysis
4. RAM measurement availability
5. Anomaly review
6. Clustering results
7. Generated visualization charts

Compatible with PyFPDF 1.7.2 and fpdf2.
"""

import os
import re
import pandas as pd
from urllib.parse import urlparse

from fpdf import FPDF

from src.config.paths import (
    CLEAN_HISTORY,
    REPORT_FILE,
    DATA_DIR
)


# ============================================================
# PATHS
# ============================================================

PROCESSED = os.path.join(
    DATA_DIR,
    "processed"
)

FEATURES = os.path.join(
    PROCESSED,
    "session_features.csv"
)

ANOMALIES = os.path.join(
    PROCESSED,
    "session_anomalies.csv"
)

CLUSTERS = os.path.join(
    PROCESSED,
    "session_clusters.csv"
)

PLOTS_DIR = os.path.join(
    PROCESSED,
    "plots"
)


# ============================================================
# PDF HELPERS
# ============================================================

def safe_text(value):
    """
    Convert text into characters supported by standard
    PDF Arial fonts.
    """

    return (
        str(value)
        .encode("latin-1", "replace")
        .decode("latin-1")
    )


def page_width(pdf):
    """
    Compatible page width for both PyFPDF and fpdf2.
    """

    return pdf.w - pdf.l_margin - pdf.r_margin


def add_line(pdf, text):

    pdf.set_x(pdf.l_margin)

    pdf.multi_cell(
        page_width(pdf),
        7,
        safe_text(text)
    )


def add_heading(pdf, text):

    pdf.ln(3)

    pdf.set_font(
        "Helvetica",
        "B",
        13
    )

    pdf.cell(
        page_width(pdf),
        9,
        safe_text(text)
    )

    pdf.ln(10)

    pdf.set_font(
        "Helvetica",
        size=11
    )


def add_section_title(pdf, text):

    pdf.set_font(
        "Helvetica",
        "B",
        16
    )

    pdf.cell(
        page_width(pdf),
        10,
        safe_text(text),
        align="C"
    )

    pdf.ln(12)

    pdf.set_font(
        "Helvetica",
        size=11
    )


# ============================================================
# DATA LOADER
# ============================================================

def load_csv(path):

    if not os.path.exists(path):
        print(f"Optional file unavailable: {path}")
        return pd.DataFrame()

    try:

        return pd.read_csv(path)

    except Exception as exc:

        print(f"Could not read {path}: {exc}")

        return pd.DataFrame()


# ============================================================
# BROWSING HISTORY
# ============================================================

def is_invalid_url(url):
    """Match only the known invalid /undefined route."""
    try:
        parsed = urlparse(str(url).strip())
        return parsed.path.rstrip("/").lower() == "/undefined"
    except (TypeError, ValueError):
        return False



def add_browsing_summary(
    pdf,
    df,
    raw_record_count,
    invalid_basic_count,
    invalid_route_count
):
    add_heading(pdf, "Browsing History Summary")

    add_line(pdf, f"Raw browser records collected: {raw_record_count}")
    add_line(
        pdf,
        f"Invalid timestamp/empty URL records excluded: {invalid_basic_count}"
    )
    add_line(
        pdf,
        f"Invalid /undefined route records excluded: {invalid_route_count}"
    )
    add_line(pdf, f"Valid browsing events analysed: {len(df)}")

    if not df.empty:
        add_line(pdf, f"First recorded visit: {df['timestamp'].min()}")
        add_line(pdf, f"Last recorded visit: {df['timestamp'].max()}")

    if "category" not in df.columns:
        add_line(pdf, "Category information is unavailable.")
        return

    categories = (
        df["category"]
        .fillna("Unknown")
        .value_counts()
    )

    if categories.empty:
        add_line(pdf, "No category information available.")
        return

    add_line(
        pdf,
        f"Most common valid category: {categories.index[0]} "
        f"({int(categories.iloc[0])} visits)"
    )
    add_line(pdf, "Valid category distribution:")

    for category, count in categories.items():
        add_line(pdf, f"  - {category}: {int(count)} visits")


# ============================================================
# SESSION AND RAM ANALYSIS
# ============================================================

def add_session_analysis(pdf, features):

    add_heading(pdf, "Session and RAM Measurements")

    if features.empty:
        add_line(pdf, "Session feature output is unavailable.")
        return

    add_line(pdf, f"Distinct sessions: {len(features)}")

    if "session_length" in features.columns:
        durations = pd.to_numeric(
            features["session_length"], errors="coerce"
        ).dropna()

        if not durations.empty:
            add_line(
                pdf,
                f"Average session duration: {durations.mean():.1f} seconds"
            )
            add_line(
                pdf,
                f"Median session duration: {durations.median():.1f} seconds"
            )

    if "avg_ram" in features.columns:
        ram = pd.to_numeric(
            features["avg_ram"], errors="coerce"
        ).dropna()

        add_line(
            pdf,
            f"Sessions with valid RAM measurements: {len(ram)} "
            f"of {len(features)}"
        )

        if not ram.empty:
            add_line(
                pdf,
                f"Average RAM across matched sessions: {ram.mean():.1f} MB"
            )

            if len(ram) < 2:
                add_line(
                    pdf,
                    "RAM measurements are available for too few sessions "
                    "to establish a reliable browsing/RAM correlation."
                )
        else:
            add_ram_unavailable_message(pdf)
    else:
        add_ram_unavailable_message(pdf)


def add_ram_unavailable_message(pdf):

    add_line(
        pdf,
        "RAM attribution unavailable: no valid "
        "time-matched RAM measurements were found."
    )

    add_line(
        pdf,
        "Historical browsing records cannot establish "
        "which websites caused system RAM usage."
    )


# ============================================================
# ANOMALY ANALYSIS
# ============================================================

def add_anomaly_analysis(pdf, anomalies):

    add_heading(
        pdf,
        "Anomaly Review"
    )

    if (
        anomalies.empty
        or "is_anomaly" not in anomalies.columns
    ):

        add_line(
            pdf,
            "Anomaly output is unavailable."
        )

        return

    flags = (
        anomalies["is_anomaly"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])
    )

    add_line(
        pdf,
        f"Sessions flagged for review: "
        f"{int(flags.sum())} of {len(anomalies)}"
    )

    add_line(
        pdf,
        "Anomaly flags indicate unusual feature patterns "
        "and require contextual review."
    )


# ============================================================
# CLUSTER ANALYSIS
# ============================================================

def add_cluster_analysis(pdf, clusters):

    add_heading(
        pdf,
        "Browsing Behaviour Clustering"
    )

    if (
        clusters.empty
        or "cluster_label" not in clusters.columns
    ):

        add_line(
            pdf,
            "Cluster analysis output is unavailable."
        )

        return

    distribution = (
        clusters["cluster_label"]
        .fillna("Unknown")
        .value_counts()
    )

    add_line(
        pdf,
        f"Total sessions clustered: {len(clusters)}"
    )

    add_line(
        pdf,
        "Cluster distribution:"
    )

    for label, count in distribution.items():

        percentage = (
            count / len(clusters)
        ) * 100

        add_line(
            pdf,
            f"  - {label}: {count} sessions "
            f"({percentage:.1f}%)"
        )


# ============================================================
# VISUALIZATION ATTACHMENTS
# ============================================================

def add_visualizations(pdf):

    if not os.path.isdir(PLOTS_DIR):

        print("Plots directory unavailable.")

        return

    plot_files = sorted(
        filename
        for filename in os.listdir(PLOTS_DIR)
        if filename.lower().endswith(".png")
    )

    if not plot_files:

        print("No visualization files found.")

        return

    print(
        f"\nAdding {len(plot_files)} visualizations to PDF..."
    )

    for filename in plot_files:

        image_path = os.path.join(
            PLOTS_DIR,
            filename
        )

        pdf.add_page()

        title = os.path.splitext(filename)[0]

        title = re.sub(
            r"[_-]+",
            " ",
            title
        ).title()

        add_section_title(
            pdf,
            title
        )

        try:

            pdf.image(
                image_path,
                x=pdf.l_margin,
                y=pdf.get_y(),
                w=page_width(pdf)
            )

            print(
                f"Added visualization: {filename}"
            )

        except Exception as exc:

            add_line(
                pdf,
                f"Could not insert chart {filename}: {exc}"
            )

            print(
                f"Chart insertion failed: {filename}: {exc}"
            )


# ============================================================
# MAIN
# ============================================================

def main():

    print("\n================================================")
    print("RAM ANALYSER - PDF REPORT GENERATOR")
    print("================================================\n")

    # --------------------------------------------------------
    # LOAD BROWSING HISTORY
    # --------------------------------------------------------

    if not os.path.exists(CLEAN_HISTORY):

        raise FileNotFoundError(
            f"Cleaned history not found: {CLEAN_HISTORY}"
        )

    raw_df = pd.read_csv(CLEAN_HISTORY)

    if raw_df.empty:
        raise ValueError("Cleaned browsing history is empty.")

    raw_record_count = len(raw_df)

    required_columns = {"timestamp", "url"}
    missing_columns = required_columns - set(raw_df.columns)
    if missing_columns:
        raise ValueError(
            f"Required columns missing from cleaned history: "
            f"{sorted(missing_columns)}"
        )

    df = raw_df.copy()
    df["timestamp"] = pd.to_datetime(
        df["timestamp"], errors="coerce"
    )
    df["url"] = df["url"].fillna("").astype(str).str.strip()

    before_basic_filter = len(df)
    df = df.dropna(subset=["timestamp"]).copy()
    df = df[df["url"].ne("")].copy()
    invalid_basic_count = before_basic_filter - len(df)

    invalid_route_mask = df["url"].map(is_invalid_url)
    invalid_route_count = int(invalid_route_mask.sum())
    df = df.loc[~invalid_route_mask].copy()

    if df.empty:
        raise ValueError(
            "No valid browsing records remain after filtering."
        )

    print("Raw browser records:", raw_record_count)
    print("Invalid timestamp/empty URL records excluded:", invalid_basic_count)
    print("/undefined records excluded:", invalid_route_count)
    print("Valid browsing events analysed:", len(df))

    # --------------------------------------------------------
    # LOAD ADDITIONAL DATA
    # --------------------------------------------------------

    features = load_csv(FEATURES)

    anomalies = load_csv(ANOMALIES)

    clusters = load_csv(CLUSTERS)

    # --------------------------------------------------------
    # INITIALIZE PDF
    # --------------------------------------------------------

    pdf = FPDF()

    pdf.set_auto_page_break(
        auto=True,
        margin=15
    )

    pdf.set_margins(
        15,
        15,
        15
    )

    pdf.add_page()

    # --------------------------------------------------------
    # TITLE
    # --------------------------------------------------------

    add_section_title(
        pdf,
        "RAM Analyser - Browsing Behaviour Report"
    )

    # --------------------------------------------------------
    # REPORT CONTENT
    # --------------------------------------------------------

    add_browsing_summary(
        pdf,
        df,
        raw_record_count,
        invalid_basic_count,
        invalid_route_count
    )

    add_session_analysis(
        pdf,
        features
    )

    add_anomaly_analysis(
        pdf,
        anomalies
    )

    add_cluster_analysis(
        pdf,
        clusters
    )

    # --------------------------------------------------------
    # REPORT DISCLAIMER
    # --------------------------------------------------------

    add_heading(
        pdf,
        "Analysis Limitations"
    )

    add_line(
        pdf,
        "RAM correlation is reported only when valid "
        "time-matched measurements are available."
    )

    add_line(
        pdf,
        "Browsing history alone does not establish "
        "causation between website activity and RAM usage."
    )

    # --------------------------------------------------------
    # ADD GENERATED CHARTS
    # --------------------------------------------------------

    add_visualizations(pdf)

    # --------------------------------------------------------
    # SAVE PDF
    # --------------------------------------------------------

    report_directory = os.path.dirname(
        REPORT_FILE
    )

    if report_directory:

        os.makedirs(
            report_directory,
            exist_ok=True
        )

    pdf.output(REPORT_FILE)

    print("\n================================================")
    print("PDF REPORT GENERATED SUCCESSFULLY")
    print("================================================")

    print("Raw browser records:", raw_record_count)
    print("Invalid records excluded:", invalid_basic_count + invalid_route_count)
    print("Valid browsing events analysed:", len(df))
    print("Session feature records:", len(features))
    print("Sessions evaluated for anomalies:", len(anomalies))
    if not anomalies.empty and "is_anomaly" in anomalies.columns:
        anomaly_flags = (
            anomalies["is_anomaly"].astype(str).str.strip().str.lower()
            .isin(["true", "1", "yes"])
        )
        print("Sessions flagged for review:", int(anomaly_flags.sum()))
    print("Sessions clustered:", len(clusters))

    print("\nReport location:")
    print(REPORT_FILE)


# ============================================================
# EXECUTION
# ============================================================

if __name__ == "__main__":
    main()
