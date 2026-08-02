"""
Unit tests for GitHub Client, Inspector, and Repository Models.
"""

import pytest
from unittest.mock import patch, MagicMock
import httpx

from github.client import GitHubClient
from github.inspector import RepositoryInspector
from models.project import FileInfo, RepositoryInfo


def test_parse_url_valid():
    """Test parsing valid GitHub URLs in various formats."""
    client = GitHubClient()

    owner, repo = client.parse_url("https://github.com/vercel/next.js")
    assert owner == "vercel"
    assert repo == "next.js"

    owner, repo = client.parse_url("https://github.com/octocat/Hello-World.git")
    assert owner == "octocat"
    assert repo == "Hello-World"

    owner, repo = client.parse_url("http://github.com/facebook/react/")
    assert owner == "facebook"
    assert repo == "react"

    owner, repo = client.parse_url("github.com/python/cpython")
    assert owner == "python"
    assert repo == "cpython"


def test_parse_url_invalid():
    """Test parsing invalid GitHub URLs raises ValueError."""
    client = GitHubClient()

    with pytest.raises(ValueError):
        client.parse_url("https://google.com")

    with pytest.raises(ValueError):
        client.parse_url("https://github.com/onlyowner")

    with pytest.raises(ValueError):
        client.parse_url("")


def test_important_file_detection():
    """Test identifying important files from a file list."""
    files = [
        FileInfo(path="README.md", type="file"),
        FileInfo(path="package.json", type="file"),
        FileInfo(path="src/index.js", type="file"),
        FileInfo(path="next.config.ts", type="file"),
        FileInfo(path=".env.example", type="file"),
        FileInfo(path="random_notes.txt", type="file"),
    ]

    important = RepositoryInspector.detect_important_files(files)
    assert "README.md" in important
    assert "package.json" in important
    assert "next.config.ts" in important
    assert ".env.example" in important
    assert "random_notes.txt" not in important


@patch("httpx.Client.get")
def test_get_repository_metadata_success(mock_get):
    """Test successful fetching and parsing of repository metadata."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "html_url": "https://github.com/octocat/Hello-World",
        "name": "Hello-World",
        "owner": {"login": "octocat"},
        "default_branch": "master",
        "description": "My first repository",
        "visibility": "public",
        "private": False,
    }
    mock_get.return_value = mock_response

    client = GitHubClient()
    metadata = client.get_repository_metadata("octocat", "Hello-World")

    assert metadata.owner == "octocat"
    assert metadata.name == "Hello-World"
    assert metadata.default_branch == "master"
    assert metadata.description == "My first repository"


@patch("httpx.Client.get")
def test_get_repository_tree_success(mock_get):
    """Test successful fetching and parsing of git repository tree."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "tree": [
            {"path": "README.md", "type": "blob", "size": 1024, "sha": "123"},
            {"path": "src", "type": "tree", "sha": "456"},
            {"path": "src/app.py", "type": "blob", "size": 2048, "sha": "789"},
            {"path": "requirements.txt", "type": "blob", "size": 50, "sha": "abc"},
        ]
    }
    mock_get.return_value = mock_response

    client = GitHubClient()
    tree = client.get_repository_tree("octocat", "Hello-World", "main")

    assert len(tree) == 4
    assert tree[0].path == "README.md"
    assert tree[0].type == "file"
    assert tree[1].path == "src"
    assert tree[1].type == "directory"


@patch("httpx.Client.get")
def test_get_repository_metadata_not_found(mock_get):
    """Test 404 response raises appropriate ValueError."""
    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_get.return_value = mock_response

    client = GitHubClient()
    with pytest.raises(ValueError, match="Repository not found or private"):
        client.get_repository_metadata("nonexistent", "repo")
