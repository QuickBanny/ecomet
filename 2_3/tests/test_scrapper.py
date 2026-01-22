import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from config.config import ScrapperConfig
from src.core.main import GithubReposScrapper
from src.http_clients.http_client import MockHttpClient

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestGithubReposScrapper:
    """Test suite demonstrating improved testability"""

    @pytest.fixture
    def test_config(self):
        """Test configuration with custom values"""
        return ScrapperConfig(
            access_token="test_token",
            max_concurrent_requests=5,
            requests_per_second=10.0,
            batch_size=2,
            default_limit=5,
            commits_lookback_days=1,
        )

    @pytest.fixture
    def mock_responses(self):
        """Mock HTTP responses for testing"""
        return {
            "search/repositories": {
                "items": [
                    {
                        "name": "test-repo-1",
                        "owner": {"login": "owner1"},
                        "stargazers_count": 1000,
                        "watchers_count": 500,
                        "forks_count": 100,
                        "language": "Python",
                    },
                    {
                        "name": "test-repo-2",
                        "owner": {"login": "owner2"},
                        "stargazers_count": 800,
                        "watchers_count": 400,
                        "forks_count": 80,
                        "language": "JavaScript",
                    },
                ]
            },
            "repos/owner1/test-repo-1/commits": [
                {"commit": {"author": {"name": "Alice"}}},
                {"commit": {"author": {"name": "Bob"}}},
                {"commit": {"author": {"name": "Alice"}}},
            ],
            "repos/owner2/test-repo-2/commits": [
                {"commit": {"author": {"name": "Charlie"}}}
            ],
        }

    @pytest.fixture
    def mock_client(self, mock_responses):
        """Mock HTTP client with predefined responses"""
        return MockHttpClient(mock_responses)

    @pytest.fixture
    def scrapper(self, mock_client, test_config):
        """Scrapper instance with mocked dependencies"""
        return GithubReposScrapper(http_client=mock_client, config=test_config)

    @pytest.mark.asyncio
    async def test_get_repositories_basic(self, scrapper, mock_client):
        """Test basic repository fetching functionality"""
        repositories = await scrapper.get_repositories(limit=2)

        # Verify results
        assert len(repositories) == 2

        # Check first repository
        repo1 = repositories[0]
        assert repo1.name == "test-repo-1"
        assert repo1.owner == "owner1"
        assert repo1.position == 1
        assert repo1.stars == 1000
        assert repo1.language == "Python"

        # Check commit statistics
        assert len(repo1.authors_commits_num_today) == 2
        alice_commits = next(
            c for c in repo1.authors_commits_num_today if c.author == "Alice"
        )
        assert alice_commits.commits_num == 2

        # Verify HTTP requests were made
        assert len(mock_client.requests_made) == 3  # 1 search + 2 commits

    @pytest.mark.asyncio
    async def test_get_repositories_with_batching(self, scrapper, mock_client):
        """Test that batching works correctly"""
        repositories = await scrapper.get_repositories(limit=2, batch_size=1)

        # Should still get 2 repositories but processed in batches
        assert len(repositories) == 2
        assert len(mock_client.requests_made) == 3

    @pytest.mark.asyncio
    async def test_configuration_usage(self, test_config):
        """Test that configuration is properly used"""
        mock_client = MockHttpClient()
        scrapper = GithubReposScrapper(http_client=mock_client, config=test_config)

        # Test default values from config
        await scrapper.get_repositories()  # Should use config.default_limit

        # Verify search request used config default
        search_request = mock_client.requests_made[0]
        assert search_request["params"]["per_page"] == test_config.default_limit

    @pytest.mark.asyncio
    async def test_error_handling(self, test_config):
        """Test error handling with failing HTTP client"""
        failing_client = AsyncMock(spec=MockHttpClient)
        failing_client.get.side_effect = Exception("Network error")

        scrapper = GithubReposScrapper(http_client=failing_client, config=test_config)

        # Should handle errors gracefully
        with pytest.raises(Exception):
            await scrapper.get_repositories()

    @pytest.mark.asyncio
    async def test_context_manager(self, mock_client, test_config):
        """Test context manager functionality"""
        async with GithubReposScrapper(
            http_client=mock_client, config=test_config
        ) as scrapper:
            repositories = await scrapper.get_repositories(limit=1)
            assert len(repositories) >= 0

        # Verify client was closed
        assert mock_client.closed

    @pytest.mark.asyncio
    async def test_empty_commits(self, test_config):
        """Test handling of repositories with no commits"""
        mock_responses = {
            "search/repositories": {
                "items": [
                    {
                        "name": "empty-repo",
                        "owner": {"login": "owner"},
                        "stargazers_count": 10,
                        "watchers_count": 5,
                        "forks_count": 1,
                        "language": "Python",
                    }
                ]
            },
            "repos/owner/empty-repo/commits": [],
        }

        mock_client = MockHttpClient(mock_responses)
        scrapper = GithubReposScrapper(http_client=mock_client, config=test_config)

        repositories = await scrapper.get_repositories(limit=1)

        assert len(repositories) == 1
        assert len(repositories[0].authors_commits_num_today) == 0


class TestScrapperConfig:
    """Test configuration validation and creation"""

    def test_config_validation_positive_values(self):
        """Test that config validates positive values"""
        with pytest.raises(
            ValueError, match="max_concurrent_requests must be positive"
        ):
            ScrapperConfig(max_concurrent_requests=0)

        with pytest.raises(ValueError, match="requests_per_second must be positive"):
            ScrapperConfig(requests_per_second=-1)

    def test_config_from_env(self, monkeypatch):
        """Test configuration creation from environment variables"""
        monkeypatch.setenv("GITHUB_ACCESS_TOKEN", "test_token")
        monkeypatch.setenv("GITHUB_MAX_CONCURRENT_REQUESTS", "15")
        monkeypatch.setenv("GITHUB_BATCH_SIZE", "25")

        config = ScrapperConfig.from_env()

        assert config.access_token == "test_token"
        assert config.max_concurrent_requests == 15
        assert config.batch_size == 25


# Example usage and integration test
async def example_usage():
    """Example of how to use the improved scrapper"""

    # Production usage
    config = ScrapperConfig.from_env()
    async with GithubReposScrapper(config=config) as scrapper:
        repositories = await scrapper.get_repositories(limit=10)
        print(f"Found {len(repositories)} repositories")

    # Testing usage
    mock_client = MockHttpClient()
    test_config = ScrapperConfig(access_token="test")

    async with GithubReposScrapper(
        http_client=mock_client, config=test_config
    ) as scrapper:
        repositories = await scrapper.get_repositories(limit=5)
        print(f"Mock test returned {len(repositories)} repositories")


if __name__ == "__main__":
    asyncio.run(example_usage())
