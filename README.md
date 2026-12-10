<!-- @format -->

# Energy Pipeline

![tests](https://github.com/sarahmoussaoui/energy-pipeline/actions/workflows/tests.yml/badge.svg)

A Python data engineering project that processes electricity consumption data in the Provence-Alpes-Côte d'Azur (PACA) region and combines it with weather observations from Marseille.

The project focuses on building a reproducible and reusable data pipeline, separating configuration, data transformations, and data exploration.

## 1. Project objectives

The objective is to transform raw electricity consumption and weather datasets into a clean hourly dataset suitable for analysis.

The pipeline includes:

- Loading and managing project configuration.
- Cleaning and transforming electricity consumption data.
- Cleaning weather observations.
- Handling duplicate timestamps and prioritizing definitive data over real-time data.
- Aggregating and aligning datasets at an hourly frequency.
- Merging consumption and weather data with timestamp validation.

## 2. Prerequisites

- Python 3.12
- Git
- pip

The project uses a standard Python virtual environment (`venv`) to isolate dependencies.

## 3. Clone the repository

```bash
git clone https://github.com/sarahmoussaoui/energy-pipeline.git
cd energy-pipeline
```

## 4. Set up the environment

### Create a virtual environment

On Windows:

```powershell
py -3.12 -m venv venv
```

### Activate the environment

PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Command Prompt (CMD):

```cmd
venv\Scripts\activate
```

### Upgrade pip

```bash
python -m pip install --upgrade pip
```

### Install the project

Install the project in editable mode:

```bash
python -m pip install -e .
```

Editable installation makes the `energy_pipeline` package importable while allowing changes to the source code without reinstalling it.

### Install development dependencies

```bash
python -m pip install --group dev
```

## 5. Verify the installation

Check the Python version:

```bash
python --version
```

Check dependency consistency:

```bash
python -m pip check
```

Verify that the package can be imported:

```bash
python -c "import energy_pipeline; print('Package imported successfully')"
```

Verify configuration loading:

```bash
python -c "from energy_pipeline.config import load_config; print(load_config())"
```

## 6. Project structure

```text
energy-pipeline/
│
├── data/
│   └── frozen/
│       ├── consumption_paca.csv
│       └── weather_marseille.csv
│
├── notebooks/
│   └── TP1 notebook(s)
│
├── src/
│   └── energy_pipeline/
│       ├── __init__.py
│       ├── config.py
│       └── transform.py
│
├── tests/
│
├── check_setup.py
├── pyproject.toml
├── .python-version
├── NAME.txt
├── README.md
└── answers.md
```

## 7. Pipeline implementation

The reusable Python code is organized inside `src/energy_pipeline/`.

### Configuration (`config.py`)

The configuration module centralizes project settings and provides a `load_config()` function.

Data paths are resolved relative to the configuration file using `pathlib`, rather than relying on hard-coded absolute paths.

This makes the project more portable across different operating systems and directory locations.

### Data transformations (`transform.py`)

The transformation module contains the main data processing functions:

| Function               | Responsibility                                           |
| ---------------------- | -------------------------------------------------------- |
| `clean_consumption()`  | Cleans and prepares electricity consumption data.        |
| `clean_weather()`      | Cleans and prepares weather observations.                |
| `build_hourly_table()` | Combines consumption and weather into an hourly dataset. |

Important implementation decisions:

- **Data integrity:** DataFrames are copied before applying transformations to avoid modifying the original input data.
- **Duplicate handling:** Records are sorted according to data priority so that definitive measurements are retained over real-time measurements when timestamps conflict.
- **Temporal alignment:** Both datasets are prepared at an hourly frequency before merging.
- **Merge validation:** `validate="one_to_one"` ensures that each timestamp occurs exactly once in each dataset during the merge.

## 8. Development tools

### Run tests

```bash
pytest
```

### Check code quality

```bash
ruff check .
```

### Automatically fix linting issues

```bash
ruff check . --fix
```

### Format Python files

```bash
ruff format .
```

## 9. TP1 documentation

The repository includes an [`answers.md`](answers.md) file containing the answers to the TP1 questions.

## 10. Environment management

To deactivate the virtual environment:

```bash
deactivate
```

To reactivate it later:

```powershell
.\venv\Scripts\Activate.ps1
```

The virtual environment is local to your machine and should not be committed to Git. Dependencies should be reproducible through the project's `pyproject.toml`.

## 12. TP Documentation

## Data pipeline

```
ingest -> validate -> transform -> validate -> save
```

Build the hourly table from the frozen copy (works offline) or from the live APIs:

```bash
python -m energy_pipeline.pipeline --source frozen
python -m energy_pipeline.pipeline --source api --days 10
```

The pipeline can be re-run safely: running it twice gives the same result as running it once (new rows replace old rows for the same hour, and the output stays sorted and free of duplicates).

## Automation

This project uses **GitHub Actions** to automate code quality checks and data updates.

### Tests on every push

The `tests.yml` workflow runs automatically on every push to any branch and on every pull request.

It performs three checks:

- **Lint:** `uv run ruff check`
- **Format check:** `uv run ruff format --check`
- **Tests:** `uv run pytest`

All checks must pass. Their results are available in the **Actions** tab of the GitHub repository. A status badge in this README displays whether the tests are passing.

### Daily data refresh

The `refresh.yml` workflow runs automatically every day at **05:17 UTC**.

It:

1. Installs the project dependencies.
2. Runs the pipeline on the last 10 days using the API source.
3. Updates `data/processed/energy_hourly.parquet`.
4. Commits and pushes the updated table if the data has changed.

The workflow can also be triggered manually using the **Run workflow** button in the Actions tab.

### Where to see the results

All workflow executions and logs are available in the repository's **GitHub Actions** tab:

- Select **tests** to inspect code quality checks and test results.
- Select **refresh data** to inspect daily pipeline executions and data updates.

A successful workflow is indicated by a green checkmark. If a workflow fails, its logs show the step that caused the failure.

## Application

A Streamlit application shows the three products of the pipeline: the indicators, the high-demand day prediction, the types of day, and a monitoring page.

Start it from the project root:

```
uv run streamlit run app/streamlit_app.py
```

Without uv (venv or conda), after `pip install -e .`:

```
streamlit run app/streamlit_app.py
```

Then open http://localhost:8501.

The application reads only files of the repository:

- `data/processed/energy_hourly.parquet`: the hourly table built by the pipeline;
- `models/`: the two exported models and their cards. To export them again after a new training: `python -m energy_pipeline.export_models`;
- `reports/monitoring.json`: the drift report, written by `python -m energy_pipeline.monitoring`.

| Tab             | Content                                                                                           |
| --------------- | ------------------------------------------------------------------------------------------------- |
| Indicators      | Peak, energy, thermosensitivity, renewable share, evening-peak days, with their definitions       |
| High-demand day | Probability and decision for one day (threshold chosen by the user), or for a CSV of several days |
| Types of day    | The clusters of daily profiles, with their names                                                  |
| Monitoring      | Freshness and completeness of the table, drift of the last 30 days                                |

## Monitoring

The module `src/energy_pipeline/monitoring.py` watches the hourly table. The scheduled workflow `refresh data` runs it every day after the refresh; it can also be run by hand:

```
uv run python -m energy_pipeline.monitoring
```

Without uv (venv or conda): `python -m energy_pipeline.monitoring`. Add `--check` to end with an error when a blocking check fails.

### What is monitored

| Check        | Question                                                                                        | Threshold                                             | Blocking |
| ------------ | ----------------------------------------------------------------------------------------------- | ----------------------------------------------------- | -------- |
| Freshness    | How old is the most recent row?                                                                 | Fails above **72 hours**                              | Yes      |
| Completeness | How many hours are missing in the last 30 days?                                                 | Fails above **2% of the hours** (more than 14 of 720) | Yes      |
| Drift        | Have the distributions of the last 30 days moved, compared with the same days one year earlier? | Normalised Wasserstein distance above 0.1             | No       |

Drift is computed with Evidently on five columns: `consumption_mw`, `temperature_c`, `wind_kmh`, `humidity_pct` and `solar_mw`. The comparison is year on year, so that the seasons are not reported as drift.

### Outputs

- `reports/monitoring.json`: a short summary (freshness, completeness, drift score per column). It is committed by the workflow and displayed in the Monitoring tab of the application.
- `reports/monitoring.html`: the full Evidently page. It is not committed; each run of the workflow keeps it for 14 days as the artifact `monitoring-report`.

### What a red run means

A red run of `refresh data` means that the data is **stale** (no new row for more than 72 hours: the refresh is not bringing data in) or **incomplete** (more than 2% of the hours of the last 30 days are missing). The message `CHECK FAILED: …` in the log of the step "Monitor the data" says which one. What to do: open the run in the Actions tab, read that message, download the artifact `monitoring-report`, then check the data source and the refresh steps.

A red run never means drift. Drift is a signal to investigate, not a failure: it is reported in the summary and in the application, and a person decides whether it matters.

Even when the run is red, the table and the summary are still committed and the report is still uploaded, so the repository and the application show the real state of the data.
