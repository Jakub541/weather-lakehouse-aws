import os
import json
import datetime
import requests
import boto3

os.system("pip install requests")

# --- KONFIGURACJA ---
BUCKET_NAME = "mini-lakehouse-weather-jakub-2026"

CITIES = [
    {"city": "warsaw", "latitude": 52.2297, "longitude": 21.0122},
    {"city": "gdansk", "latitude": 54.3520, "longitude": 18.6466},
    {"city": "krakow", "latitude": 50.0647, "longitude": 19.9450},
    {"city": "wroclaw", "latitude": 51.1079, "longitude": 17.0385}
]

s3_client = boto3.client("s3")


def fetch_weather_data(city_config):
    city = city_config["city"]
    latitude = city_config["latitude"]
    longitude = city_config["longitude"]

    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={latitude}"
        f"&longitude={longitude}"
        "&current_weather=true"
        "&hourly=temperature_2m,relative_humidity_2m,wind_speed_10m,rain"
        "&timezone=UTC"
    )

    print(f"Pobieranie danych pogodowych dla miasta: {city}")

    response = requests.get(url, timeout=30)

    if response.status_code != 200:
        raise Exception(f"Błąd API dla {city}: {response.status_code}, {response.text}")

    data = response.json()

    # Dodajemy własne metadane techniczne
    data["metadata"] = {
        "city": city,
        "latitude": latitude,
        "longitude": longitude,
        "source": "open-meteo",
        "ingested_at_utc": datetime.datetime.utcnow().isoformat()
    }

    return data


def save_to_s3_bronze(data, city):
    now = datetime.datetime.utcnow()

    year = now.strftime("%Y")
    month = now.strftime("%m")
    day = now.strftime("%d")
    timestamp = now.strftime("%Y%m%d_%H%M%S")

    file_key = (
        f"bronze/weather/"
        f"city={city}/"
        f"year={year}/"
        f"month={month}/"
        f"day={day}/"
        f"weather_{city}_{timestamp}.json"
    )

    json_data = json.dumps(data, indent=4)

    print(f"Zapisywanie do S3: s3://{BUCKET_NAME}/{file_key}")

    s3_client.put_object(
        Bucket=BUCKET_NAME,
        Key=file_key,
        Body=json_data,
        ContentType="application/json"
    )

    print(f"Sukces: zapisano dane Bronze dla {city}")


if __name__ == "__main__":
    try:
        for city_config in CITIES:
            city = city_config["city"]

            raw_data = fetch_weather_data(city_config)
            save_to_s3_bronze(raw_data, city)

        print("Pipeline Bronze zakończony sukcesem.")

    except Exception as e:
        print(f"Wystąpił błąd w pipeline Bronze: {e}")
        raise