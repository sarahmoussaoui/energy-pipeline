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
