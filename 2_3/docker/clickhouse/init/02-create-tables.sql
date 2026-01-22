-- Create tables for GitHub repositories scrapper
USE test;

-- Repositories table
CREATE TABLE IF NOT EXISTS repositories
(
    name String,
    owner String,
    stars Int32,
    watchers Int32,
    forks Int32,
    language String,
    updated DateTime
) ENGINE = ReplacingMergeTree(updated)
ORDER BY (name, owner);

-- Repository positions table
CREATE TABLE IF NOT EXISTS repositories_positions
(
    date Date,
    repo String,
    position UInt32
) ENGINE = ReplacingMergeTreeORDER BY (date, repo);

-- Repository authors commits table
CREATE TABLE IF NOT EXISTS repositories_authors_commits
(
    date Date,
    repo String,
    author String,
    commits_num Int32
) ENGINE = ReplacingMergeTreeORDER BY (date, repo, author);

-- Create indexes for better query performance
-- Note: ClickHouse automatically creates indexes based on ORDER BY
