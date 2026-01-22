import logging
from abc import ABC, abstractmethod

import asyncpg
from fastapi import HTTPException
from src.config.config import db_config

# Configure logging
logger = logging.getLogger(__name__)


class AbstractDatabaseManager(ABC):
    """Abstract base class for database managers"""

    @abstractmethod
    async def init_pool(self):
        """Initialize database connection pool"""
        pass

    @abstractmethod
    async def close_pool(self):
        """Close database connection pool"""
        pass

    @abstractmethod
    async def get_connection(self):
        """Get connection from pool"""
        pass

    @abstractmethod
    async def release_connection(self, connection):
        """Release connection back to pool"""
        pass

    @abstractmethod
    async def execute_query(self, query: str, *args):
        """Execute a query and return result"""
        pass


class PostgreSQLManager(AbstractDatabaseManager):
    """PostgreSQL database connection pool manager"""

    def __init__(self):
        self.pool: asyncpg.Pool = None

    async def init_pool(self):
        """Initialize PostgreSQL connection pool"""
        try:
            self.pool = await asyncpg.create_pool(
                host=db_config.host,
                port=db_config.port,
                user=db_config.user,
                password=db_config.password,
                database=db_config.database,
                min_size=db_config.pool_min_size,
                max_size=db_config.pool_max_size,
                timeout=db_config.pool_timeout,
                command_timeout=db_config.command_timeout,
            )
            logger.info("PostgreSQL connection pool initialized")
        except Exception as e:
            logger.error(f"Failed to initialize PostgreSQL pool: {e}")
            raise

    async def close_pool(self):
        """Close PostgreSQL connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("PostgreSQL connection pool closed")

    async def get_connection(self) -> asyncpg.Connection:
        """Get connection from PostgreSQL pool"""
        if not self.pool:
            logger.error("PostgreSQL pool not initialized")
            raise HTTPException(status_code=500, detail="Database service unavailable")

        try:
            return await self.pool.acquire()
        except Exception as e:
            logger.error(f"Failed to acquire PostgreSQL connection: {e}")
            raise HTTPException(status_code=500, detail="Database service unavailable")

    async def release_connection(self, connection: asyncpg.Connection):
        """Release connection back to PostgreSQL pool"""
        if self.pool and connection:
            await self.pool.release(connection)

    async def execute_query(self, query: str, *args):
        """Execute a query on PostgreSQL and return result"""
        connection = None
        try:
            connection = await self.get_connection()
            result = await connection.fetchval(query, *args)
            return result
        finally:
            if connection:
                await self.release_connection(connection)


class MockDatabaseManager(AbstractDatabaseManager):
    """Mock database manager for testing"""

    def __init__(self):
        self.initialized = False

    async def init_pool(self):
        """Mock initialization"""
        self.initialized = True
        logger.info("Mock database initialized")

    async def close_pool(self):
        """Mock close"""
        self.initialized = False
        logger.info("Mock database closed")

    async def get_connection(self):
        """Mock connection"""
        if not self.initialized:
            raise HTTPException(status_code=500, detail="Database service unavailable")
        return "mock_connection"

    async def release_connection(self, connection):
        """Mock release"""
        pass

    async def execute_query(self, query: str, *args):
        """Mock query execution"""
        if "version()" in query:
            return "PostgreSQL 15.0 (Mock Version)"
        return "mock_result"
