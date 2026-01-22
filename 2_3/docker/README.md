# Docker Setup for GitHub Repositories Scrapper

This directory contains Docker configuration for running ClickHouse with the GitHub Repositories Scrapper.

## 🐳 Quick Start

### 1. Start ClickHouse only

```bash
docker-compose up -d clickhouse
```

### 2. Start ClickHouse + Application

```bash
# Set your GitHub token
export GITHUB_ACCESS_TOKEN=your_token_here

# Start with application
docker-compose --profile app up -d
```

### 3. Check ClickHouse health

```bash
# Check if ClickHouse is ready
curl http://localhost:8123/ping

# Check tables
curl "http://localhost:8123/?query=SHOW TABLES FROM test"
```

## 📁 Directory Structure

```
docker/
├── clickhouse/
│   ├── init/                    # Initialization scripts
│   │   ├── 01-create-database.sql
│   │   └── 02-create-tables.sql
│   └── config/                  # ClickHouse configuration
│       └── custom.xml
└── README.md                    # This file
```

## 🔧 Configuration

### ClickHouse Settings

- **HTTP Port**: 8123 (accessible at <http://localhost:8123>)
- **Native Port**: 9000
- **Database**: test
- **User**: default (no password)
- **Data Volume**: `clickhouse_data`

### Tables Created

- `test.repositories` - Repository information
- `test.repositories_positions` - Repository positions by date
- `test.repositories_authors_commits` - Author commit counts

## 🚀 Usage Examples

### Run scrapper with Docker ClickHouse

```bash
# Start ClickHouse
docker-compose up -d clickhouse

# Wait for ClickHouse to be ready
sleep 10

# Run your scrapper
python test_reorganized_structure.py
```

### Execute queries directly

```bash
# Query repositories
curl "http://localhost:8123/?query=SELECT COUNT(*) FROM test.repositories"

# Query with formatting
curl "http://localhost:8123/?query=SELECT * FROM test.repositories LIMIT 5 FORMAT JSONEachRow"
```

## 🛠️ Troubleshooting

### ClickHouse not starting

```bash
# Check logs
docker-compose logs clickhouse

# Restart service
docker-compose restart clickhouse
```

### Connection issues

```bash
# Test connection
docker exec -it github_scrapper_clickhouse clickhouse-client --query "SELECT 1"

# Check network
docker network ls
docker network inspect github_scrapper_scrapper_network
```

### Reset data

```bash
# Stop and remove volumes
docker-compose down -v

# Start fresh
docker-compose up -d clickhouse
```

## 📊 Monitoring

### Check ClickHouse status

```bash
# Health check
curl http://localhost:8123/ping

# System info
curl "http://localhost:8123/?query=SELECT version()"

# Database size
curl "http://localhost:8123/?query=SELECT database, sum(bytes_on_disk) as size FROM system.parts WHERE database='test' GROUP BY database"
```

### View logs

```bash
# ClickHouse logs
docker-compose logs -f clickhouse

# Application logs (if using --profile app)
docker-compose logs -f github_scrapper
```
