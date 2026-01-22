-- Test query to get hourly views by phrase for specific campaign
USE test;

-- Main query to calculate hourly views from cumulative data
WITH hourly_data AS (
    SELECT
        phrase,
        views,
        TOHOUR(dt) AS hour,
        LAGINFRAME(views, 1, 0) OVER (
            PARTITION BY campaign_id, phrase
            ORDER BY dt
        ) AS prev_views
    FROM phrases_views
    WHERE
        campaign_id = 1111111
        AND TODATE(dt) = '2025-01-01'  -- Test date
),

hourly_views AS (
    SELECT
        phrase,
        hour,
        MAX(views - prev_views) AS views_per_hour
    FROM hourly_data
    WHERE views > prev_views
    GROUP BY phrase, hour
)

SELECT
    phrase,
    GROUPARRAY((hour, views_per_hour)) AS views_by_hour
FROM hourly_views
GROUP BY phrase
ORDER BY phrase;
