# AI Sandbox GitHub Runner

## 1. What This Project Is
**AI Sandbox GitHub Runner** is an automated system designed to enable AI assistants to accept a public GitHub repository URL, inspect its contents, detect technology stacks and project types, provision an isolated execution sandbox, install missing dependencies, manage environment variables, execute the project, classify execution failures, and expose interactive capabilities to the user.

---

## 2. Completed Stages

### Stage 1: Project Foundation (Completed)
- Modular project architecture established.
- Model-Context Protocol (MCP) server foundation created with FastMCP.
- Clean package layout (`github/`, `analyzer/`, `models/`, `tests/`).
- Initial diagnostic tool (`health_check`) implemented.

### Stage 2: GitHub Repository Inspection (Completed)
- Integrated `httpx` HTTP client supporting public GitHub repositories and optional `GITHUB_TOKEN` authentication.
- Robust GitHub repository URL parser (`github/client.py`).
- GitHub REST API integration for repository metadata extraction.
- GitHub Git Trees API integration for recursive file-tree extraction.
- Automatic detection of important project files (`github/inspector.py`).
- MCP tool `inspect_repository` added to `server.py`.

### Stage 3: Weighted Technology Detection Engine (Completed)
- Deterministic, rule-based technology detection engine ([analyzer/technology.py](file:///c:/Users/Lenovo/OneDrive/Desktop/ex/main%20pro/analyzer/technology.py)).
- **Weighted Evidence System & Location Scoring**:
  - **Root Config Files (+100.0)**: High-confidence evidence from root project descriptors (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pom.xml`, `build.gradle`, `next.config.*`, `tsconfig.json`).
  - **Core Source Files (+50.0)**: Medium-high evidence from `src/`, `lib/`, `packages/*/`, `apps/*/`.
  - **Secondary Folders (+5.0)**: Low evidence from auxiliary subdirectories (`examples/`, `demos/`, `docs/`, `website/`, `benchmarks/`, `fixtures/`, `tests/`, `scripts/`, `tooling/`).
- **Primary vs. Secondary Technology Classification**:
  - **Primary Technologies (score >= 50.0)**: Technologies required to build/run the root project. Returned by default in the MCP `detect_technology` response.
  - **Secondary Technologies (score < 50.0)**: Preserved internally on `TechnologyResult` for future sandbox selection and optional dependency installation.
- Configurable thresholds via `DetectionConfig` constants.
- MCP tool `detect_technology` added to `server.py`.

---

## 3. Technology Stack
- **Language**: Python 3.10+
- **MCP Framework**: Official Python MCP SDK (`mcp`) via `FastMCP`
- **HTTP Client**: `httpx`
- **Testing**: `pytest`
- **Virtual Environment Manager**: Python `venv`

---

## 4. MCP Tools

### `health_check`
- **Description**: Diagnostic tool confirming server operational status.
- **Inputs**: None
- **Returns**: `"AI Sandbox MCP server is running."`

### `inspect_repository`
- **Description**: Inspects a public GitHub repository to retrieve metadata, file-tree structure, key directories, and important configuration files.
- **Inputs**: `repo_url: string` (e.g., `"https://github.com/vercel/next.js"`)
- **Returns**: Formatted text summary containing repository info, file listing, and important files.

### `detect_technology`
- **Description**: Analyzes repository structure to detect primary programming languages, runtimes, package managers, frameworks, containers, and developer configurations using weighted evidence scoring.
- **Inputs**: `repo_url: string` (e.g., `"https://github.com/spring-projects/spring-boot"`)
- **Returns**: Structured Primary Technology report.

---

## 5. Planned Future Stages
1. **Project Type Classification**: Determine whether a repository is a web application, CLI, microservice, or library.
2. **Sandbox Template & Environment Manager**: Select and configure isolated execution environments (Docker/containers).
3. **Repository Cloning & Dependency Installation**: Safely clone repositories and execute build/install scripts.
4. **Environment Variable Handling**: Infer or prompt for required environment configuration parameters.
5. **Execution & Failure Classification**: Launch projects, monitor logs, and categorize runtime errors.
6. **User Interaction Interface**: Expose interactive feedback loops for debugging and state control.

---

## 6. Virtual Environment Setup & Installation

### Setup Environment
```bash
python -m venv .venv
```

### Activate Virtual Environment
- **Windows (PowerShell)**: `.\.venv\Scripts\Activate.ps1`
- **Windows (CMD)**: `.\.venv\Scripts\activate.bat`
- **Linux / macOS**: `source .venv/bin/activate`

### Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 7. Running & Testing the Server

### Run MCP Server
```bash
python server.py
```

### Run Automated Unit Tests
```bash
pytest
```

### Run Manual Inspection & Detection Script
```bash
python tests/test_manual_inspection.py
```

### Test with MCP Inspector
```bash
npx @modelcontextprotocol/inspector .venv\Scripts\python.exe server.py
```
Inside the MCP Inspector web UI:
1. Select `detect_technology`.
2. Input JSON: `{"repo_url": "https://github.com/spring-projects/spring-boot"}`
3. Run tool to view the structured Primary Technology report.
