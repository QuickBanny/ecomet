import asyncio
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

from config.config import ScrapperConfig
from src.http_clients.http_client import AbstractHttpClient, GitHubHttpClient
from src.repositories.repository import AbstractRepository
from src.repositories.repository_factory import RepositoryFactory


@dataclass
class RepositoryAuthorCommitsNum:
    author: str
    commits_num: int


@dataclass
class Repository:
    name: str
    owner: str
    position: int
    stars: int
    watchers: int
    forks: int
    language: str
    authors_commits_num_today: list[RepositoryAuthorCommitsNum]


class GithubReposScrapper:
    def __init__(
        self,
        http_client: Optional[AbstractHttpClient] = None,
        repository: Optional[AbstractRepository] = None,
        config: Optional[ScrapperConfig] = None,
    ):
        self.config = config or ScrapperConfig.from_env()
        self.http_client = http_client or GitHubHttpClient(self.config)
        self.repository = repository or RepositoryFactory.create_from_config(
            self.config
        )

    async def _make_request(
        self, endpoint: str, params: dict[str, Any] | None = None
    ) -> Any:
        """Make HTTP request using injected client"""
        return await self.http_client.get(endpoint, params)

    async def _get_top_repositories(self, limit: int = 100) -> list[dict[str, Any]]:
        """GitHub REST API: Search repositories endpoint"""
        data = await self._make_request(
            endpoint="search/repositories",
            params={
                "q": "stars:>1",
                "sort": "stars",
                "order": "desc",
                "per_page": limit,
            },
        )
        return data.get("items", []) if data else []

    async def _get_repository_commits(
        self, owner: str, repo: str
    ) -> list[dict[str, Any]]:
        """GitHub REST API: List commits endpoint"""
        # Get commits from the configured lookback period
        since = (
            datetime.now(timezone.utc)
            - timedelta(days=self.config.commits_lookback_days)
        ).isoformat()

        try:
            data = await self._make_request(
                endpoint=f"repos/{owner}/{repo}/commits",
                params={"since": since, "per_page": 100},
            )
            return data if isinstance(data, list) else []
        except Exception:
            # Return empty list if repository is not accessible or has errors
            return []

    async def get_repositories(
        self, limit: Optional[int] = None, batch_size: Optional[int] = None
    ) -> list[Repository]:
        """Get top repositories with commit statistics for today - OPTIMIZED VERSION"""
        # Use config defaults if not provided
        limit = limit or self.config.default_limit
        batch_size = batch_size or self.config.batch_size

        # Get top repositories
        repo_data = await self._get_top_repositories(limit)

        # Process repositories in batches for better resource management
        repositories = []

        for batch_start in range(0, len(repo_data), batch_size):
            batch_end = min(batch_start + batch_size, len(repo_data))
            batch_repos = repo_data[batch_start:batch_end]

            # Create actual asyncio tasks for parallel execution
            commit_tasks = []
            for repo in batch_repos:
                owner = repo["owner"]["login"]
                name = repo["name"]
                # Create actual asyncio task, not just coroutine
                task = asyncio.create_task(self._get_repository_commits(owner, name))
                commit_tasks.append((repo, task))

            # Wait for all tasks in batch to complete concurrently
            batch_results = []
            for repo, task in commit_tasks:
                try:
                    commits = await task
                    batch_results.append((repo, commits))
                except Exception:
                    # Log error but continue processing
                    batch_results.append((repo, []))

            # Process batch results
            for i, (repo, commits) in enumerate(batch_results):
                # Count commits by author for today
                author_commits = defaultdict(int)
                for commit in commits:
                    try:
                        author = commit["commit"]["author"]["name"]
                        author_commits[author] += 1
                    except (KeyError, TypeError):
                        # Skip malformed commit data
                        continue

                # Create RepositoryAuthorCommitsNum objects
                authors_commits_num_today = [
                    RepositoryAuthorCommitsNum(author=author, commits_num=count)
                    for author, count in author_commits.items()
                ]

                # Create Repository object
                repository = Repository(
                    name=repo["name"],
                    owner=repo["owner"]["login"],
                    position=batch_start + i + 1,
                    stars=repo["stargazers_count"],
                    watchers=repo["watchers_count"],
                    forks=repo["forks_count"],
                    language=repo.get("language", "Unknown"),
                    authors_commits_num_today=authors_commits_num_today,
                )

                repositories.append(repository)

        return repositories

    async def save_repositories(
        self, repositories: list[Repository], scraping_date: Optional[date] = None
    ) -> None:
        """Save repositories data to configured database"""
        if not repositories:
            return

        scraping_date = scraping_date or date.today()
        stats = await self.repository.save_repositories_data(
            repositories, scraping_date
        )
        return stats

    async def close(self):
        """Close HTTP client and repository connection"""
        await self.http_client.close()
        await self.repository.close()

    async def __aenter__(self):
        """Context manager entry"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        await self.close()
