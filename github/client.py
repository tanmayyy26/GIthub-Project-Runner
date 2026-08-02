"""
GitHub API Client.
Handles GitHub repository URL parsing, REST API metadata retrieval, and Git Trees API inspection using httpx.
Integrates with RepositoryCache interface and tracks API request counts.
"""

import os
import re
from typing import Tuple, List, Optional
import httpx

from models.project import RepositoryInfo, FileInfo, InspectionResult
from github.inspector import RepositoryInspector
from github.cache import RepositoryCache, InMemoryRepositoryCache


class GitHubClient:
    """
    Client for interacting with GitHub REST API to inspect public repositories.
    Supports optional GITHUB_TOKEN authentication via environment variable and caching.
    """

    GITHUB_API_BASE = "https://api.github.com"
    _default_cache: RepositoryCache = InMemoryRepositoryCache()

    def __init__(self, token: Optional[str] = None, cache: Optional[RepositoryCache] = None):
        """
        Initializes GitHubClient.

        Args:
            token: Optional GitHub personal access token. If omitted, checks GITHUB_TOKEN env var.
            cache: Optional RepositoryCache implementation. Defaults to InMemoryRepositoryCache.
        """
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.cache = cache or self._default_cache
        self.api_requests_count: int = 0
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "AI-Sandbox-GitHub-Runner",
        }
        if self.token:
            self.headers["Authorization"] = f"Bearer {self.token}"

    @staticmethod
    def parse_url(url: str) -> Tuple[str, str]:
        """
        Parses a GitHub repository URL to extract (owner, repository_name).
        """
        if not url or not isinstance(url, str):
            raise ValueError("GitHub URL must be a non-empty string.")

        clean_url = url.strip()

        pattern = r"^(?:https?://)?(?:www\.)?github\.com/([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+?)(?:\.git)?(?:[/#?].*)?$"
        match = re.match(pattern, clean_url)

        if not match:
            raise ValueError(f"Invalid GitHub repository URL: '{url}'. Expected format: 'https://github.com/owner/repository'")

        owner, repo = match.groups()
        if not owner or not repo:
            raise ValueError(f"Could not parse owner and repository from URL: '{url}'")

        return owner, repo

    def get_repository_metadata(self, owner: str, repo: str) -> RepositoryInfo:
        """
        Fetches repository metadata from GitHub REST API.
        """
        api_url = f"{self.GITHUB_API_BASE}/repos/{owner}/{repo}"

        try:
            self.api_requests_count += 1
            with httpx.Client(headers=self.headers, timeout=10.0) as client:
                response = client.get(api_url)
        except httpx.RequestError as e:
            raise RuntimeError(f"Network error while reaching GitHub API: {type(e).__name__}") from e

        if response.status_code == 404:
            raise ValueError(f"Repository not found or private: '{owner}/{repo}'. Please check repository visibility and URL.")
        elif response.status_code == 403:
            raise RuntimeError("GitHub API rate limit exceeded or access forbidden. Please try again later or provide a GITHUB_TOKEN.")
        elif response.status_code != 200:
            raise RuntimeError(f"GitHub API returned error (HTTP {response.status_code}): {response.text}")

        try:
            data = response.json()
        except Exception as e:
            raise RuntimeError("Invalid JSON response received from GitHub API.") from e

        return RepositoryInfo(
            url=data.get("html_url", f"https://github.com/{owner}/{repo}"),
            owner=data.get("owner", {}).get("login", owner),
            name=data.get("name", repo),
            default_branch=data.get("default_branch", "main"),
            description=data.get("description") or "No description provided.",
            visibility=data.get("visibility", "public"),
            is_private=data.get("private", False),
        )

    def get_repository_tree(self, owner: str, repo: str, branch: str = "main") -> List[FileInfo]:
        """
        Fetches full file tree of the repository using GitHub Git Trees API.
        """
        api_url = f"{self.GITHUB_API_BASE}/repos/{owner}/{repo}/git/trees/{branch}?recursive=1"

        try:
            self.api_requests_count += 1
            with httpx.Client(headers=self.headers, timeout=15.0) as client:
                response = client.get(api_url)
        except httpx.RequestError as e:
            raise RuntimeError(f"Network error fetching repository tree: {type(e).__name__}") from e

        if response.status_code != 200:
            return self._fallback_get_contents(owner, repo)

        try:
            data = response.json()
        except Exception as e:
            raise RuntimeError("Invalid JSON tree response received from GitHub API.") from e

        tree_items = data.get("tree", [])
        files: List[FileInfo] = []

        for item in tree_items:
            item_type = "directory" if item.get("type") == "tree" else "file"
            files.append(
                FileInfo(
                    path=item.get("path", ""),
                    type=item_type,
                    size=item.get("size"),
                    sha=item.get("sha"),
                )
            )

        return files

    def _fallback_get_contents(self, owner: str, repo: str) -> List[FileInfo]:
        """
        Fallback method using Contents API if Git Trees API is unavailable.
        """
        api_url = f"{self.GITHUB_API_BASE}/repos/{owner}/{repo}/contents"

        try:
            self.api_requests_count += 1
            with httpx.Client(headers=self.headers, timeout=10.0) as client:
                response = client.get(api_url)
                if response.status_code == 200:
                    items = response.json()
                    return [
                        FileInfo(
                            path=item.get("name", ""),
                            type="directory" if item.get("type") == "dir" else "file",
                            size=item.get("size"),
                            sha=item.get("sha"),
                        )
                        for item in items
                    ]
        except Exception:
            pass
        return []

    def inspect_repository(self, repo_url: str) -> InspectionResult:
        """
        Full repository inspection workflow with caching.

        Args:
            repo_url: Public GitHub repository URL.

        Returns:
            InspectionResult: Complete inspection output.
        """
        # Check cache first
        cached_result = self.cache.get(repo_url)
        if cached_result:
            return cached_result

        owner, repo = self.parse_url(repo_url)
        metadata = self.get_repository_metadata(owner, repo)
        files = self.get_repository_tree(owner, repo, metadata.default_branch)

        important_files = RepositoryInspector.detect_important_files(files)
        _, directories = RepositoryInspector.extract_structure(files)

        result = InspectionResult(
            repository=metadata,
            files=files,
            directories=directories,
            important_files=important_files,
        )

        # Store in cache
        self.cache.set(repo_url, result)
        return result
