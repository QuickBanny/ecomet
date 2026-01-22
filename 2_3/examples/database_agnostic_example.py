#!/usr/bin/env python3
"""
Example demonstrating database-agnostic repository pattern
Shows how to easily switch between ClickHouse, PostgreSQL, and Mock implementations
"""

import asyncio
import logging

from config.config import ScrapperConfig
from src.core.main import GithubReposScrapper
from src.http_clients.http_client import MockHttpClient
from src.repositories.repository_factory import DatabaseType, RepositoryFactory

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def demo_database_switching():
    """Demonstrate switching between different database implementations"""

    # Create mock HTTP responses for consistent testing
    mock_responses = {
        "search/repositories": {
            "items": [
                {
                    "name": "awesome-repo",
                    "owner": {"login": "github"},
                    "stargazers_count": 10000,
                    "watchers_count": 5000,
                    "forks_count": 2000,
                    "language": "Python",
                },
                {
                    "name": "cool-project",
                    "owner": {"login": "microsoft"},
                    "stargazers_count": 8000,
                    "watchers_count": 4000,
                    "forks_count": 1500,
                    "language": "JavaScript",
                },
            ]
        },
        "repos/github/awesome-repo/commits": [
            {"commit": {"author": {"name": "Alice"}}},
            {"commit": {"author": {"name": "Bob"}}},
            {"commit": {"author": {"name": "Alice"}}},
        ],
        "repos/microsoft/cool-project/commits": [
            {"commit": {"author": {"name": "Charlie"}}}
        ],
    }

    mock_http_client = MockHttpClient(mock_responses)
    config = ScrapperConfig(access_token="test_token")

    logger.info("=== Database-Agnostic Repository Demo ===")

    # Demo 1: Mock Database
    logger.info("\n1. Using Mock Database")
    mock_repo = RepositoryFactory.create_repository(DatabaseType.MOCK)

    async with GithubReposScrapper(
        http_client=mock_http_client, repository=mock_repo, config=config
    ) as scrapper:
        repositories = await scrapper.get_repositories(limit=2)
        stats = await scrapper.save_repositories(repositories)

        logger.info(
            f"Mock DB - Saved: {stats.repositories_saved} repos, "
            f"{stats.authors_commits_saved} commits, {stats.positions_saved} positions"
        )

        # Verify data was saved to mock
        assert len(mock_repo.repositories_data) == 2
        logger.info("✅ Mock database test passed")

    # Demo 2: ClickHouse Database (if available)
    logger.info("\n2. Using ClickHouse Database")
    try:
        clickhouse_repo = RepositoryFactory.create_repository(
            DatabaseType.CLICKHOUSE, config
        )

        # Test health check
        is_healthy = await clickhouse_repo.health_check()
        if is_healthy:
            async with GithubReposScrapper(
                http_client=mock_http_client, repository=clickhouse_repo, config=config
            ) as scrapper:
                repositories = await scrapper.get_repositories(limit=2)
                stats = await scrapper.save_repositories(repositories)

                logger.info(
                    f"ClickHouse - Saved: {stats.repositories_saved} repos, "
                    f"{stats.authors_commits_saved} commits, "
                    f"{stats.positions_saved} positions"
                )
                logger.info("✅ ClickHouse database test passed")
        else:
            logger.warning("⚠️ ClickHouse not available, skipping")

        await clickhouse_repo.close()

    except Exception as e:
        logger.warning(f"⚠️ ClickHouse test failed: {e}")

    # Demo 3: PostgreSQL Database (if available)
    logger.info("\n3. Using PostgreSQL Database")
    try:
        postgresql_repo = RepositoryFactory.create_repository(
            DatabaseType.POSTGRESQL, config
        )

        # Test health check
        is_healthy = await postgresql_repo.health_check()
        if is_healthy:
            async with GithubReposScrapper(
                http_client=mock_http_client, repository=postgresql_repo, config=config
            ) as scrapper:
                repositories = await scrapper.get_repositories(limit=2)
                stats = await scrapper.save_repositories(repositories)

                logger.info(
                    f"PostgreSQL - Saved: {stats.repositories_saved} repos, "
                    f"{stats.authors_commits_saved} commits, "
                    f"{stats.positions_saved} positions"
                )
                logger.info("✅ PostgreSQL database test passed")
        else:
            logger.warning("⚠️ PostgreSQL not available, skipping")

        await postgresql_repo.close()

    except Exception as e:
        logger.warning(f"⚠️ PostgreSQL test failed: {e}")


async def demo_factory_usage():
    """Demonstrate different ways to create repositories using factory"""

    logger.info("\n=== Repository Factory Demo ===")

    config = ScrapperConfig(access_token="test_token")

    # Method 1: Direct creation with enum
    logger.info("1. Direct creation with DatabaseType enum")
    repo1 = RepositoryFactory.create_repository(DatabaseType.MOCK)
    logger.info(f"Created: {type(repo1).__name__}")
    await repo1.close()

    # Method 2: Creation from config
    logger.info("2. Creation from configuration")
    repo2 = RepositoryFactory.create_from_config(config)
    logger.info(f"Created: {type(repo2).__name__}")
    await repo2.close()

    # Method 3: Creation from environment variable
    logger.info("3. Creation from environment variable")
    import os

    os.environ["DATABASE_TYPE"] = "mock"
    repo3 = RepositoryFactory.create_from_env_var()
    logger.info(f"Created: {type(repo3).__name__}")
    await repo3.close()


async def demo_same_code_different_databases():
    """Show how the same scrapper code works with different databases"""

    logger.info("\n=== Same Code, Different Databases Demo ===")

    mock_responses = {
        "search/repositories": {
            "items": [
                {
                    "name": "test-repo",
                    "owner": {"login": "testuser"},
                    "stargazers_count": 1000,
                    "watchers_count": 500,
                    "forks_count": 100,
                    "language": "Python",
                }
            ]
        },
        "repos/testuser/test-repo/commits": [
            {"commit": {"author": {"name": "Developer"}}}
        ],
    }

    mock_http_client = MockHttpClient(mock_responses)
    config = ScrapperConfig(access_token="test_token")

    # Function that works with any repository implementation
    async def scrape_and_save_with_any_db(repository_impl):
        async with GithubReposScrapper(
            http_client=mock_http_client, repository=repository_impl, config=config
        ) as scrapper:
            # Same code works with any database!
            repositories = await scrapper.get_repositories(limit=1)
            stats = await scrapper.save_repositories(repositories)

            logger.info(f"  Database: {type(repository_impl).__name__}")
            logger.info(
                f"  Saved: {stats.repositories_saved} repos, "
                f"{stats.authors_commits_saved} commits"
            )

            return stats

    # Test with different databases
    databases = [
        ("Mock", RepositoryFactory.create_repository(DatabaseType.MOCK)),
        # Add more databases here as they become available
    ]

    for db_name, repo in databases:
        logger.info(f"\nTesting with {db_name} database:")
        try:
            await scrape_and_save_with_any_db(repo)
            logger.info(f"✅ {db_name} test successful")
        except Exception as e:
            logger.error(f"❌ {db_name} test failed: {e}")
        finally:
            await repo.close()


async def demo_configuration_switching():
    """Show how to switch databases via configuration"""

    logger.info("\n=== Configuration-Based Database Switching Demo ===")

    import os

    # Test different database types via environment variable
    database_types = ["mock", "clickhouse", "postgresql"]

    for db_type in database_types:
        logger.info(f"\nTesting DATABASE_TYPE={db_type}")

        # Set environment variable
        os.environ["DATABASE_TYPE"] = db_type

        try:
            # Factory automatically picks the right implementation
            repository = RepositoryFactory.create_from_env_var()

            # Test health check
            is_healthy = await repository.health_check()
            logger.info(f"  Repository: {type(repository).__name__}")
            logger.info(f"  Health: {'✅ Healthy' if is_healthy else '⚠️ Unhealthy'}")

            await repository.close()

        except Exception as e:
            logger.warning(f"  ⚠️ Failed to create {db_type} repository: {e}")


async def main():
    """Run all demos"""
    try:
        await demo_database_switching()
        await demo_factory_usage()
        await demo_same_code_different_databases()
        await demo_configuration_switching()

        logger.info("\n🎉 All database-agnostic demos completed successfully!")

    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
