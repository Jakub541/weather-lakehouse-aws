# Athena SQL Files

This folder contains SQL scripts for the Mini Lakehouse Weather Data project.

## Files

### create_tables.sql

Creates the Athena database and external tables:

- `weather_silver`
- `weather_gold_daily`

It also runs:

```sql
MSCK REPAIR TABLE weather_silver;
MSCK REPAIR TABLE weather_gold_daily;
```

to detect partitions in S3.

### example_queries.sql

Contains example analytical queries for:

- previewing Silver and Gold data,
- average temperature by city,
- maximum wind speed,
- total rainfall,
- comfort index,
- number of alerts,
- partition-based queries.

## How to use

1. Open Amazon Athena.
2. Open Query Editor.
3. Paste and run `create_tables.sql`.
4. After running Glue jobs, run:

```sql
MSCK REPAIR TABLE weather_silver;
MSCK REPAIR TABLE weather_gold_daily;
```

5. Run queries from `example_queries.sql`.
