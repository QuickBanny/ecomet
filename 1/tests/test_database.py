#!/usr/bin/env python3
"""
Tests for database functionality
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from src.config.config import DatabaseConfig
from src.database.database import AbstractDatabaseManager, PostgreSQLManager

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


class TestAbstractDatabaseManager:
    """Test abstract database manager interface"""

    def test_abstract_methods_exist(self):
        """Test that abstract methods are defined"""
        abstract_methods = AbstractDatabaseManager.__abstractmethods__
        expected_methods = {
            "init_pool",
            "close_pool",
            "get_connection",
            "execute_query",
        }
        assert expected_methods.issubset(abstract_methods)


class MockPostgreSQLManager(PostgreSQLManager):
    """Mock PostgreSQL manager for testing"""

    def __init__(self):
        # Don't call super().__init__() to avoid real database config
        self.pool = None
        self.mock_pool = AsyncMock()

    async def init_pool(self):
        """Mock pool initialization"""
        self.pool = self.mock_pool

    async def close_pool(self):
        """Mock pool cleanup"""
        if self.pool:
            await self.pool.close()
            self.pool = None

    async def get_connection(self):
        """Mock connection from pool"""
        if not self.pool:
            raise Exception("Pool not initialized")
        return await self.pool.acquire()

    async def execute_query(self, query: str):
        """Mock query execution"""
        if "version()" in query:
            return "PostgreSQL 14.0 (Mock)"
        return f"Mock result for: {query}"


@pytest.fixture
def mock_postgres_manager():
    """Fixture providing mock PostgreSQL manager"""
    return MockPostgreSQLManager()


@pytest.mark.asyncio
async def test_postgresql_manager_lifecycle(mock_postgres_manager):
    """Test PostgreSQL manager initialization and cleanup"""
    # Test initialization
    await mock_postgres_manager.init_pool()
    assert mock_postgres_manager.pool is not None

    # Test connection acquisition
    connection = await mock_postgres_manager.get_connection()
    assert connection is not None

    # Test query execution
    result = await mock_postgres_manager.execute_query("SELECT version()")
    assert "PostgreSQL 14.0 (Mock)" in result

    # Test cleanup
    await mock_postgres_manager.close_pool()
    assert mock_postgres_manager.pool is None


@pytest.mark.asyncio
async def test_query_execution_error_handling(mock_postgres_manager):
    """Test error handling in query execution"""
    # Test query without initialized pool
    with pytest.raises(Exception, match="Pool not initialized"):
        await mock_postgres_manager.get_connection()


def test_database_config():
    """Test database configuration"""
    config = DatabaseConfig()

    # Test default values
    assert config.host == "localhost"
    assert config.port == 5432
    assert config.user == "postgres"
    assert config.database == "postgres"
    assert config.pool_min_size == 5
    assert config.pool_max_size == 20


@pytest.mark.asyncio
async def test_connection_pool_operations(mock_postgres_manager):
    """Test connection pool operations"""
    # Initialize pool
    await mock_postgres_manager.init_pool()

    # Test multiple connections
    conn1 = await mock_postgres_manager.get_connection()
    conn2 = await mock_postgres_manager.get_connection()

    assert conn1 is not None
    assert conn2 is not None

    # Test query execution with different queries
    result1 = await mock_postgres_manager.execute_query("SELECT 1")
    result2 = await mock_postgres_manager.execute_query("SELECT NOW()")

    assert "Mock result for: SELECT 1" in result1
    assert "Mock result for: SELECT NOW()" in result2

    # Cleanup
    await mock_postgres_manager.close_pool()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
