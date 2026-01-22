# GitHub Repositories Scrapper

Асинхронный скраппер GitHub репозиториев с поддержкой ClickHouse и database-agnostic архитектурой.

## 🚀 Быстрый старт

```bash
# 1. Запустить ClickHouse
docker-compose up -d clickhouse

# 2. Установить зависимости
pip install -r requirements.txt

# 3. Запустить тесты
python tests/quick_test.py
```

## 💻 Использование

```python
from src.core.main import GithubReposScrapper
from src.repositories.repository_factory import RepositoryFactory, DatabaseType
from config.config import ScrapperConfig

config = ScrapperConfig(access_token="your_github_token")
repository = RepositoryFactory.create_repository(DatabaseType.CLICKHOUSE, config)

async with GithubReposScrapper(repository=repository, config=config) as scrapper:
    repositories = await scrapper.get_repositories(limit=10)
    await scrapper.save_repositories(repositories)
```

## 🔧 Конфигурация

Создать файл `.env`:

```bash
GITHUB_ACCESS_TOKEN=your_token
CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=8123
CLICKHOUSE_DATABASE=test
DATABASE_TYPE=clickhouse
```

## 🐳 Docker

```bash
# Запустить ClickHouse
docker-compose up -d clickhouse

# Проверить статус
curl http://localhost:8123/ping

# Посмотреть данные
curl "http://localhost:8123/?query=SELECT COUNT(*) FROM test.repositories"
```

## 🏗️ Архитектура

- **Repository Pattern**: Независимый от БД доступ к данным
- **Factory Pattern**: Динамическое создание репозиториев
- **Async/Await**: Нативные асинхронные операции
- **ClickHouse Substitutions**: Защита от SQL инъекций

## ✨ Возможности

- ✅ ClickHouse и Mock базы данных
- ✅ Асинхронные операции с aiochclient
- ✅ Ограничение скорости и батчевая обработка
- ✅ Docker интеграция
- ✅ Type hints и обработка ошибок

## 🧪 Тестирование

```bash
python tests/quick_test.py              # Базовая функциональность
python tests/test_reorganized_structure.py  # Полный workflow
python tests/test_docker_clickhouse.py      # Docker интеграция
```
