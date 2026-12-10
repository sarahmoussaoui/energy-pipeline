<!-- @format -->

# TP1

## Step 1: running the notebook

**1.3 Shape of the relationship**
Daily consumption against daily temperature is U-shaped (V-like): consumption
is lowest at mild temperatures and rises when it gets colder (heating) and when
it gets hotter (air conditioning). The relationship is not linear, so a simple
linear model would fit it badly.

**1.4 Running the cell twice**
The cell modifies the consumption column in place (the unit conversion is
applied to the data already converted). Running it twice applies the conversion
twice, so the values shrink again and the plots get squeezed. The shape of the
relationship stays the same, but the scale is wrong, so every number and axis
becomes incorrect without any error message. The cell is not idempotent: the
result depends on how many times it was run and in which order, because the
notebook keeps hidden state.

## Question 1: obstacles to reusing the notebook in six months

1. Hard-coded absolute paths: it only runs on the author's computer.
2. seaborn is imported but not declared anywhere: ModuleNotFoundError on another machine.
3. No dependency or Python versions recorded (no pyproject.toml entry, no
   lock file): a newer pandas could behave differently.
4. Constants (filter values, region, coordinates) are written in the code, so
   changing a rule means hunting through cells.
5. Cells depend on execution order and one of them must not be run twice:
   the result depends on hidden state.
6. All the logic is in notebook cells: it cannot be imported, reused or tested.
7. No README: nobody knows what the notebook does, where the data comes from or how to run it.
8. Unclear output name (final_final2.csv) and no documentation of the columns.

## Question 2

The notebook would fail on the imports cell with
`ModuleNotFoundError: No module named 'seaborn'`. seaborn only worked for the
author because it was installed by hand in their environment. Since it is not
in pyproject.toml, `uv sync` would not install it for anyone else.

## Question 3

- Portability: Windows separates folders with `\` and Linux/macOS with `/`.
  A string built with `+ "/" +` hard-codes one separator. pathlib's `/` operator
  is not a string character: it builds the path with the right separator for
  the machine it runs on.
- Robustness: `path.parent` and `data_dir` are `Path` objects, so pathlib
  handles trailing slashes, `..` and absolute paths correctly, and gives
  methods such as `.is_absolute()`, `.exists()` and `.resolve()`.
  `path + "/"` would not even work, because a `Path` cannot be added to a string
  (TypeError).

## Question 4

- Sorting by priority first ensures that the kept data is the definitive one. If we have a situation where data is different within the same timestamp, not sorting by priority will keep the oldest one which is the real-time one (for example) and the data wont be coherent.

## Question 5

- copying the data first instead of affecting it directly will avoid affecting the original dataframe when applying operations (same concept as a pointer), creating a copy ensure that the original dataframe stays untouched.

**Command to test the length and dimensions of the merged DataFrame:**

```cmd
python -c "import pandas as pd; from energy_pipeline.config import load_config; from energy_pipeline.transform import clean_consumption, clean_weather, build_hourly_table; config = load_config(); consumption_raw = pd.read_csv(config.data_dir / 'frozen' / 'consumption_paca.csv', sep=';'); weather_raw = pd.read_csv(config.data_dir / 'frozen' / 'weather_marseille.csv'); consumption = clean_consumption(consumption_raw); weather = clean_weather(weather_raw); hourly = build_hourly_table(consumption, weather); print(hourly.head()); print('\nShape (rows, columns):', hourly.shape); print('Number of rows:', len(hourly)); print('Number of columns:', len(hourly.columns));"
```

**Validate one-to-one**

- validate="one_to_one" ensures that each timestamp in the consumption DataFrame matches exactly one timestamp in the weather DataFrame, and vice versa. This prevents any duplication or mismatched rows during the merge process.

# TP2

## Question 1

nature values: Données temps réel are raw, provisional measurements. Données consolidées have been validated, but only as an intermediate step. Données définitives are the final published values. Définitives are the most reliable for a report. But when following the link, theres only data of nature "donnnées en temp réels".

## Question 2

NaN in the last weather rows: an archive of observed weather is built from reanalysis and observation data, which arrives with a delay of a few days. The most recent hours therefore come back empty. The line (df.dropna(subset=["temperature_2m"], inplace=True)) in clean_weather deals with it.

## Question 3

Range too narrow or too wide: a range that is too narrow rejects legitimate extremes, such as a cold snap, or an extremely hot day resulting in the pipeline being stopped. One that is too wide lets real errors through, for example a unit mistake (like TP1) or a value ten times too small.

## Question 4

A new or renamed column can no longer slip into the saved file unnoticed. The pipeline fails and forces a schema update.

## Question 5

To examine the data types of the columns in the processed Parquet file, we run:

```bash
python -c "import pandas as pd; df = pd.read_parquet('data/processed/energy_hourly.parquet'); print(df.dtypes.to_string())"
```

**Output:**

```text
timestamp         datetime64[ns, UTC]
consumption_mw                float64
solar_mw                      float64
wind_mw                       float64
hydro_mw                      float64
thermal_mw                    float64
temperature_c                 float64
wind_kmh                      float64
humidity_pct                  float64
```

**Output if CSV was read**

```text
(venv) C:\Users\moous\Desktop\SID\Processus data\Data Process Practical Work\energy-pipeline>python -c "import pandas as pd; df = pd.read_csv('data/frozen/consumption_paca.csv'); print(df.dtypes.to_string())"
date_heure;nature;consommation;thermique;nucleaire;eolien;solaire;hydraulique;bioenergies;ech_physiques    object
```

**Parquet vs CSV:**

Parquet preserves column data types, including the timezone-aware UTC timestamp (`datetime64[ns, UTC]`) and numeric types (`float64`). CSV does not store data types explicitly. When reading a CSV file, pandas may infer the types, and timestamps (including their timezone information) may need to be parsed explicitly using `parse_dates` or `pd.to_datetime()`.

## Question 6

Failure visible from row counts alone: ingest shows about 40,000 rows but transform gives 0 or very few hourly rows, so the join lost the data.

## Question 7

Keep the new row, not the old one: temps réel values are provisional and later replaced by consolidées or définitives. A row fetched later is therefore more likely to be the corrected version.

Git status doesnt list the processed folder because it is ignored in .gitignore.

# TP3

## Question 1

The uv sync --locked command ensures that the dependencies installed on the server are exactly those specied infi uv.lock, without silently updating the lockfile.

This strict behaviour is important on a server because it guarantees reproducibility and consistency across different environments. Every developer and every GitHub Actions run uses the same dependency versions.

If pyproject.toml and uv.lock are inconsistent, the command fails immediately instead of installing potentially different versions. This prevents unexpected behaviour, compatibility issues and bugs caused by dependency changes.

## Question 2

The GitHub Actions runner has no access to my laptop, so it cannot rely on files, variables or dependencies that exist only locally.

Two problems in the original messy notebook that this run would have revealed are:

- Missing dependencies: The notebook relies on libraries installed manually on my laptop but not declared in pyproject.toml. The GitHub runner would fail when importing those libraries because it installs only the declared dependencies.

- Hidden dependencies on local files or paths: The notebook uses local datasets, absolute file paths or files that are not included in the GitHub repository. Since the runner starts with a clean environment and only retrieves the committed code, it would fail when trying to access those missing ignored files.

## Question 3

The GitHub Actions automated tests protected the main branch.

When I pushed the modified code and opened a pull request, GitHub automatically triggered the tests workflow. The deliberate change from .mean() to .max() caused a test to fail, and GitHub displayed a red cross. It compared the value 3500 (mean) to 4000 (max) and failed.

## Question 4

The property is idempotency: running the pipeline multiple times with overlapping data should produce the same final table, without introducing duplicate records.

Fetching 10 days rather than just 1 day is useful because data may be published late or updated after its initial publication. The 10-day window allows the pipeline to retrieve missing records and corrections to previously published measurements.

## Question 5

Avoiding empty commits keeps the Git history clean and meaningful. A commit should represent an actual change in the data rather than simply indicate that the workflow ran.

## Question 6

Storing data directly in Git becomes unsuitable for large or frequently updated datasets for two main reasons:

- Repository size and performance: Git keeps the history of previous versions of files. Large datasets make the repository grow significantly, increasing cloning, downloading and storage times. Tools such as Git LFS (Large File Storage) help manage large files.

- Frequent data updates: Binary files such as Parquet are not efficiently versioned by Git. Even small changes can result in large new file versions being stored in the repository. Using other solutions such as Amazon S3, Azure Blob Storage or Google Cloud Storage is more appropriate.

### Exercise B

**Execution log:**

```text
2026-12-07 11:27:58,898 INFO ingest: 960 consumption rows, 264 weather rows (source=api)
2026-12-07 11:27:58,938 INFO validate: raw consumption is valid
2026-12-07 11:27:58,949 INFO transform: 240 hourly rows from 2026-11-27 00:00:00+00:00 to 2026-12-06 23:00:00+00:00
2026-12-07 11:27:59,015 ERROR validation failed, nothing was saved. 12493 problem(s), first ones:
        column               check  failure_case
consumption_mw in_range(500, 4000)        4027.0
consumption_mw in_range(500, 4000)        5463.5
consumption_mw in_range(500, 4000)        5457.5
consumption_mw in_range(500, 4000)        5321.5
consumption_mw in_range(500, 4000)        5169.0
consumption_mw in_range(500, 4000)        4965.0
consumption_mw in_range(500, 4000)        4918.0
consumption_mw in_range(500, 4000)        5228.5
consumption_mw in_range(500, 4000)        5760.5
consumption_mw in_range(500, 4000)        5719.5
Error: Process completed with exit code 1.
```

**Result:** The ingestion and initial validation steps completed successfully. However, the pipeline failed during the final validation because 12,493 values violated the `consumption_mw` range constraint of 500–4,000 MW.

As a result, **nothing was saved**.

### Exercice C

The log shows: %DEMO_API_KEY%

## Question 7

The API key is still compromised because **Git preserves the entire commit history**. Even if the file containing the key is deleted in a subsequent commit, the original commit still contains it and anyone with access to the repository history may retrieve it.

**The only real fix:**

1. Revoke the exposed API key immediately.
2. Generate a new API key.
3. Store the new key securely using environment variables or GitHub Actions secrets.
4. Never commit API keys or other secrets to the repository.

# TP4

## Question 1. Why convert UTC to Europe/Paris?

In July, France uses UTC+2 (summer time). Therefore, a UTC day ending at 23:59 corresponds to 01:59 the next day in local time.

If we calculate daily peak hours using UTC days, we may:

- Assign evening consumption peaks to the wrong calendar day (previous day hours in the next one).
- Misrepresent the local peak hour because the grouping does not match the region's actual calendar day.

Converting to `Europe/Paris` ensures that daily KPIs reflect local consumption patterns.

## Question 2. Impact of incomplete days

- **KPI badly affected: `energy_gwh`**. Since it is calculated by summing hourly consumption, missing hours lead to an underestimated daily energy consumption.
- **KPI that would hardly move: `mean_mw`**. It is an average, so if the missing hours have consumption values similar to the remaining hours, the mean remains relatively stable.

## Question 3. Renewable share

Regional renewable production divided by regional consumption does not necessarily represent the actual share of renewable electricity consumed in the region. Some of it might be exported for example.

**Where should the warning appear?**

In the dashboard, next to the renewable share KPI, as a note explaining that it represents regional renewable production divided by regional consumption.

### Exercice A

The fourth day does not disturb the result because it is above the thereshold, thus the function will not consider it.

## Question 4. Why not use today's `mean_mw` as a feature?

Today's `mean_mw` is the value we are trying to predict (the target).

If we include it as an input feature, the model already knows the answer before making its prediction (data-leakage). It would simply learn to use that value to predict itself, resulting in a perfect score. The model would be useless in real-world conditions because today's consumption is unknown when the prediction is made.

This mistake is called **data leakage**.

## Question 5. Why use a chronological split instead of a random split?

Energy consumption depends on time and weather conditions.

For example, several days in the same cold week may have very similar consumption patterns.

With a random split:

- Some days from that cold week could end up in the training set.
- Other days from the same week could end up in the test set.
- The model has already learned patterns very similar to those in the test set.

As a result, the test data is not sufficiently independent from the training data, and the model appears to perform better than it would in real-world conditions.

## Question 6. Why calculate the threshold using training data only?

The threshold determines which days are classified as high-demand days.

If we calculate it using the entire dataset, information from the test period influences the threshold used to classify high-demand days (data-leakage).

**In short:** The threshold must be calculated using training data only to ensure a fair evaluation on unseen future data (this resembles fitting a scaler on the training set only).

### Examined Case

The threshold is calculated using the training data's 85th percentile. During the selected test period, consumption values happen to fall entirely on one side of this threshold.

As a result, the model cannot be properly evaluated because there are no examples of both classes in the test set.

Without the validation check, every model would report an F1-score of 0, not necessarily because the models are incorrect, but because the test dataset is unsuitable for evaluating classification performance.

### Run_classification

**1. Where does a run start and end?**

A run starts with `with mlflow.start_run(run_name=name) as run:`. It creates a new MLflow run with a name corresponding to the model being tested. The run ends automatically when execution exits the `with` block.

**2. What are the three kinds of information logged?**

- **Parameters (`mlflow.log_params()`):** Records the model configuration, such as the model type, hyperparameters..etc
- **Metrics (`mlflow.log_metrics()`):** Records the model's performance, including F1-score, precision, recall and ROC-AUC.
- **Model (`mlflow.sklearn.log_model()`):** Saves the trained model as an MLflow artifact, along with its input/output signature and an example of valid input. Answers: Which trained model can we reuse?

**3. Why is the model a Pipeline that contains the scaler?**

The Pipeline combines `StandardScaler()` and the classification algorithm into a single object. The scaler standardizes the input features before they are passed to the model.

Using a Pipeline ensures that:

- The scaler is fitted only on training data, avoiding data leakage.
- The same scaling transformation is applied during training and prediction.
- Both the scaler and the trained model are saved together in MLflow, making the model easier to reuse.

## Question 7

The baseline (`DummyClassifier(strategy="prior")`) always predicts the majority class, "ordinary day". It never finds a high-demand day, so recall, precision and F1 are 0, and its score is the same for every day, so AUC = 0.5 (no ranking ability).

It is logged because it is the reference point: a metric only has meaning compared with what a model that learned nothing would get. It also shows that accuracy would be misleading here: this useless model is right about 85% of the time, simply because 85% of days are ordinary. Any real model must clearly beat the baseline, and having it in the same MLflow table makes that comparison immediate and reproducible.

## Question 8

The feature that probably contributes most is `mean_mw_lag1`, yesterday's mean consumption (followed by the day's temperature). Daily consumption changes slowly: a high-demand day is almost always preceded by a high-demand day, in the same cold spell.

This means the problem is easy: "today will look like yesterday" is nearly enough, and even a linear model reaches an AUC of 0.99. The high score says more about the persistence of the data than about the quality of the model.

More difficult and more useful question on the same data would be to predict several days ahead (3 to 7 days), where yesterday's consumption is not available;

## Question 9

In three months the table will contain more days, so the default split will move: the test year, the training period and therefore the threshold will all be different.

These parameters will be needed to:

- know exactly which data each model was trained and tested on;
- compare runs fairly: two F1 scores measured on different test periods or with different thresholds are not comparable, and a change in the metric could come from the data rather than from the model;
- reproduce an old run, or explain why the registered model behaves differently from a new one.

Without them, a run would be a score with no way of knowing what it measured.

## Exercise D

The experiment now contains the 8 old runs and 10 new ones, and `high-demand-classifier` has a version 2.

Is it the same run as before? No. The script retrains every model and registers the best F1 of the new execution, so version 2 points to a new run, with a new run ID and a new date. If random forest is still the best, version 2 has the same model type, parameters and metrics as version 1 (same data, same `random_state`), but it is a different run. The registry keeps both versions, each linked to the run that produced it.

## Exercise E

After running `classify` again, each new run has `confusion_matrix.png` in its Artifacts tab. The matrix shows what F1 summarises: for the baseline, the whole "high-demand" row is in the "ordinary" column (every high-demand day is missed); for the best model, most days are on the diagonal, and the off-diagonal cells show how many high-demand days were missed and how many false alarms were raised.

## Question 10

There are no labels, so nothing can be "right" or "wrong". The four numbers describe the shape and the reliability of the groups:

- **`silhouette`** (between -1 and 1, should be **high**): for each day, compares its distance to its own cluster with its distance to the nearest other cluster. Near 1, clusters are compact and well separated; near 0, they overlap.
- **`davies_bouldin`** (0 or more, should be **low**): ratio between the spread inside clusters and the distance between their centres. 0 would be perfectly separated clusters.
- **`stability_ari`** (should be **high**, 1 at best): agreement between clusterings started from five different seeds. 1 means the same groups every time.
- **`smallest_cluster_days`** (should be **large enough**, here at least 20): size of the smallest group. It is not a quality score but a guard: a cluster of a few days is a set of outliers, not a "typical kind of day".

## Question 11

A stability of 0.4 means that running the same code with another random start puts many days in different groups. The good silhouette then describes only one partition among several equally plausible ones.

A report built on it could not be reproduced: next month, or on a colleague's machine, the "types of day" would have different members, sizes and profiles. Conclusions drawn from the groups (names, counts, comparisons) would be artefacts of the seed, not properties of the data.

## Question 12

No. `choose_clustering` picked k = 2 because the coarsest separation is usually the cleanest, so it gets the best silhouette. But the most obvious split may tell the reader nothing new, while a slightly less compact grouping (k = 4: silhouette 0.322, stability 0.933, smallest cluster 117 days) can still be stable and far more informative.

The metrics are useful to eliminate bad candidates (unstable runs, tiny clusters). Among the admissible ones, the final decision belongs to the person who will use the groups, here someone who knows the electricity network, and the rule and the reason for the choice should be written down.

## Exercise F

Script `explore_clusters.py`
**k = 2, mean profiles.**

- Cluster 0, "heating-season days": the flattest curve (from 0.86 to 1.10 times the daily mean). The night stays relatively high (minimum 0.86 around 04:00-05:00), the morning rise is early (the daily mean is reached at 08:00), then a plateau around 1.05 until 13:00, a dip in the afternoon (0.98 at 16:00-17:00) and the daily maximum in the evening, at 19:00 (1.10).
- Cluster 1, "warm-season days": more contrast (from 0.79 to 1.15). The night is deeper (0.79 at 05:00), the morning rise is later (the daily mean is reached around 09:00), the maximum is at midday (1.15 at 13:00), the afternoon stays high, and the evening peak at 19:00 (1.12) is lower than the midday one.

In short: in the heating season the day peaks in the evening; in the warm season it peaks at midday.

**k = 4, mean profiles.**

- Cluster 2, "winter days": the flattest profile. High night (0.88), early morning rise (1.02 at 08:00), plateau at 1.04-1.05 until 13:00, afternoon dip (0.96 at 16:00), and a clear evening peak at 19:00 (1.11), the maximum of the day.
- Cluster 0, "summer days": the most contrasted profile. Deepest night (0.78 at 05:00), slow morning, maximum in the early afternoon (1.16 at 14:00), and consumption stays above 1.10 from 12:00 to 20:00, with almost no afternoon dip.
- Cluster 3, "mid-season working days": low night (0.81), steep morning rise from 06:00 (1.04 at 09:00), then two peaks of about the same height, at midday (1.12 at 12:00-13:00) and in the evening (1.11 at 19:00), with a dip between them (1.03 at 17:00).
- Cluster 1, "weekend-type days": the late morning is what sets it apart. At 08:00 consumption is still at 0.90, against 0.99 for mid-season working days: people get up later. The maximum is at lunchtime (1.12 at 13:00), the afternoon dip is marked (1.01 at 17:00), the evening peak is at 19:00 (1.10), and the end of the evening stays higher than in the other clusters (1.07 at 23:00).

### Which grouping for a network operator?

The k = 4 grouping. With k = 2 the operator only learns that winter differs from summer, which they already know, and the day of the week does not appear at all. With k = 4 two things appear that k = 2 hides: a separate regime for spring and autumn working days, with two equal peaks, and a weekend and holiday profile with a late morning ramp. These differences (time of the morning ramp, midday or evening maximum, depth of the afternoon dip) are what an operator needs to anticipate the shape of tomorrow's load curve. The grouping is still stable (0.933) and its smallest cluster has 117 days, so no group is a handful of outliers. The automatic rule chose k = 2 because it has the best silhouette, but the most useful grouping here is k = 4.

## Exercise G

A second algorithm, a Gaussian mixture, with the algorithm logged in the parameter `model`.

**Algorithms without `predict`.** KMeans and the Gaussian mixture store centres (or distributions), so a new day is assigned to the nearest one with `predict`. `AgglomerativeClustering` (Ward) only builds a tree over the days it was given: it has `fit_predict` but no `predict`. For a product that must assign tomorrow to a cluster, that leaves two options:

- refit on all the days including the new one, which is slow and can change the labels of past days, so the history shown to the user is no longer stable;
- train a second model on the labels (for example a nearest-centroid classifier), which means two models to save, version and monitor.

For this product an algorithm with `predict` is therefore the better choice, even if another one has slightly better scores.

# TP5

## Question 1

1. Training and test dates: Check whether the training data is still representative of current demand patterns. The model was trained until December 7, 2025, so changes in consumption patterns (concept drift) could explain incorrect predictions in March 2026.

2. Classification threshold (threshold_mw = 5227.9): Check whether this threshold is still appropriate for identifying high-demand periods.

3. Evaluation metrics: Pay particular attention to recall (0.3191) and F1-score (0.4286). The low recall indicates that the model misses many actual high-demand events, suggesting that its predictions may already have limitations.

## Question 2

Loading this .joblib file is acceptable because it was generated by our own training pipeline, exported from our MLflow experiment, and its origin and integrity are trusted.

However, it would not be acceptable to load a file from an unknown or untrusted source, such as a model downloaded from an unverified website. Joblib uses Python serialization (pickle), which can execute arbitrary code during deserialization. A malicious file could therefore execute harmful code on the application server.

## Question 3

Without `ttl`, `@st.cache_data` keeps the result of `load_hourly()` for as long as the application process runs. The parquet file would be read once, at the first visit, and never again.

Tomorrow, after the daily refresh, the file on disk would contain the new day, but the user would still see yesterday's table: the same last date in the indicators, the same charts, and predictions pre-filled with old values. The freshness banner would even end up red ("older than ... hours: the daily refresh may be broken"), because the age is computed from the cached table, although the refresh worked.

With `ttl=3600`, the cached copy expires after one hour, so the new data appears at most one hour after the refresh, while the file is still not read again at every click.

## Question 4

**For the tests.** The KPIs, the features, the freshness and completeness checks are ordinary functions in `src/`, which take a DataFrame and return a result. They are tested with `pytest` on small invented tables, quickly and without starting a web server or clicking in a browser. If the calculations were written inside the Streamlit script, they could only be checked by hand, by looking at the page, and the tests workflow on GitHub would not protect them. It also guarantees a single definition: the number shown in the application is produced by the same tested function as the number in a report or a notebook, so two places cannot compute the same KPI differently.

**If Streamlit is replaced.** The application is only a display layer: it loads data, calls functions from `src/` and draws the results. Replacing Streamlit by another tool means rewriting only that layer.

## Question 5

Everything came from the Git repository, or was rebuilt from what the repository describes:

- **Code:** from the repository itself: `app/streamlit_app.py` and the package in `src/energy_pipeline/`. The application finds the package either because `uv sync` (or `pip install -e .`) installed the project, or through the line `sys.path.insert(0, str(ROOT / "src"))`.
- **Data:** from the file `data/processed/energy_hourly.parquet`, which is committed in the repository (and updated by the daily refresh). The application does not download or rebuild anything: it only reads this file.
- **Models:** from the files in `models/` (`high-demand-classifier.joblib`, `daily-profile-clusters.joblib` and their `.json` cards), written by `python -m energy_pipeline.export_models` and committed. This is why `mlflow.db` is not needed: MLflow and its registry are used on my machine to train, compare and choose, and the chosen models are then exported as ordinary files. The card keeps what the application displays (version, parameters, metrics).
- **Packages:** they are not in the repository. `uv sync` created a new `.venv` and downloaded them, using `pyproject.toml` (what the project needs) and `uv.lock` (the exact versions). The copy therefore runs with the same versions as my project.

# TP6

## Question 1

**With the previous 30 days.** Every autumn the temperature falls, consumption rises and solar production drops from one month to the next. The comparison would report drift on almost every column, although nothing abnormal is happening: it would detect the seasons change.

**With the whole history.** The reference would mix all seasons, so its distributions are wide averages of the year. Drift would be reported almost all the time, whatever the month. And a real change would be harder to see.

Comparing with the same calendar days one year earlier removes the seasonal effect: what remains is the difference between this year and last year.

## Question 2

The comparison is between 10 November - 9 December 2026 and the same days of 2025. Four of the five monitored columns are flagged, against a threshold of 0.1:

| Column         | Score | Drifted |
| -------------- | ----- | ------- |
| consumption_mw | 0.43  | yes     |
| temperature_c  | 0.38  | yes     |
| wind_kmh       | 0.34  | yes     |
| humidity_pct   | 0.34  | yes     |
| solar_mw       | 0.03  | no      |

The three weather columns and consumption have drifted; solar production has not. That pattern points to the weather: this period did not have the same weather as last year's, consumption followed because it depends on temperature, while solar production, which depends mostly on the length of the day, is almost identical on the same calendar days.

**How many degrees separate the two periods?** The mean temperature is 11.7 °C for the current period (10 November - 9 December 2026) against 10.1 °C for the same days of 2025: this year is about 1.7 °C warmer. The difference comes mainly from mid-November, which was very mild (17 to 19 °C, above the usual range of the reference), while the end of the period is back in that range, with a short cold spell near 0 °C in early December.

**Is the pipeline broken?** No. The two checks that describe the pipeline are ok: the last row is 14.9 hours old (limit: 72 hours) and 0 hour out of 720 is missing in the last 30 days. The data arrives on time, complete, and the values are plausible. The drift describes the real world, not a defect.

**Is a model trained on last year still valid?** The drift does not answer that. The inputs of the classifier have moved (temperature, and consumption of the previous days), but the model stays valid as long as the relationship it learned still holds and the new values remain inside the range seen in training.

## Question 3

Stale or incomplete data is a defect of the pipeline: the product shows wrong or outdated figures, the cause is technical (an API that failed, a job that did not run) and someone can fix it. Stopping the workflow is the right reaction.

Drift is information about the world, not a defect. My own run shows it: freshness and completeness are ok, yet 4 columns out of 5 are flagged, in a fair year-on-year comparison. If drift were blocking:

- the scheduled workflow would be red most of the time; a workflow that is always red is ignored, including on the day it is red for a real reason;
- stopping would not repair anything, since the data is correct;
- it could make things worse: if the refresh stops, the table becomes stale and the application shows older data.

**When to make it blocking:** A very large drift can only be an error (a change of unit, a sensor stuck at one value): that is in fact a data quality check, with a much higher threshold.

## Question 4

Without `method=DRIFT_METHOD`, Evidently chooses the method itself from the number of rows. With about 720 rows per period, the page shows "K-S p_value" for the five columns: a Kolmogorov-Smirnov test, whose score is a p-value and no longer a distance.

The two kinds of score have opposite meanings:

- a **distance** (Wasserstein): drift when the score is **large**, above the threshold (0.1);
- a **p-value** (K-S test): drift when the score is **small**, below the threshold (0.05).

### Exercice B:

```cmd
python -c "import pandas as pd; from energy_pipeline import monitoring; hourly = pd.read_parquet('data/processed/energy_hourly.parquet'); end = hourly['timestamp'].max(); in_gap = (hourly['timestamp'] > end - pd.Timedelta(days=17)) & (hourly['timestamp'] <= end - pd.Timedelta(days=14)); with_gap = hourly[~in_gap]; summary = {'freshness': monitoring.freshness(with_gap), 'completeness': monitoring.completeness(with_gap)}; print(summary['freshness']); print(summary['completeness']); print(monitoring.failed_checks(summary))"
```

**Which check catches it?** The completeness check. It expects 720 hours in the last 30 days and finds 648: 72 hours are missing, that is 10% of the period, above the limit of 2%. `failed_checks` returns one message, "72 hours missing in 30 days", and with `--check` the workflow would stop.

**Would freshness alone have detected it?** No. Freshness only looks at the most recent row: its date has not changed. A table can be perfectly up to date and still have a hole in it.

## Question 5

By default, when a step fails, GitHub Actions skips all the following steps. The monitoring step ends with exit code 1 when the data is stale or incomplete, so without `if: always()` the two last steps would not run on exactly the morning they are most needed:

- **The Evidently page would not be uploaded.** The full report of the failing run, the one needed to understand what went wrong, would be lost when the runner is destroyed.
- **Nothing would be committed.** The rows downloaded that morning would be thrown away, and `reports/monitoring.json` would stay at its last good version. The Monitoring tab of the application would keep showing yesterday's healthy summary while the run is red: the application would hide the problem.

## Question 6

**Who receives the email?** Only one person, not the group. For a scheduled workflow, GitHub notifies the user who last modified the `schedule` in the workflow file (for a manual run), and only if that person's notification settings include failed Actions runs.

**What I would set up:**

- a last step with `if: failure()` that sends a message to the group's shared channel (Discord, Teams, etc..); or without any external service, a step that opens a GitHub issue ("Data refresh failed on <date>"), since every member watching the repository is notified of new issues;
- the status badge of the workflow at the top of the README, so the state is visible to anyone opening the repository;
- a named person responsible each week, because an alert sent to everyone is easily assumed to be handled by someone else.

## Exercise C

The function `classifier_performance` rebuilds the daily features, keeps the last 30 days, labels each day with the threshold stored on the model card, and compares with the predictions of the exported classifier.

|           | Last 30 days | Model card (test year) |
| --------- | ------------ | ---------------------- |
| Precision | 0.60         | 0.65                   |
| Recall    | 0.75         | 0.32                   |

On the last 30 days there were 4 high-demand days and the model announced 5: 3 were right, 2 were false alarms, and 1 high-demand day was missed (precision 3/5 = 0.60, recall 3/4 = 0.75).

**Comparison.** Precision is at the level of the card (0.60 against 0.65). Recall is much higher than on the card (0.75 against 0.32), but this must not be read as an improvement: with only 4 high-demand days, each one is worth 25 points of recall, and a single extra miss would have given 0.50. What can be said is that nothing indicates a degradation: on recent days the model behaves at least as well as on its test year.

## Exercise D

The function `cluster_shares` assigns each complete day of the two periods to a cluster with the exported model.

|                                 | Same days in 2025 | Last 30 days (2026) |
| ------------------------------- | ----------------- | ------------------- |
| Heating-season days (cluster 0) | 93.1% (27 days)   | 79.3% (23 days)     |
| Warm-season days (cluster 1)    | 6.9% (2 days)     | 20.7% (6 days)      |

Each period counts 29 days and not 30, because the periods are cut in UTC: the first and last local days are incomplete and `daily_profiles` leaves them out.

This year, 6 days of the period still had the profile of the warm season, against 2 last year. This is consistent with the rest of the monitoring: the period was 1.7 °C milder, mostly because of a very mild mid-November, so the switch to the heating-season rhythm came later. The clustering gives a readable version of the drift: instead of a score of 0.38 on temperature, "four more days than last year still looked like autumn".
