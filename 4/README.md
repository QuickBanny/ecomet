# ClickHouse Phrases Views Test

Тест SQL-запроса для получения просмотров по поисковым запросам по часам из кумулятивных данных.

## 📁 Структура

```
4/
├── docker/
│   └── clickhouse/
│       ├── init/
│       │   ├── 01-create-table.sql      # Создание таблицы phrases_views
│       │   ├── 02-insert-test-data.sql  # Вставка тестовых данных
│       │   └── 03-test-query.sql        # Основной тестовый запрос
│       └── config/
│           └── custom.xml               # Конфигурация ClickHouse
├── docker-compose.yml                   # Docker Compose для ClickHouse
├── test-phrases-query.sh               # Скрипт автоматического тестирования
└── README.md                           # Этот файл
```

## 🚀 Быстрый запуск

### 1. Запустить ClickHouse с тестовыми данными

```bash
cd 4
docker-compose up -d clickhouse
```

### 2. Запустить автоматический тест

```bash
./test-phrases-query.sh
```

## 📊 Описание задачи

**Задача**: Получить просмотры по поисковым запросам по часам за день из таблицы с кумулятивными данными.

**Входные данные**: Таблица `phrases_views` с кумулятивными просмотрами

```sql
CREATE TABLE phrases_views
(
    dt          DateTime,
    campaign_id Int32,
    phrase      String,
    views       Int32  -- Кумулятивные просмотры
)
```

**Ожидаемый результат**:

```
phrase    views_by_hour
платье   [(12, 1), (13, 4), (14, 6), (15, 4)]
```

## 🔍 SQL-запрос

```sql
WITH hourly_data AS (
    SELECT
        phrase,
        toHour(dt) as hour,
        views,
        lagInFrame(views, 1, 0) OVER (
            PARTITION BY campaign_id, phrase
            ORDER BY dt
        ) as prev_views
    FROM phrases_views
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
ORDER BY phrase;
```

## 🧪 Тестовые данные

Данные для фразы "платье" с кампанией 1111111:

- 12:00 - views: 1 (прирост: 1)
- 13:00-13:50 - views: 1→5 (прирост: 4)
- 14:00-14:50 - views: 5→11 (прирост: 6)
- 15:00-15:50 - views: 11→15 (прирост: 4)

**Ожидаемый результат**: `[(12,1), (13,4), (14,6), (15,4)]`

## 🛠️ Ручное тестирование

### Запустить отдельные команды

```bash
# 1. Запуск ClickHouse
docker-compose up -d clickhouse

# 2. Проверка готовности
curl http://localhost:8123/ping

# 3. Проверка данных
curl -G "http://localhost:8123" --data-urlencode "query=SELECT COUNT(*) FROM test.phrases_views"

# 4. Выполнение основного запроса
curl -G "http://localhost:8123" --data-urlencode "query=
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
```

## 🔧 Остановка

```bash
docker-compose down
```

## 📝 Объяснение запроса

1. **CTE `hourly_data`**:
   - Извлекаем час из datetime
   - Используем `lagInFrame()` для получения предыдущего значения views
   - Фильтруем по campaign_id и дате

2. **CTE `hourly_views`**:
   - Вычисляем разность `views - prev_views` для получения просмотров за час
   - Группируем по фразе и часу

3. **Основной SELECT**:
   - Используем `groupArray()` для создания массива кортежей (час, просмотры)
   - Группируем по фразе
