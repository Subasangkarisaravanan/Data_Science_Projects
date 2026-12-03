"""
RAM Analyser — Professional Streamlit Dashboard
Run from the project root:
    streamlit run src/app.py

Uses the existing project CSV/text/PDF outputs. Plotly is used for interactive charts:
    pip install plotly
"""

import os
import sys
from urllib.parse import urlparse

import pandas as pd
import streamlit as st

try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False


# ---------------------------------------------------------------------
# Project paths and page setup
# ---------------------------------------------------------------------
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.config.paths import CLEAN_HISTORY, DATA_DIR, INSIGHTS_FILE, REPORT_FILE

PROCESSED = os.path.join(DATA_DIR, "processed")
FEATURES_FILE = os.path.join(PROCESSED, "session_features.csv")
ANOMALIES_FILE = os.path.join(PROCESSED, "session_anomalies.csv")
CLUSTERS_FILE = os.path.join(PROCESSED, "session_clusters.csv")
RECOMMENDATIONS_FILE = os.path.join(PROCESSED, "recommendations.txt")

st.set_page_config(
    page_title="RAM Analyser | Behaviour Intelligence",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }
    .stApp {
        background:
          radial-gradient(circle at 10% 0%, rgba(38, 91, 150, .18), transparent 28%),
          linear-gradient(145deg, #07111f 0%, #0b1728 48%, #101d31 100%);
        color: #edf4ff;
    }
    [data-testid="stHeader"] { background: rgba(7,17,31,.75); }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0b1728 0%, #101f34 100%);
        border-right: 1px solid rgba(148, 177, 214, .15);
    }
    [data-testid="stSidebar"] * { color: #e7effb; }
    .block-container { padding-top: 1.8rem; padding-bottom: 2.5rem; max-width: 1500px; }
    h1, h2, h3 { font-family: 'Manrope', sans-serif !important; letter-spacing: -.03em; }
    h1 { color: #f4f8ff; font-weight: 800 !important; }
    h2, h3 { color: #eaf2ff; font-weight: 700 !important; }
    p, label, .stMarkdown { color: #c4d2e5; }
    .hero {
        padding: 1.55rem 1.7rem;
        border-radius: 22px;
        border: 1px solid rgba(148, 184, 230, .22);
        background: linear-gradient(115deg, rgba(24, 54, 91, .96), rgba(18, 39, 66, .88) 55%, rgba(24, 67, 88, .78));
        box-shadow: 0 18px 50px rgba(0,0,0,.22);
        margin-bottom: 1.2rem;
    }
    .hero-kicker { color: #83c5ff; font-size: .78rem; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; }
    .hero-title { color: #ffffff; font-family: 'Manrope', sans-serif; font-size: 2.05rem; font-weight: 800; line-height: 1.15; margin: .35rem 0 .45rem 0; }
    .hero-sub { color: #c4d8ef; font-size: .98rem; max-width: 850px; }
    .section-kicker { color: #75bfff; font-size: .72rem; font-weight: 700; letter-spacing: .13em; text-transform: uppercase; margin-bottom: .2rem; }
    .section-title { color: #f2f7ff; font-family: 'Manrope', sans-serif; font-size: 1.28rem; font-weight: 750; margin-bottom: .7rem; }
    .metric-card {
        background: linear-gradient(145deg, rgba(22,42,68,.96), rgba(15,31,52,.96));
        border: 1px solid rgba(132,169,214,.20);
        border-radius: 17px;
        padding: 1rem 1.05rem .95rem 1.05rem;
        min-height: 112px;
        box-shadow: 0 10px 26px rgba(0,0,0,.12);
    }
    .metric-label { color: #9fb4cf; font-size: .78rem; font-weight: 600; margin-bottom: .45rem; }
    .metric-value { color: #f5f9ff; font-family: 'Manrope', sans-serif; font-size: 1.72rem; font-weight: 800; line-height: 1.15; }
    .metric-note { color: #7fa7d1; font-size: .72rem; margin-top: .35rem; }
    .info-card {
        background: rgba(17,35,58,.82);
        border: 1px solid rgba(132,169,214,.18);
        border-radius: 16px;
        padding: 1rem 1.1rem;
        margin-bottom: .7rem;
    }
    .muted { color: #9fb4cf; }
    .status-pill {
        display: inline-block; padding: .28rem .65rem; border-radius: 99px;
        background: rgba(46, 185, 135, .13); color: #7ee2b8;
        border: 1px solid rgba(86, 220, 170, .24); font-size: .75rem; font-weight: 700;
    }
    div[data-testid="stMetric"] {
        background: rgba(18,36,60,.8); border: 1px solid rgba(132,169,214,.18);
        border-radius: 15px; padding: .8rem 1rem;
    }
    div[data-testid="stMetric"] label { color: #9fb4cf !important; }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #f4f8ff !important; }
    .stTabs [data-baseweb="tab-list"] { gap: .45rem; background: rgba(14,29,48,.75); padding: .4rem; border-radius: 13px; }
    .stTabs [data-baseweb="tab"] { color: #a9bdd5; border-radius: 10px; padding: .55rem 1rem; }
    .stTabs [aria-selected="true"] { background: #1d4269 !important; color: #fff !important; }
    .stButton button, .stDownloadButton button {
        border-radius: 10px; border: 1px solid rgba(113,174,235,.35);
        background: linear-gradient(100deg, #1d5b91, #267e9c);
        color: white; font-weight: 700;
    }
    .stDataFrame { border: 1px solid rgba(132,169,214,.18); border-radius: 12px; }
    hr { border-color: rgba(132,169,214,.16); }

    /* Date range controls: readable text on both the input and calendar */
    [data-testid="stDateInput"] input {
        background-color: #f4f7fb !important;
        color: #17263a !important;
        -webkit-text-fill-color: #17263a !important;
        border: 1px solid #9db3cc !important;
        border-radius: 9px !important;
        font-weight: 600 !important;
    }
    [data-testid="stDateInput"] label {
        color: #d9e7f7 !important;
        font-weight: 600 !important;
    }
    [data-testid="stDateInput"] button {
        color: #17263a !important;
    }
    [data-baseweb="calendar"] {
        background: #f7f9fc !important;
        color: #17263a !important;
        border: 1px solid #b8c8da !important;
        border-radius: 12px !important;
    }
    [data-baseweb="calendar"] *,
    [data-baseweb="popover"] [role="grid"] *,
    [data-baseweb="popover"] [role="dialog"] * {
        color: #17263a !important;
    }
    [data-baseweb="calendar"] button {
        color: #17263a !important;
    }
    [data-baseweb="calendar"] button[aria-selected="true"] {
        background: #1d6f91 !important;
        color: #ffffff !important;
    }
    [data-baseweb="popover"] {
        background: #f7f9fc !important;
    }
    /* Keep chart headings, legends and plot areas visually separated */
    [data-testid="stPlotlyChart"] {
        padding-top: .35rem;
        margin-bottom: .9rem;
    }
    [data-testid="stPlotlyChart"] iframe {
        border-radius: 12px;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------
# Data loading and helpers
# ---------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_csv(path, modified_time):
    if not os.path.exists(path):
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except Exception:
        return pd.DataFrame()


def cached_csv(path):
    modified = os.path.getmtime(path) if os.path.exists(path) else 0
    return load_csv(path, modified)


@st.cache_data(show_spinner=False)
def load_text(path, modified_time):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return [line.strip() for line in handle if line.strip()]
    except OSError:
        return []


def cached_text(path):
    modified = os.path.getmtime(path) if os.path.exists(path) else 0
    return load_text(path, modified)


def is_invalid_route(url):
    try:
        return urlparse(str(url).strip()).path.rstrip("/").lower() == "/undefined"
    except (TypeError, ValueError):
        return False


def format_duration(seconds):
    if pd.isna(seconds):
        return "—"
    seconds = max(float(seconds), 0)
    if seconds >= 3600:
        return f"{seconds / 3600:.1f} hr"
    if seconds >= 60:
        return f"{seconds / 60:.1f} min"
    return f"{seconds:.0f} sec"


def domain_from_url(url):
    try:
        return (urlparse(str(url)).hostname or "").lower().removeprefix("www.")
    except (TypeError, ValueError):
        return ""


def section(title, kicker=None):
    if kicker:
        st.markdown(f'<div class="section-kicker">{kicker}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)


def metric_card(label, value, note=""):
    st.markdown(
        f"""
        <div class="metric-card">
          <div class="metric-label">{label}</div>
          <div class="metric-value">{value}</div>
          <div class="metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_chart(fig, height=360):
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(13,27,45,.45)",
        font=dict(family="DM Sans, sans-serif", color="#c7d7ea", size=12),
        # Extra top/bottom space prevents chart title, legend and tick labels
        # from colliding with the plot or neighbouring dashboard content.
        margin=dict(l=35, r=28, t=100, b=65),
        title=dict(
            x=0.02,
            xanchor="left",
            y=0.98,
            yanchor="top",
            pad=dict(t=8, b=18),
            font=dict(family="Manrope, sans-serif", size=16, color="#f1f6ff"),
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            yanchor="bottom",
            y=1.08,
            xanchor="right",
            x=1,
            title_text="",
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            automargin=True,
            title_standoff=14,
        ),
        yaxis=dict(
            gridcolor="rgba(145,170,205,.13)",
            zeroline=False,
            automargin=True,
            title_standoff=14,
        ),
    )
    return fig


def anomaly_mask(series):
    return series.astype(str).str.strip().str.lower().isin(["true", "1", "yes"])


history_raw = cached_csv(CLEAN_HISTORY)
features = cached_csv(FEATURES_FILE)
anomalies = cached_csv(ANOMALIES_FILE)
clusters = cached_csv(CLUSTERS_FILE)
insights_text = cached_text(INSIGHTS_FILE)
recommendations_text = cached_text(RECOMMENDATIONS_FILE)

if history_raw.empty:
    st.error("No cleaned browsing history was found. Run `python run_pipeline.py` from the project root.")
    st.stop()

if not {"timestamp", "url"}.issubset(history_raw.columns):
    st.error("The cleaned history must contain `timestamp` and `url` columns.")
    st.stop()

# Use the same known invalid-route exclusion as the session builder/report.
raw_count = len(history_raw)
history = history_raw.copy()
history["timestamp"] = pd.to_datetime(history["timestamp"], errors="coerce")
history["url"] = history["url"].fillna("").astype(str).str.strip()
before_basic_filter = len(history)
history = history.dropna(subset=["timestamp"])
history = history[history["url"].ne("")].copy()
invalid_basic = before_basic_filter - len(history)
invalid_route_mask = history["url"].map(is_invalid_route)
invalid_route_count = int(invalid_route_mask.sum())
history = history.loc[~invalid_route_mask].copy()
history["domain"] = history["url"].map(domain_from_url)
history["date"] = history["timestamp"].dt.date
history["hour"] = history["timestamp"].dt.hour
history["day_name"] = history["timestamp"].dt.day_name()

if history.empty:
    st.error("No valid browsing events remain after filtering.")
    st.stop()

# Normalize numeric session fields without mutating source files.
for frame in (features, anomalies, clusters):
    for column in (
        "session_length", "pages_visited", "unique_domains",
        "domain_switches", "session_complexity", "session_intensity",
        "avg_ram", "peak_ram", "avg_browser_ram", "peak_browser_ram",
        "avg_cpu", "max_cpu", "anomaly_score"
    ):
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")

if not anomalies.empty and "is_anomaly" in anomalies.columns:
    anomalies["_is_anomaly"] = anomaly_mask(anomalies["is_anomaly"])
else:
    anomalies["_is_anomaly"] = False

# ---------------------------------------------------------------------
# Sidebar controls
# ---------------------------------------------------------------------
st.sidebar.markdown("## 🧠 RAM ANALYSER")
st.sidebar.caption("Behaviour intelligence workspace")
st.sidebar.markdown("---")
st.sidebar.markdown("### Explore your data")

min_date = history["date"].min()
max_date = history["date"].max()
date_range = st.sidebar.date_input(
    "Analysis period",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)
filtered = history.copy()
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    filtered = filtered[filtered["date"].between(date_range[0], date_range[1])]

categories = sorted(filtered["category"].dropna().astype(str).unique()) if "category" in filtered else []
selected_categories = st.sidebar.multiselect(
    "Browsing categories",
    categories,
    default=categories,
)
if "category" in filtered:
    filtered = filtered[filtered["category"].astype(str).isin(selected_categories)]

available_browsers = sorted(filtered["browser"].dropna().astype(str).unique()) if "browser" in filtered else []
if available_browsers:
    selected_browsers = st.sidebar.multiselect(
        "Browser",
        available_browsers,
        default=available_browsers,
    )
    filtered = filtered[filtered["browser"].astype(str).isin(selected_browsers)]

st.sidebar.markdown("---")
st.sidebar.caption(
    f"Raw events: {raw_count:,}\n\n"
    f"Excluded `/undefined`: {invalid_route_count:,}\n\n"
    f"Valid events: {len(history):,}"
)
if st.sidebar.button("↻ Refresh dashboard data", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

if filtered.empty:
    st.warning("No browsing events match the selected filters. Adjust the sidebar filters.")
    st.stop()

# ---------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
      <div class="hero-kicker">Personal analytics • Behaviour intelligence</div>
      <div class="hero-title">RAM Analyser</div>
      <div class="hero-sub">
        Understand browsing patterns, session behaviour, system resource measurements
        and unusual activity through one interactive analytics workspace.
      </div>
      <div style="margin-top: .9rem"><span class="status-pill">● Analytics data loaded</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.caption(
    f"Analysis window: {filtered['timestamp'].min():%d %b %Y} — "
    f"{filtered['timestamp'].max():%d %b %Y}  ·  "
    f"Showing {len(filtered):,} valid browsing events"
)

# KPI calculations: session KPIs use all generated sessions, not date-filtered events.
total_visits = len(filtered)
unique_domains = filtered.loc[filtered["domain"].ne(""), "domain"].nunique()
category_count = filtered["category"].nunique() if "category" in filtered else 0
session_count = len(features) if not features.empty else (
    features["session_id"].nunique() if "session_id" in features else 0
)
anomaly_count = int(anomalies["_is_anomaly"].sum()) if not anomalies.empty else 0
ram_values = (
    pd.to_numeric(features["avg_ram"], errors="coerce").dropna()
    if not features.empty and "avg_ram" in features else pd.Series(dtype=float)
)
ram_sessions = len(ram_values)

kpi_cols = st.columns(5)
with kpi_cols[0]:
    metric_card("VALID PAGE VISITS", f"{total_visits:,}", "After invalid-route filtering")
with kpi_cols[1]:
    metric_card("SESSIONS", f"{session_count:,}", "Generated session records")
with kpi_cols[2]:
    metric_card("UNIQUE DOMAINS", f"{unique_domains:,}", "Distinct visited websites")
with kpi_cols[3]:
    metric_card("CATEGORIES", f"{category_count:,}", "Browsing activity groups")
with kpi_cols[4]:
    metric_card("ANOMALIES", f"{anomaly_count:,}", "Sessions flagged for review")

st.markdown("<div style='height:.8rem'></div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------
# Main navigation
# ---------------------------------------------------------------------
overview_tab, activity_tab, sessions_tab, system_tab, intelligence_tab, data_tab = st.tabs(
    [
        "◈ Overview",
        "⌁ Activity",
        "▦ Sessions & Clusters",
        "◉ System & RAM",
        "✧ AI Intelligence",
        "⬇ Data & Reports",
    ]
)

with overview_tab:
    section("Your browsing at a glance", "Executive overview")
    left, right = st.columns([1.35, 1])
    with left:
        if "category" in filtered:
            category_counts = (
                filtered["category"].fillna("Unknown").value_counts()
                .rename_axis("Category").reset_index(name="Visits")
            )
            if PLOTLY_AVAILABLE:
                fig = px.bar(
                    category_counts.sort_values("Visits"),
                    x="Visits", y="Category", orientation="h",
                    color="Visits", color_continuous_scale=["#245078", "#42c6c5"],
                    title="Browsing activity by category",
                    text="Visits",
                )
                fig.update_traces(textposition="outside", marker_line_width=0)
                fig.update_layout(coloraxis_showscale=False)
                st.plotly_chart(style_chart(fig, 390), use_container_width=True)
            else:
                st.bar_chart(category_counts.set_index("Category")["Visits"])
    with right:
        domain_counts = (
            filtered.loc[filtered["domain"].ne(""), "domain"]
            .value_counts().head(10).rename_axis("Domain").reset_index(name="Visits")
        )
        if PLOTLY_AVAILABLE and not domain_counts.empty:
            fig = px.pie(
                domain_counts, names="Domain", values="Visits", hole=.62,
                title="Top 10 domains",
                color_discrete_sequence=px.colors.sequential.Teal,
            )
            fig.update_traces(textposition="inside", textinfo="percent")
            st.plotly_chart(style_chart(fig, 390), use_container_width=True)
        elif not domain_counts.empty:
            st.bar_chart(domain_counts.set_index("Domain"))

    st.markdown("---")
    col_a, col_b = st.columns([1.35, 1])
    with col_a:
        daily = filtered.groupby("date").size().rename("Visits").reset_index()
        if PLOTLY_AVAILABLE:
            fig = px.area(
                daily, x="date", y="Visits", title="Browsing volume over time",
                color_discrete_sequence=["#42c6c5"],
            )
            fig.update_traces(line_width=2, fillcolor="rgba(66,198,197,.16)")
            st.plotly_chart(style_chart(fig, 330), use_container_width=True)
        else:
            st.line_chart(daily.set_index("date"))
    with col_b:
        hourly = filtered.groupby("hour").size().reindex(range(24), fill_value=0).rename("Visits").reset_index()
        hourly.columns = ["Hour", "Visits"]
        if PLOTLY_AVAILABLE:
            fig = px.bar(
                hourly, x="Hour", y="Visits", title="Activity by hour",
                color="Visits", color_continuous_scale=["#244b70", "#49c4bd"],
            )
            fig.update_layout(coloraxis_showscale=False)
            st.plotly_chart(style_chart(fig, 330), use_container_width=True)
        else:
            st.bar_chart(hourly.set_index("Hour"))

    if not features.empty and "session_length" in features:
        durations = pd.to_numeric(features["session_length"], errors="coerce").dropna()
        if not durations.empty:
            st.markdown("---")
            section("Session snapshot", "Engagement")
            a, b, c = st.columns(3)
            a.metric("Average session", format_duration(durations.mean()))
            b.metric("Median session", format_duration(durations.median()))
            pages_mean = pd.to_numeric(features.get("pages_visited", pd.Series(dtype=float)), errors="coerce").mean()
            c.metric("Average pages / session", f"{pages_mean:.1f}" if pd.notna(pages_mean) else "—")

with activity_tab:
    section("Activity patterns", "When and where")
    c1, c2 = st.columns(2)
    with c1:
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        day_counts = filtered["day_name"].value_counts().reindex(day_order, fill_value=0).rename_axis("Day").reset_index(name="Visits")
        if PLOTLY_AVAILABLE:
            fig = px.bar(day_counts, x="Day", y="Visits", title="Visits by day of week",
                         color="Visits", color_continuous_scale=["#244b70", "#42c6c5"])
            fig.update_layout(coloraxis_showscale=False)
            st.plotly_chart(style_chart(fig, 340), use_container_width=True)
        else:
            st.bar_chart(day_counts.set_index("Day"))
    with c2:
        heat = filtered.groupby(["day_name", "hour"]).size().reset_index(name="Visits")
        heat["day_name"] = pd.Categorical(heat["day_name"], categories=day_order, ordered=True)
        if PLOTLY_AVAILABLE:
            fig = px.density_heatmap(
                heat, x="hour", y="day_name", z="Visits", histfunc="sum",
                category_orders={"day_name": day_order},
                color_continuous_scale="Tealgrn", title="Browsing intensity • day vs hour",
            )
            st.plotly_chart(style_chart(fig, 340), use_container_width=True)
        else:
            st.info("Install Plotly to enable the day/hour activity heatmap.")
    st.markdown("---")
    c3, c4 = st.columns(2)
    with c3:
        top_domains = filtered.loc[filtered["domain"].ne(""), "domain"].value_counts().head(15).rename_axis("Domain").reset_index(name="Visits")
        if PLOTLY_AVAILABLE and not top_domains.empty:
            fig = px.bar(top_domains.sort_values("Visits"), x="Visits", y="Domain",
                         orientation="h", title="Most visited domains",
                         color="Visits", color_continuous_scale=["#244b70", "#42c6c5"])
            fig.update_layout(coloraxis_showscale=False)
            st.plotly_chart(style_chart(fig, 430), use_container_width=True)
        elif not top_domains.empty:
            st.bar_chart(top_domains.set_index("Domain"))
    with c4:
        if "category" in filtered:
            category_daily = filtered.groupby([pd.Grouper(key="timestamp", freq="D"), "category"]).size().reset_index(name="Visits")
            if PLOTLY_AVAILABLE:
                fig = px.line(
                    category_daily, x="timestamp", y="Visits", color="category",
                    title="Category trends over time",
                    color_discrete_sequence=px.colors.qualitative.Safe,
                )
                st.plotly_chart(style_chart(fig, 430), use_container_width=True)
            else:
                st.info("Install Plotly to enable multi-category trend lines.")

with sessions_tab:
    section("Session behaviour and segmentation", "Session analytics")
    if features.empty:
        st.warning("Session features are not available. Run the session feature pipeline.")
    else:
        session_data = features.copy()
        if not clusters.empty and "session_id" in session_data and "session_id" in clusters:
            cluster_cols = [c for c in ["session_id", "cluster_label", "cluster"] if c in clusters.columns]
            if len(cluster_cols) > 1:
                session_data = session_data.merge(
                    clusters[cluster_cols].drop_duplicates("session_id"),
                    on="session_id", how="left", suffixes=("", "_cluster")
                )

        if not anomalies.empty and "session_id" in session_data and "session_id" in anomalies:
            anomaly_cols = [c for c in ["session_id", "is_anomaly", "anomaly_score"] if c in anomalies.columns]
            if len(anomaly_cols) > 1:
                session_data = session_data.merge(
                    anomalies[anomaly_cols].drop_duplicates("session_id"),
                    on="session_id", how="left", suffixes=("", "_anomaly")
                )

        sc1, sc2, sc3 = st.columns(3)
        sc1.metric("Sessions", f"{len(session_data):,}")
        if "pages_visited" in session_data:
            sc2.metric("Median pages / session", f"{pd.to_numeric(session_data['pages_visited'], errors='coerce').median():.0f}")
        if "session_length" in session_data:
            sc3.metric("Median duration", format_duration(pd.to_numeric(session_data["session_length"], errors="coerce").median()))

        cluster_col = "cluster_label" if "cluster_label" in session_data else None
        if cluster_col:
            cluster_counts = session_data[cluster_col].fillna("Unassigned").value_counts().rename_axis("Cluster").reset_index(name="Sessions")
            if PLOTLY_AVAILABLE:
                fig = px.pie(cluster_counts, names="Cluster", values="Sessions", hole=.58,
                             title="Session segments", color_discrete_sequence=["#42c6c5", "#3976b8", "#8c78cf"])
                st.plotly_chart(style_chart(fig, 330), use_container_width=True)
            else:
                st.bar_chart(cluster_counts.set_index("Cluster"))
        else:
            st.info("Cluster labels are not present in the session feature file.")

        if PLOTLY_AVAILABLE and {"pages_visited", "session_length"}.issubset(session_data.columns):
            fig = px.scatter(
                session_data, x="session_length", y="pages_visited",
                color=cluster_col if cluster_col else None,
                size="unique_domains" if "unique_domains" in session_data else None,
                hover_data=[c for c in ["session_id", "domain_switches", "session_complexity"] if c in session_data],
                title="Session map • duration vs pages",
                color_discrete_sequence=["#42c6c5", "#8c78cf", "#e3a65a"],
            )
            fig.update_xaxes(title="Session duration (seconds)")
            fig.update_yaxes(title="Pages visited")
            st.plotly_chart(style_chart(fig, 390), use_container_width=True)

        section("Session-level records", "Explore")
        display_cols = [
            c for c in [
                "session_id", "session_length", "pages_visited", "unique_domains",
                "domain_switches", "category_switches", "session_complexity",
                "cluster_label", "avg_ram", "avg_cpu", "anomaly_score", "is_anomaly"
            ] if c in session_data.columns
        ]
        st.dataframe(
            session_data[display_cols] if display_cols else session_data,
            use_container_width=True,
            hide_index=True,
        )

with system_tab:
    section("System resource monitoring", "RAM & CPU")
    if ram_sessions:
        ram_mean = ram_values.mean()
        st.metric("Average RAM across matched sessions", f"{ram_mean:,.1f} MB")
        st.caption(f"Valid RAM measurements are available for {ram_sessions} of {len(features)} sessions.")
    else:
        st.warning("No time-aligned RAM measurements are available in the session feature dataset.")
    if not features.empty:
        ram_cols = [c for c in ["avg_ram", "peak_ram", "avg_browser_ram", "peak_browser_ram", "avg_cpu", "max_cpu"] if c in features]
        if ram_cols:
            st.dataframe(features[ram_cols].describe().T, use_container_width=True)
    st.info(
        "Interpretation note: the current dataset contains only one RAM-matched session. "
        "RAM values are shown descriptively; this sample is insufficient for reliable "
        "category-level or session-level correlation claims."
    )
    st.markdown("---")
    st.markdown("**Monitoring charts**")
    plot_dir = os.path.join(PROCESSED, "plots")
    resource_charts = [
        ("ram_usage_over_time.png", "System RAM usage over time"),
        ("browser_ram_usage.png", "Browser RAM usage over time"),
        ("cpu_usage_over_time.png", "CPU usage over time"),
    ]
    available_charts = [(name, label) for name, label in resource_charts if os.path.exists(os.path.join(plot_dir, name))]
    if available_charts:
        chart_cols = st.columns(len(available_charts))
        for col, (name, label) in zip(chart_cols, available_charts):
            with col:
                st.markdown(f"**{label}**")
                st.image(os.path.join(plot_dir, name), use_container_width=True)
    else:
        st.caption("No resource monitoring chart images found yet.")

with intelligence_tab:
    section("AI-assisted intelligence", "Models & insights")
    anomaly_total = len(anomalies)
    if anomaly_total and "_is_anomaly" in anomalies:
        anomaly_pct = anomaly_count / anomaly_total * 100
        a, b = st.columns(2)
        a.metric("Sessions flagged", f"{anomaly_count} / {anomaly_total}")
        b.metric("Flagged share", f"{anomaly_pct:.1f}%")
        st.caption("Anomaly flags identify unusual feature patterns. They are not diagnoses or definitive judgments about behaviour.")
        flagged = anomalies[anomalies["_is_anomaly"]].copy()
        if not flagged.empty:
            display = [c for c in ["session_id", "anomaly_score", "session_length", "pages_visited", "unique_domains"] if c in flagged]
            st.dataframe(flagged[display] if display else flagged, use_container_width=True, hide_index=True)
    else:
        st.info("Anomaly output is not available.")

    st.markdown("---")
    left, right = st.columns(2)
    with left:
        section("Behaviour insights")
        if insights_text:
            for item in insights_text:
                st.markdown(f"- {item}")
        else:
            st.caption("No generated behaviour insights found.")
    with right:
        section("Recommendations")
        if recommendations_text:
            for item in recommendations_text:
                st.markdown(f"- {item}")
        else:
            st.caption("No generated recommendations found.")

    st.markdown("---")
    st.markdown(
        """
        <div class="info-card">
          <strong>Model interpretation</strong><br>
          <span class="muted">
          The LSTM is an experimental sequence-classification component. Its test accuracy
          and macro-F1 should be interpreted alongside class-level support and imbalance.
          The autoencoder identifies unusual feature combinations for review, not harmful
          or unhealthy behaviour.
          </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

with data_tab:
    section("Data quality, exports and reports", "Project outputs")
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Raw records", f"{raw_count:,}")
    q2.metric("Invalid route records", f"{invalid_route_count:,}")
    q3.metric("Valid events", f"{len(history):,}")
    q4.metric("Filtered events", f"{len(filtered):,}")

    st.markdown("---")
    st.markdown("**Data processing summary**")
    quality = pd.DataFrame(
        {
            "Processing stage": [
                "Raw cleaned-history input",
                "Invalid timestamp / empty URL exclusion",
                "Invalid /undefined route exclusion",
                "Valid browsing events",
                "Sessions generated",
            ],
            "Records": [
                raw_count,
                invalid_basic,
                invalid_route_count,
                len(history),
                len(features) if not features.empty else 0,
            ],
        }
    )
    st.dataframe(quality, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("**Download project outputs**")
    download_cols = st.columns(3)
    with download_cols[0]:
        st.download_button(
            "⬇ Filtered browsing CSV",
            data=filtered.drop(columns=["date", "hour", "day_name", "domain"], errors="ignore").to_csv(index=False).encode("utf-8"),
            file_name="filtered_browsing_history.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with download_cols[1]:
        if os.path.exists(REPORT_FILE):
            with open(REPORT_FILE, "rb") as report_handle:
                report_bytes = report_handle.read()
            st.download_button(
                "⬇ PDF analysis report",
                data=report_bytes,
                file_name="RAM_Analysis_Report.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        else:
            st.button("PDF report unavailable", disabled=True, use_container_width=True)
    with download_cols[2]:
        if not features.empty:
            st.download_button(
                "⬇ Session features CSV",
                data=features.to_csv(index=False).encode("utf-8"),
                file_name="session_features.csv",
                mime="text/csv",
                use_container_width=True,
            )

    st.markdown("---")
    with st.expander("Show available project output files"):
        output_files = [
            CLEAN_HISTORY, FEATURES_FILE, ANOMALIES_FILE, CLUSTERS_FILE,
            INSIGHTS_FILE, RECOMMENDATIONS_FILE, REPORT_FILE,
        ]
        status_df = pd.DataFrame(
            {
                "Output": [os.path.basename(p) for p in output_files],
                "Status": ["Available" if os.path.exists(p) else "Missing" for p in output_files],
            }
        )
        st.dataframe(status_df, use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------
st.markdown("---")
st.markdown(
    """
    <div style="text-align:center; color:#7890ad; font-size:.76rem; padding:.4rem 0 1rem 0;">
      RAM Analyser · Behaviour analytics and system monitoring ·
      Interpret automated insights in context
    </div>
    """,
    unsafe_allow_html=True,
)
