# Mini Lakehouse for Weather Data on AWS

**Author:** Jakub Krupa  
**Project:** Mini Weather Data Lakehouse  
**Platform:** Amazon Web Services  
**Main services:** Amazon S3, AWS Glue, Amazon Athena  
**Programming language:** Python  
**Data format:** JSON, Apache Parquet  
**Architecture:** Bronze → Silver → Gold  

---

## 1. Project Objective

The objective of this project was to design and implement a mini Data Lakehouse for weather data using AWS cloud services.

The system downloads weather data from the Open-Meteo REST API, stores raw data in Amazon S3, processes it using AWS Glue, creates cleaned and aggregated datasets, and enables SQL analysis using Amazon Athena.

The project follows the Medallion Architecture, which divides the data pipeline into three layers:

- **Bronze** — raw data,
- **Silver** — cleaned and validated data,
- **Gold** — aggregated analytical data.

This architecture makes the pipeline easier to maintain, debug and extend.

---

## 2. General Architecture

The implemented data pipeline has the following structure:

```text
Open-Meteo REST API
        ↓
AWS Glue Bronze Job
        ↓
Amazon S3 Bronze Layer — Raw JSON
        ↓
AWS Glue Silver Job
        ↓
Amazon S3 Silver Layer — Cleaned Parquet
        ↓
AWS Glue Gold Job
        ↓
Amazon S3 Gold Layer — Aggregated Metrics
        ↓
Amazon Athena
        ↓
SQL Analytics / HTML Report
```

Amazon S3 is used as the storage layer, AWS Glue is used for ETL processing, and Amazon Athena is used for SQL-based analysis.

---

## 3. Data Source

The data source used in the project is the **Open-Meteo REST API**.

The pipeline downloads weather data for selected Polish cities, for example:

- Warsaw,
- Gdansk,
- Krakow,
- Wroclaw.

The collected weather variables include:

- temperature,
- relative humidity,
- wind speed,
- rainfall,
- timestamps,
- latitude and longitude.

---

## 4. Bronze Layer

The Bronze layer stores the raw data exactly as received from the API.

The data is saved in JSON format and stored in Amazon S3. This layer is important because it preserves the original version of the data. If a transformation error appears in later layers, the data can be reprocessed from Bronze without calling the external API again.

Example S3 structure:

```text
bronze/weather/
    city=warsaw/
        year=2026/
            month=06/
                day=25/
                    weather_warsaw_20260625_200000.json
```

Main characteristics of the Bronze layer:

- raw JSON format,
- no business transformations,
- historical source data preserved,
- metadata added,
- partitioned by city and date,
- useful for debugging and reprocessing.

---

## 5. Silver Layer

The Silver layer contains cleaned and validated data.

In this step, JSON files from the Bronze layer are transformed into a flat tabular structure. The result is stored as Apache Parquet files.

Example columns in the Silver layer:

```text
city
timestamp
temperature_c
humidity_percent
wind_speed_kmh
rain_mm
latitude
longitude
source_file
extracted_at_utc
```

Data quality rules applied in the Silver layer:

- missing timestamps are removed,
- missing city values are removed,
- duplicate records are removed using `city + timestamp`,
- temperature must be between `-50°C` and `50°C`,
- humidity must be between `0%` and `100%`,
- wind speed must be greater than or equal to `0`,
- rainfall must be greater than or equal to `0`,
- data types are explicitly enforced.

Example S3 structure:

```text
silver/weather/
    year=2026/
        month=06/
            day=25/
                weather_silver_20260625_201000.parquet
```

The Silver layer improves data reliability and prepares the dataset for analytical processing.

---

## 6. Gold Layer

The Gold layer contains aggregated analytical metrics ready for reporting.

The data is aggregated by:

```text
city + date
```

The following metrics are calculated:

- average temperature,
- minimum temperature,
- maximum temperature,
- average humidity,
- maximum wind speed,
- total rainfall,
- number of records,
- wind alert,
- rain alert,
- comfort index,
- processing timestamp.

Example S3 structure:

```text
gold/weather_daily/
    year=2026/
        month=06/
            day=25/
                weather_gold_daily_20260625_201500.parquet
```

The Gold layer is the main layer used for analytical queries, dashboards and reports.

---

## 7. Apache Parquet

Apache Parquet is used as the storage format for the Silver and Gold layers.

Parquet is a columnar file format optimized for analytical workloads. Unlike CSV, which stores data row by row, Parquet stores data column by column.

This gives several advantages:

- faster analytical queries,
- better compression,
- smaller file size,
- lower amount of data scanned by Athena,
- lower query cost,
- strong compatibility with AWS Glue and Athena.

For example, if Athena executes the query:

```sql
SELECT avg_temperature_c
FROM weather_gold_daily;
```

it can scan only the `avg_temperature_c` column instead of reading the entire dataset.

---

## 8. Partitioning

The project uses partitioning in Amazon S3.

Partitioning means organizing files into folders based on selected values such as year, month and day.

Example:

```text
gold/weather_daily/
    year=2026/
        month=06/
            day=25/
```

Partitioning improves Athena performance because only relevant folders are scanned.

Example query using partitions:

```sql
SELECT *
FROM weather_gold_daily
WHERE year = '2026'
AND month = '06'
AND day = '25';
```

This reduces query execution time and processing cost.

---

## 9. AWS Glue Jobs

The pipeline consists of several AWS Glue Python Shell jobs.

### 9.1 Bronze Job

The Bronze job is responsible for:

- calling the Open-Meteo API,
- downloading weather data,
- adding basic metadata,
- saving raw JSON files into S3.

### 9.2 Bronze to Silver Job

The Silver job is responsible for:

- reading JSON files from the Bronze layer,
- flattening the JSON structure,
- applying data quality rules,
- removing duplicates,
- enforcing data types,
- saving cleaned data as Parquet.

### 9.3 Silver to Gold Job

The Gold job is responsible for:

- reading cleaned Parquet data from the Silver layer,
- grouping data by city and date,
- calculating daily weather metrics,
- creating alert flags,
- saving aggregated results as Parquet.

### 9.4 HTML Report Job

An additional Glue job generates an HTML report based on the Gold layer. The report is saved in S3 in the `reports/` folder.

---

## 10. Amazon Athena

Amazon Athena was used to query the data stored in S3.

Athena allows SQL queries to be executed directly on files stored in Amazon S3 without creating or managing a traditional database server.

The following external tables were created:

- `weather_silver`,
- `weather_gold_daily`.

After new partitioned data is added, partitions can be refreshed using:

```sql
MSCK REPAIR TABLE weather_silver;
MSCK REPAIR TABLE weather_gold_daily;
```

This command allows Athena to detect new folders and new data partitions in S3.

---

## 11. Example SQL Queries

### Display Gold layer data

```sql
SELECT *
FROM weather_gold_daily
ORDER BY date DESC, city;
```

### Average temperature by city

```sql
SELECT
    city,
    ROUND(AVG(avg_temperature_c), 2) AS average_temperature
FROM weather_gold_daily
GROUP BY city
ORDER BY average_temperature DESC;
```

### Maximum wind speed by city

```sql
SELECT
    city,
    MAX(max_wind_speed_kmh) AS max_wind_speed
FROM weather_gold_daily
GROUP BY city
ORDER BY max_wind_speed DESC;
```

### Total rainfall by city

```sql
SELECT
    city,
    SUM(total_rain_mm) AS total_rainfall
FROM weather_gold_daily
GROUP BY city
ORDER BY total_rainfall DESC;
```

### Comfort index

```sql
SELECT
    city,
    date,
    comfort_index,
    avg_temperature_c,
    avg_humidity_percent
FROM weather_gold_daily
ORDER BY comfort_index DESC;
```

---

## 12. HTML Report

The project includes an automatically generated HTML report.

The report is generated from the Gold layer and saved in Amazon S3:

```text
reports/weather_report_YYYYMMDD_HHMMSS.html
```

The HTML report contains:

- number of cities,
- average temperature,
- maximum wind speed,
- total rainfall,
- average comfort index,
- ranking tables,
- full Gold layer data.

Because public S3 access may be blocked in AWS Academy, the report can be downloaded from the S3 console and opened locally in a browser.

---

## 13. Data Quality

Data quality is handled mainly in the Silver layer.

The purpose of this layer is to ensure that the data used for analysis is clean, consistent and reliable.

The most important validation rules are:

- removing missing values,
- removing duplicate records,
- validating numerical ranges,
- checking temperature values,
- checking humidity values,
- checking wind speed values,
- checking rainfall values,
- enforcing correct data types.

This prevents incorrect records from affecting the Gold layer metrics.

---

## 14. Results

The project successfully implements a complete mini Data Lakehouse pipeline.

Implemented elements:

- weather data ingestion from a REST API,
- Bronze layer with raw JSON data,
- Silver layer with cleaned Parquet data,
- Gold layer with aggregated metrics,
- S3 partitioning,
- data quality validation,
- Athena SQL queries,
- HTML report generation,
- support for multiple cities.

The final result is a working data engineering pipeline that transforms raw weather data into analytical information.

---

## 15. Conclusions

The project demonstrates how a modern data pipeline can be implemented using AWS cloud services.

The Medallion Architecture helps organize the data processing flow into clear stages:

- Bronze stores raw source data,
- Silver stores cleaned and validated data,
- Gold stores business-ready analytical metrics.

Using Parquet and partitioning improves query performance and reduces the amount of data scanned by Athena.

Amazon Athena enables SQL analysis directly on S3 data, while AWS Glue automates the ETL process.

The project can be further extended with scheduled execution, dashboards and more advanced reporting.

---

## 16. Possible Future Improvements

Possible future improvements include:

- automatic scheduling using Amazon EventBridge,
- orchestration using AWS Glue Workflows,
- dashboard creation in Amazon QuickSight,
- adding more cities,
- adding historical weather data,
- adding more weather metrics,
- adding charts to the HTML report,
- sending weather alerts by email,
- using AWS Step Functions for orchestration.

---

## 17. Short Presentation Summary

This project implements a Mini Lakehouse for weather data on AWS. Weather data is downloaded from the Open-Meteo API and stored as raw JSON in the Bronze layer. Then it is cleaned, validated and converted to Parquet in the Silver layer. The Gold layer contains daily aggregated metrics such as average temperature, maximum wind speed, rainfall and comfort index. Amazon Athena is used to query the data directly from S3 using SQL. The project also includes an automatically generated HTML report based on the Gold layer.

---

## 18. Key Defense Questions

### What is a Data Lakehouse?

A Data Lakehouse is a data architecture that combines low-cost and flexible data storage with analytical SQL capabilities. In this project, data is stored in Amazon S3, processed by AWS Glue and queried using Amazon Athena.

### What is Apache Parquet?

Apache Parquet is a columnar storage format optimized for analytical queries. It allows Athena to read only the required columns, which improves performance and reduces cost.

### What is partitioning?

Partitioning means dividing data into folders based on values such as year, month and day. It improves Athena query performance because only relevant partitions are scanned.

### Why do we separate Bronze, Silver and Gold layers?

We separate the layers to make the pipeline easier to maintain, debug and extend. Bronze stores raw data, Silver stores cleaned data and Gold stores aggregated metrics ready for reporting.

### How can the pipeline be automated?

The pipeline can be automated using Amazon EventBridge, AWS Glue Workflows or AWS Step Functions. The jobs can be executed in order: Bronze, Silver, Gold and HTML report generation.
