-- ==========================================================
-- Mini Lakehouse for Weather Data on AWS
-- Athena SQL: Example Analytical Queries
-- Author: Jakub Krupa
-- ==========================================================

USE weather_lakehouse;

-- ==========================================================
-- 1. Refresh partitions after running Glue jobs
-- ==========================================================

MSCK REPAIR TABLE weather_silver;
MSCK REPAIR TABLE weather_gold_daily;

-- ==========================================================
-- 2. Preview Silver layer data
-- ==========================================================

SELECT *
FROM weather_silver
LIMIT 10;

-- ==========================================================
-- 3. Preview Gold layer data
-- ==========================================================

SELECT *
FROM weather_gold_daily
ORDER BY date DESC, city;

-- ==========================================================
-- 4. Average temperature by city
-- ==========================================================

SELECT
    city,
    ROUND(AVG(avg_temperature_c), 2) AS average_temperature
FROM weather_gold_daily
GROUP BY city
ORDER BY average_temperature DESC;

-- ==========================================================
-- 5. Maximum wind speed by city
-- ==========================================================

SELECT
    city,
    MAX(max_wind_speed_kmh) AS max_wind_speed
FROM weather_gold_daily
GROUP BY city
ORDER BY max_wind_speed DESC;

-- ==========================================================
-- 6. Maximum wind speed per day
-- ==========================================================

SELECT
    city,
    date,
    max_wind_speed_kmh,
    wind_alert
FROM weather_gold_daily
ORDER BY max_wind_speed_kmh DESC;

-- ==========================================================
-- 7. Total rainfall by city
-- ==========================================================

SELECT
    city,
    ROUND(SUM(total_rain_mm), 2) AS total_rainfall
FROM weather_gold_daily
GROUP BY city
ORDER BY total_rainfall DESC;

-- ==========================================================
-- 8. Comfort index ranking
-- ==========================================================

SELECT
    city,
    date,
    comfort_index,
    avg_temperature_c,
    avg_humidity_percent
FROM weather_gold_daily
ORDER BY comfort_index DESC;

-- ==========================================================
-- 9. Number of weather alerts by city
-- ==========================================================

SELECT
    city,
    COUNT(*) AS number_of_alerts
FROM weather_gold_daily
WHERE wind_alert <> 'no alert'
   OR rain_alert <> 'no alert'
GROUP BY city
ORDER BY number_of_alerts DESC;

-- ==========================================================
-- 10. Average humidity per hour from Silver layer
-- ==========================================================

SELECT
    city,
    HOUR(timestamp) AS hour,
    ROUND(AVG(humidity_percent), 2) AS average_humidity
FROM weather_silver
GROUP BY city, HOUR(timestamp)
ORDER BY city, hour;

-- ==========================================================
-- 11. Query only one partition
-- Example: selected year, month and day
-- ==========================================================

SELECT *
FROM weather_gold_daily
WHERE year = '2026'
  AND month = '06'
  AND day = '25'
ORDER BY city;

-- ==========================================================
-- 12. Daily weather summary
-- ==========================================================

SELECT
    city,
    date,
    avg_temperature_c,
    min_temperature_c,
    max_temperature_c,
    avg_humidity_percent,
    max_wind_speed_kmh,
    total_rain_mm,
    comfort_index,
    wind_alert,
    rain_alert
FROM weather_gold_daily
ORDER BY date DESC, city;
