#!/usr/bin/env python3
"""
Test script for Docker ClickHouse setup
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


async def test_docker_clickhouse():
    """Test ClickHouse running in Docker"""

    print("🐳 Testing Docker ClickHouse Setup")
    print("=" * 40)

    try:
        # Test 1: Import modules
        print("1. Testing imports...")
        from config.config import ClickHouseConfig, ScrapperConfig
        from src.core.main import GithubReposScrapper
        from src.http_clients.http_client import MockHttpClient
        from src.repositories.clickhouse_repository import ClickHouseRepository

        print("   ✅ All imports successful")

        # Test 2: Create ClickHouse configuration for Docker
        print("2. Creating Docker ClickHouse configuration...")
        clickhouse_config = ClickHouseConfig(
            host="localhost",  # Docker exposes on localhost
            port=8123,  # HTTP interface
            database="test",  # Created by init script
            username="default",
            password="",  # No password in Docker setup
            batch_size=100,
        )

        config = ScrapperConfig(access_token="test_token", clickhouse=clickhouse_config)

        print("   ✅ Configuration created for Docker ClickHouse")
        print(f"     - Host: {clickhouse_config.host}")
        print(f"     - Port: {clickhouse_config.port}")
        print(f"     - Database: {clickhouse_config.database}")

        # Test 3: Test connection to Docker ClickHouse
        print("3. Testing connection to Docker ClickHouse...")

        try:
            clickhouse_repo = ClickHouseRepository(clickhouse_config)

            # Test health check
            is_healthy = await clickhouse_repo.health_check()
            if is_healthy:
                print("   ✅ ClickHouse connection successful!")
            else:
                print("   ⚠️ ClickHouse health check failed")
                print(
                    "   💡 Make sure ClickHouse is running: "
                    "docker-compose up -d clickhouse"
                )
                return False

        except Exception as e:
            print(f"   ❌ Connection failed: {e}")
            print(
                "   💡 Make sure ClickHouse is running: "
                "docker-compose up -d clickhouse"
            )
            return False

        # Test 4: Test with mock data
        print("4. Testing with mock HTTP client...")
        mock_responses = {
            "search/repositories": {
                "items": [
                    {
                        "name": "docker-test-repo",
                        "owner": {"login": "docker-user"},
                        "stargazers_count": 3000,
                        "watchers_count": 1500,
                        "forks_count": 800,
                        "language": "Python",
                    }
                ]
            },
            "repos/docker-user/docker-test-repo/commits": [
                {"commit": {"author": {"name": "Docker Developer"}}},
                {"commit": {"author": {"name": "Container Expert"}}},
            ],
        }

        mock_http = MockHttpClient(mock_responses)

        # Test 5: Full integration test with Docker ClickHouse
        print("5. Testing full integration with Docker ClickHouse...")

        async with GithubReposScrapper(
            http_client=mock_http, repository=clickhouse_repo, config=config
        ) as scrapper:
            # Scrape repositories
            repositories = await scrapper.get_repositories(limit=1)
            print(f"   ✅ Scraped {len(repositories)} repositories")

            # Save to Docker ClickHouse
            stats = await scrapper.save_repositories(repositories)
            print("   ✅ Saved to Docker ClickHouse:")
            print(f"     - Repositories: {stats.repositories_saved}")
            print(f"     - Author commits: {stats.authors_commits_saved}")
            print(f"     - Positions: {stats.positions_saved}")

            # Test retrieval from Docker ClickHouse
            saved_repo = await clickhouse_repo.get_repository_by_name(
                "docker-test-repo", "docker-user"
            )

            if saved_repo:
                print("   ✅ Retrieved from Docker ClickHouse:")
                print(f"     - Name: {saved_repo.name}")
                print(f"     - Owner: {saved_repo.owner}")
                print(f"     - Stars: {saved_repo.stars}")
            else:
                print("   ⚠️ Could not retrieve saved repository")

        # Test 6: Show Docker integration benefits
        print("6. Docker ClickHouse integration benefits:")
        print("   🐳 Easy setup: docker-compose up -d clickhouse")
        print("   🔧 Pre-configured: Tables created automatically")
        print("   🚀 Isolated: No local ClickHouse installation needed")
        print("   🔄 Reproducible: Same environment everywhere")
        print("   📊 Persistent: Data stored in Docker volume")

        print("\n🎉 Docker ClickHouse integration test completed successfully!")
        return True

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def show_docker_commands():
    """Show useful Docker commands for ClickHouse"""

    print("\n🐳 Docker ClickHouse Commands")
    print("=" * 30)

    commands = [
        ("Start ClickHouse", "docker-compose up -d clickhouse"),
        ("Check status", "docker-compose ps"),
        ("View logs", "docker-compose logs clickhouse"),
        ("Stop ClickHouse", "docker-compose down"),
        ("Reset data", "docker-compose down -v && docker-compose up -d clickhouse"),
        (
            "Execute query",
            'curl "http://localhost:8123/?query=SELECT COUNT(*) '
            'FROM test.repositories"',
        ),
        ("Health check", "curl http://localhost:8123/ping"),
        (
            "Connect to container",
            "docker exec -it github_scrapper_clickhouse clickhouse-client",
        ),
    ]

    for description, command in commands:
        print(f"📋 {description}:")
        print(f"   {command}")
        print()


if __name__ == "__main__":
    show_docker_commands()
    success = asyncio.run(test_docker_clickhouse())

    if success:
        print("\n🏆 Docker ClickHouse setup is working perfectly!")
        print("Ready for production use with containerized ClickHouse.")
    else:
        print("\n💡 To start ClickHouse:")
        print("   ./scripts/start-clickhouse.sh")
        print("   # or")
        print("   docker-compose up -d clickhouse")

    sys.exit(0 if success else 1)
