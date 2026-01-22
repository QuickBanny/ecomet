#!/usr/bin/env python3
"""
Example usage of GitHub Repositories Scrapper with ClickHouse integration
"""

import asyncio
import logging

from config.config import ScrapperConfig
from src.core.main import GithubReposScrapper
from src.http_clients.http_client import MockHttpClient
from src.repositories.repository import MockRepository

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def example_production_usage():
    """Example of production usage with real GitHub API and ClickHouse"""
    logger.info("Starting production scraping example...")

    try:
        # Load configuration from environment
        config = ScrapperConfig.from_env()

        # Use context manager for automatic cleanup
        async with GithubReposScrapper(config=config) as scrapper:
            # Scrape repositories
            repositories = await scrapper.get_repositories(
                limit=50,  # Get top 50 repositories
                batch_size=10,  # Process in batches of 10
            )

            # Save to ClickHouse
            await scrapper.save_repositories(repositories)

            logger.info(
                f"Successfully scraped and saved {len(repositories)} repositories"
            )

            # Print some statistics
            total_commits = sum(
                len(repo.authors_commits_num_today) for repo in repositories
            )
            logger.info(f"Total unique authors with commits today: {total_commits}")

            # Show top 5 repositories
            for i, repo in enumerate(repositories[:5], 1):
                logger.info(
                    f"{i}. {repo.owner}/{repo.name} - {repo.stars} stars, "
                    f"{len(repo.authors_commits_num_today)} active authors today"
                )

    except Exception as e:
        logger.error(f"Production scraping failed: {e}")
        raise


async def example_testing_usage():
    """Example of testing usage with mock clients"""
    logger.info("Starting testing example with mocks...")

    # Create mock responses
    mock_http_responses = {
        "search/repositories": {
            "items": [
                {
                    "name": "awesome-project",
                    "owner": {"login": "github"},
                    "stargazers_count": 50000,
                    "watchers_count": 25000,
                    "forks_count": 10000,
                    "language": "Python",
                },
                {
                    "name": "cool-library",
                    "owner": {"login": "microsoft"},
                    "stargazers_count": 30000,
                    "watchers_count": 15000,
                    "forks_count": 5000,
                    "language": "JavaScript",
                },
            ]
        },
        "repos/github/awesome-project/commits": [
            {"commit": {"author": {"name": "Alice Developer"}}},
            {"commit": {"author": {"name": "Bob Coder"}}},
            {"commit": {"author": {"name": "Alice Developer"}}},  # Alice has 2 commits
        ],
        "repos/microsoft/cool-library/commits": [
            {"commit": {"author": {"name": "Charlie Engineer"}}}
        ],
    }

    # Create mock clients
    mock_http_client = MockHttpClient(mock_http_responses)
    mock_repository = MockRepository()

    # Create test configuration
    test_config = ScrapperConfig(
        access_token="test_token",
        max_concurrent_requests=5,
        batch_size=2,
        default_limit=10,
    )

    # Use scrapper with mock clients
    async with GithubReposScrapper(
        http_client=mock_http_client, repository=mock_repository, config=test_config
    ) as scrapper:
        # Scrape repositories
        repositories = await scrapper.get_repositories(limit=2)

        # Save to ClickHouse
        await scrapper.save_repositories(repositories)

        logger.info(f"Mock scraping completed: {len(repositories)} repositories")

        # Verify results
        assert len(repositories) == 2
        assert repositories[0].name == "awesome-project"
        assert repositories[0].stars == 50000
        assert len(repositories[0].authors_commits_num_today) == 2  # Alice and Bob

        # Check Alice has 2 commits
        alice_commits = next(
            c
            for c in repositories[0].authors_commits_num_today
            if c.author == "Alice Developer"
        )
        assert alice_commits.commits_num == 2

        # Verify mock repository received data
        assert len(mock_repository.repositories_data) == 2

        logger.info("All test assertions passed!")

        # Print mock repository data for verification
        logger.info("Mock Repository data:")
        logger.info(f"- Repositories: {len(mock_repository.repositories_data)}")
        logger.info(f"- Save calls: {len(mock_repository.save_calls)}")


async def example_memory_efficient_large_batch():
    """Example of processing large number of repositories with memory efficiency"""
    logger.info("Starting memory-efficient large batch example...")

    # Configuration optimized for large batches
    config = ScrapperConfig(
        access_token="test_token",
        max_concurrent_requests=20,  # Higher concurrency
        requests_per_second=50.0,  # Higher RPS
        batch_size=50,  # Larger batches
        default_limit=1000,  # Process 1000 repositories
    )

    mock_repository = MockRepository()

    # Create large mock dataset
    mock_items = []
    for i in range(100):  # Create 100 mock repositories
        mock_items.append(
            {
                "name": f"repo-{i}",
                "owner": {"login": f"owner-{i}"},
                "stargazers_count": 1000 - i,
                "watchers_count": 500 - i // 2,
                "forks_count": 100 - i // 10,
                "language": "Python" if i % 2 == 0 else "JavaScript",
            }
        )

    mock_responses = {"search/repositories": {"items": mock_items}}

    # Add commit responses for each repo
    for i in range(100):
        mock_responses[f"repos/owner-{i}/repo-{i}/commits"] = [
            {"commit": {"author": {"name": f"Author-{i}-1"}}},
            {"commit": {"author": {"name": f"Author-{i}-2"}}},
        ]

    mock_http_client = MockHttpClient(mock_responses)

    async with GithubReposScrapper(
        http_client=mock_http_client, repository=mock_repository, config=config
    ) as scrapper:
        # Scrape repositories in batches
        repositories = await scrapper.get_repositories(
            limit=100, batch_size=25  # Process in batches of 25
        )

        # Save to repository
        await scrapper.save_repositories(repositories)

        logger.info(
            f"Large batch processing completed: {len(repositories)} repositories"
        )
        logger.info(
            f"Memory usage simulation - Repository batches: "
            f"{len(mock_repository.save_calls)}"
        )

        # Verify efficient batching
        assert len(repositories) == 100
        assert len(mock_repository.repositories_data) == 100

        logger.info("Large batch processing test passed!")


async def main():
    """Main function to run all examples"""
    logger.info("=== GitHub Repositories Scrapper Examples ===")

    try:
        # Run testing example (always works with mocks)
        await example_testing_usage()
        logger.info("✅ Testing example completed successfully")

        # Run memory efficiency example
        await example_memory_efficient_large_batch()
        logger.info("✅ Memory efficiency example completed successfully")

        # Uncomment to run production example
        # (requires real GitHub token and ClickHouse)
        # await example_production_usage()
        # logger.info("✅ Production example completed successfully")

    except Exception as e:
        logger.error(f"❌ Example failed: {e}")
        raise

    logger.info("=== All examples completed ===")


if __name__ == "__main__":
    asyncio.run(main())
