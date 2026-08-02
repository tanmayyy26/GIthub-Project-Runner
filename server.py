"""
FastMCP Server for AI Sandbox GitHub Runner.
Exposes MCP tools for repository inspection, health checks, and technology detection.
"""

from typing import Dict, Any, List
from mcp.server.fastmcp import FastMCP

from github.client import GitHubClient
from analyzer.technology import TechnologyAnalyzer

# Initialize FastMCP Server
mcp = FastMCP("AI Sandbox GitHub Runner")
github_client = GitHubClient()
technology_analyzer = TechnologyAnalyzer()


@mcp.tool()
def health_check() -> str:
    """
    Verifies that the AI Sandbox MCP Server is running and healthy.
    """
    return "AI Sandbox MCP server is running."


@mcp.tool()
def inspect_repository(repo_url: str) -> str:
    """
    Inspects a public GitHub repository, retrieves metadata, constructs the file tree,
    and identifies key architectural files and directories.

    Args:
        repo_url: Full URL of the public GitHub repository (e.g. 'https://github.com/owner/repo')

    Returns:
        Formatted summary of repository metadata, structure, and important files.
    """
    try:
        inspection_result = github_client.inspect_repository(repo_url)

        repo = inspection_result.repository
        output = [
            f"Repository:\n{repo.owner}/{repo.name}\n",
            f"Default Branch:\n{repo.default_branch}\n",
            f"Description:\n{repo.description}\n",
            "Files:",
        ]

        # Top 15 files preview
        for f in inspection_result.files[:15]:
            output.append(f"- {f.path}")

        if len(inspection_result.files) > 15:
            output.append(f"... and {len(inspection_result.files) - 15} more files.")

        output.append("\nImportant Files:")
        for imp in inspection_result.important_files:
            output.append(f"- {imp}")

        return "\n".join(output)

    except ValueError as ve:
        return f"Input Error: {str(ve)}"
    except RuntimeError as re:
        return f"GitHub Inspection Error: {str(re)}"
    except Exception as e:
        return f"Unexpected Error: {type(e).__name__}: {str(e)}"


@mcp.tool()
def detect_technology(repo_url: str, debug: bool = False) -> str:
    """
    Detects the Primary Technologies of a GitHub repository using a deterministic
    weighted evidence system. Filters out secondary technologies (docs, examples, tests).

    Args:
        repo_url: Full URL of the public GitHub repository.
        debug: If True, includes internal execution metrics (time, files inspected, API requests).

    Returns:
        Structured report listing primary languages, runtimes, package managers, frameworks, containers, and configs.
    """
    try:
        req_before = github_client.api_requests_count
        inspection_result = github_client.inspect_repository(repo_url)
        req_made = github_client.api_requests_count - req_before

        tech_result = technology_analyzer.detect(inspection_result, api_requests_made=req_made)

        output = [
            f"--- Primary Technology Report for: {repo_url} ---",
            f"Repository:\n{tech_result.repository}\n",
            "Languages:",
            "\n".join(tech_result.languages) if tech_result.languages else "None detected",
            "\nRuntime:",
            "\n".join(tech_result.runtimes) if tech_result.runtimes else "None detected",
            "\nPackage Manager:",
            "\n".join(tech_result.package_managers) if tech_result.package_managers else "None detected",
            "\nFrameworks:",
            "\n".join(tech_result.frameworks) if tech_result.frameworks else "None detected",
            "\nContainer:",
            "\n".join(tech_result.containers) if tech_result.containers else "None detected",
            "\nConfiguration:",
            "\n".join(tech_result.configurations) if tech_result.configurations else "None detected",
        ]

        if debug:
            output.append("\n--- Internal Performance Metrics ---")
            output.append(f"Execution Time: {tech_result.execution_time_ms:.2f} ms")
            output.append(f"Files Inspected: {tech_result.files_inspected}")
            output.append(f"API Requests Made: {tech_result.api_requests_made}")

        output.append("-" * 50)
        return "\n".join(output)

    except ValueError as ve:
        return f"Input Error: {str(ve)}"
    except RuntimeError as re:
        return f"Technology Detection Error: {str(re)}"
    except Exception as e:
        return f"Unexpected Error: {type(e).__name__}: {str(e)}"


if __name__ == "__main__":
    mcp.run()
