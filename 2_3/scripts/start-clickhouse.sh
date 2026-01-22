#!/bin/bash

# Start ClickHouse Docker container for GitHub Scrapper
# Usage: ./scripts/start-clickhouse.sh

set -e

echo "🐳 Starting ClickHouse for GitHub Repositories Scrapper..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose is not installed. Please install docker-compose first."
    exit 1
fi

# Start ClickHouse service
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

# Verify tables are created
echo "🔍 Verifying tables..."
TABLES=$(curl -s "http://localhost:8123/?query=SHOW TABLES FROM test FORMAT TabSeparated")
if [[ $TABLES == *"repositories"* ]]; then
    echo "✅ Tables created successfully:"
    echo "$TABLES" | sed 's/^/  - /'
else
    echo "⚠️  Tables not found. Check initialization scripts."
fi

# Show connection info
echo ""
echo "🎉 ClickHouse is ready!"
echo "📊 Connection details:"
echo "  - HTTP Interface: http://localhost:8123"
echo "  - Native Port: localhost:9000"
echo "  - Database: test"
echo "  - User: default (no password)"
echo ""
echo "🧪 Test connection:"
echo "  curl http://localhost:8123/ping"
echo "  curl \"http://localhost:8123/?query=SELECT COUNT(*) FROM test.repositories\""
echo ""
echo "🛑 To stop: docker-compose down"
