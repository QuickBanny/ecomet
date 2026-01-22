import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class ClickHouseConfig:
    """Configuration for ClickHouse database"""

    host: str = "localhost"
    port: int = 8123
    database: str = "test"
    username: str = "default"
    password: str = ""
    secure: bool = False

    # Batch processing settings
    batch_size: int = 1000
    max_memory_usage: int = 1024 * 1024 * 100  # 100MB

    def __post_init__(self):
        """Validate ClickHouse configuration"""
        if self.port <= 0:
            raise ValueError("port must be positive")
        if self.batch_size <= 0:
            raise ValueError("batch_size must be positive")
        if self.max_memory_usage <= 0:
            raise ValueError("max_memory_usage must be positive")

    @classmethod
    def from_env(cls) -> "ClickHouseConfig":
        """Create ClickHouse configuration from environment variables"""
        return cls(
            host=os.getenv("CLICKHOUSE_HOST", "localhost"),
            port=int(os.getenv("CLICKHOUSE_PORT", "8123")),
            database=os.getenv("CLICKHOUSE_DATABASE", "test"),
            username=os.getenv("CLICKHOUSE_USERNAME", "default"),
            password=os.getenv("CLICKHOUSE_PASSWORD", ""),
            secure=os.getenv("CLICKHOUSE_SECURE", "false").lower() == "true",
            batch_size=int(os.getenv("CLICKHOUSE_BATCH_SIZE", "1000")),
            max_memory_usage=int(
                os.getenv("CLICKHOUSE_MAX_MEMORY_USAGE", str(1024 * 1024 * 100))
            ),
        )


@dataclass
class ScrapperConfig:
    """Configuration for GitHub repositories scrapper"""

    # API Configuration
    github_api_base_url: str = "https://api.github.com"
    access_token: Optional[str] = None

    # Rate Limiting
    max_concurrent_requests: int = 10
    requests_per_second: float = 30.0

    # Request Configuration
    timeout: float = 30.0
    retries: int = 3

    # Processing Configuration
    batch_size: int = 20
    default_limit: int = 100
    commits_lookback_days: int = 1

    # HTTP Configuration
    user_agent: str = "GitHub-Repos-Scrapper/1.0"
    accept_header: str = "application/vnd.github.v3+json"

    # ClickHouse Configuration
    clickhouse: ClickHouseConfig = None

    def __post_init__(self):
        """Validate configuration values"""
        if self.max_concurrent_requests <= 0:
            raise ValueError("max_concurrent_requests must be positive")
        if self.requests_per_second <= 0:
            raise ValueError("requests_per_second must be positive")
        if self.timeout <= 0:
            raise ValueError("timeout must be positive")
        if self.retries < 0:
            raise ValueError("retries must be non-negative")
        if self.batch_size <= 0:
            raise ValueError("batch_size must be positive")
        if self.commits_lookback_days <= 0:
            raise ValueError("commits_lookback_days must be positive")

    @classmethod
    def from_env(cls) -> "ScrapperConfig":
        """Create configuration from environment variables"""
        return cls(
            github_api_base_url=os.getenv(
                "GITHUB_API_BASE_URL", "https://api.github.com"
            ),
            access_token=os.getenv("GITHUB_ACCESS_TOKEN"),
            max_concurrent_requests=int(
                os.getenv("GITHUB_MAX_CONCURRENT_REQUESTS", "10")
            ),
            requests_per_second=float(os.getenv("GITHUB_REQUESTS_PER_SECOND", "30.0")),
            timeout=float(os.getenv("GITHUB_TIMEOUT", "30.0")),
            retries=int(os.getenv("GITHUB_RETRIES", "3")),
            batch_size=int(os.getenv("GITHUB_BATCH_SIZE", "20")),
            default_limit=int(os.getenv("GITHUB_DEFAULT_LIMIT", "100")),
            commits_lookback_days=int(os.getenv("GITHUB_COMMITS_LOOKBACK_DAYS", "1")),
            user_agent=os.getenv("GITHUB_USER_AGENT", "GitHub-Repos-Scrapper/1.0"),
            accept_header=os.getenv(
                "GITHUB_ACCEPT_HEADER", "application/vnd.github.v3+json"
            ),
            clickhouse=ClickHouseConfig.from_env(),
        )


# Global configuration instance
config = ScrapperConfig.from_env()
