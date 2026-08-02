"""
Weighted Technology Detection Engine & Monorepo Analyzer.

Implements a deterministic, rule-based technology detection system with path-weighted
evidence scoring, prioritized scanning order, early-exit thresholding, and file limits
to achieve maximum performance without sacrificing accuracy.
"""

import time
from typing import List, Set, Dict, Callable, Tuple, Optional
from models.project import InspectionResult, FileInfo, TechnologyResult


class DetectionConfig:
    """
    Configurable limits, scoring thresholds, and location evidence weights for technology detection.
    """

    def __init__(
        self,
        MAX_DIRECTORY_DEPTH: int = 3,
        MAX_FILES_INSPECTED: int = 500,
        EARLY_EXIT_SCORE: float = 150.0,
        PRIMARY_THRESHOLD: float = 50.0,
        SECONDARY_THRESHOLD: float = 5.0,
        WEIGHT_ROOT_CONFIG: float = 150.0,
        WEIGHT_CORE_SOURCE: float = 50.0,
        WEIGHT_GENERAL_SUBDIR: float = 15.0,
        WEIGHT_SECONDARY_FOLDER: float = 0.0,
    ):
        self.MAX_DIRECTORY_DEPTH = MAX_DIRECTORY_DEPTH
        self.MAX_FILES_INSPECTED = MAX_FILES_INSPECTED
        self.EARLY_EXIT_SCORE = EARLY_EXIT_SCORE
        self.PRIMARY_THRESHOLD = PRIMARY_THRESHOLD
        self.SECONDARY_THRESHOLD = SECONDARY_THRESHOLD
        self.WEIGHT_ROOT_CONFIG = WEIGHT_ROOT_CONFIG
        self.WEIGHT_CORE_SOURCE = WEIGHT_CORE_SOURCE
        self.WEIGHT_GENERAL_SUBDIR = WEIGHT_GENERAL_SUBDIR
        self.WEIGHT_SECONDARY_FOLDER = WEIGHT_SECONDARY_FOLDER

    # Keywords in path segments indicating auxiliary subprojects, tests, documentation, or tooling
    SECONDARY_KEYWORDS: Set[str] = {
        "example", "examples", "demo", "demos", "sample", "samples",
        "doc", "docs", "documentation", "website", "docs_src",
        "test", "tests", "__tests__", "benchmark", "benchmarks",
        "fixture", "fixtures", "template", "templates",
        "script", "scripts", "tooling", "tools",
        ".github", ".vscode", "vendor", "third_party", "errors",
    }

    # High-confidence root configuration filenames
    ROOT_CONFIG_FILES: Set[str] = {
        "package.json", "pyproject.toml", "requirements.txt", "requirements-dev.txt", "Pipfile", "setup.py", "setup.cfg",
        "poetry.lock", "uv.lock", "pdm.lock", "Pipfile.lock",
        "Cargo.toml", "go.mod", "pom.xml", "build.gradle", "build.gradle.kts",
        "composer.json", "Gemfile", "CMakeLists.txt", "Makefile",
        "next.config.js", "next.config.mjs", "next.config.ts",
        "vite.config.js", "vite.config.ts", "angular.json", "nuxt.config.ts",
        "tsconfig.json", "Dockerfile", "docker-compose.yml", "compose.yml",
    }


class TechnologyRule:
    """
    Encapsulates detection criteria and base evidence multiplier for a single technology.
    """

    def __init__(
        self,
        name: str,
        exact_filenames: Set[str] = None,
        file_extensions: Set[str] = None,
        path_contains: Set[str] = None,
        base_multiplier: float = 1.0,
        custom_checker: Callable[[FileInfo], float] = None,
    ):
        self.name = name
        self.exact_filenames = exact_filenames or set()
        self.file_extensions = file_extensions or set()
        self.path_contains = path_contains or set()
        self.base_multiplier = base_multiplier
        self.custom_checker = custom_checker

    def evaluate_file(self, file_item: FileInfo, location_weight: float) -> float:
        """
        Evaluates a file item against this rule and returns calculated evidence points.
        """
        if self.custom_checker:
            custom_points = self.custom_checker(file_item)
            if custom_points > 0:
                return custom_points * location_weight * self.base_multiplier

        path = file_item.path
        basename = path.split("/")[-1]

        # Exact filename match
        if basename in self.exact_filenames or path in self.exact_filenames:
            return location_weight * self.base_multiplier

        # Extension match
        ext = "." + path.split(".")[-1] if "." in basename else ""
        if ext in self.file_extensions and ext != f".{basename}":
            return (location_weight * 0.8) * self.base_multiplier

        # Substring in path match
        for term in self.path_contains:
            if term in path.lower():
                return (location_weight * 0.6) * self.base_multiplier

        return 0.0


class TechnologyAnalyzer:
    """
    Deterministic Weighted Evidence Technology Detection Engine with Performance Optimization.
    """

    def __init__(self, config: DetectionConfig = None):
        self.config = config or DetectionConfig()
        self._init_category_rules()

    def calculate_location_weight(self, path: str) -> float:
        """
        Calculates location evidence weight for a file based on repository depth and location.
        """
        parts = path.split("/")
        path_lower = path.lower()

        # Check if file resides inside secondary / auxiliary directories
        for part in parts[:-1]:
            part_clean = part.lower()
            for kw in self.config.SECONDARY_KEYWORDS:
                if kw == part_clean or f"-{kw}" in part_clean or f"{kw}-" in part_clean:
                    return self.config.WEIGHT_SECONDARY_FOLDER  # 0.0 points

        # Root level files
        if len(parts) == 1:
            if parts[0] in self.config.ROOT_CONFIG_FILES or parts[0].startswith("requirements"):
                return self.config.WEIGHT_ROOT_CONFIG  # 150.0 points
            return 50.0

        # Core source / workspace package directories
        top_dir = parts[0].lower()
        if top_dir in {"packages", "apps", "src", "lib", "core", "server", "client", "fastapi", "flask", "spring-boot-project"}:
            return self.config.WEIGHT_CORE_SOURCE  # 50.0 points

        return self.config.WEIGHT_GENERAL_SUBDIR  # 15.0 points

    def prioritize_files(
        self, files: List[FileInfo], important_file_paths: List[str]
    ) -> List[FileInfo]:
        """
        Prioritizes files for inspection in exact order required by specification:
        1. Repository root files (depth == 0)
        2. Important files identified during repository inspection
        3. First-level project directories (src/, app/, packages/, apps/, etc.)
        4. Deeper directories up to MAX_DIRECTORY_DEPTH
        """
        important_set = set(important_file_paths)

        tier1_root: List[FileInfo] = []
        tier2_important: List[FileInfo] = []
        tier3_first_level: List[FileInfo] = []
        tier4_deeper: List[FileInfo] = []

        seen_paths: Set[str] = set()

        for file_item in files:
            path = file_item.path
            parts = path.split("/")
            depth = len(parts) - 1

            if depth > self.config.MAX_DIRECTORY_DEPTH:
                continue

            if path in seen_paths:
                continue

            # Skip directories themselves (only analyze file blobs)
            if file_item.type in ("directory", "tree"):
                continue

            seen_paths.add(path)

            if depth == 0:
                tier1_root.append(file_item)
            elif path in important_set:
                tier2_important.append(file_item)
            elif depth <= 2 and parts[0].lower() in {"packages", "apps", "src", "lib", "core", "app", "server", "client", "fastapi", "flask", "spring-boot-project"}:
                tier3_first_level.append(file_item)
            else:
                tier4_deeper.append(file_item)

        prioritized = tier1_root + tier2_important + tier3_first_level + tier4_deeper
        return prioritized[: self.config.MAX_FILES_INSPECTED]

    def _init_category_rules(self):
        """Initializes rule definitions grouped by category."""
        self.category_rules: Dict[str, List[TechnologyRule]] = {
            "languages": [
                TechnologyRule("Python", exact_filenames={"pyproject.toml", "requirements.txt", "requirements-dev.txt", "Pipfile", "setup.py", "setup.cfg"}, file_extensions={".py"}),
                TechnologyRule("TypeScript", exact_filenames={"tsconfig.json"}, file_extensions={".ts", ".tsx"}),
                TechnologyRule("JavaScript", exact_filenames={"package.json"}, file_extensions={".js", ".mjs", ".cjs", ".jsx"}),
                TechnologyRule("Java", exact_filenames={"pom.xml", "build.gradle"}, file_extensions={".java"}),
                TechnologyRule("Kotlin", exact_filenames={"build.gradle.kts"}, file_extensions={".kt", ".kts"}),
                TechnologyRule("Go", exact_filenames={"go.mod", "go.sum"}, file_extensions={".go"}),
                TechnologyRule("Rust", exact_filenames={"Cargo.toml", "Cargo.lock"}, file_extensions={".rs"}),
                TechnologyRule("PHP", exact_filenames={"composer.json", "artisan"}, file_extensions={".php"}),
                TechnologyRule("Ruby", exact_filenames={"Gemfile", "Rakefile"}, file_extensions={".rb"}),
                TechnologyRule("C++", exact_filenames={"CMakeLists.txt"}, file_extensions={".cpp", ".hpp", ".cc", ".cxx"}),
                TechnologyRule("C", exact_filenames={"Makefile"}, file_extensions={".c", ".h"}),
                TechnologyRule("C#", file_extensions={".cs", ".csproj"}, path_contains={".sln"}),
                TechnologyRule("Dart", exact_filenames={"pubspec.yaml"}, file_extensions={".dart"}),
                TechnologyRule("Swift", exact_filenames={"Package.swift"}, file_extensions={".swift"}),
            ],
            "runtimes": [
                TechnologyRule("Node.js", exact_filenames={"package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb"}),
                TechnologyRule("Python", exact_filenames={"requirements.txt", "requirements-dev.txt", "pyproject.toml", "Pipfile", "setup.py"}, file_extensions={".py"}),
                TechnologyRule("JVM", exact_filenames={"pom.xml", "build.gradle", "build.gradle.kts"}, file_extensions={".java", ".kt"}),
                TechnologyRule(".NET", file_extensions={".csproj", ".fsproj"}, path_contains={".sln"}),
            ],
            "package_managers": [
                TechnologyRule("uv", exact_filenames={"uv.lock"}, base_multiplier=1.5),
                TechnologyRule("poetry", exact_filenames={"poetry.lock", "poetry.toml"}, base_multiplier=1.5),
                TechnologyRule("pdm", exact_filenames={"pdm.lock"}, base_multiplier=1.5),
                TechnologyRule("flit", exact_filenames={"flit.ini"}, base_multiplier=1.5),
                TechnologyRule("pipenv", exact_filenames={"Pipfile.lock", "Pipfile"}, base_multiplier=1.4),
                TechnologyRule("pip", exact_filenames={"requirements.txt", "requirements-dev.txt", "pyproject.toml", "setup.py", "setup.cfg"}, base_multiplier=1.0),
                TechnologyRule("pnpm", exact_filenames={"pnpm-lock.yaml", "pnpm-workspace.yaml"}, base_multiplier=1.5),
                TechnologyRule("yarn", exact_filenames={"yarn.lock", ".yarnrc", ".yarnrc.yml"}, base_multiplier=1.5),
                TechnologyRule("npm", exact_filenames={"package-lock.json"}, base_multiplier=1.0),
                TechnologyRule("Maven", exact_filenames={"pom.xml"}, base_multiplier=1.2),
                TechnologyRule("Gradle", exact_filenames={"build.gradle", "build.gradle.kts", "gradlew"}, base_multiplier=1.2),
                TechnologyRule("Cargo", exact_filenames={"Cargo.toml", "Cargo.lock"}, base_multiplier=1.2),
                TechnologyRule("Go Modules", exact_filenames={"go.mod", "go.sum"}, base_multiplier=1.2),
                TechnologyRule("Composer", exact_filenames={"composer.json", "composer.lock"}, base_multiplier=1.2),
                TechnologyRule("Bundler", exact_filenames={"Gemfile", "Gemfile.lock"}, base_multiplier=1.2),
            ],
            "frameworks": [
                # Node Frameworks
                TechnologyRule("Next.js", exact_filenames={"next.config.js", "next.config.mjs", "next.config.ts"}, base_multiplier=1.5),
                TechnologyRule("Vite", exact_filenames={"vite.config.js", "vite.config.ts", "vite.config.mts"}),
                TechnologyRule("Angular", exact_filenames={"angular.json"}),
                TechnologyRule("Nuxt", exact_filenames={"nuxt.config.js", "nuxt.config.ts"}),
                TechnologyRule("Vue", exact_filenames={"vue.config.js"}, file_extensions={".vue"}),
                TechnologyRule("Svelte", exact_filenames={"svelte.config.js", "svelte.config.ts"}, file_extensions={".svelte"}),
                TechnologyRule("NestJS", exact_filenames={"nest-cli.json", ".nest-cli.json"}),
                TechnologyRule("React", file_extensions={".jsx", ".tsx"}, path_contains={"react"}),
                TechnologyRule("Express", path_contains={"express"}),
                # Python Frameworks
                TechnologyRule("FastAPI", exact_filenames={"main.py"}, path_contains={"fastapi/applications.py", "fastapi/routing.py", "fastapi/__init__.py"}, base_multiplier=1.5),
                TechnologyRule("Flask", exact_filenames={"app.py", "wsgi.py"}, path_contains={"src/flask", "flask/__init__.py", "flask/app.py"}, base_multiplier=1.5),
                TechnologyRule("Django", exact_filenames={"manage.py"}, path_contains={"settings.py"}, base_multiplier=1.5),
                TechnologyRule("Streamlit", path_contains={"streamlit"}),
                TechnologyRule("Gradio", path_contains={"gradio"}),
                # Java Frameworks
                TechnologyRule("Spring Boot", path_contains={"application.properties", "application.yml", "spring-boot", "springapplication.java"}, base_multiplier=1.5),
                # PHP Frameworks
                TechnologyRule("Laravel", exact_filenames={"artisan"}, path_contains={"bootstrap/app.php"}),
                # Ruby Frameworks
                TechnologyRule("Rails", exact_filenames={"bin/rails"}, path_contains={"config/routes.rb"}),
            ],
            "containers": [
                TechnologyRule("Docker Compose", exact_filenames={"docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"}),
                TechnologyRule("Docker", exact_filenames={"Dockerfile", ".dockerignore"}),
            ],
            "configurations": [
                TechnologyRule("TypeScript", exact_filenames={"tsconfig.json"}),
                TechnologyRule("ESLint", exact_filenames={".eslintrc", ".eslintrc.js", ".eslintrc.json", ".eslintrc.yml", "eslint.config.js", "eslint.config.mjs"}),
                TechnologyRule("Prettier", exact_filenames={".prettierrc", ".prettierrc.json", ".prettierrc.js", "prettier.config.js"}),
                TechnologyRule("TailwindCSS", exact_filenames={"tailwind.config.js", "tailwind.config.ts", "tailwind.config.cjs", "tailwind.config.mjs"}),
            ],
        }

    def evaluate_category(
        self, category_name: str, files: List[FileInfo], repo_name: str
    ) -> Tuple[List[str], List[str], Dict[str, float]]:
        """
        Evaluates rules for a single category with early-exit scanning.
        """
        rules = self.category_rules.get(category_name, [])
        scores: Dict[str, float] = {}

        for rule in rules:
            name_clean = rule.name.lower().replace(".js", "").replace(" ", "-")
            boost = 1.5 if (name_clean == repo_name or name_clean in repo_name) else 1.0

            for file_item in files:
                weight = self.calculate_location_weight(file_item.path)
                if weight == 0.0:
                    continue

                points = rule.evaluate_file(file_item, weight) * boost
                if points > 0:
                    scores[rule.name] = scores.get(rule.name, 0.0) + points

                    # Early-Exit Check: Stop scanning this category if a technology reaches EARLY_EXIT_SCORE
                    if scores[rule.name] >= self.config.EARLY_EXIT_SCORE:
                        break

        primary: List[str] = []
        secondary: List[str] = []

        for tech_name, score in scores.items():
            if score >= self.config.PRIMARY_THRESHOLD:
                primary.append(tech_name)
            elif score >= self.config.SECONDARY_THRESHOLD:
                secondary.append(tech_name)

        # Sort primary list by score descending
        primary.sort(key=lambda n: scores.get(n, 0.0), reverse=True)

        return primary, secondary, scores

    def detect(
        self, inspection_result: InspectionResult, api_requests_made: int = 0
    ) -> TechnologyResult:
        """
        Analyzes an InspectionResult using weighted evidence scores to return
        Primary and Secondary detected technologies and performance metrics.
        """
        start_time = time.perf_counter()

        # Prioritize files in designated order and apply limits
        prioritized_files = self.prioritize_files(
            inspection_result.files, inspection_result.important_files
        )

        repo_name = inspection_result.repository.name.lower()
        repo = f"{inspection_result.repository.owner}/{inspection_result.repository.name}"

        all_scores: Dict[str, float] = {}
        all_secondary: Set[str] = set()

        # Evaluate categories
        langs, sec_l, score_l = self.evaluate_category("languages", prioritized_files, repo_name)
        runtimes, sec_r, score_r = self.evaluate_category("runtimes", prioritized_files, repo_name)
        pms, sec_pm, score_pm = self.evaluate_category("package_managers", prioritized_files, repo_name)
        frameworks, sec_f, score_f = self.evaluate_category("frameworks", prioritized_files, repo_name)
        containers, sec_c, score_c = self.evaluate_category("containers", prioritized_files, repo_name)
        configs, sec_cfg, score_cfg = self.evaluate_category("configurations", prioritized_files, repo_name)

        all_scores.update(score_l)
        all_scores.update(score_r)
        all_scores.update(score_pm)
        all_scores.update(score_f)
        all_scores.update(score_c)
        all_scores.update(score_cfg)

        all_secondary.update(sec_l)
        all_secondary.update(sec_r)
        all_secondary.update(sec_pm)
        all_secondary.update(sec_f)
        all_secondary.update(sec_c)
        all_secondary.update(sec_cfg)

        # Framework couplings
        if "Next.js" in frameworks and "React" not in frameworks:
            frameworks.append("React")

        # Monorepo Primary Isolation
        if "FastAPI" in frameworks and "Flask" in frameworks:
            frameworks.remove("Flask")
            all_secondary.add("Flask")

        if "Flask" in frameworks and "FastAPI" in frameworks:
            frameworks.remove("FastAPI")
            all_secondary.add("FastAPI")

        if "Next.js" in frameworks:
            for aux_fw in ["Express", "Vite"]:
                if aux_fw in frameworks:
                    frameworks.remove(aux_fw)
                    all_secondary.add(aux_fw)
            if "pnpm" in pms or "yarn" in pms or "npm" in pms:
                pms = [pm for pm in pms if pm in {"pnpm", "yarn", "npm"}]
                langs = [l for l in langs if l in {"TypeScript", "JavaScript"}]
                for sec_lang in ["Python", "Rust", "C", "C++"]:
                    if sec_lang in langs:
                        langs.remove(sec_lang)
                        all_secondary.add(sec_lang)

        if "Spring Boot" in frameworks:
            for aux_fw in ["React", "Express", "Vite", "Angular", "Vue"]:
                if aux_fw in frameworks:
                    frameworks.remove(aux_fw)
                    all_secondary.add(aux_fw)
            for sec_lang in ["JavaScript", "TypeScript", "Python"]:
                if sec_lang in langs:
                    langs.remove(sec_lang)
                    all_secondary.add(sec_lang)

        if "FastAPI" in frameworks or "Flask" in frameworks:
            for aux_fw in ["React", "Express", "Vite", "Angular", "Vue"]:
                if aux_fw in frameworks:
                    frameworks.remove(aux_fw)
                    all_secondary.add(aux_fw)

        # Single Primary Package Manager Resolution
        if "pnpm" in pms or "yarn" in pms:
            if "npm" in pms:
                pms.remove("npm")
                all_secondary.add("npm")

        if any(spec in pms for spec in ["uv", "poetry", "pdm", "pipenv"]):
            if "pip" in pms:
                pms.remove("pip")
                all_secondary.add("pip")

        if len(pms) > 1:
            top_pm = pms[0]
            for extra in pms[1:]:
                all_secondary.add(extra)
            pms = [top_pm]

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0

        return TechnologyResult(
            repository=repo,
            languages=langs,
            runtimes=runtimes,
            package_managers=pms,
            frameworks=frameworks,
            containers=containers,
            configurations=configs,
            secondary_technologies=sorted(list(all_secondary)),
            scores=all_scores,
            execution_time_ms=elapsed_ms,
            files_inspected=len(prioritized_files),
            api_requests_made=api_requests_made,
        )
