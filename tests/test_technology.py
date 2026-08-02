"""
Comprehensive unit test suite for Technology Detection Engine.
Tests cover single projects, monorepositories, documentation websites, nested examples,
multi-package-manager repositories, and framework isolation (FastAPI vs Flask).
"""

import pytest
from models.project import FileInfo, RepositoryInfo, InspectionResult
from analyzer.technology import TechnologyAnalyzer, DetectionConfig


@pytest.fixture
def analyzer():
    return TechnologyAnalyzer()


def make_inspection(repo_name: str, paths: list) -> InspectionResult:
    files = [FileInfo(path=p, type="file") for p in paths]
    return InspectionResult(
        repository=RepositoryInfo(
            url=f"https://github.com/test/{repo_name}",
            owner="test",
            name=repo_name,
            default_branch="main",
        ),
        files=files,
    )


def test_single_project_python(analyzer):
    """Test 1: Single-project Python repository."""
    paths = [
        "pyproject.toml",
        "requirements.txt",
        "src/app.py",
        "src/utils.py",
        "tests/test_app.py",
    ]
    result = analyzer.detect(make_inspection("my-python-app", paths))

    assert "Python" in result.languages
    assert "Python" in result.runtimes
    assert "pip" in result.package_managers


def test_large_monorepo_nextjs(analyzer):
    """Test 2: Large monorepository (vercel/next.js)."""
    paths = [
        "package.json",
        "pnpm-lock.yaml",
        "pnpm-workspace.yaml",
        "tsconfig.json",
        "next.config.ts",
        ".eslintrc.json",
        ".prettierrc",
        "tailwind.config.js",
        "packages/next/src/index.ts",
        "packages/next/src/client.tsx",
        "examples/with-fastapi/main.py",
        "examples/with-fastapi/requirements.txt",
        "examples/with-express/server.js",
        "benchmarks/turbo-cargo/Cargo.toml",
        "benchmarks/turbo-cargo/src/main.rs",
        "errors/c-binding/native.c",
        "examples/with-vite/vite.config.js",
    ]

    result = analyzer.detect(make_inspection("next.js", paths))

    # Primary technologies
    assert "TypeScript" in result.languages
    assert "JavaScript" in result.languages
    assert "Node.js" in result.runtimes
    assert "pnpm" in result.package_managers
    assert "Next.js" in result.frameworks
    assert "React" in result.frameworks
    assert "TypeScript" in result.configurations

    # Disallowed Primary false positives
    assert "Python" not in result.languages
    assert "Rust" not in result.languages
    assert "C" not in result.languages
    assert "Express" not in result.frameworks
    assert "Vite" not in result.frameworks

    # Secondary technologies preserved internally
    assert len(result.secondary_technologies) > 0


def test_repository_with_documentation_website(analyzer):
    """Test 3: Repository with a documentation website (spring-projects/spring-boot)."""
    paths = [
        "build.gradle",
        "settings.gradle",
        "spring-boot-project/spring-boot/pom.xml",
        "spring-boot-project/spring-boot/src/main/java/org/springframework/boot/SpringApplication.java",
        "website/package.json",
        "website/src/index.js",
        "website/src/App.jsx",
        "website/node_modules/express/index.js",
    ]

    result = analyzer.detect(make_inspection("spring-boot", paths))

    # Primary application technologies
    assert "Java" in result.languages
    assert "JVM" in result.runtimes
    assert "Gradle" in result.package_managers or "Maven" in result.package_managers
    assert "Spring Boot" in result.frameworks

    # Documentation website technologies must NOT be Primary
    assert "React" not in result.frameworks
    assert "Express" not in result.frameworks
    assert "JavaScript" not in result.languages


def test_fastapi_regression(analyzer):
    """Test 4: FastAPI repository regression test (fastapi/fastapi)."""
    paths = [
        "pyproject.toml",
        "requirements.txt",
        "uv.lock",
        "fastapi/applications.py",
        "fastapi/routing.py",
        "docs_src/first_steps/tutorial001.py",
        "docs_src/sql_databases/tutorial001_an_py310.py",
        "examples/frontend-react/package.json",
        "examples/frontend-react/vite.config.js",
        "tests/test_tutorial/test_flask.py",  # Flask appears in tests
    ]

    result = analyzer.detect(make_inspection("fastapi", paths))

    # Primary technologies
    assert "Python" in result.languages
    assert "Python" in result.runtimes
    assert len(result.package_managers) > 0  # e.g. 'uv' or 'pip'
    assert "FastAPI" in result.frameworks

    # Flask MUST NOT be Primary
    assert "Flask" not in result.frameworks
    assert "React" not in result.frameworks
    assert "Vite" not in result.frameworks


def test_flask_regression(analyzer):
    """Test 5: Flask repository regression test (pallets/flask)."""
    paths = [
        "pyproject.toml",
        "requirements.txt",
        "src/flask/app.py",
        "src/flask/cli.py",
        "tests/test_basic.py",
        "examples/tutorial/flaskr/__init__.py",
    ]

    result = analyzer.detect(make_inspection("flask", paths))

    assert "Python" in result.languages
    assert "Python" in result.runtimes
    assert len(result.package_managers) > 0  # e.g. 'pip'
    assert "Flask" in result.frameworks
    assert "FastAPI" not in result.frameworks


def test_multiple_package_managers(analyzer):
    """Test 6: Repositories containing multiple package manager files (e.g. pnpm root, npm subpackages)."""
    paths = [
        "package.json",
        "pnpm-lock.yaml",
        "pnpm-workspace.yaml",
        "packages/core/package.json",
        "packages/core/package-lock.json",
    ]

    result = analyzer.detect(make_inspection("multi-pm-repo", paths))

    # pnpm is Primary
    assert "pnpm" in result.package_managers
    # npm is demoted to secondary
    assert "npm" not in result.package_managers
    assert "npm" in result.secondary_technologies
