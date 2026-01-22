# FastAPI Projects Collection

Коллекция FastAPI проектов с различными архитектурными подходами и технологиями.

## 📁 Структура проектов

```
FastAPIProject1/
├── 1/           # FastAPI + PostgreSQL
├── 2_3/         # GitHub Scrapper + ClickHouse  
├── 4/           # ClickHouse SQL тесты
└── setup-precommit.sh  # Настройка pre-commit для всех проектов
```

## 🚀 Проекты

### **1/ - FastAPI PostgreSQL Application**
- Асинхронное FastAPI приложение с PostgreSQL
- Repository pattern и Dependency Injection
- Docker интеграция
- Полный набор тестов

### **2_3/ - GitHub Repositories Scrapper**
- Асинхронный скраппер GitHub репозиториев
- ClickHouse для хранения данных
- Database-agnostic архитектура
- aiochclient для нативных async операций

### **4/ - ClickHouse Phrases Test**
- Тестирование SQL запросов ClickHouse
- Анализ кумулятивных данных по часам
- Docker ClickHouse интеграция

## 🔧 Pre-commit хуки

Настроены для всех проектов:

```bash
# Установка для всех проектов
./setup-precommit.sh

# Ручной запуск
pre-commit run --all-files
```

### Настроенные хуки:
- ✅ **Black** - форматирование кода
- ✅ **isort** - сортировка импортов  
- ✅ **flake8** - линтинг
- ✅ **mypy** - проверка типов
- ✅ **bandit** - проверка безопасности
- ✅ **hadolint** - линтинг Dockerfile
- ✅ **sqlfluff** - форматирование SQL (проект 4)

## 🧪 Тестирование

Каждый проект содержит полный набор тестов:

```bash
# Проект 1
cd 1 && pytest tests/ -v

# Проект 2_3  
cd 2_3 && python tests/quick_test.py

# Проект 4
cd 4 && ./test-phrases-query.sh
```

## 🐳 Docker

Все проекты поддерживают Docker:

```bash
# Проект 1
cd 1 && docker-compose up --build

# Проект 2_3
cd 2_3 && docker-compose up -d clickhouse

# Проект 4
cd 4 && docker-compose up -d clickhouse
```

## 🎯 Технологии

- **FastAPI** - современный async веб-фреймворк
- **PostgreSQL** - реляционная база данных
- **ClickHouse** - колоночная OLAP база данных
- **Docker** - контейнеризация
- **pytest** - тестирование
- **pre-commit** - качество кода
