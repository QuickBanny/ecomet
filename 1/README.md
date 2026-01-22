# FastAPI PostgreSQL Application

Асинхронное FastAPI приложение с PostgreSQL и чистой архитектурой.

## 🚀 Быстрый старт

```bash
# 1. Запустить с Docker
docker-compose up --build

# 2. Приложение доступно на http://localhost:8000
```

## 💻 Локальный запуск

```bash
# 1. Установить зависимости
pip install -r requirements.txt

# 2. Настроить окружение
cp .env.example .env

# 3. Запустить приложение
python -m src.api.main
```

## 🔧 Конфигурация

Создать файл `.env`:

```bash
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=password
DB_NAME=postgres
```

## 🏗️ Архитектура

```
src/
├── api/          # FastAPI роуты и endpoints
├── database/     # Менеджеры баз данных
├── config/       # Конфигурация приложения
tests/            # Тесты
```

## 📡 API

- `GET /api/db_version` - версия PostgreSQL

## 🧪 Тестирование

```bash
pytest tests/ -v                    # Все тесты
pytest tests/test_api.py -v         # API тесты
pytest tests/test_database.py -v    # База данных
```
