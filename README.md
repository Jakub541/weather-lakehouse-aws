# Mini Lakehouse for Weather Data on AWS

Author: Jakub Krupa

## Project Description

This project implements a mini Data Lakehouse for weather data using AWS services. Weather data is downloaded from the Open-Meteo REST API, stored in Amazon S3, processed using AWS Glue, and analyzed with Amazon Athena.

The project follows the Medallion Architecture:

```text
Bronze -> Silver -> Gold
```

## Architecture

```text
Open-Meteo REST API
        ↓
AWS Glue Bronze Job
        ↓
S3 Bronze Layer - Raw JSON
        ↓
AWS Glue Silver Job
        ↓
S3 Silver Layer - Cleaned Parquet
        ↓
AWS Glue Gold Job
        ↓
S3 Gold Layer - Aggregated Metrics
        ↓
Amazon Athena
        ↓
SQL Analytics / HTML Report
```

## Technologies Used

- Amazon S3
- AWS Glue
- Amazon Athena
- Python
- pandas
- boto3
- requests
- Apache Parquet
- Open-Meteo API

## Data Layers

### Bronze Layer

The Bronze layer stores raw weather data downloaded directly from the Open-Meteo API. The data is saved in JSON format and stored in Amazon S3.

Example path:

```text
bronze/weather/city=warsaw/year=2026/month=06/day=25/
```

### Silver Layer

The Silver layer contains cleaned and validated data. JSON files from Bronze are transformed into a tabular structure and saved as Parquet files.

Data quality rules include:

- removing missing values,
- removing duplicates,
- validating temperature range,
- validating humidity range,
- validating wind speed,
- validating rainfall,
- enforcing correct data types.

Example path:

```text
silver/weather/year=2026/month=06/day=25/
```

### Gold Layer

The Gold layer contains aggregated daily metrics ready for reporting and analysis.

Calculated metrics include:

- average temperature,
- minimum temperature,
- maximum temperature,
- average humidity,
- maximum wind speed,
- total rainfall,
- number of records,
- wind alert,
- rain alert,
- comfort index.

Example path:

```text
gold/weather_daily/year=2026/month=06/day=25/
```

## Apache Parquet

Apache Parquet is used in the Silver and Gold layers. It is a columnar storage format optimized for analytical queries. It improves query performance and reduces the amount of data scanned by Amazon Athena.

## Partitioning

Data is partitioned by date using folders such as:

```text
year=2026/month=06/day=25/
```

Partitioning helps Athena scan only relevant folders, which makes SQL queries faster and more cost-efficient.

## Athena Tables

The project uses Amazon Athena external tables:

- `weather_silver`
- `weather_gold_daily`

After new partitioned data is added, partitions can be refreshed using:

```sql
MSCK REPAIR TABLE weather_silver;
MSCK REPAIR TABLE weather_gold_daily;
```

## Example SQL Queries

Average temperature by city:

```sql
SELECT
    city,
    ROUND(AVG(avg_temperature_c), 2) AS average_temperature
FROM weather_gold_daily
GROUP BY city
ORDER BY average_temperature DESC;
```

Maximum wind speed by city:

```sql
SELECT
    city,
    MAX(max_wind_speed_kmh) AS max_wind_speed
FROM weather_gold_daily
GROUP BY city
ORDER BY max_wind_speed DESC;
```

Total rainfall by city:

```sql
SELECT
    city,
    SUM(total_rain_mm) AS total_rainfall
FROM weather_gold_daily
GROUP BY city
ORDER BY total_rainfall DESC;
```

## How to Run the Project

Run the AWS Glue jobs in the following order:

1. `bronze.py`
2. `bronze_to_silver.py`
3. `silver_to_gold.py`
4. `generate_html_report.py`

Each job should finish with the status:

```text
Succeeded
```

After that, open Amazon Athena and run SQL queries on the Gold layer.

## HTML Report

The project can generate an HTML report based on the Gold layer. The report is saved in S3 under:

```text
reports/
```

Because public S3 access may be blocked in AWS Academy, the report should be downloaded from the S3 console and opened locally in a browser.

## Future Improvements

Possible improvements:

- automate the pipeline with Amazon EventBridge,
- use AWS Glue Workflows,
- create dashboards in Amazon QuickSight,
- add more cities,
- add historical weather data,
- add email alerts,
- add more advanced weather indicators.

## Summary

This project demonstrates a working mini Data Lakehouse architecture on AWS. It stores raw data, cleans and validates it, creates analytical metrics, and enables SQL-based analysis using Amazon Athena.
