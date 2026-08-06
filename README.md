# LocalLens — AI Code Reviewer

LocalLens is a privacy-first code review dashboard for Python and JavaScript projects. It combines deterministic static analysis with optional local LLM feedback through [Ollama](https://ollama.com/). Uploaded files are processed in memory and are not stored by the application.

## What it does

- Upload individual Python/JavaScript files or a ZIP project.
- Detect likely bugs, security risks, maintainability issues, and missing documentation.
- Calculate file and function-level cyclomatic complexity.
- Identify similar source files with Scikit-Learn TF-IDF and cosine similarity.
- Generate a Markdown codebase overview automatically.
- Add a contextual AI review with any locally installed Ollama model.
- Filter findings by severity and export the complete report as JSON.

## Supported source files

`.py`, `.js`, `.jsx`, `.mjs`, and `.cjs`

Dependency and metadata directories such as `node_modules`, `.git`, `dist`, `build`, `venv`, and `.venv` are ignored inside ZIP files.

## Run locally

Requirements:

- Python 3.10–3.13 (Python 3.12 recommended; the current Scikit-Learn pin does not support Python 3.14)
- `pip`

From the project directory:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

## Enable Ollama (optional)

Static analysis works without Ollama. To add the local AI review:

1. Install and start [Ollama](https://ollama.com/download).
2. Pull a coding model:

   ```bash
   ollama pull qwen2.5-coder:3b
   ```

3. Keep Ollama running, start LocalLens, and enable **Enhance with Ollama** in the dashboard.

To use a different model or Ollama server:

```bash
export OLLAMA_MODEL="qwen2.5-coder:7b"
export OLLAMA_URL="http://localhost:11434"
python run.py
```

All prompts are sent to the configured Ollama endpoint. With the default endpoint, code never leaves your computer.

## Run with Docker

Run only the reviewer and use an Ollama instance already running on your computer:

```bash
docker compose up --build reviewer
```

For Docker Desktop, change `OLLAMA_URL` in `docker-compose.yml` to `http://host.docker.internal:11434` when using the host's Ollama service.

Or run both services in Docker:

```bash
docker compose --profile ollama up --build
docker compose exec ollama ollama pull qwen2.5-coder:3b
```

Then visit [http://localhost:5000](http://localhost:5000).

## Run tests

```bash
python -m pip install -r requirements-dev.txt
pytest
```

## API

### `POST /api/analyze`

Send a `multipart/form-data` request with:

- `files`: one or more supported source files or ZIP archives
- `use_ollama`: `true` or `false`
- `ollama_model`: optional local model name

Example:

```bash
curl -X POST http://localhost:5000/api/analyze \
  -F "files=@example.py" \
  -F "use_ollama=false"
```

### `GET /api/health`

Returns application health.

### `GET /api/ollama/status`

Checks whether the configured Ollama service is reachable and lists installed models.

## Safety limits

Defaults can be changed with environment variables:

| Variable | Default | Purpose |
| --- | ---: | --- |
| `MAX_UPLOAD_MB` | `10` | Maximum HTTP upload size |
| `MAX_FILES` | `200` | Maximum supported files per review |
| `MAX_FILE_KB` | `512` | Maximum size of one source file |
| `OLLAMA_TIMEOUT` | `90` | Local AI request timeout in seconds |
| `FLASK_DEBUG` | `false` | Enable Flask debug mode for local development |

ZIP entries are validated to prevent path traversal, oversized expansion, and binary-file processing. Uploaded code is read in memory and never executed.

## Architecture

```text
Browser dashboard
       │ multipart upload
       ▼
Flask API and safe scanner
       │
       ├── Python AST analyzer
       ├── JavaScript pattern analyzer
       ├── Complexity metrics
       ├── Scikit-Learn similarity engine
       ├── Documentation generator
       └── Optional Ollama client
               │
               ▼
        Structured JSON report
```

## Current scope

This is an educational local reviewer, not a substitute for production security tooling. Its rules are intentionally explainable and conservative. Future extensions can add TypeScript parsing, Git diff reviews, inline code views, custom rule packs, and persistent review history.
