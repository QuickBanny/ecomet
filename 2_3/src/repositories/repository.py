from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from src.core.main import Repository


@dataclass
class RepositoryStats:
    """Statistics about saved data"""

    repositories_saved: int
    authors_commits_saved: int
    positions_saved: int


class AbstractRepository(ABC):
    """Abstract repository interface for database-agnostic storage"""

    @abstractmethod
    async def save_repositories_data(
        self, repositories: List["Repository"], scraping_date: date
    ) -> RepositoryStats:
        """Save complete repositories data to storage"""
        pass

    @abstractmethod
    async def get_repository_by_name(
        self, name: str, owner: str
    ) -> Optional["Repository"]:
        """Get repository by name and owner"""
        pass

    @abstractmethod
    async def get_top_repositories_by_stars(
        self, limit: int = 100
    ) -> List["Repository"]:
        """Get top repositories by stars count"""
        pass

    @abstractmethod
    async def close(self) -> None:
        """Close repository connection"""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if repository is healthy and accessible"""
        pass


class MockRepository(AbstractRepository):
    """Mock repository for testing"""

    def __init__(self):
        self.repositories_data: List["Repository"] = []
        self.save_calls = []
        self.closed = False

    async def save_repositories_data(
        self, repositories: List["Repository"], scraping_date: date
    ) -> RepositoryStats:
        """Mock save repositories data"""
        self.repositories_data.extend(repositories)

        # Count statistics
        authors_commits_count = sum(
            len(repo.authors_commits_num_today) for repo in repositories
        )

        stats = RepositoryStats(
            repositories_saved=len(repositories),
            authors_commits_saved=authors_commits_count,
            positions_saved=len(repositories),
        )

        self.save_calls.append(
            {
                "date": scraping_date,
                "stats": stats,
                "repositories_count": len(repositories),
            }
        )

        return stats

    async def get_repository_by_name(
        self, name: str, owner: str
    ) -> Optional["Repository"]:
        """Mock get repository by name"""
        for repo in self.repositories_data:
            if repo.name == name and repo.owner == owner:
                return repo
        return None

    async def get_top_repositories_by_stars(
        self, limit: int = 100
    ) -> List["Repository"]:
        """Mock get top repositories"""
        sorted_repos = sorted(
            self.repositories_data, key=lambda r: r.stars, reverse=True
        )
        return sorted_repos[:limit]

    async def close(self) -> None:
        """Mock close"""
        self.closed = True

    async def health_check(self) -> bool:
        """Mock health check"""
        return not self.closed
