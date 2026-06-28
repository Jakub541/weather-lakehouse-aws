import json
import datetime
import boto3
import pandas as pd
from io import BytesIO

# --- KONFIGURACJA ---
BUCKET_NAME = "mini-lakehouse-weather-jakub-2026"
BRONZE_PREFIX = "bronze/weather/"
SILVER_PREFIX = "silver/weather/"

s3_client = boto3.client("s3")


def list_bronze_files():
    """Zwraca listę wszystkich plików JSON z warstwy Bronze."""
    response = s3_client.list_objects_v2(
        Bucket=BUCKET_NAME,
        Prefix=BRONZE_PREFIX
    )

    if "Contents" not in response:
        raise Exception("Brak plików w warstwie Bronze.")

    files = [
        obj["Key"]
        for obj in response["Contents"]
        if obj["Key"].endswith(".json")
    ]

    if not files:
        raise Exception("Nie znaleziono plików JSON w Bronze.")

    return files


def read_json_from_s3(key):
    """Czyta plik JSON z S3."""
    response = s3_client.get_object(Bucket=BUCKET_NAME, Key=key)
    return json.loads(response["Body"].read().decode("utf-8"))


def extract_partition_value(key, partition_name):
    """
    Wyciąga wartość partycji z klucza S3.
    Przykład: city=warsaw -> warsaw
    """
    parts = key.split("/")

    for part in parts:
        if part.startswith(f"{partition_name}="):
            return part.split("=")[1]

    return None


def transform_file_to_dataframe(bronze_key):
    """Transformuje pojedynczy plik Bronze JSON do DataFrame Silver."""
    raw_json = read_json_from_s3(bronze_key)

    hourly_data = raw_json["hourly"]

    city = raw_json.get("metadata", {}).get("city")
    if city is None:
        city = extract_partition_value(bronze_key, "city")

    df = pd.DataFrame({
        "city": city,
        "timestamp": pd.to_datetime(hourly_data["time"], utc=True),
        "temperature_c": hourly_data["temperature_2m"],
        "humidity_percent": hourly_data["relative_humidity_2m"],
        "wind_speed_kmh": hourly_data["wind_speed_10m"],
        "rain_mm": hourly_data.get("rain", [0] * len(hourly_data["time"])),
        "latitude": raw_json["latitude"],
        "longitude": raw_json["longitude"],
        "source_file": bronze_key,
        "extracted_at_utc": pd.Timestamp.utcnow()
    })

    return df


def apply_data_quality_rules(df):
    """Czyści i waliduje dane w warstwie Silver."""
    print(f"Liczba rekordów przed walidacją: {len(df)}")

    df = df.dropna(subset=["city", "timestamp", "temperature_c"])

    df = df.drop_duplicates(subset=["city", "timestamp"])

    df = df[
        (df["temperature_c"] >= -50) &
        (df["temperature_c"] <= 50) &
        (df["humidity_percent"] >= 0) &
        (df["humidity_percent"] <= 100) &
        (df["wind_speed_kmh"] >= 0) &
        (df["rain_mm"] >= 0)
    ]

    df["temperature_c"] = df["temperature_c"].astype("float64")
    df["humidity_percent"] = df["humidity_percent"].astype("int64")
    df["wind_speed_kmh"] = df["wind_speed_kmh"].astype("float64")
    df["rain_mm"] = df["rain_mm"].astype("float64")
    df["latitude"] = df["latitude"].astype("float64")
    df["longitude"] = df["longitude"].astype("float64")

    print(f"Liczba rekordów po walidacji: {len(df)}")

    return df


def save_dataframe_to_silver(df):
    """Zapisuje DataFrame jako Parquet do warstwy Silver."""
    now = datetime.datetime.utcnow()

    year = now.strftime("%Y")
    month = now.strftime("%m")
    day = now.strftime("%d")
    timestamp = now.strftime("%Y%m%d_%H%M%S")

    silver_key = (
        f"{SILVER_PREFIX}"
        f"year={year}/"
        f"month={month}/"
        f"day={day}/"
        f"weather_silver_{timestamp}.parquet"
    )

    parquet_buffer = BytesIO()
    df.to_parquet(parquet_buffer, index=False, engine="pyarrow")

    print(f"Zapisywanie Silver do S3: s3://{BUCKET_NAME}/{silver_key}")

    s3_client.put_object(
        Bucket=BUCKET_NAME,
        Key=silver_key,
        Body=parquet_buffer.getvalue(),
        ContentType="application/octet-stream"
    )

    print("Sukces! Warstwa Silver została zapisana.")


def transform_bronze_to_silver():
    bronze_files = list_bronze_files()

    print(f"Znaleziono plików Bronze: {len(bronze_files)}")

    dataframes = []

    for bronze_key in bronze_files:
        print(f"Przetwarzanie pliku: {bronze_key}")
        df = transform_file_to_dataframe(bronze_key)
        dataframes.append(df)

    silver_df = pd.concat(dataframes, ignore_index=True)

    silver_df = apply_data_quality_rules(silver_df)

    save_dataframe_to_silver(silver_df)


if __name__ == "__main__":
    try:
        transform_bronze_to_silver()
    except Exception as e:
        print(f"Błąd podczas przetwarzania Bronze → Silver: {e}")
        raise