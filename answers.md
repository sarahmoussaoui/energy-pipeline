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
