import os
import datetime
import boto3
import pandas as pd
from io import BytesIO

# Automatyczna instalacja bibliotek w środowisku AWS Glue
os.system("pip install pandas pyarrow")

# --- KONFIGURACJA ---
BUCKET_NAME = "mini-lakehouse-weather-jakub-2026"
SILVER_PREFIX = "silver/weather/"
GOLD_PREFIX = "gold/weather_daily/"

s3_client = boto3.client("s3")


def get_latest_silver_file():
    """Wyszukuje najnowszy plik Parquet w warstwie Silver."""
    response = s3_client.list_objects_v2(
        Bucket=BUCKET_NAME,
        Prefix=SILVER_PREFIX
    )

    if "Contents" not in response:
        raise Exception("Folder silver/weather/ jest pusty!")

    files = [
        obj for obj in response["Contents"]
        if obj["Key"].endswith(".parquet")
    ]

    if not files:
        raise Exception("Nie znaleziono plików Parquet w Silver.")

    files = sorted(files, key=lambda x: x["LastModified"], reverse=True)

    return files[0]["Key"]


def read_silver_parquet(silver_key):
    """Wczytuje plik Parquet z S3 do DataFrame."""
    print(f"Wczytywanie pliku Silver: s3://{BUCKET_NAME}/{silver_key}")

    response = s3_client.get_object(
        Bucket=BUCKET_NAME,
        Key=silver_key
    )

    parquet_data = response["Body"].read()

    return pd.read_parquet(BytesIO(parquet_data))


def calculate_comfort_index(row):
    """
    Prosty comfort index:
    im bliżej 22°C i 50% wilgotności, tym lepiej.
    Wynik orientacyjny, do raportowania.
    """
    temperature_score = abs(row["avg_temperature_c"] - 22)
    humidity_score = abs(row["avg_humidity_percent"] - 50) / 5

    comfort_index = 100 - temperature_score - humidity_score

    if comfort_index < 0:
        comfort_index = 0

    return round(comfort_index, 2)


def aggregate_to_gold(df):
    """Tworzy dzienne metryki Gold."""
    print("Wyliczanie agregatów Gold...")

    required_columns = [
        "city",
        "timestamp",
        "temperature_c",
        "humidity_percent",
        "wind_speed_kmh",
        "rain_mm"
    ]

    for column in required_columns:
        if column not in df.columns:
            raise Exception(f"Brakuje wymaganej kolumny w Silver: {column}")

    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df["date"] = df["timestamp"].dt.date

    gold_df = df.groupby(["city", "date"]).agg(
        avg_temperature_c=("temperature_c", "mean"),
        min_temperature_c=("temperature_c", "min"),
        max_temperature_c=("temperature_c", "max"),
        avg_humidity_percent=("humidity_percent", "mean"),
        max_wind_speed_kmh=("wind_speed_kmh", "max"),
        total_rain_mm=("rain_mm", "sum"),
        number_of_records=("timestamp", "count")
    ).reset_index()

    gold_df["avg_temperature_c"] = gold_df["avg_temperature_c"].round(2)
    gold_df["min_temperature_c"] = gold_df["min_temperature_c"].round(2)
    gold_df["max_temperature_c"] = gold_df["max_temperature_c"].round(2)
    gold_df["avg_humidity_percent"] = gold_df["avg_humidity_percent"].round(2)
    gold_df["max_wind_speed_kmh"] = gold_df["max_wind_speed_kmh"].round(2)
    gold_df["total_rain_mm"] = gold_df["total_rain_mm"].round(2)

    gold_df["wind_alert"] = gold_df["max_wind_speed_kmh"].apply(
        lambda x: "ALERT: strong wind" if x > 20.0 else "no alert"
    )

    gold_df["rain_alert"] = gold_df["total_rain_mm"].apply(
        lambda x: "ALERT: heavy rain" if x > 10.0 else "no alert"
    )

    gold_df["comfort_index"] = gold_df.apply(calculate_comfort_index, axis=1)

    gold_df["processed_at_utc"] = pd.Timestamp.utcnow()

    print("\n--- WYGENEROWANE METRYKI GOLD ---")
    print(gold_df.to_string())
    print("---------------------------------\n")

    return gold_df


def save_gold_to_s3(gold_df):
    """Zapisuje warstwę Gold jako Parquet do S3."""
    now = datetime.datetime.utcnow()

    year = now.strftime("%Y")
    month = now.strftime("%m")
    day = now.strftime("%d")
    timestamp = now.strftime("%Y%m%d_%H%M%S")

    gold_key = (
        f"{GOLD_PREFIX}"
        f"year={year}/"
        f"month={month}/"
        f"day={day}/"
        f"weather_gold_daily_{timestamp}.parquet"
    )

    parquet_buffer = BytesIO()
    gold_df.to_parquet(parquet_buffer, index=False, engine="pyarrow")

    print(f"Zapisywanie Gold do S3: s3://{BUCKET_NAME}/{gold_key}")

    s3_client.put_object(
        Bucket=BUCKET_NAME,
        Key=gold_key,
        Body=parquet_buffer.getvalue(),
        ContentType="application/octet-stream"
    )

    print("Sukces! Warstwa Gold została zapisana.")


def aggregate_silver_to_gold():
    silver_key = get_latest_silver_file()
    silver_df = read_silver_parquet(silver_key)
    gold_df = aggregate_to_gold(silver_df)
    save_gold_to_s3(gold_df)


if __name__ == "__main__":
    try:
        aggregate_silver_to_gold()
    except Exception as e:
        print(f"Błąd podczas generowania warstwy Gold: {e}")
        raise