
import os
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.config.paths import DATA_DIR


# ============================================================
# CONFIGURATION
# ============================================================

INPUT_FILE = os.path.join(
    DATA_DIR, "processed", "session_features.csv"
)

OUTPUT_FILE = os.path.join(
    DATA_DIR, "processed", "session_clusters.csv"
)

SUMMARY_FILE = os.path.join(
    DATA_DIR, "processed", "cluster_summary.csv"
)

PLOT_DIR = os.path.join(
    DATA_DIR, "processed", "plots"
)

RANDOM_STATE = 42
MAX_CLUSTERS = 7
N_INIT = 20
PLOT_DPI = 180

os.makedirs(
    os.path.dirname(OUTPUT_FILE),
    exist_ok=True
)

os.makedirs(
    PLOT_DIR,
    exist_ok=True
)


# ============================================================
# HELPER FUNCTION: SAVE AND DISPLAY PLOTS
# ============================================================

def save_plot(fig, filename):
    """
    Save the chart and display it interactively.
    The chart window closes when the user closes it.
    """

    output_path = os.path.join(
        PLOT_DIR,
        filename
    )

    fig.tight_layout()

    # Save chart before displaying it.
    fig.savefig(
        output_path,
        dpi=PLOT_DPI,
        bbox_inches="tight",
        facecolor="white"
    )

    if not os.path.exists(output_path):
        raise RuntimeError(
            f"Chart was not created: {output_path}"
        )

    file_size = os.path.getsize(output_path)

    if file_size == 0:
        raise RuntimeError(
            f"Chart file is empty: {filename}"
        )

    print(f"\nDisplaying: {filename}")
    print(f"Saved: {output_path}")
    print(f"File size: {file_size:,} bytes")

    # Display the chart.
    # Close the chart window to continue to the next chart.
    plt.show(block=True)

    plt.close(fig)

    if file_size < 5000:
        warnings.warn(
            f"Chart file is unusually small: "
            f"{filename} ({file_size} bytes)"
        )


# ============================================================
# HELPER FUNCTION: ASSIGN CLUSTER LABELS
# ============================================================

def assign_cluster_labels(summary):
    """
    Assign descriptive browsing behaviour labels
    based on cluster averages.
    """

    labels = {}

    for cluster_id, row in summary.iterrows():

        duration = row.get(
            "session_length", 0
        )

        pages = row.get(
            "pages_visited", 0
        )

        domains = row.get(
            "unique_domains", 0
        )

        if duration >= 2000 and pages >= 40:

            label = "Heavy Multitasking"

        elif pages >= 20 or domains >= 8:

            label = "Exploratory Browsing"

        elif duration < 500 and pages < 20:

            label = "Casual Browsing"

        else:

            label = "Focused Work"

        labels[cluster_id] = label

    return labels


# ============================================================
# START
# ============================================================

print("\n================================================")
print("STEP 6 : SESSION CLUSTERING")
print("================================================\n")

print("Input:", INPUT_FILE)
print("Output:", OUTPUT_FILE)
print("Plots:", PLOT_DIR)


# ============================================================
# LOAD DATA
# ============================================================

if not os.path.exists(INPUT_FILE):

    raise FileNotFoundError(
        f"Session feature file not found: {INPUT_FILE}"
    )

df = pd.read_csv(INPUT_FILE)

if df.empty:

    raise ValueError(
        "Session feature dataset is empty."
    )

print("\nRows loaded:", len(df))


# ============================================================
# FEATURE SELECTION
# ============================================================

candidate_features = [
    "session_length",
    "pages_visited",
    "unique_domains",
    "domain_switches",
    "session_complexity",
    "ram_per_page",
    "session_intensity"
]

feature_cols = []

for col in candidate_features:

    if col not in df.columns:
        continue

    numeric = pd.to_numeric(
        df[col],
        errors="coerce"
    )

    valid_count = numeric.notna().sum()

    unique_count = numeric.nunique(
        dropna=True
    )

    if valid_count == 0:

        print(
            f"Excluded {col}: all values are missing"
        )

        continue

    if unique_count <= 1:

        print(
            f"Excluded {col}: constant feature"
        )

        continue

    feature_cols.append(col)


if len(feature_cols) < 2:

    raise ValueError(
        "At least two valid numeric features "
        "are required for clustering."
    )


print("\nFeatures selected:")

for col in feature_cols:
    print(" -", col)


# ============================================================
# CLEAN AND IMPUTE FEATURES
# ============================================================

features = df[feature_cols].copy()

for col in feature_cols:

    features[col] = pd.to_numeric(
        features[col],
        errors="coerce"
    )

    median_value = features[col].median()

    features[col] = features[col].fillna(
        median_value
    )


# ============================================================
# REMOVE INVALID ROWS
# ============================================================

valid_mask = np.isfinite(
    features.to_numpy(dtype=float)
).all(axis=1)

if not valid_mask.all():

    removed = int(
        (~valid_mask).sum()
    )

    print(
        f"\nRemoving {removed} rows containing "
        "invalid feature values."
    )

    df = df.loc[valid_mask].copy()

    features = features.loc[valid_mask].copy()


if len(features) < 3:

    raise ValueError(
        "Not enough valid sessions for clustering."
    )


# ============================================================
# OUTLIER CLIPPING
# ============================================================

print("\nApplying outlier clipping...")

lower = features.quantile(0.01)

upper = features.quantile(0.99)

features = features.clip(
    lower=lower,
    upper=upper,
    axis=1
)


# ============================================================
# SCALE FEATURES
# ============================================================

print("Applying StandardScaler...")

scaler = StandardScaler()

X = scaler.fit_transform(
    features
)

if not np.isfinite(X).all():

    raise ValueError(
        "Scaled features contain NaN or infinite values."
    )


# ============================================================
# DETERMINE VALID CLUSTER RANGE
# ============================================================

max_k = min(
    MAX_CLUSTERS,
    len(features) - 1
)

K_range = list(
    range(2, max_k + 1)
)

if not K_range:

    raise ValueError(
        "Unable to calculate cluster scores."
    )


print("\nCluster range:", K_range)


# ============================================================
# ELBOW METHOD
# ============================================================

print("\nCalculating Elbow Method...")

inertia_values = []

for k in K_range:

    model = KMeans(
        n_clusters=k,
        random_state=RANDOM_STATE,
        n_init=N_INIT
    )

    model.fit(X)

    inertia_values.append(
        model.inertia_
    )


fig, ax = plt.subplots(
    figsize=(9, 5)
)

ax.plot(
    K_range,
    inertia_values,
    marker="o",
    linewidth=2
)

ax.set_title(
    "Elbow Method",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel(
    "Number of Clusters (K)"
)

ax.set_ylabel(
    "Inertia"
)

ax.set_xticks(
    K_range
)

ax.grid(
    alpha=0.3
)

save_plot(
    fig,
    "elbow.png"
)


# ============================================================
# SILHOUETTE ANALYSIS
# ============================================================

print("\nCalculating Silhouette Scores...")

scores = {}

for k in K_range:

    model = KMeans(
        n_clusters=k,
        random_state=RANDOM_STATE,
        n_init=N_INIT
    )

    labels = model.fit_predict(X)

    if len(np.unique(labels)) < 2:
        continue

    if len(np.unique(labels)) >= len(X):
        continue

    score = silhouette_score(
        X,
        labels
    )

    scores[k] = score

    print(
        f"K={k} | Silhouette Score={score:.4f}"
    )


if not scores:

    raise ValueError(
        "No valid silhouette scores could be calculated."
    )


# ============================================================
# SELECT BEST K
# ============================================================

best_k = max(
    scores,
    key=scores.get
)

best_score = scores[best_k]

print("\nBest K:", best_k)

print(
    "Best Silhouette Score:",
    round(best_score, 4)
)


# ============================================================
# SILHOUETTE PLOT
# ============================================================

fig, ax = plt.subplots(
    figsize=(9, 5)
)

ax.plot(
    list(scores.keys()),
    list(scores.values()),
    marker="o",
    linewidth=2
)

ax.axvline(
    best_k,
    linestyle="--",
    alpha=0.7,
    label=f"Selected K = {best_k}"
)

ax.set_title(
    "Silhouette Analysis",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel(
    "Number of Clusters (K)"
)

ax.set_ylabel(
    "Silhouette Score"
)

ax.set_xticks(
    list(scores.keys())
)

ax.legend()

ax.grid(
    alpha=0.3
)

save_plot(
    fig,
    "silhouette.png"
)


# ============================================================
# FINAL KMEANS MODEL
# ============================================================

print("\nTraining final KMeans model...")

final_model = KMeans(
    n_clusters=best_k,
    random_state=RANDOM_STATE,
    n_init=N_INIT
)

df["cluster"] = final_model.fit_predict(X)


# ============================================================
# CLUSTER SUMMARY
# ============================================================

summary = (
    df.groupby("cluster")[feature_cols]
    .mean()
    .sort_values("session_length")
)

labels_map = assign_cluster_labels(
    summary
)

df["cluster_label"] = df["cluster"].map(
    labels_map
)

summary = summary.reset_index()

summary["cluster_label"] = summary["cluster"].map(
    labels_map
)

summary.to_csv(
    SUMMARY_FILE,
    index=False
)

print("\nCLUSTER SUMMARY:")

print(
    summary.to_string(index=False)
)

print("\nCLUSTER LABELS:")

print(labels_map)

print("\nCLUSTER DISTRIBUTION:")

print(
    df["cluster_label"].value_counts().to_string()
)


# ============================================================
# CHART 1: CLUSTER DISTRIBUTION
# ============================================================

distribution = (
    df["cluster_label"]
    .value_counts()
    .sort_values(ascending=False)
)

fig, ax = plt.subplots(
    figsize=(9, 5)
)

bars = ax.bar(
    distribution.index,
    distribution.values
)

ax.set_title(
    "Session Cluster Distribution",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel(
    "Browsing Behaviour Cluster"
)

ax.set_ylabel(
    "Number of Sessions"
)

ax.tick_params(
    axis="x",
    rotation=15
)

ax.bar_label(
    bars,
    padding=3
)

ax.grid(
    axis="y",
    alpha=0.3
)

save_plot(
    fig,
    "cluster_distribution.png"
)


# ============================================================
# CHART 2: CLUSTER FEATURE COMPARISON
# ============================================================

# Calculate cluster averages using the same clipped
# feature values supplied to the K-Means algorithm.

cluster_means = (
    features.assign(
        cluster=df["cluster"].to_numpy()
    )
    .groupby("cluster")[feature_cols]
    .mean()
)

# Fit the comparison scaler using the FULL session dataset.
# This avoids artificially forcing the cluster means
# to -1 and +1 by fitting on only the cluster averages.

comparison_scaler = StandardScaler()

comparison_scaler.fit(
    features[feature_cols]
)

comparison_values = comparison_scaler.transform(
    cluster_means[feature_cols]
)

comparison_df = pd.DataFrame(
    comparison_values,
    index=[
        labels_map.get(i, str(i))
        for i in cluster_means.index
    ],
    columns=feature_cols
)

fig, ax = plt.subplots(
    figsize=(13, 7)
)

comparison_df.T.plot(
    kind="bar",
    ax=ax,
    width=0.75
)

ax.set_title(
    "Cluster Feature Comparison (Standardized Means)",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel(
    "Browsing Behaviour Features"
)

ax.set_ylabel(
    "Standardized Mean (Z-score)"
)

ax.legend(
    title="Browsing Cluster",
    bbox_to_anchor=(1.02, 1),
    loc="upper left"
)

ax.tick_params(
    axis="x",
    rotation=35
)

ax.axhline(
    y=0,
    color="black",
    linewidth=0.8,
    alpha=0.6
)

ax.grid(
    axis="y",
    alpha=0.3
)

save_plot(
    fig,
    "cluster_feature_comparison.png"
)


# ============================================================
# CHART 3: CLUSTER SCATTER USING PCA
# ============================================================

pca = PCA(
    n_components=2,
    random_state=RANDOM_STATE
)

X_pca = pca.fit_transform(X)

pca_df = pd.DataFrame({
    "PC1": X_pca[:, 0],
    "PC2": X_pca[:, 1],
    "cluster": df["cluster"].to_numpy(),
    "cluster_label": df["cluster_label"].to_numpy()
})

fig, ax = plt.subplots(
    figsize=(9, 6)
)

for cluster_id in sorted(
    pca_df["cluster"].unique()
):

    subset = pca_df[
        pca_df["cluster"] == cluster_id
    ]

    label = labels_map.get(
        cluster_id,
        str(cluster_id)
    )

    ax.scatter(
        subset["PC1"],
        subset["PC2"],
        label=label,
        alpha=0.7,
        s=35
    )


ax.set_title(
    "Session Clusters - PCA Visualization",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel(
    "Principal Component 1"
)

ax.set_ylabel(
    "Principal Component 2"
)

ax.legend()

ax.grid(
    alpha=0.3
)

explained = pca.explained_variance_ratio_.sum()

ax.text(
    0.02,
    0.98,
    f"Variance explained by 2 components: {explained:.1%}",
    transform=ax.transAxes,
    verticalalignment="top"
)

save_plot(
    fig,
    "cluster_scatter.png"
)


# ============================================================
# CHART 4: SESSION LENGTH BY CLUSTER
# ============================================================

cluster_order = [
    labels_map[i]
    for i in sorted(labels_map)
]

duration_data = [
    df.loc[
        df["cluster_label"] == label,
        "session_length"
    ].dropna().values
    for label in cluster_order
]

fig, ax = plt.subplots(
    figsize=(9, 5)
)

ax.boxplot(
    duration_data,
    showfliers=True
)

ax.set_xticks(
    range(1, len(cluster_order) + 1)
)

ax.set_xticklabels(
    cluster_order
)

ax.set_title(
    "Session Length by Cluster",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel(
    "Browsing Behaviour Cluster"
)

ax.set_ylabel(
    "Session Duration (Seconds)"
)

ax.tick_params(
    axis="x",
    rotation=15
)

ax.grid(
    axis="y",
    alpha=0.3
)

save_plot(
    fig,
    "session_length_by_cluster.png"
)


# ============================================================
# CHART 5: PAGES VISITED BY CLUSTER
# ============================================================

pages_data = [
    df.loc[
        df["cluster_label"] == label,
        "pages_visited"
    ].dropna().values
    for label in cluster_order
]

fig, ax = plt.subplots(
    figsize=(9, 5)
)

ax.boxplot(
    pages_data,
    showfliers=True
)

ax.set_xticks(
    range(1, len(cluster_order) + 1)
)

ax.set_xticklabels(
    cluster_order
)

ax.set_title(
    "Pages Visited by Cluster",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel(
    "Browsing Behaviour Cluster"
)

ax.set_ylabel(
    "Pages Visited"
)

ax.tick_params(
    axis="x",
    rotation=15
)

ax.grid(
    axis="y",
    alpha=0.3
)

save_plot(
    fig,
    "pages_by_cluster.png"
)


# ============================================================
# SAVE FINAL DATASET
# ============================================================

df.to_csv(
    OUTPUT_FILE,
    index=False
)


# ============================================================
# FINAL OUTPUT VALIDATION
# ============================================================

expected_plots = [
    "elbow.png",
    "silhouette.png",
    "cluster_distribution.png",
    "cluster_feature_comparison.png",
    "cluster_scatter.png",
    "session_length_by_cluster.png",
    "pages_by_cluster.png"
]

print("\n================================================")
print("CLUSTERING OUTPUT VALIDATION")
print("================================================")

all_valid = True

for filename in expected_plots:

    path = os.path.join(
        PLOT_DIR,
        filename
    )

    if os.path.exists(path):

        size = os.path.getsize(path)

        status = (
            "OK"
            if size >= 5000
            else "CHECK - SMALL FILE"
        )

        print(
            f"{filename}: {size:,} bytes | {status}"
        )

        if size < 5000:
            all_valid = False

    else:

        print(
            f"{filename}: MISSING"
        )

        all_valid = False


print("\n================================================")
print("SESSION CLUSTERING COMPLETED")
print("================================================")

print(
    "Sessions clustered:",
    len(df)
)

print(
    "Features used:",
    feature_cols
)

print(
    "Selected K:",
    best_k
)

print(
    "Silhouette Score:",
    round(best_score, 4)
)

print(
    "Output dataset:",
    OUTPUT_FILE
)

print(
    "Cluster summary:",
    SUMMARY_FILE
)

print(
    "Plot directory:",
    PLOT_DIR
)

if all_valid:

    print(
        "\nAll seven clustering charts passed "
        "file-size validation."
    )

else:

    print(
        "\nWARNING: One or more charts need "
        "further inspection."
    )
