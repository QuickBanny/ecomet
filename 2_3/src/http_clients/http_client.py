import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

import aiohttp
from aiohttp import ClientError, ClientResponseError, ClientSession
from config.config import ScrapperConfig

logger = logging.getLogger(__name__)


class AbstractHttpClient(ABC):
    """Abstract HTTP client for testability"""

    @abstractmethod
    async def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """Make GET request to endpoint"""
        pass

    @abstractmethod
    async def close(self):
        """Close client session"""
        pass


class GitHubHttpClient(AbstractHttpClient):
    """Production HTTP client for GitHub API"""

    def __init__(self, config: ScrapperConfig):
        self.config = config
        self._session: Optional[ClientSession] = None
        self._semaphore = asyncio.Semaphore(config.max_concurrent_requests)
        self._last_request_time = 0.0

        if not config.access_token:
            raise ValueError("GitHub access token is required")

    @property
    def session(self) -> ClientSession:
        """Lazy initialization of session"""
        if self._session is None:
            headers = {
                "Accept": self.config.accept_header,
                "Authorization": f"Bearer {self.config.access_token}",
                "User-Agent": self.config.user_agent,
            }
            timeout = aiohttp.ClientTimeout(total=self.config.timeout)
            self._session = ClientSession(headers=headers, timeout=timeout)
        return self._session

    async def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """Make GET request with rate limiting and retries"""
        async with self._semaphore:  # MCR limiting
            await self._rate_limit()

            for attempt in range(self.config.retries + 1):
                try:
                    url = f"{self.config.github_api_base_url}/{endpoint}"
                    async with self.session.get(url, params=params) as response:
                        # Handle rate limiting
                        if (
                            response.status == 403
                            and "rate limit"
                            in response.headers.get("X-RateLimit-Remaining", "")
                        ):
                            reset_time = int(
                                response.headers.get("X-RateLimit-Reset", 0)
                            )
                            wait_time = max(
                                0, reset_time - asyncio.get_event_loop().time()
                            )
                            logger.warning(
                                f"Rate limit hit, waiting {wait_time} seconds"
                            )
                            await asyncio.sleep(wait_time)
                            continue

                        # Handle other HTTP errors
                        if response.status == 404:
                            logger.debug(f"Resource not found: {endpoint}")
                            return None

                        response.raise_for_status()
                        return await response.json()

                except ClientResponseError as e:
                    logger.warning(
                        f"HTTP error {e.status} on attempt {attempt + 1} for {endpoint}"
                    )
                    if attempt == self.config.retries:
                        raise

                except ClientError as e:
                    logger.warning(
                        f"Network error on attempt {attempt + 1} for {endpoint}: {e}"
                    )
                    if attempt == self.config.retries:
                        raise

                # Exponential backoff
                if attempt < self.config.retries:
                    wait_time = 2**attempt
                    await asyncio.sleep(wait_time)

            raise Exception(f"Failed after {self.config.retries + 1} attempts")

    async def _rate_limit(self):
        """Implement simple rate limiting"""
        current_time = asyncio.get_event_loop().time()
        time_since_last = current_time - self._last_request_time
        min_interval = 1.0 / self.config.requests_per_second

        if time_since_last < min_interval:
            wait_time = min_interval - time_since_last
            await asyncio.sleep(wait_time)

        self._last_request_time = asyncio.get_event_loop().time()

    async def close(self):
        """Close the session"""
        if self._session:
            await self._session.close()


class MockHttpClient(AbstractHttpClient):
    """Mock HTTP client for testing"""

    def __init__(self, responses: Optional[Dict[str, Any]] = None):
        self.responses = responses or {}
        self.requests_made = []
        self.closed = False

    async def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """Mock GET request"""
        self.requests_made.append({"endpoint": endpoint, "params": params})

        # Return predefined response if available
        if endpoint in self.responses:
            return self.responses[endpoint]

        # Default mock responses
        if endpoint == "search/repositories":
            return {
                "items": [
                    {
                        "name": "test-repo",
                        "owner": {"login": "test-owner"},
                        "stargazers_count": 1000,
                        "watchers_count": 500,
                        "forks_count": 100,
                        "language": "Python",
                    }
                ]
            }

        if "commits" in endpoint:
            return [{"commit": {"author": {"name": "Test Author"}}}]

        return {}

    async def close(self):
        """Mock close"""
        self.closed = True
