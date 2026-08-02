"""
Repository Inspector Helper.
Analyzes file tree paths to identify key project structure and important files.
"""

from typing import List, Set, Tuple
from models.project import FileInfo


class RepositoryInspector:
    """
    Inspector for identifying important configuration files and structural directories
    from a repository's file tree.
    """

    # Set of filename basenames or exact relative paths recognized as important
    IMPORTANT_FILES: Set[str] = {
        # Documentation
        "README.md", "README", "README.txt", "README.rst",
        # JavaScript / Node.js
        "package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb",
        "next.config.js", "next.config.mjs", "next.config.ts",
        "vite.config.js", "vite.config.ts", "vite.config.mts",
        "angular.json", "nuxt.config.js", "nuxt.config.ts",
        "tsconfig.json", "jsconfig.json",
        # Python
        "requirements.txt", "pyproject.toml", "Pipfile", "Pipfile.lock", "uv.lock", "setup.py",
        # Rust / Go / Java / Kotlin
        "Cargo.toml", "go.mod", "pom.xml", "build.gradle", "build.gradle.kts",
        # PHP / Ruby / C++
        "composer.json", "Gemfile", "CMakeLists.txt", "Makefile",
        # Docker / Containers
        "Dockerfile", "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml",
        # Environment configuration
        ".env", ".env.example", ".env.sample", ".env.template", ".example.env",
    }

    # Key structural directories to highlight
    KEY_DIRECTORIES: Set[str] = {
        "src", "app", "pages", "components", "public",
        "backend", "frontend", "models", "tests", "test",
        "lib", "api", "routes", "services", "server", "client",
    }

    @classmethod
    def detect_important_files(cls, files: List[FileInfo]) -> List[str]:
        """
        Filters the list of files to return paths matching recognized important files.

        Args:
            files: List of FileInfo objects from the repository.

        Returns:
            List[str]: File paths identified as important.
        """
        important: List[str] = []
        for file_item in files:
            # Check basename or path against IMPORTANT_FILES
            basename = file_item.path.split("/")[-1]
            if basename in cls.IMPORTANT_FILES or file_item.path in cls.IMPORTANT_FILES:
                important.append(file_item.path)
        return important

    @classmethod
    def extract_structure(cls, files: List[FileInfo]) -> Tuple[List[str], List[str]]:
        """
        Extracts clean list of top-level or key files and directories.

        Args:
            files: List of FileInfo objects.

        Returns:
            Tuple[List[str], List[str]]: (display_file_paths, key_directories)
        """
        display_paths: List[str] = []
        directories: Set[str] = set()

        for file_item in files:
            path = file_item.path
            parts = path.split("/")

            # Track top-level or key directories
            if len(parts) > 1:
                top_dir = parts[0]
                if top_dir.lower() in cls.KEY_DIRECTORIES or file_item.type in ("directory", "tree"):
                    directories.add(f"{top_dir}/")
            elif file_item.type in ("directory", "tree"):
                directories.add(f"{path}/")

            # Collect top-level files or important sub-files for concise listing
            if len(parts) == 1 or file_item.path in cls.IMPORTANT_FILES or parts[-1] in cls.IMPORTANT_FILES:
                display_paths.append(path)

        sorted_directories = sorted(list(directories))
        return display_paths, sorted_directories
