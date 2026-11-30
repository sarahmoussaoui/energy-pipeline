"""Clean each source, then join them into one hourly table."""

import pandas as pd

# The same timestamp can be published several times;
# the most reviewed version wins.
NATURE_PRIORITY = {
    "Données définitives": 0,
    "Données consolidées": 1,
    "Données temps réel": 2,
}

CONSUMPTION_RENAME = {
    "consommation": "consumption_mw",
    "solaire": "solar_mw",
    "eolien": "wind_mw",
    "hydraulique": "hydro_mw",
    "thermique": "thermal_mw",
}

WEATHER_RENAME = {
    "temperature_2m": "temperature_c",
    "wind_speed_10m": "wind_kmh",
    "relative_humidity_2m": "humidity_pct",
}

HOURLY_COLUMNS = [
    "timestamp",
    *CONSUMPTION_RENAME.values(), # unpacking the list
    *WEATHER_RENAME.values(),
]


def clean_consumption(raw: pd.DataFrame) -> pd.DataFrame:
    """Return one row per UTC hour with the mean power (MW) over that hour."""

    df = raw.copy()

    df["timestamp"] = pd.to_datetime(df["date_heure"], utc=True)

    for column in CONSUMPTION_RENAME:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df["priority"] = (
        df["nature"]
        .map(NATURE_PRIORITY)
        .fillna(len(NATURE_PRIORITY))
    )

    df = (
        df.sort_values(["timestamp", "priority"])
        .drop_duplicates("timestamp", keep="first")
    )

    df = df.rename(columns=CONSUMPTION_RENAME)

    hourly = (
        df.set_index("timestamp")[list(CONSUMPTION_RENAME.values())]
        .resample("1h")
        .mean()
        .dropna(subset=["consumption_mw"])
        .reset_index()
    )

    return hourly

def clean_weather(raw: pd.DataFrame) -> pd.DataFrame:
  """Return one row per UTC hour with temperature, wind and humidity."""
  
  df = raw.copy()
  # already is an hourly data

  df["timestamp"] = pd.to_datetime(df["time"], utc=True)

  for column in WEATHER_RENAME:
      df[column] = pd.to_numeric(df[column], errors="coerce")

  # drop rows without a temperature value
  df.dropna(subset=["temperature_2m"], inplace=True)

  # keep one row per timestamp
  df.drop_duplicates("timestamp", inplace=True)
  
  # return only the weather columns and the timestamp ordered by time 
  return (
      df[["timestamp", *WEATHER_RENAME.keys()]]
      .rename(columns=WEATHER_RENAME)
      .sort_values("timestamp")
  )
  
def build_hourly_table(consumption: pd.DataFrame, weather: pd.DataFrame) ->pd.DataFrame:
  """ Join consumption and weather on the hour. Hours missing on one side are dropped. 
      return hourly columns sorted by time, Hint: DataFrame.merge(..., how="inner", val-
      idate="one_to_one"). Find out what validate="one_to_one" protects you from.
  """
  
  hourly = pd.merge(
      consumption,
      weather,
      on="timestamp",
      how="inner",
      validate="one_to_one" # validate="one_to_one" ensures that each timestamp in the consumption DataFrame matches exactly one timestamp in the weather DataFrame, and vice versa. This prevents any duplication or mismatched rows during the merge process.
  )

  return hourly[HOURLY_COLUMNS].sort_values("timestamp")