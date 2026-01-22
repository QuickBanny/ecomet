import os


class DatabaseConfig:
    """Database configuration settings"""

    def __init__(self):
        self.host: str = os.getenv("DB_HOST", "localhost")
        self.port: int = int(os.getenv("DB_PORT", "5432"))
        self.user: str = os.getenv("DB_USER", "postgres")
        self.password: str = os.getenv("DB_PASSWORD", "password")
        self.database: str = os.getenv("DB_NAME", "postgres")
        # Connection pool settings
        self.pool_min_size: int = int(os.getenv("DB_POOL_MIN_SIZE", "5"))
        self.pool_max_size: int = int(os.getenv("DB_POOL_MAX_SIZE", "20"))
        self.pool_timeout: float = float(os.getenv("DB_POOL_TIMEOUT", "30.0"))
        self.command_timeout: float = float(os.getenv("DB_COMMAND_TIMEOUT", "10.0"))


class ServerConfig:
    """Server configuration settings"""

    def __init__(self):
        self.host: str = os.getenv("HOST", "0.0.0.0")
        self.port: int = int(os.getenv("PORT", "8000"))


class AppConfig:
    """Application configuration"""

    def __init__(self):
        self.title: str = os.getenv("APP_TITLE", "e-Comet")
        self.debug: bool = os.getenv("DEBUG", "false").lower() == "true"


# Global configuration instances
db_config = DatabaseConfig()
server_config = ServerConfig()
app_config = AppConfig()
