#!/usr/bin/env python3
"""
Test script for reorganized folder structure
"""

import asyncio
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


async def test_reorganized_structure():
    """Test the reorganized folder structure"""

    print("🚀 Testing Reorganized Structure")
    print("=" * 40)

    try:
        # Test 1: Import all modules with new structure
        print("1. Testing imports with new structure...")

        from config.config import ScrapperConfig
        from src.core.main import GithubReposScrapper
        from src.http_clients.http_client import MockHttpClient
        from src.repositories.repository_factory import DatabaseType, RepositoryFactory

        print("   ✅ All imports successful")

        # Test 2: Create configuration
        print("2. Testing configuration creation...")
        config = ScrapperConfig(access_token="test_token")
        print(f"   ✅ Config created: {config.access_token}")

        # Test 3: Test factory pattern
        print("3. Testing repository factory...")
        mock_repo = RepositoryFactory.create_repository(DatabaseType.MOCK)
        print(f"   ✅ Factory created: {type(mock_repo).__name__}")

        # Test 4: Test scrapper creation
        print("4. Testing scrapper creation...")
        mock_http = MockHttpClient(
            {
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
                    {"commit": {"author": {"name": "Test Author"}}}
                ],
            }
        )

        scrapper = GithubReposScrapper(
            http_client=mock_http, repository=mock_repo, config=config
        )
        print("   ✅ Scrapper created successfully")

        # Test 5: Test full workflow
        print("5. Testing full workflow...")
        repositories = await scrapper.get_repositories(limit=1)
        stats = await scrapper.save_repositories(repositories)

        print(
            f"   ✅ Workflow completed: {len(repositories)} repos, "
            f"{stats.repositories_saved} saved"
        )

        # Test 6: Verify data
        print("6. Verifying saved data...")
        saved_repo = await mock_repo.get_repository_by_name("test-repo", "test-owner")
        if saved_repo:
            print(
                f"   ✅ Data verified: {saved_repo.name} with {saved_repo.stars} stars"
            )
        else:
            print("   ❌ Data verification failed")
            return False

        # Cleanup
        await scrapper.close()

        print("\n🎉 All tests passed! Reorganized structure is working correctly.")
        return True

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_folder_structure():
    """Test that all expected folders and files exist"""

    print("\n🔍 Testing folder structure...")

    # Get the project root directory (parent of tests folder)
    project_root = Path(__file__).parent.parent
    os.chdir(project_root)

    expected_structure = {
        "src/": ["__init__.py"],
        "src/core/": ["__init__.py", "main.py"],
        "src/repositories/": [
            "__init__.py",
            "repository.py",
            "clickhouse_repository.py",
            "repository_factory.py",
        ],
        "src/http_clients/": ["__init__.py", "http_client.py"],
        "config/": ["config.py"],
        "tests/": [
            "__init__.py",
            "quick_test.py",
            "test_scrapper.py",
            "test_docker_clickhouse.py",
            "test_reorganized_structure.py",
        ],
        "examples/": [
            "__init__.py",
            "database_agnostic_example.py",
            "example_usage.py",
        ],
    }

    missing_items = []

    for folder, files in expected_structure.items():
        folder_path = Path(folder)
        if not folder_path.exists():
            missing_items.append(f"Missing folder: {folder}")
            continue

        for file in files:
            file_path = folder_path / file
            if not file_path.exists():
                missing_items.append(f"Missing file: {folder}{file}")

    if missing_items:
        print("   ❌ Missing items:")
        for item in missing_items:
            print(f"     - {item}")
        return False
    else:
        print("   ✅ All expected folders and files exist")
        return True


def show_project_structure():
    """Display the current project structure"""

    print("\n📁 Current Project Structure:")
    print("=" * 40)

    def print_tree(path, prefix="", max_depth=3, current_depth=0):
        if current_depth >= max_depth:
            return

        items = sorted(path.iterdir(), key=lambda x: (x.is_file(), x.name))

        for i, item in enumerate(items):
            is_last = i == len(items) - 1
            current_prefix = "└── " if is_last else "├── "
            print(f"{prefix}{current_prefix}{item.name}")

            if (
                item.is_dir()
                and not item.name.startswith(".")
                and item.name != "__pycache__"
            ):
                next_prefix = prefix + ("    " if is_last else "│   ")
                print_tree(item, next_prefix, max_depth, current_depth + 1)

    print_tree(Path("."))


if __name__ == "__main__":
    print("🏗️ GitHub Repositories Scrapper - Reorganized Structure Test")
    print("=" * 60)

    # Show current structure
    show_project_structure()

    # Test folder structure
    structure_ok = test_folder_structure()

    if structure_ok:
        # Test functionality
        success = asyncio.run(test_reorganized_structure())
        sys.exit(0 if success else 1)
    else:
        print("\n❌ Folder structure test failed")
        sys.exit(1)
