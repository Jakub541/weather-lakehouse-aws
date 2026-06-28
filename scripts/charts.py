import boto3
import pandas as pd
from io import BytesIO
from datetime import datetime

# ----------------------
# KONFIGURACJA
# ----------------------

BUCKET_NAME = "mini-lakehouse-weather-jakub-2026"
GOLD_PREFIX = "gold/weather_daily/"
REPORT_PREFIX = "reports/"

s3 = boto3.client("s3")

# ----------------------
# Znajdź najnowszy plik Gold
# ----------------------

response = s3.list_objects_v2(
    Bucket=BUCKET_NAME,
    Prefix=GOLD_PREFIX
)

files = [
    obj["Key"]
    for obj in response["Contents"]
    if obj["Key"].endswith(".parquet")
]

latest_file = sorted(files)[-1]

print("Wczytywanie:", latest_file)

# ----------------------
# Wczytaj Parquet
# ----------------------

obj = s3.get_object(
    Bucket=BUCKET_NAME,
    Key=latest_file
)

df = pd.read_parquet(
    BytesIO(obj["Body"].read())
)

# ----------------------
# KPI
# ----------------------

number_of_cities = df["city"].nunique()

avg_temp = round(
    df["avg_temperature_c"].mean(),
    2
)

max_wind = round(
    df["max_wind_speed_kmh"].max(),
    2
)

total_rain = round(
    df["total_rain_mm"].sum(),
    2
)

# ----------------------
# HTML
# ----------------------

html = f"""
<html>

<head>
<title>Weather Lakehouse Report</title>

<style>

body {{
    font-family: Arial;
    margin: 40px;
}}

h1 {{
    color: #003366;
}}

.kpi {{
    background-color: #f2f2f2;
    padding: 15px;
    margin: 10px;
    border-radius: 10px;
}}

table {{
    border-collapse: collapse;
    width: 100%;
}}

th, td {{
    border: 1px solid black;
    padding: 8px;
}}

th {{
    background-color: #dddddd;
}}

</style>

</head>

<body>

<h1>Weather Lakehouse Report</h1>

<p>
Generated:
{datetime.utcnow()}
UTC
</p>

<div class="kpi">
<h2>Number of Cities</h2>
<p>{number_of_cities}</p>
</div>

<div class="kpi">
<h2>Average Temperature</h2>
<p>{avg_temp} °C</p>
</div>

<div class="kpi">
<h2>Maximum Wind Speed</h2>
<p>{max_wind} km/h</p>
</div>

<div class="kpi">
<h2>Total Rainfall</h2>
<p>{total_rain} mm</p>
</div>

<h2>Gold Layer Data</h2>

{df.to_html(index=False)}

</body>

</html>
"""

# ----------------------
# Zapis raportu
# ----------------------

report_name = (
    f"weather_report_"
    f"{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.html"
)

report_key = REPORT_PREFIX + report_name

s3.put_object(
    Bucket=BUCKET_NAME,
    Key=report_key,
    Body=html,
    ContentType="text/html"
)

print("Raport zapisany:")
print(f"s3://{BUCKET_NAME}/{report_key}")