"""
Performance Benchmark Test Suite for Technology Detection Engine & GitHub Client Cache.
Verifies execution time, file inspection limits, API request counts, and RepositoryCache behavior.
"""

import pytest
import time
from models.project import FileInfo, RepositoryInfo, InspectionResult
from analyzer.technology import TechnologyAnalyzer, DetectionConfig
from github.cache import InMemoryRepositoryCache
from github.client import GitHubClient


def test_performance_limits_and_prioritization():
    """Test 1: Verifies file prioritization cap and execution time on synthetic 10,000 file monorepo."""
    config = DetectionConfig(MAX_FILES_INSPECTED=500, MAX_DIRECTORY_DEPTH=3)
    analyzer = TechnologyAnalyzer(config=config)

    # Generate synthetic 10,000 files
    files = [FileInfo(path="package.json", type="file")]
    files.append(FileInfo(path="next.config.ts", type="file"))
    files.append(FileInfo(path="tsconfig.json", type="file"))

    for i in range(9997):
        files.append(FileInfo(path=f"packages/pkg_{i}/src/deep/nested/file_{i}.ts", type="file"))

    inspection = InspectionResult(
        repository=RepositoryInfo(
            url="https://github.com/test/huge-monorepo",
            owner="test",
            name="huge-monorepo",
            default_branch="main",
        ),
        files=files,
        important_files=["package.json", "next.config.ts"],
    )

    result = analyzer.detect(inspection)

    # Assert file inspection cap
    assert result.files_inspected <= 500
    # Assert execution time is fast (< 50ms)
    assert result.execution_time_ms < 50.0
    # Primary tech accurately identified
    assert "Next.js" in result.frameworks
    assert "TypeScript" in result.languages


def test_repository_cache_interface():
    """Test 2: Verifies RepositoryCache prevents duplicate API calls."""
    cache = InMemoryRepositoryCache()
    client = GitHubClient(cache=cache)

    dummy_result = InspectionResult(
        repository=RepositoryInfo(
            url="https://github.com/test/cached-repo",
            owner="test",
            name="cached-repo",
            default_branch="main",
        )
    )

    url = "https://github.com/test/cached-repo"
    cache.set(url, dummy_result)

    # Initial requests count
    before = client.api_requests_count
    # Should fetch from cache without calling network
    retrieved = client.inspect_repository(url)

    assert retrieved.repository.name == "cached-repo"
    assert client.api_requests_count == before
