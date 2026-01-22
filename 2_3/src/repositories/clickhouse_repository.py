from __future__ import annotations

import json
import logging
from datetime import date, datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from aiochclient import ChClient
from config.config import ClickHouseConfig
from src.repositories.repository import AbstractRepository, RepositoryStats

if TYPE_CHECKING:
    from src.core.main import Repository

logger = logging.getLogger(__name__)


class ClickHouseRepository(AbstractRepository):
    """ClickHouse implementation of repository interface using aiochclient"""

    def __init__(self, config: ClickHouseConfig):
        self.config = config
        self._client: Optional[ChClient] = None

    @property
    def client(self) -> ChClient:
        """Lazy initialization of async ClickHouse client"""
        if self._client is None:
            # Build connection URL for aiochclient
            protocol = "https" if self.config.secure else "http"
            url = f"{protocol}://{self.config.host}:{self.config.port}"

            self._client = ChClient(
                url=url,
                user=self.config.username,
                password=self.config.password,
                database=self.config.database,
            )
        return self._client

    async def save_repositories_data(
        self, repositories: List["Repository"], scraping_date: date
    ) -> RepositoryStats:
        """Save repositories data to ClickHouse tables using aiochclient"""
        if not repositories:
            return RepositoryStats(0, 0, 0)

        try:
            # Prepare all data in a single pass for efficiency
            all_data = self._prepare_all_data(repositories, scraping_date)

            # Insert all data with error handling
            await self._insert_all_data(all_data)

            stats = RepositoryStats(
                repositories_saved=len(all_data["repositories"]),
                authors_commits_saved=len(all_data["commits"]),
                positions_saved=len(all_data["positions"]),
            )

            logger.info(
                f"ClickHouse (aiochclient): Saved {stats.repositories_saved} "
                f"repositories, {stats.authors_commits_saved} author commits, "
                f"{stats.positions_saved} positions"
            )

            return stats

        except Exception as e:
            logger.error(f"Failed to save data to ClickHouse: {e}")
            raise

    def _prepare_all_data(
        self, repositories: List["Repository"], scraping_date: date
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Prepare all data for insertion in a single pass"""
        repo_data = []
        positions_data = []
        commits_data = []
        current_time = datetime.now()

        for repo in repositories:
            # Repository data
            repo_data.append(
                {
                    "name": repo.name,
                    "owner": repo.owner,
                    "stars": repo.stars,
                    "watchers": repo.watchers,
                    "forks": repo.forks,
                    "language": repo.language,
                    "updated": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )

            # Position data
            positions_data.append(
                {
                    "date": scraping_date.strftime("%Y-%m-%d"),
                    "repo": repo.name,
                    "position": repo.position,
                }
            )

            # Commits data
            for author_commit in repo.authors_commits_num_today:
                commits_data.append(
                    {
                        "date": scraping_date.strftime("%Y-%m-%d"),
                        "repo": repo.name,
                        "author": author_commit.author,
                        "commits_num": author_commit.commits_num,
                    }
                )

        return {
            "repositories": repo_data,
            "positions": positions_data,
            "commits": commits_data,
        }

    async def _insert_all_data(self, all_data: Dict[str, List[Dict[str, Any]]]) -> None:
        """Insert all data with proper error handling"""
        try:
            # Insert repositories first (main data)
            if all_data["repositories"]:
                await self._insert_batch("repositories", all_data["repositories"])

            # Insert positions (depends on repositories)
            if all_data["positions"]:
                await self._insert_batch(
                    "repositories_positions", all_data["positions"]
                )

            # Insert commits (depends on repositories)
            if all_data["commits"]:
                await self._insert_batch(
                    "repositories_authors_commits", all_data["commits"]
                )

        except Exception as e:
            logger.error(f"Failed to insert data batch: {e}")
            # In a real implementation, you might want to implement rollback logic here
            raise

    async def _insert_batch(self, table: str, data: List[Dict[str, Any]]) -> None:
        """Insert data in batches using aiochclient with correct format"""
        if not data:
            return

        batch_size = self.config.batch_size
        for i in range(0, len(data), batch_size):
            batch = data[i : i + batch_size]

            # Convert to JSONEachRow format for aiochclient
            json_data = "\n".join(json.dumps(row) for row in batch)

            # Use correct aiochclient INSERT format
            await self.client.execute(
                f"INSERT INTO {table} FORMAT JSONEachRow", json_data
            )

    async def get_repository_by_name(
        self, name: str, owner: str
    ) -> Optional["Repository"]:
        """Get repository by name and owner from ClickHouse using substitutions"""
        try:
            # Use ClickHouse substitutions - the safest approach
            query = """
            SELECT name, owner, stars, watchers, forks, language
            FROM repositories
            WHERE name = {name:String} AND owner = {owner:String}
            ORDER BY updated DESC
            LIMIT 1
            """

            # aiochclient supports ClickHouse substitutions via keyword arguments
            result = await self.client.execute(query, name=name, owner=owner)

            if result and len(result) > 0:
                row = result[0]
                # Import Repository here to avoid circular import
                from src.core.main import Repository

                return Repository(
                    name=row[0],
                    owner=row[1],
                    position=0,  # Not stored in this query
                    stars=row[2],
                    watchers=row[3],
                    forks=row[4],
                    language=row[5],
                    authors_commits_num_today=[],  # Would need separate query
                )

            return None

        except Exception as e:
            logger.error(
                f"Failed to get repository {owner}/{name} from ClickHouse: {e}"
            )
            return None

    async def get_top_repositories_by_stars(
        self, limit: int = 100
    ) -> List["Repository"]:
        """Get top repositories by stars from ClickHouse using substitutions"""
        try:
            # Validate limit parameter
            if not isinstance(limit, int) or limit <= 0:
                limit = 100

            # Use ClickHouse substitutions for safe parameterization
            query = """
            SELECT name, owner, stars, watchers, forks, language
            FROM repositories
            ORDER BY stars DESC
            LIMIT {limit:UInt32}
            """

            # Pass limit as substitution parameter
            result = await self.client.execute(query, limit=limit)

            repositories = []
            if result:
                # Import Repository here to avoid circular import
                from src.core.main import Repository

                for i, row in enumerate(result, 1):
                    repo = Repository(
                        name=row[0],
                        owner=row[1],
                        position=i,
                        stars=row[2],
                        watchers=row[3],
                        forks=row[4],
                        language=row[5],
                        authors_commits_num_today=[],  # Would need separate query
                    )
                    repositories.append(repo)

            return repositories

        except Exception as e:
            logger.error(f"Failed to get top repositories from ClickHouse: {e}")
            return []

    async def close(self) -> None:
        """Close ClickHouse client connection"""
        if self._client:
            await self._client.close()
            self._client = None
            logger.info("ClickHouse repository connection closed")

    async def health_check(self) -> bool:
        """Check ClickHouse connection health using substitutions"""
        try:
            # Use substitution even for simple health check
            query = "SELECT {check_value:UInt8}"
            result = await self.client.execute(query, check_value=1)
            return len(result) == 1 and result[0][0] == 1
        except Exception as e:
            logger.error(f"ClickHouse health check failed: {e}")
            return False

    async def get_repositories_by_language(
        self, language: str, limit: int = 50
    ) -> List["Repository"]:
        """Get repositories by programming language using substitutions"""
        try:
            if not isinstance(limit, int) or limit <= 0:
                limit = 50

            query = """
            SELECT name, owner, stars, watchers, forks, language
            FROM repositories
            WHERE language = {language:String}
            ORDER BY stars DESC
            LIMIT {limit:UInt32}
            """

            result = await self.client.execute(query, language=language, limit=limit)

            repositories = []
            if result:
                # Import Repository here to avoid circular import
                from src.core.main import Repository

                for i, row in enumerate(result, 1):
                    repo = Repository(
                        name=row[0],
                        owner=row[1],
                        position=i,
                        stars=row[2],
                        watchers=row[3],
                        forks=row[4],
                        language=row[5],
                        authors_commits_num_today=[],
                    )
                    repositories.append(repo)

            return repositories

        except Exception as e:
            logger.error(f"Failed to get repositories by language {language}: {e}")
            return []

    async def get_repositories_by_date_range(
        self, start_date: date, end_date: date
    ) -> List["Repository"]:
        """Get repositories updated within date range using substitutions"""
        try:
            query = """
            SELECT DISTINCT r.name, r.owner, r.stars, r.watchers, r.forks, r.language
            FROM repositories r
            JOIN repositories_positions rp ON r.name = rp.repo
            WHERE rp.date >= {start_date:Date} AND rp.date <= {end_date:Date}
            ORDER BY r.stars DESC
            LIMIT 1000
            """

            result = await self.client.execute(
                query,
                start_date=start_date.strftime("%Y-%m-%d"),
                end_date=end_date.strftime("%Y-%m-%d"),
            )

            repositories = []
            if result:
                # Import Repository here to avoid circular import
                from src.core.main import Repository

                for i, row in enumerate(result, 1):
                    repo = Repository(
                        name=row[0],
                        owner=row[1],
                        position=i,
                        stars=row[2],
                        watchers=row[3],
                        forks=row[4],
                        language=row[5],
                        authors_commits_num_today=[],
                    )
                    repositories.append(repo)

            return repositories

        except Exception as e:
            logger.error(f"Failed to get repositories by date range: {e}")
            return []
