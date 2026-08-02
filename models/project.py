"""
Data models for AI Sandbox GitHub Runner.
Defines typed representation for repository metadata, file trees, inspection results,
and technology detection results.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class FileInfo:
    """
    Represents metadata for a single file or directory in a repository.
    """
    path: str
    type: str  # "file" (blob) or "directory" (tree)
    size: Optional[int] = None
    sha: Optional[str] = None


@dataclass
class RepositoryInfo:
    """
    Metadata extracted from GitHub REST API for a repository.
    """
    url: str
    owner: str
    name: str
    default_branch: str
    description: Optional[str] = ""
    visibility: Optional[str] = "public"
    is_private: bool = False


@dataclass
class InspectionResult:
    """
    Structured output of repository inspection containing metadata, file listing,
    key directories, and identified important files.
    """
    repository: RepositoryInfo
    files: List[FileInfo] = field(default_factory=list)
    directories: List[str] = field(default_factory=list)
    important_files: List[str] = field(default_factory=list)


@dataclass
class TechnologyResult:
    """
    Structured output of technology detection for a repository.
    Categorizes detected primary technologies for standard MCP reporting and stores
    secondary/auxiliary technologies internally for sandbox environment configuration.
    """
    repository: str
    languages: List[str] = field(default_factory=list)
    runtimes: List[str] = field(default_factory=list)
    package_managers: List[str] = field(default_factory=list)
    frameworks: List[str] = field(default_factory=list)
    containers: List[str] = field(default_factory=list)
    configurations: List[str] = field(default_factory=list)
    # Secondary technologies discovered in examples, docs, websites, benchmarks, tests, etc.
    secondary_technologies: List[str] = field(default_factory=list)
    # Internal confidence evidence scores for all evaluated technologies
    scores: Dict[str, float] = field(default_factory=dict)
    # Performance & diagnostic metrics (kept internal by default)
    execution_time_ms: float = 0.0
    files_inspected: int = 0
    api_requests_made: int = 0


@dataclass
class ProjectInfo:
    """
    Represents metadata and classification details for a GitHub repository.
    Extensible for future stages.
    """
    repo_url: str
    name: str = ""
    technologies: List[str] = field(default_factory=list)
    project_type: Optional[str] = None
    env_vars: Dict[str, str] = field(default_factory=dict)
