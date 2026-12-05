# RAM Analyser

### Browser Activity Analytics, Session Analysis and System Resource Monitoring

## Project Overview

RAM Analyser is a Python-based project that analyses browser activity
and system resource usage. It collects browser history and monitoring
data, prepares the data for analysis, groups browsing events into
sessions, applies machine-learning techniques, and presents the analysis
through an interactive Streamlit dashboard.

The project explores browsing patterns and how they may relate to system
resource usage. It combines data collection, data cleaning, activity
classification, feature engineering, machine learning, visualisation,
and reporting in one workflow.

## How the Project Works

1.  **Browser history collection** -- Reads browsing visit information
    from supported local browser profiles, including Chrome and
    Microsoft Edge.
2.  **System monitoring** -- Collects system resource information while
    monitoring is running.
3.  **Data cleaning and classification** -- Prepares browser records,
    handles incomplete or invalid entries, extracts available
    search-query information, and classifies activity using rule-based
    logic and AI-assisted classification.
4.  **Session building** -- Groups related browsing events into
    sessions. Browser and profile information are considered, and an
    inactivity threshold is used to identify session boundaries.
5.  **Data preparation and merging** -- Prepares browsing and
    system-monitoring data for analysis and aligns available records
    using timestamps.
6.  **Feature engineering** -- Derives session-level features such as
    duration, pages visited, unique domains, domain changes, category
    changes, and session complexity.
7.  **Machine-learning analysis** -- Uses clustering to group sessions,
    an autoencoder to flag unusual session patterns, and an LSTM model
    for browsing-category sequence analysis.
8.  **Behaviour analysis** -- Produces descriptive summaries and
    recommendations based on processed activity data.
9.  **Dashboard and reporting** -- Presents the available analysis in a
    Streamlit dashboard and supports report generation.

The workflow can be run through the pipeline script or by executing
individual modules in sequence.

## Main Features

-   Browser history extraction from supported browser profiles
-   Data cleaning and preparation
-   Rule-based and AI-assisted browsing activity classification
-   Search-query extraction where available
-   Browser session identification
-   Session feature engineering
-   RAM and CPU monitoring
-   Time-based matching of browsing and system-monitoring data
-   K-Means session clustering
-   Autoencoder-based anomaly detection
-   LSTM-based sequence analysis
-   Behaviour summaries and recommendation generation
-   Interactive Streamlit dashboard
-   PDF report generation

## Technology and Requirements

### Software requirements

-   Windows operating system
-   Python 3.10
-   PyCharm or another Python IDE
-   Google Chrome and/or Microsoft Edge for browser-history collection
-   Git, if the project is managed using GitHub

### Main Python libraries

The project uses the following libraries and frameworks. The
repository's `requirements.txt` should be treated as the source of truth
for exact dependencies and versions.

-   **pandas** and **NumPy** -- data handling and numerical operations
-   **Matplotlib** and **Seaborn** -- data visualisation
-   **Plotly** -- interactive dashboard charts
-   **scikit-learn** -- preprocessing, clustering, and machine-learning
    utilities
-   **TensorFlow / Keras** -- LSTM and autoencoder modelling
-   **Streamlit** -- interactive dashboard
-   **psutil** -- system resource monitoring
-   **SciPy**, **statsmodels**, **joblib**, and other supporting
    libraries where used

Install dependencies from the project root:

``` powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `requirements.txt` is not present in the repository, create or update
it from the dependencies used by the current project before running the
installation command.

## Project Structure

The project is organised into modules by responsibility:

``` text
RAM_Analyser/
│
├── src/
│   ├── app.py
│   ├── collect/
│   │   ├── history_extractor.py
│   │   ├── ram_logger.py
│   │   └── active_tab_tracker.py
│   ├── prep/
│   │   ├── clean_history.py
│   │   └── session_builder.py
│   ├── data_processing/
│   │   └── merge_data.py
│   ├── models/
│   │   ├── session_features.py
│   │   ├── session_clustering.py
│   │   ├── autoencoder_model.py
│   │   └── lstm_model.py
│   ├── analytics/
│   │   ├── ram_correlation.py
│   │   ├── social_loop_detection.py
│   │   ├── recommendation_engine.py
│   │   ├── behavior_insights.py
│   │   └── report_generator.py
│   └── config/
│       └── paths.py
│
├── data/
├── run_pipeline.py
├── requirements.txt
└── README.md
```

The `src` directory contains the application modules. The `data`
directory is used for working data. Data and generated artefacts are
created or updated when the relevant modules run; individual generated
files are intentionally not enumerated here.

## Setup Instructions

### 1. Clone the repository

``` powershell
git clone https://github.com/YOUR_USERNAME/RAM_Analyser.git
cd RAM_Analyser
```

Replace `YOUR_USERNAME` with the GitHub account that hosts the
repository.

### 2. Create a Python virtual environment

``` powershell
py -3.10 -m venv venv
```

### 3. Activate the virtual environment

``` powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks script activation, run the following in the current
terminal session and then activate the environment:

``` powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

``` powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Running the Project

Run commands from the project root with the virtual environment
activated.

### Run the complete workflow

``` powershell
python run_pipeline.py
```

The pipeline coordinates the collection and analysis stages and runs the
configured modules in sequence.

### Run without starting the live collectors

Use this when the required input data is already available and you only
want to run the processing and analysis stages:

``` powershell
python run_pipeline.py --skip-collectors
```

### Run individual modules

Individual modules can be executed from the project root using Python
module notation:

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

Run a module only after its required input data and preceding stages are
available.

### Launch the Streamlit dashboard

``` powershell
streamlit run src/app.py
```

Streamlit displays a local address in the terminal. Open that address in
a browser to use the dashboard.

## Important Notes

-   Run commands from the repository root so Python can resolve the
    `src` modules and project paths correctly.
-   Use the Python 3.10 virtual environment for this project.
-   Browser-history collection depends on supported browser profiles
    being present on the machine.
-   System monitoring collects information while the monitoring process
    is running. It cannot automatically provide historical resource
    measurements for earlier browsing activity.
-   Time-based matching is possible only when corresponding monitoring
    samples are available.
-   Machine-learning results depend on the available data, its quality,
    and category distribution. They are analytical indicators, not
    definitive conclusions about a person's intent, health, or
    productivity.
-   Keep personal browser-history data, credentials, tokens, local
    configuration secrets, and other sensitive information out of public
    GitHub repositories.

## Development

Check the current Git working tree:

``` powershell
git status
```

Stage and commit changes:

``` powershell
git add .
git commit -m "Describe your changes"
```

Push committed changes to GitHub:

``` powershell
git push
```

Before pushing, review the staged files and ensure private data, virtual
environments, caches, credentials, and local-only files are excluded.

## Author

Add your preferred author name and project links here.
