#!/usr/bin/env python3
"""
Simple tests for FastAPI PostgreSQL application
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


class SimpleMockDatabaseManager(AbstractDatabaseManager):
    """Simple mock database manager for testing"""

    def __init__(self):
        self.pool_initialized = True  # Always initialized
        self.pool_closed = False

    async def init_pool(self):
        self.pool_initialized = True

    async def close_pool(self):
        self.pool_closed = True

    async def get_connection(self):
        return AsyncMock()

    async def release_connection(self, connection):
        pass

    async def execute_query(self, query: str):
        if "version()" in query:
            return "PostgreSQL 14.0 (Mock)"
        return "Mock result"


def test_app_creation():
    """Test app creation"""
    app = create_app()
    assert app is not None
    assert app.title == "e-Comet"


def test_db_version_endpoint():
    """Test database version endpoint with simple mock"""
    mock_db = SimpleMockDatabaseManager()

    with patch("src.api.main.postgres_db_manager", mock_db):
        app = create_app()
        client = TestClient(app)

        response = client.get("/api/db_version")
        assert response.status_code == 200
        data = response.json()
        assert "version" in data
        assert "PostgreSQL 14.0 (Mock)" in data["version"]


def test_health_check():
    """Test basic health check via db_version endpoint"""
    mock_db = SimpleMockDatabaseManager()

    with patch("src.api.main.postgres_db_manager", mock_db):
        app = create_app()
        client = TestClient(app)

        response = client.get("/api/db_version")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"


@pytest.mark.asyncio
async def test_database_manager_operations():
    """Test database manager operations"""
    mock_db = SimpleMockDatabaseManager()

    # Test initialization
    await mock_db.init_pool()
    assert mock_db.pool_initialized is True

    # Test query execution
    result = await mock_db.execute_query("SELECT version()")
    assert "PostgreSQL 14.0 (Mock)" in result

    # Test cleanup
    await mock_db.close_pool()
    assert mock_db.pool_closed is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
