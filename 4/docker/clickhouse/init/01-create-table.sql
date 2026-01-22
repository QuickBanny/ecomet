-- Create test database if it doesn't exist
CREATE DATABASE IF NOT EXISTS test;

-- Use test database
USE test;

-- Create phrases_views table for testing hourly views query
CREATE TABLE IF NOT EXISTS phrases_views
(
    dt          DateTime,
    campaign_id Int32 COMMENT 'Идентификатор рекламной кампании',
    phrase      String COMMENT 'Поисковой запрос',
    views       Int32 COMMENT 'Кумулятивное (суммарное) количество просмотров по поисковому запросу за всё время'
) ENGINE = ReplacingMergeTree
ORDER BY (dt, campaign_id, phrase);
