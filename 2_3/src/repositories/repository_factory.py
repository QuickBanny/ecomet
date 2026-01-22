from enum import Enum
from typing import Optional

from config.config import ScrapperConfig
from src.repositories.clickhouse_repository import ClickHouseRepository
from src.repositories.repository import AbstractRepository, MockRepository


class DatabaseType(Enum):
    """Supported database types"""

    CLICKHOUSE = "clickhouse"
    MOCK = "mock"


class RepositoryFactory:
    """Factory for creating repository instances based on configuration"""

    @staticmethod
    def create_repository(
        db_type: DatabaseType, config: Optional[ScrapperConfig] = None
    ) -> AbstractRepository:
        """Create repository instance based on database type"""

        if db_type == DatabaseType.CLICKHOUSE:
            if not config or not config.clickhouse:
                raise ValueError("ClickHouse configuration is required")
            return ClickHouseRepository(config.clickhouse)

        elif db_type == DatabaseType.MOCK:
            return MockRepository()

        else:
            raise ValueError(f"Unsupported database type: {db_type}")

    @staticmethod
    def create_from_config(config: ScrapperConfig) -> AbstractRepository:
        """Create repository from configuration settings"""
        # You can add a database_type field to ScrapperConfig
        # For now, default to ClickHouse if clickhouse config exists
        if config.clickhouse:
            return RepositoryFactory.create_repository(DatabaseType.CLICKHOUSE, config)
        else:
            return RepositoryFactory.create_repository(DatabaseType.MOCK)

    @staticmethod
    def create_from_env_var(env_var_name: str = "DATABASE_TYPE") -> AbstractRepository:
        """Create repository from environment variable"""
        import os

        from config.config import ScrapperConfig

        db_type_str = os.getenv(env_var_name, "clickhouse").lower()

        try:
            db_type = DatabaseType(db_type_str)
        except ValueError:
            raise ValueError(f"Invalid database type in {env_var_name}: {db_type_str}")

        config = ScrapperConfig.from_env()
        return RepositoryFactory.create_repository(db_type, config)
