-- ==========================================================
-- Mini Lakehouse for Weather Data on AWS
-- Athena SQL: Create Database and External Tables
-- Author: Jakub Krupa
-- ==========================================================

-- 1. Create database
CREATE DATABASE IF NOT EXISTS weather_lakehouse;

-- 2. Use database
USE weather_lakehouse;

-- ==========================================================
-- SILVER TABLE
-- Cleaned hourly weather data stored as Parquet in S3
-- ==========================================================

DROP TABLE IF EXISTS weather_silver;

CREATE EXTERNAL TABLE IF NOT EXISTS weather_silver (
    city string,
    timestamp timestamp,
    temperature_c double,
    humidity_percent bigint,
    wind_speed_kmh double,
    rain_mm double,
    latitude double,
    longitude double,
    source_file string,
    extracted_at_utc timestamp
)
PARTITIONED BY (
    year string,
    month string,
    day string
)
STORED AS PARQUET
LOCATION 's3://mini-lakehouse-weather-jakub-2026/silver/weather/';

-- Detect partitions in S3
MSCK REPAIR TABLE weather_silver;

-- ==========================================================
-- GOLD TABLE
-- Aggregated daily weather metrics stored as Parquet in S3
-- ==========================================================

DROP TABLE IF EXISTS weather_gold_daily;

CREATE EXTERNAL TABLE IF NOT EXISTS weather_gold_daily (
    city string,
    date date,
    avg_temperature_c double,
    min_temperature_c double,
    max_temperature_c double,
    avg_humidity_percent double,
    max_wind_speed_kmh double,
    total_rain_mm double,
    number_of_records bigint,
    wind_alert string,
    rain_alert string,
    comfort_index double,
    processed_at_utc timestamp
)
PARTITIONED BY (
    year string,
    month string,
    day string
)
STORED AS PARQUET
LOCATION 's3://mini-lakehouse-weather-jakub-2026/gold/weather_daily/';

-- Detect partitions in S3
MSCK REPAIR TABLE weather_gold_daily;
