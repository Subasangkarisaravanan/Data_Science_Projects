# RAM Analyser

### Browsing Behaviour Analytics, Session Intelligence & System Resource Monitoring

RAM Analyser is a Python-based analytics project that studies browser
activity, groups browsing events into sessions, identifies behavioural
patterns, detects unusual sessions, and brings the results together in
an interactive Streamlit dashboard and PDF report.

The project combines browser-history processing, feature engineering,
machine-learning techniques, system resource monitoring, visual
analytics, and automated reporting.

> **Project status:** The core pipeline and Streamlit dashboard are
> operational. The latest validated dataset contained 24,197 raw
> cleaned-history records. The session workflow excluded 20,047 records
> matching the known invalid `/undefined` route and retained 4,150 valid
> browsing events, which were grouped into 214 sessions.

------------------------------------------------------------------------

## Table of Contents

-   [Project Overview](#project-overview)
-   [Key Features](#key-features)
-   [Technology Stack](#technology-stack)
-   [Project Workflow](#project-workflow)
-   [Project Structure](#project-structure)
-   [Machine Learning and Analytics](#machine-learning-and-analytics)
-   [Latest Validated Results](#latest-validated-results)
-   [Dashboard](#dashboard)
-   [Generated Outputs](#generated-outputs)
-   [Installation](#installation)
-   [Running the Project](#running-the-project)
-   [Configuration](#configuration)
-   [Data Processing Notes](#data-processing-notes)
-   [Limitations and Responsible
    Interpretation](#limitations-and-responsible-interpretation)
-   [Privacy and Security](#privacy-and-security)
-   [Future Enhancements](#future-enhancements)
-   [Author](#author)

------------------------------------------------------------------------

## Project Overview

Modern browsers generate large volumes of activity data. Looking at
individual page visits alone does not provide a useful picture of
browsing behaviour or how browsing activity relates to system resource
usage.

RAM Analyser processes browser history and available system-monitoring
data to create a session-level view of activity.

The project is designed to answer questions such as:

-   Which browsing categories account for the most recorded visits?
-   Which websites are visited most frequently?
-   At what times and on which days is browsing activity highest?
-   How can individual page visits be grouped into meaningful sessions?
-   Which sessions show higher browsing intensity or multitasking
    patterns?
-   Which sessions contain unusual feature combinations?
-   What RAM and CPU measurements are available during the monitoring
    period?
-   What summaries and recommendations can be generated from the
    processed data?

The system provides descriptive analytics and experimental
machine-learning outputs. It does not attempt to diagnose a user or
infer intent from browsing activity.

------------------------------------------------------------------------

## Key Features

### 1. Browser History Extraction

-   Extracts browser visit history from supported local browser
    profiles.
-   Supports the configured Chrome and Microsoft Edge profile locations.
-   Preserves individual visit records, including repeat visits.
-   Uses a database-safe extraction approach to read browser history.
-   Writes the extracted records to a raw CSV output.

### 2. Data Cleaning and Activity Classification

-   Cleans and prepares extracted browser history.
-   Uses rule-based classification for recognizable activity patterns.
-   Uses an AI-assisted classification step for records requiring
    additional context.
-   Extracts search-query information where available.
-   Stores cleaned records and a separate classification-review output.
-   Retains an `Other` or low-confidence outcome where classification is
    uncertain.

### 3. Session Building

-   Groups browsing events into sessions.
-   Separates sessions by browser and profile.
-   Uses a 15-minute inactivity threshold to identify a new session.
-   Excludes the known invalid `/undefined` route from session-building
    data.
-   Preserves the original cleaned-history input.
-   Retains valid repeated visits.

### 4. Session Feature Engineering

Session-level features include, where available:

-   Session duration
-   Pages visited
-   Unique domains
-   Domain switches
-   Category switches
-   Session complexity
-   Session intensity
-   Session start hour
-   Dominant browsing category

These features provide the inputs for clustering, anomaly detection, and
behaviour summaries.

### 5. RAM and CPU Monitoring

-   Collects system resource measurements during the configured
    monitoring period.
-   Produces RAM and CPU usage outputs and visualizations.
-   Attempts to align resource samples with browsing activity by time.
-   Reports the availability of matched measurements rather than
    assuming that every historical browsing event has a corresponding
    RAM sample.

### 6. Behavioural Clustering

-   Uses K-Means clustering to group sessions with similar feature
    patterns.
-   Uses feature scaling before clustering.
-   Evaluates candidate cluster counts using elbow and silhouette
    analysis.
-   Produces cluster assignments and supporting visualizations.

The current project labels the two resulting groups as **Casual
Browsing** and **Heavy Multitasking**. These are descriptive labels for
the observed feature groups, not fixed personality or productivity
categories.

### 7. Autoencoder-Based Anomaly Detection

-   Trains an autoencoder on session features.
-   Uses reconstruction error to identify unusual feature combinations.
-   Applies a data-driven threshold to flag sessions for review.
-   Exports anomaly scores and flags.

An anomaly is an unusual statistical pattern and should be reviewed in
context. It is not evidence of harmful, unhealthy, or intentional
behaviour.

### 8. LSTM Sequence Analysis

-   Uses an LSTM-based sequence model for browsing-category sequence
    analysis.
-   Uses an embedding layer and stacked LSTM layers.
-   Applies dropout and early stopping during training.
-   Saves the trained model and category mapping.

The LSTM is an experimental component. Its results must be interpreted
alongside class-level precision, recall, F1-score, and category support,
especially because the browsing categories are imbalanced.

### 9. Behaviour Insights and Recommendations

-   Summarizes category distribution and session patterns.
-   Highlights activity trends and selected session indicators.
-   Generates text-based recommendations from available analytics.
-   Includes cautionary language where an indicator should not be
    treated as a definitive judgement.

### 10. Interactive Streamlit Dashboard

The dashboard provides a consolidated interface for exploring the
processed outputs.

Current dashboard areas include:

-   Executive overview
-   Browsing activity analytics
-   Session and clustering analysis
-   System and RAM monitoring
-   AI-assisted intelligence and recommendations
-   Data quality, CSV exports, and PDF report download

The dashboard includes date, category, and browser filters where the
corresponding source fields are available.

### 11. Automated PDF Reporting

The PDF report combines:

-   Raw and filtered record counts
-   Valid browsing category distribution
-   Session statistics
-   RAM measurement availability
-   Anomaly review summary
-   Cluster distribution
-   Generated visualizations

The report distinguishes raw browser records from valid browsing events
used in session analysis.

------------------------------------------------------------------------

## Technology Stack

  -----------------------------------------------------------------------
  Area                                Technologies
  ----------------------------------- -----------------------------------
  Programming language                Python

  Data processing                     Pandas, NumPy

  Visualization                       Matplotlib, Seaborn, Plotly

  Dashboard                           Streamlit

  Machine learning                    Scikit-learn

  Sequence modelling                  TensorFlow / Keras

  Deep learning utilities             PyTorch (used in the project
                                      environment for related
                                      experiments)

  Data storage                        CSV files

  Reporting                           FPDF / PyFPDF-compatible PDF
                                      generation

  Development environment             PyCharm, Python virtual environment

  Operating environment               Windows
  -----------------------------------------------------------------------

The exact installed package versions are environment-dependent. Use the
project's `requirements.txt` if one is maintained in the repository.

------------------------------------------------------------------------

## Project Workflow

The end-to-end workflow is:

``` text
Browser Profiles
      |
      v
Browser History Extraction
      |
      v
Raw Browsing History CSV
      |
      v
Cleaning and Activity Classification
      |
      v
Cleaned Browsing History
      |
      +------------------------------+
      |                              |
      v                              v
Session Building              RAM / CPU Collection
      |                              |
      v                              |
Session Feature Engineering          |
      |                              |
      +---------------+--------------+
                      |
                      v
             Time-Based Data Matching
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
       K-Means    Autoencoder     LSTM
      Clustering  Anomalies    Sequences
          |           |           |
          +-----------+-----------+
                      |
                      v
          Behaviour Insights & Recommendations
                      |
              +-------+-------+
              |               |
              v               v
       Streamlit Dashboard   PDF Report
```

The diagram is a logical overview. The exact execution order is
controlled by the project's pipeline script and individual modules.

------------------------------------------------------------------------

## Project Structure

The following is the logical structure used by the project. Some
generated files appear only after the corresponding pipeline stages have
run.

``` text
RAM_Analyser/
│
├── data/
│   ├── browsing_history_raw.csv
│   ├── ram_browsing_merged.csv
│   │
│   └── processed/
│       ├── cleaned_history.csv
│       ├── classification_review.csv
│       ├── browsing_sessions.csv
│       ├── session_features.csv
│       ├── session_clusters.csv
│       ├── session_anomalies.csv
│       ├── social_loops.csv
│       ├── recommendations.txt
│       ├── behavior_insights.txt
│       ├── lstm_model.keras
│       ├── lstm_categories.json
│       │
│       └── plots/
│           ├── browser_ram_usage.png
│           ├── category_distribution.png
│           ├── cluster_distribution.png
│           ├── cluster_feature_comparison.png
│           ├── cluster_scatter.png
│           ├── cpu_usage_over_time.png
│           ├── daily_activity.png
│           ├── elbow.png
│           ├── hourly_activity.png
│           ├── pages_by_cluster.png
│           ├── pages_per_session.png
│           ├── ram_usage_over_time.png
│           ├── session_duration_distribution.png
│           ├── session_length_by_cluster.png
│           ├── silhouette.png
│           └── top_websites.png
│
├── src/
│   ├── app.py
│   │
│   ├── collect/
│   │   ├── history_extractor.py
│   │   ├── ram_logger.py
│   │   └── active_tab_tracker.py
│   │
│   ├── prep/
│   │   ├── clean_history.py
│   │   └── session_builder.py
│   │
│   ├── data_processing/
│   │   └── merge_data.py
│   │
│   ├── models/
│   │   ├── session_features.py
│   │   ├── session_clustering.py
│   │   ├── autoencoder_model.py
│   │   └── lstm_model.py
│   │
│   ├── analytics/
│   │   ├── ram_correlation.py
│   │   ├── social_loop_detection.py
│   │   ├── recommendation_engine.py
│   │   ├── behavior_insights.py
│   │   └── report_generator.py
│   │
│   └── config/
│       └── paths.py
│
├── run_pipeline.py
├── requirements.txt
├── RAM_Analysis_Report.pdf
└── README.md
```

> This tree documents the modules and outputs used during the project
> workflow. If your local repository has additional files or slightly
> different names, retain the actual repository structure when
> publishing it.

------------------------------------------------------------------------

## Machine Learning and Analytics

### K-Means Clustering

K-Means groups sessions using engineered browsing features. Features are
scaled before clustering so that variables with larger numeric ranges do
not automatically dominate the distance calculation.

The project evaluates candidate values of K using:

-   Elbow method
-   Silhouette score

The current validated run selected **K = 2**.

### Autoencoder Anomaly Detection

The autoencoder learns to reconstruct session feature vectors.
Reconstruction error is used as an anomaly score.

Sessions with reconstruction errors above the selected threshold are
flagged for review.

### LSTM Sequence Model

The LSTM model processes sequences of browsing categories and predicts a
category outcome using a neural-network classification architecture.

The model uses:

-   Embedding layer
-   LSTM layers
-   Dropout
-   Dense classification layers
-   Adam optimizer
-   Categorical cross-entropy loss
-   Early stopping

Because the category distribution is imbalanced, overall accuracy alone
is not sufficient to evaluate this model.

### Behavioural Analytics

Descriptive analytics summarize browsing activity by category, website,
date, hour, and session. Recommendations are based on these observed
summaries and should be interpreted as prompts for review rather than
definitive conclusions.

------------------------------------------------------------------------

## Latest Validated Results

The following figures are from the validated run documented during
development. They are a snapshot of that dataset, not permanent
performance guarantees.

### Browsing data and sessions

  -----------------------------------------------------------------------
  Metric                                                           Result
  ------------------------------ ----------------------------------------
  Raw cleaned-history records                                      24,197

  Known invalid `/undefined`                                       20,047
  routes excluded from session   
  analysis                       

  Valid browsing events                                             4,150

  Browser/profile pairs                                                 3

  Sessions generated                                                  214

  Session inactivity threshold                                 15 minutes
  -----------------------------------------------------------------------

### Valid browsing category distribution

  Category             Visits
  --------------- -----------
  Education             1,465
  Work                  1,176
  Technology              397
  Other                   365
  Shopping                327
  Social Media            151
  Personal                107
  Gaming                   76
  Entertainment            72
  News                      8
  Finance                   6
  **Total**         **4,150**

### Clustering

  Cluster                Sessions      Share
  -------------------- ---------- ----------
  Casual Browsing             195      91.1%
  Heavy Multitasking           19       8.9%
  **Total**               **214**   **100%**

-   Selected cluster count: 2
-   Silhouette score in the validated run: approximately 0.802

### Anomaly detection

  Metric                          Result
  ----------------------------- --------
  Sessions evaluated                 214
  Sessions flagged for review          4

### RAM matching limitation

  Metric                                                     Result
  -------------------------------------- --------------------------
  RAM monitoring samples collected                              120
  Sessions with valid RAM measurements                     1 of 214
  Average RAM in matched session data      Approximately 7,492.9 MB

The RAM measurements are descriptive only. One matched session is not
enough to establish a reliable statistical relationship between browsing
categories and RAM consumption.

### LSTM evaluation

The latest documented LSTM run reported:

  Metric             Result
  ---------------- --------
  Test accuracy      64.89%
  Macro F1-score     0.5309

These results should be presented as experimental. Performance varies by
category, and the dataset contains substantial class imbalance.

------------------------------------------------------------------------

## Dashboard

Start the dashboard from the project root:

``` bash
streamlit run src/app.py
```

The dashboard includes interactive filters and visualizations for:

-   Browsing category distribution
-   Most visited websites
-   Daily and hourly activity
-   Day-of-week and time-of-day patterns
-   Session durations and page counts
-   Session clusters
-   Anomaly flags
-   RAM and CPU monitoring charts
-   Behaviour insights and recommendations
-   CSV and PDF downloads

### Suggested screenshots for the GitHub README

Add screenshots from your running dashboard to a folder such as
`docs/images/` and include them here:

``` markdown
![Dashboard overview](docs/images/dashboard-overview.png)

![Activity analytics](docs/images/activity-analytics.png)

![Session clustering](docs/images/session-clustering.png)

![System monitoring](docs/images/system-monitoring.png)

![AI insights](docs/images/ai-insights.png)
```

Replace these example image paths with screenshots captured from your
own dashboard.

------------------------------------------------------------------------

## Generated Outputs

  -----------------------------------------------------------------------
  Output                              Purpose
  ----------------------------------- -----------------------------------
  `browsing_history_raw.csv`          Extracted browser visit records

  `cleaned_history.csv`               Cleaned and classified browsing
                                      history

  `classification_review.csv`         Records requiring manual
                                      classification review

  `browsing_sessions.csv`             Events grouped into sessions

  `ram_browsing_merged.csv`           Browsing and resource data prepared
                                      for matching

  `session_features.csv`              Engineered session-level features

  `session_clusters.csv`              Session cluster assignments

  `session_anomalies.csv`             Anomaly scores and flags

  `social_loops.csv`                  Sessions identified by the
                                      social-concentration heuristic

  `recommendations.txt`               Generated recommendations

  `behavior_insights.txt`             Generated behaviour summaries

  `lstm_model.keras`                  Saved LSTM model

  `lstm_categories.json`              Category mapping used by the LSTM

  `RAM_Analysis_Report.pdf`           Generated PDF report
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## Installation

### Prerequisites

-   Windows or another supported Python environment
-   Python 3.10 is the version used for the validated development
    environment
-   Git
-   A local browser profile for browser-history extraction
-   Sufficient disk space for generated CSV files, model artifacts,
    charts, and reports

### 1. Clone the repository

``` bash
git clone https://github.com/YOUR_USERNAME/RAM_Analyser.git
cd RAM_Analyser
```

Replace `YOUR_USERNAME` with your GitHub username and use the actual
repository URL.

### 2. Create a virtual environment

Windows PowerShell:

``` powershell
py -3.10 -m venv venv
```

Activate it:

``` powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use the Python interpreter in the
virtual environment directly or follow your organization's PowerShell
execution policy.

### 3. Install dependencies

If the repository includes a tested `requirements.txt`:

``` powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The dashboard's interactive charts use Plotly. If it is not already
included:

``` powershell
pip install plotly
```

Do not install arbitrary latest versions of every deep-learning package
into an existing working environment. Use compatible versions from the
project's tested environment.

### 4. Verify the project paths

Check that `src/config/paths.py` points to the intended project data
directories. The project should be run from the repository root.

------------------------------------------------------------------------

## Running the Project

### Run the complete pipeline

From the project root with the virtual environment activated:

``` powershell
python run_pipeline.py
```

The pipeline orchestrator runs the configured collection and analytics
stages. Depending on the configuration, live RAM and active-tab
collection may run for a defined monitoring period.

### Run without starting the live collectors

If the required raw and collected data already exist and you want to
rerun the configured processing stages:

``` powershell
python run_pipeline.py --skip-collectors
```

Review the pipeline script before using this option to understand which
stages it still executes.

### Run individual modules

Run modules from the project root using module execution:

``` powershell
python -m src.collect.history_extractor
python -m src.prep.clean_history
python -m src.prep.session_builder
python -m src.data_processing.merge_data
python -m src.models.session_features
python -m src.analytics.ram_correlation
python -m src.models.session_clustering
python -m src.models.autoencoder_model
python -m src.models.lstm_model
python -m src.analytics.social_loop_detection
python -m src.analytics.recommendation_engine
python -m src.analytics.behavior_insights
python -m src.analytics.report_generator
```

Run a module only when its required input files are available.

### Run the Streamlit dashboard

``` powershell
streamlit run src/app.py
```

Streamlit displays a local URL in the terminal. Open that URL in your
browser.

------------------------------------------------------------------------

## Configuration

The project uses `src/config/paths.py` to centralize important file
paths.

Review this file when moving the project to another machine or changing
the data directory.

The session builder currently uses a **900-second (15-minute)**
inactivity threshold. Change this only if you intentionally want to
redefine the sessionization logic, and then rebuild downstream
session-based outputs.

------------------------------------------------------------------------

## Data Processing Notes

### Invalid `/undefined` route filtering

The validated dataset contained 20,047 records whose URL path was
`/undefined`.

These records were excluded from session-building and reporting analysis
because they represented an invalid route in the collected history. The
original cleaned-history CSV was retained.

The filtering is deliberately narrow: it targets the known invalid route
rather than deleting all records with missing titles or other
potentially valid browsing events.

### Raw and filtered record counts

The raw cleaned-history record count and valid session-analysis event
count are different measures. Reports and dashboards should show both so
that filtering is transparent.

### Repeat visits

Repeated visits are retained as individual browser events. The project
does not treat repeated visits as duplicates automatically because they
may represent genuine activity.

------------------------------------------------------------------------

## Limitations and Responsible Interpretation

1.  **RAM correlation coverage:** Resource monitoring ran for a much
    shorter period than the historical browser dataset. Only one session
    had a valid RAM match in the latest validated run. This is
    insufficient for reliable session-level or category-level RAM
    correlation.
2.  **LSTM class imbalance:** Some categories have substantially fewer
    training and test examples than others. Overall accuracy can hide
    weak performance on minority categories.
3.  **Anomaly interpretation:** Anomaly flags identify unusual feature
    patterns. They do not establish intent, productivity, health, or
    misconduct.
4.  **Behavioural cluster labels:** Labels such as Casual Browsing and
    Heavy Multitasking are descriptive interpretations of clusters, not
    objective assessments of a person.
5.  **Classification uncertainty:** Rule-based and AI-assisted
    categorization can make mistakes. The review output should be used
    to inspect uncertain classifications.
6.  **Browser coverage:** Extracted history depends on the supported
    browser profiles and local permissions available to the running
    account.
7.  **Local monitoring:** RAM and CPU values reflect the machine and
    monitoring period on which the collectors ran. They should not be
    generalized to other machines or time periods.

------------------------------------------------------------------------

## Privacy and Security

Browser history can contain highly sensitive personal and organizational
information.

Before publishing or sharing this project:

-   Do not commit personal browser-history CSV files.
-   Do not commit raw browsing URLs, search queries, profile databases,
    or personally identifying data.
-   Do not upload real browser-history exports to a public GitHub
    repository.
-   Keep credentials, tokens, passwords, and local configuration secrets
    out of source control.
-   Use synthetic or anonymized sample data for demonstrations.
-   Review screenshots and PDF reports for private URLs, account names,
    email addresses, and other sensitive information.
-   Follow applicable organizational policies before collecting or
    processing browser activity.

A suggested `.gitignore` is included below.

------------------------------------------------------------------------

## Suggested `.gitignore`

Create a `.gitignore` file in the repository root:

``` gitignore
# Python
__pycache__/
*.py[cod]
*.pyo
.pytest_cache/

# Virtual environments
venv/
.venv/
env/

# IDE
.idea/
.vscode/

# Sensitive or machine-specific browser data
data/browsing_history_raw.csv
data/ram_browsing_merged.csv
data/processed/cleaned_history.csv
data/processed/classification_review.csv
data/processed/browsing_sessions.csv
data/processed/session_features.csv
data/processed/session_clusters.csv
data/processed/session_anomalies.csv
data/processed/social_loops.csv

# Generated reports and model artifacts (include only if intentionally publishing)
RAM_Analysis_Report.pdf
data/processed/*.keras
data/processed/*.h5

# Local logs and temporary files
*.log
*.tmp
```

If you want to publish selected plots or a sample report, explicitly add
sanitized copies in a separate documentation folder rather than
committing private source data.

------------------------------------------------------------------------

## Future Enhancements

Potential improvements for future versions include:

-   Increase the overlap between browser activity collection and RAM/CPU
    monitoring.
-   Collect resource samples continuously during the same browsing
    sessions.
-   Evaluate RAM relationships only after enough matched sessions are
    available.
-   Improve minority-category LSTM evaluation using suitable class
    balancing and per-class metrics.
-   Add model versioning and reproducible experiment tracking.
-   Add automated data-quality checks and pipeline validation.
-   Add dashboard filters for session-level exploration and anomaly
    review.
-   Add configurable monitoring duration and session timeout.
-   Add exportable session-level summaries.
-   Add tests for extraction, filtering, session boundaries, and report
    generation.
-   Package the application for controlled deployment with appropriate
    privacy safeguards.

------------------------------------------------------------------------

## Author

**RAM Analyser --- Browsing Behaviour Analytics & System Resource
Monitoring**

Developed as a Python and Data Science project integrating data
extraction, preprocessing, feature engineering, machine learning,
visualization, and reporting.

When publishing the repository, add your preferred author name,
professional profile links, and contact details here.

------------------------------------------------------------------------

## Disclaimer

This project is intended for educational, analytical, and personal
experimentation purposes. It processes browsing and system-monitoring
data from the configured local environment. Automated classifications,
clusters, recommendations, and anomaly flags can be inaccurate and
should not be used as the sole basis for consequential decisions.
