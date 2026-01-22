#!/usr/bin/env python3
"""
Tests for FastAPI PostgreSQL application
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from src.api.main import create_app
from src.database.database import AbstractDatabaseManager

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


class MockDatabaseManager(AbstractDatabaseManager):
    """Mock database manager for testing"""

    def __init__(self):
        self.pool_initialized = False
        self.pool_closed = False

    async def init_pool(self):
        self.pool_initialized = True

    async def close_pool(self):
        self.pool_closed = True

    async def get_connection(self):
        return AsyncMock()

    async def release_connection(self, connection):
        """Release connection back to pool"""
        pass

    async def execute_query(self, query: str):
        if "version()" in query:
            return "PostgreSQL 14.0 (Mock)"
        return "Mock result"


@pytest.fixture
def mock_db_manager():
    """Fixture providing mock database manager"""
    return MockDatabaseManager()


@pytest.fixture
async def test_app(mock_db_manager):
    """Fixture providing test FastAPI app with mock database"""
    with patch("src.api.main.postgres_db_manager", mock_db_manager):
        # Initialize the mock database manager
        await mock_db_manager.init_pool()
        app = create_app()
        yield app
        # Cleanup
        await mock_db_manager.close_pool()


@pytest.fixture
def client(test_app):
    """Fixture providing test client"""
    return TestClient(test_app)


def test_db_version_endpoint(client):
    """Test database version endpoint"""
    response = client.get("/api/db_version")
    assert response.status_code == 200
    data = response.json()
    assert "version" in data
    assert "PostgreSQL 14.0 (Mock)" in data["version"]


def test_app_creation():
    """Test app creation"""
    app = create_app()
    assert app is not None
    assert app.title == "e-Comet"


@pytest.mark.asyncio
async def test_database_manager_lifecycle(mock_db_manager):
    """Test database manager initialization and cleanup"""
    # Test initialization
    await mock_db_manager.init_pool()
    assert mock_db_manager.pool_initialized is True

    # Test query execution
    result = await mock_db_manager.execute_query("SELECT version()")
    assert "PostgreSQL 14.0 (Mock)" in result

    # Test cleanup
    await mock_db_manager.close_pool()
    assert mock_db_manager.pool_closed is True


def test_health_check(client):
    """Test basic health check via db_version endpoint"""
    response = client.get("/api/db_version")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"


@pytest.mark.asyncio
async def test_error_handling():
    """Test error handling in database operations"""
    from fastapi import HTTPException
    from src.api.main import get_db_version

    # Mock database manager that raises exception
    error_db_manager = AsyncMock()
    error_db_manager.execute_query.side_effect = Exception("Database error")

    # Test that HTTPException is raised
    with pytest.raises(HTTPException) as exc_info:
        await get_db_version(error_db_manager)

    assert exc_info.value.status_code == 500
    assert "Internal server error" in str(exc_info.value.detail)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
