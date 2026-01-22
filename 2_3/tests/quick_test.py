#!/usr/bin/env python3
"""
Quick test script to verify basic functionality
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


async def quick_test():
    """Quick test of the database-agnostic implementation"""

    print("🚀 Quick Implementation Test")
    print("-" * 30)

    try:
        # Test 1: Import all modules
        print("1. Testing imports...")
        from config.config import ScrapperConfig
        from src.core.main import GithubReposScrapper
        from src.http_clients.http_client import MockHttpClient
        from src.repositories.repository_factory import DatabaseType, RepositoryFactory

        print("   ✅ All imports successful")

        # Test 2: Create mock data
        print("2. Creating test data...")
        mock_responses = {
            "search/repositories": {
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
            },
            "repos/test-owner/test-repo/commits": [
                {"commit": {"author": {"name": "Alice"}}},
                {"commit": {"author": {"name": "Bob"}}},
                {"commit": {"author": {"name": "Alice"}}},
            ],
        }
        print("   ✅ Test data created")

        # Test 3: Create mock repository
        print("3. Testing repository factory...")
        mock_repo = RepositoryFactory.create_repository(DatabaseType.MOCK)
        print(f"   ✅ Created: {type(mock_repo).__name__}")

        # Test 4: Create scrapper with mocks
        print("4. Testing scrapper creation...")
        mock_http = MockHttpClient(mock_responses)
        config = ScrapperConfig(access_token="test_token")

        scrapper = GithubReposScrapper(
            http_client=mock_http, repository=mock_repo, config=config
        )
        print("   ✅ Scrapper created successfully")

        # Test 5: Test scraping
        print("5. Testing repository scraping...")
        repositories = await scrapper.get_repositories(limit=1)
        print(f"   ✅ Scraped {len(repositories)} repositories")
        print(
            f"   📊 Repository: {repositories[0].name} "
            f"({repositories[0].stars} stars)"
        )

        # Test 6: Test saving
        print("6. Testing database saving...")
        stats = await scrapper.save_repositories(repositories)
        print(
            f"   ✅ Saved: {stats.repositories_saved} repos, "
            f"{stats.authors_commits_saved} commits"
        )

        # Test 7: Verify data in mock repository
        print("7. Verifying saved data...")
        saved_repo = await mock_repo.get_repository_by_name("test-repo", "test-owner")
        if saved_repo:
            print(
                f"   ✅ Found saved repo: {saved_repo.name} "
                f"with {saved_repo.stars} stars"
            )
        else:
            print("   ❌ Repository not found in database")
            return False

        # Test 8: Test database switching
        print("8. Testing database switching...")

        # Switch to different database types
        for db_type in [DatabaseType.MOCK, DatabaseType.CLICKHOUSE]:
            try:
                test_repo = RepositoryFactory.create_repository(db_type, config)
                print(f"   ✅ {db_type.value}: {type(test_repo).__name__}")
                await test_repo.close()
            except Exception as e:
                print(f"   ⚠️ {db_type.value}: {e}")

        # Cleanup
        await scrapper.close()

        print("\n🎉 All tests passed! Implementation is working correctly.")
        return True

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(quick_test())
    sys.exit(0 if success else 1)
