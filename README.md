# ForkMind

ForkMind is a conflict-aware memory governance system for AI agents. It uses self-hosted open-source Cognee as the memory layer while ForkMind manages review state, conflicts, approvals, supersession, audit logs, and item-level forgetting.

## Problem statement

AI agents increasingly make and remember operational decisions across sessions. In a company, those remembered facts can conflict, become stale, or include sensitive temporary information. ForkMind treats AI memory like a pull request: proposed memories are compared, reviewed, approved, superseded, improved into permanent memory, or forgotten.

## Why persistent memory matters

Without persistent memory, agents repeat context-gathering work. Without governed persistent memory, they can confidently retrieve outdated or contradictory decisions. ForkMind adds a human approval loop around memory so current decisions remain visible, explainable, and reversible.

## Why Cognee is central

Cognee powers real memory storage and retrieval. ForkMind stores workflow metadata in SQLite, but the memory lifecycle is routed through one adapter around Cognee v1.0 APIs:

- `remember()` for proposed session memory.
- `recall()` for related memory retrieval and answers.
- `improve()` for promoting approved session knowledge.
- `forget()` for item-level deletion.

The tested Cognee version is `1.2.1`, recorded in `backend/requirements.txt`.

Official sources used:

- https://docs.cognee.ai/python-api
- https://docs.cognee.ai/python-api/remember
- https://docs.cognee.ai/python-api/recall
- https://docs.cognee.ai/python-api/improve
- https://docs.cognee.ai/python-api/forget
- https://github.com/topoteretes/cognee

## Architecture

```text
Product Agent    Engineering Agent    Finance Agent
      \                 |                 /
       \                |                /
        +---------- ForkMind API --------+
        | approvals, conflicts, audit    |
        | SQLite workflow metadata       |
        +---------------+----------------+
                        |
                        v
              Cognee graph-vector memory
              remember / recall / improve / forget
                        |
                        v
                 React governance UI
```

## Memory lifecycle

1. An agent proposes a memory.
2. ForkMind stores it in Cognee session memory with `self_improvement=False` when supported.
3. ForkMind recalls related memories from Cognee.
4. A deterministic classifier detects obvious date, budget, status, ownership, policy, and negation conflicts.
5. A reviewer accepts, keeps, merges, or dismisses the conflict.
6. Approved session memory is promoted with Cognee `improve()`.
7. Fresh recall uses Cognee retrieval and ForkMind approval status to answer with provenance.
8. Sensitive or stale memories are deleted with Cognee item-level `forget()`.

## Local installation

Python 3.11 is recommended for Cognee. The current repo can run in fallback mode without paid services, but real Cognee mode requires the Cognee package plus an LLM and embedding configuration supported by Cognee/LiteLLM.

PowerShell:

```powershell
Copy-Item .env.example .env
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
$env:PYTHONPATH = "$PWD\backend"
uvicorn app.main:app --reload --app-dir backend
```

In another PowerShell:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173`.

## Real Cognee preflight

Before judging with real Cognee, run:

```powershell
$env:PYTHONPATH = "$PWD\backend"
python backend\scripts\cognee_real_preflight.py
```

This prints the installed Cognee version, live signatures for `remember`, `recall`, `improve`, and `forget`, the active mode, and any missing environment variables.

For a real OpenAI-backed Cognee run:

```powershell
$env:COGNEE_MODE = "real"
$env:LLM_PROVIDER = "openai"
$env:LLM_MODEL = "gpt-4o-mini"
$env:LLM_API_KEY = "<your key>"
$env:PYTHONPATH = "$PWD\backend"
python backend\scripts\cognee_lifecycle_probe.py
```

For a local provider such as Ollama, Cognee requires a running local model endpoint and compatible embedding settings. Set `LLM_PROVIDER=ollama`, `LLM_MODEL`, `LLM_ENDPOINT`, `LLM_API_KEY`, and the `EMBEDDING_*` variables for the embedding provider you have installed. The current local verification machine did not have Ollama or a real LLM key configured, so real Cognee lifecycle execution was not claimed.

## Docker

```powershell
docker compose up --build
```

Backend: `http://localhost:8000`

Frontend: `http://localhost:5173`

Copy `.env.example` to `.env` only when you want to override defaults or run real Cognee with provider credentials.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | SQLite URL for ForkMind workflow metadata. |
| `CORS_ORIGINS` | Comma-separated frontend origins. |
| `COGNEE_MODE` | `auto`, `real`, or `fallback`. |
| `COGNEE_TESTED_VERSION` | Recorded tested Cognee version. |
| `FALLBACK_STORE_PATH` | Local persisted fallback memory store. |
| `DATA_ROOT_DIRECTORY` | Cognee raw data storage directory. |
| `SYSTEM_ROOT_DIRECTORY` | Cognee system database directory. |
| `CACHE_ROOT_DIRECTORY` | Cognee session cache directory. |
| `COGNEE_LOGS_DIR` | Cognee log directory. |
| `ENABLE_BACKEND_ACCESS_CONTROL` | `false` for the local hackathon demo. |
| `LLM_PROVIDER` | Single MVP provider name. |
| `LLM_API_KEY` | Provider key for real Cognee/LLM-backed runs. |
| `LLM_ENDPOINT` | Optional provider endpoint, required for local providers such as Ollama. |
| `EMBEDDING_PROVIDER` | Optional explicit embedding provider for real Cognee runs. |
| `EMBEDDING_MODEL` | Optional explicit embedding model. |
| `EMBEDDING_DIMENSIONS` | Required when Cognee cannot infer embedding vector size. |
| `EMBEDDING_ENDPOINT` | Optional embedding endpoint. |
| `EMBEDDING_API_KEY` | Optional embedding API key. |
| `HUGGINGFACE_TOKENIZER` | Tokenizer name required by some local embedding configurations. |
| `VITE_API_BASE_URL` | Frontend API base URL. |

## Demo instructions

1. Start backend and frontend.
2. Open Dashboard.
3. Click `Reset`.
4. Click `Seed Demo`.
5. Open Conflict Inbox and show the VegasPay date conflict and decision.
6. Open Ask ForkMind and ask: `When is VegasPay launching, and why was the date changed?`
7. Add `Temporary deployment API key: demo-secret-123` in Memory Feed.
8. Ask for the key, then forget that specific memory.
9. Ask again and verify the answer does not reveal the fake secret.

The full narration is in `demo/demo_script.md`.

Automated API acceptance check:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\demo\run_acceptance.ps1 -ApiBase http://127.0.0.1:8000
```

The script resets the demo, seeds the VegasPay conflict, verifies approval and fresh recall, adds the fake secret, forgets it, verifies absence, and checks graph/audit endpoints.

## API overview

- `GET /api/health`
- `POST /api/projects`
- `GET /api/projects`
- `POST /api/memories`
- `GET /api/memories`
- `GET /api/memories/{memory_id}`
- `DELETE /api/memories/{memory_id}`
- `POST /api/recall`
- `GET /api/conflicts`
- `GET /api/conflicts/{conflict_id}`
- `POST /api/conflicts/{conflict_id}/accept-new`
- `POST /api/conflicts/{conflict_id}/keep-old`
- `POST /api/conflicts/{conflict_id}/merge`
- `POST /api/conflicts/{conflict_id}/dismiss`
- `GET /api/graph`
- `GET /api/audit-events`
- `POST /api/demo/reset`
- `POST /api/demo/seed`

## Screenshots

Add final screenshots after running the UI:

- Dashboard with Cognee health and lifecycle diagram.
- Memory Feed with VegasPay memories.
- Conflict Inbox with date conflict.
- Ask ForkMind answer with provenance.
- Memory Graph with governance relationships.

## Testing

```powershell
$env:PYTHONPATH = "$PWD\backend"
pytest
```

Optional real Cognee integration test:

```powershell
$env:RUN_REAL_COGNEE_TESTS = "1"
$env:COGNEE_MODE = "real"
$env:LLM_API_KEY = "<your key>"
pytest backend\tests\test_cognee_adapter.py -k optional_real
```

If the optional test is skipped, do not claim real Cognee passed.

## Known limitations

- Fallback mode is a deterministic local memory store for demos without credentials; it is not Cognee.
- Real Cognee lifecycle verification needs Python 3.11 plus provider config. On the current host, Python 3.14 could import Cognee but failed at runtime because `greenlet` could not load its native extension; use the Python 3.11 Dockerfile or a Python 3.11 virtual environment for real Cognee judging.
- Docker is configured, but the local Docker daemon must be running before `docker compose up --build`.
- Raw Cognee graph output is not assumed. The UI labels the graph as ForkMind governance metadata unless the running Cognee API exposes graph output cleanly.
- Conflict detection uses deterministic structured fallbacks. A production LLM classifier can be added behind the same Pydantic schema.
- Authentication, permissions, integrations, and multi-provider switching are intentionally out of scope.

## Future improvements

- Add real LLM JSON classification behind the existing validator.
- Surface raw Cognee graph relationships when the installed API returns them.
- Add reviewer identities and approval comments.
- Add dataset export and replay tooling.
- Add production auth and organization boundaries.

## Hackathon judging alignment

- Potential impact: governed AI memory prevents stale or contradictory decisions from silently spreading across agents.
- Creativity: memory pull requests make agent memory reviewable and reversible.
- Technical excellence: typed APIs, isolated Cognee adapter, tests, Docker, audit logs, and clear failure handling.
- Best use of Cognee: the core lifecycle routes through remember, recall, improve, forget, sessions, and permanent memory.
- User experience: the UI makes the complete lifecycle understandable without opening source code.
- Presentation quality: the demo runs in about three minutes with a prepared script.

## AI assistant disclosure

See `AI_USAGE_DISCLOSURE.md`.
#   F o r k m i n d -  
 