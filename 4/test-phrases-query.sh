#!/bin/bash

# Test script for phrases_views hourly query
# Usage: ./test-phrases-query.sh

set -e

echo "🔍 Testing Phrases Views Hourly Query"
echo "=" * 40

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Start ClickHouse
echo "🚀 Starting ClickHouse container..."
docker-compose up -d clickhouse

# Wait for ClickHouse to be ready
echo "⏳ Waiting for ClickHouse to be ready..."
for i in {1..30}; do
    if curl -s http://localhost:8123/ping > /dev/null 2>&1; then
        echo "✅ ClickHouse is ready!"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "❌ ClickHouse failed to start within 30 seconds"
        echo "📋 Checking logs:"
        docker-compose logs clickhouse
        exit 1
    fi
    sleep 1
done

# Verify table exists
echo "🔍 Verifying table exists..."
TABLE_EXISTS=$(curl -s -G "http://localhost:8123" --data-urlencode "query=EXISTS TABLE test.phrases_views")
if [[ $TABLE_EXISTS == "1" ]]; then
    echo "✅ Table phrases_views exists"
else
    echo "❌ Table phrases_views not found"
    exit 1
fi

# Check data count
echo "📊 Checking test data..."
DATA_COUNT=$(curl -s -G "http://localhost:8123" --data-urlencode "query=SELECT COUNT(*) FROM test.phrases_views")
echo "   Data rows: $DATA_COUNT"

# Run the test query
echo "🔍 Running hourly views query..."
echo "Query result:"
curl -s -G "http://localhost:8123" --data-urlencode "query=
WITH hourly_data AS (
    SELECT
        phrase,
        toHour(dt) as hour,
        views,
        lagInFrame(views, 1, 0) OVER (
            PARTITION BY campaign_id, phrase
            ORDER BY dt
        ) as prev_views
    FROM test.phrases_views
    WHERE campaign_id = 1111111
      AND toDate(dt) = '2025-01-01'
),
hourly_views AS (
    SELECT
        phrase,
        hour,
        max(views - prev_views) as views_per_hour
    FROM hourly_data
    WHERE views > prev_views
    GROUP BY phrase, hour
)
SELECT
    phrase,
    groupArray((hour, views_per_hour)) as views_by_hour
FROM hourly_views
GROUP BY phrase
ORDER BY phrase
FORMAT JSONEachRow"

echo ""
echo ""

# Also show in TabSeparated format for better readability
echo "📋 Same result in readable format:"
curl -s -G "http://localhost:8123" --data-urlencode "query=
WITH hourly_data AS (
    SELECT
        phrase,
        toHour(dt) as hour,
        views,
        lagInFrame(views, 1, 0) OVER (
            PARTITION BY campaign_id, phrase
            ORDER BY dt
        ) as prev_views
    FROM test.phrases_views
    WHERE campaign_id = 1111111
      AND toDate(dt) = '2025-01-01'
),
hourly_views AS (
    SELECT
        phrase,
        hour,
        max(views - prev_views) as views_per_hour
    FROM hourly_data
    WHERE views > prev_views
    GROUP BY phrase, hour
)
SELECT
    phrase,
    groupArray((hour, views_per_hour)) as views_by_hour
FROM hourly_views
GROUP BY phrase
ORDER BY phrase
FORMAT TabSeparated"

echo ""
echo ""

# Show intermediate results for debugging
echo "🔍 Debug: Showing intermediate hourly data..."
curl -s -G "http://localhost:8123" --data-urlencode "query=
WITH hourly_data AS (
    SELECT
        phrase,
        toHour(dt) as hour,
        views,
        lagInFrame(views, 1, 0) OVER (
            PARTITION BY campaign_id, phrase
            ORDER BY dt
        ) as prev_views,
        views - lagInFrame(views, 1, 0) OVER (
            PARTITION BY campaign_id, phrase
            ORDER BY dt
        ) as hourly_diff
    FROM test.phrases_views
    WHERE campaign_id = 1111111
      AND toDate(dt) = '2025-01-01'
)
SELECT
    phrase,
    hour,
    max(views) as max_views,
    max(prev_views) as max_prev_views,
    max(hourly_diff) as views_per_hour
FROM hourly_data
WHERE hourly_diff > 0
GROUP BY phrase, hour
ORDER BY phrase, hour
FORMAT TabSeparated"

echo ""
echo "🎉 Test completed!"
echo ""
echo "💡 To stop ClickHouse: docker-compose down"
