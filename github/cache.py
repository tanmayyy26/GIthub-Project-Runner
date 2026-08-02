"""
Repository Cache Layer.
Provides an abstract RepositoryCache interface and InMemoryRepositoryCache implementation.
Allows caching repository inspection results to avoid duplicate GitHub API calls.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict
from models.project import InspectionResult


class RepositoryCache(ABC):
    """
    Abstract interface for repository inspection result caching.
    Can be backed by in-memory storage, Redis, SQLite, or disk cache in future stages.
    """

    @abstractmethod
    def get(self, repo_url: str) -> Optional[InspectionResult]:
        """
        Retrieves a cached InspectionResult for a repository URL.
        """
        pass

    @abstractmethod
    def set(self, repo_url: str, result: InspectionResult) -> None:
        """
        Stores an InspectionResult in the cache for a repository URL.
        """
        pass

    @abstractmethod
    def clear(self) -> None:
        """
        Clears the cache.
        """
        pass


class InMemoryRepositoryCache(RepositoryCache):
    """
    In-Memory implementation of RepositoryCache.
    """

    def __init__(self):
        self._cache: Dict[str, InspectionResult] = {}

    def get(self, repo_url: str) -> Optional[InspectionResult]:
        clean_url = repo_url.strip().lower()
        return self._cache.get(clean_url)

    def set(self, repo_url: str, result: InspectionResult) -> None:
        clean_url = repo_url.strip().lower()
        self._cache[clean_url] = result

    def clear(self) -> None:
        self._cache.clear()
