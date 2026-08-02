"""
Manual integration test script for inspect_repository and detect_technology MCP tools.
Includes performance metric logging (execution time, files inspected, API requests made).
"""

import sys
from server import health_check, inspect_repository, detect_technology


def run_manual_inspection():
    print("=" * 50)
    print("1. Testing Health Check Tool")
    print("=" * 50)
    print(health_check())
    print()

    print("=" * 50)
    print("2. Testing inspect_repository ('https://github.com/octocat/Hello-World')")
    print("=" * 50)
    print(inspect_repository("https://github.com/octocat/Hello-World"))
    print()

    print("=" * 50)
    print("3. Testing detect_technology with Performance Metrics across Verification Repositories")
    print("=" * 50)

    test_repos = [
        "https://github.com/vercel/next.js",
        "https://github.com/spring-projects/spring-boot",
        "https://github.com/fastapi/fastapi",
        "https://github.com/pallets/flask",
    ]

    for repo_url in test_repos:
        print(f"\n--- Technology Report & Performance Metrics for: {repo_url} ---")
        report = detect_technology(repo_url, debug=True)
        print(report)
        print("-" * 50)


if __name__ == "__main__":
    run_manual_inspection()
