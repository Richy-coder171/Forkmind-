# ForkMind pre-hackathon audit

Date: 2026-06-27

Scope: inspection, documentation, and environment verification only. No ForkMind product implementation or UI design was intentionally changed.

## Repository inventory

Root files and folders observed:

- `.agents/`
- `.git/`
- `.pytest_cache/`
- `.venv/`
- `backend/`
- `demo/`
- `frontend/`
- `.env.example`
- `.gitignore`
- `AI_USAGE_DISCLOSURE.md`
- `docker-compose.yml`
- `forkmind.db`
- `IMPLEMENTATION_STATUS.md`
- `pytest.ini`
- `README.md`

Backend structure observed:

- `backend/app/main.py` - FastAPI application setup.
- `backend/app/database.py` - SQLAlchemy engine, session, and table creation.
- `backend/app/api/routes.py` - API routes.
- `backend/app/core/config.py` - settings, environment handling, Cognee path defaults.
- `backend/app/core/logging.py` - logging setup.
- `backend/app/models/entities.py` - Project, Memory, Conflict, AuditEvent models.
- `backend/app/schemas/api.py` - Pydantic request and response models.
- `backend/app/services/audit.py` - audit event writer.
- `backend/app/services/cognee_memory.py` - real Cognee adapter and fallback memory adapter in one file.
- `backend/app/services/conflict_detector.py` - deterministic claim extraction and conflict detection.
- `backend/app/services/decision_service.py` - accept, keep, merge, dismiss workflows.
- `backend/app/services/graph_service.py` - governance graph from ForkMind metadata.
- `backend/app/services/memory_service.py` - remember, conflict candidate lookup, forget flow.
- `backend/app/services/project_service.py` - project creation and dataset name derivation.
- `backend/app/services/recall_service.py` - recall answer composition and provenance.
- `backend/scripts/cognee_real_preflight.py` - non-destructive Cognee version, signature, and config preflight.
- `backend/scripts/cognee_lifecycle_probe.py` - lifecycle probe for remember, recall, improve, restart recall, and forget.
- `backend/tests/` - API flow, Cognee adapter, conflict detector tests.
- `backend/data/`, `backend/logs/`, `backend/test_forkmind.db` - local runtime/test artifacts.

Frontend structure observed:

- `frontend/package.json`, `package-lock.json`, `vite.config.mjs`, `tsconfig.json`, Tailwind/PostCSS config.
- `frontend/src/App.tsx`, `main.tsx`, `styles.css`.
- `frontend/src/pages/` - Dashboard, Memory Feed, Conflict Inbox, Ask ForkMind, Memory Graph.
- `frontend/src/components/` - shared display components.
- `frontend/src/services/api.ts` - API client.
- `frontend/src/types/api.ts` - frontend API types.
- `frontend/node_modules/`, `frontend/dist/`, `frontend/.vite-cache/` - local dependency/build/cache artifacts.

Demo and documentation observed:

- `demo/seed_data.json`
- `demo/run_acceptance.ps1`
- `demo/demo_script.md`
- `README.md`
- `IMPLEMENTATION_STATUS.md`
- `AI_USAGE_DISCLOSURE.md`

## Implemented features

- FastAPI backend with health, projects, memories, recall, conflicts, decisions, graph, audit, demo reset, and demo seed endpoints.
- SQLite workflow metadata for projects, memories, conflicts, and audit events.
- Cognee adapter with wrapper methods for `remember()`, `recall()`, `improve()`, and `forget()`.
- Local fallback adapter persisted to JSON for demos without real Cognee configuration.
- Memory proposal flow that stores session memory, extracts a claim, recalls related memories, and detects conflicts.
- Conflict decisions for accept-new, keep-old, merge, and dismiss.
- Approval flows that call adapter `improve()` for accepted or merged memories.
- Recall service that selects current approved/proposed memories and returns provenance.
- Forget flow that calls adapter `forget()` and performs a follow-up recall absence check.
- Deterministic conflict detector for date, budget, status, ownership/policy-like text, and negation patterns.
- Audit events for remember failures/completions, conflicts, approvals, dismissals, recalls, and forgets.
- Governance graph endpoint derived from ForkMind workflow metadata.
- React frontend pages for dashboard, memory feed, conflict inbox, ask/recall, and memory graph.
- Demo script and API acceptance script for the fallback demo path.
- Backend tests for API flow, conflict detection, and adapter behavior.

## Partially implemented features

- Real Cognee integration is wired through the adapter, but the current environment is not configured for a real lifecycle run.
- Cognee v1 APIs are importable in the workspace `.venv` and signatures were inspected, but actual real `remember()`, `recall()`, `improve()`, and `forget()` operations were not executed.
- Item-level forget is implemented by passing Cognee `data_id` to `forget()`, but real Cognee item deletion is unverified.
- Restart recall persistence is implemented in `backend/scripts/cognee_lifecycle_probe.py`, but only the existing fallback artifact claims prove a prior fallback path.
- Dataset separation exists per ForkMind project, but the intended application dataset `forkmind-vegas-pay` does not match the current auto-derived VegasPay dataset `forkmind_vegaspay`.
- Session separation exists by `session_id`; default sessions are stable per project and agent, but there is no user/tenant session boundary.
- Graph visualization is implemented from ForkMind metadata, not raw Cognee graph output.
- Backend access control is explicitly disabled for the local demo path.

## Missing features or setup

- Python 3.11 is not installed or discoverable through `py -3.11`.
- A Python 3.11 virtual environment for real Cognee judging is not present.
- Real Cognee provider configuration is missing because `LLM_API_KEY` is blank.
- Real embedding configuration is blank.
- Docker daemon is not running or reachable.
- Codex Cognee Plugin marketplace/plugin installation was not performed today.
- Screenshots and demo recording are not present.
- Real Cognee API acceptance test is not present as a required, passing gate.
- Silent fallback is not disabled for judged real-mode runs.
- README has a stray encoded/trailing `# Forkmind-` artifact at the end.

## Unverified features

- Real Cognee `remember()` storing application memory.
- Real Cognee `recall()` returning retrievable context after remember.
- Real Cognee `improve()` promoting approved session memory.
- Real Cognee recall after backend restart.
- Real Cognee item-level `forget()` deletion by `data_id`.
- API acceptance script under `COGNEE_MODE=real`.
- Docker container startup because Docker daemon is unavailable.
- Browser/UI smoke test during this prep pass; frontend production build was verified.
- Codex Cognee Plugin actual install and memory write, because only command availability was checked.

## Verification run today

- Backend tests were run with `.venv` Python 3.14.3: `12 passed, 1 skipped, 43 warnings`.
- The skipped test was the optional real Cognee integration test gated by `RUN_REAL_COGNEE_TESTS` and `LLM_API_KEY`.
- Frontend build initially failed in the sandbox with `EPERM` while Vite wrote `frontend/node_modules/.vite-temp`.
- Frontend build passed when rerun unsandboxed with `npm.cmd run build`.
- `docker compose config --quiet` completed.
- `docker info` failed outside the sandbox because the Docker daemon/pipe was not available.
- System `python` could not import Cognee.
- Workspace `.venv` can import `cognee==1.2.1`, but it is Python 3.14.3, not Python 3.11.

## Cognee configuration audit

Expected Cognee package version:

- `backend/requirements.txt` pins `cognee==1.2.1`.
- `.env.example` sets `COGNEE_TESTED_VERSION=1.2.1`.
- `README.md` states the tested Cognee version is `1.2.1`.

Live Cognee API signatures inspected from `.venv`:

- `remember(data, dataset_name='main_dataset', *, session_id=None, run_in_background=False, self_improvement=True, session_ids=None, **kwargs)`
- `recall(query_text, query_type=None, *, datasets=None, top_k=15, session_id=None, include_references=False, llm_config=None, embedding_config=None, ...)`
- `improve(dataset='main_dataset', *, run_in_background=False, session_ids=None, build_global_context_index=False, **kwargs)`
- `forget(*, data_id=None, dataset=None, dataset_id=None, everything=False, memory_only=False, user=None)`

Current adapter calls:

- `_real_remember()` calls Cognee `remember()` with content, `dataset_name`, `session_id`, `self_improvement`, `run_in_background=False`, and optional LLM/embedding config.
- `_real_recall()` calls Cognee `recall()` with query, `datasets=[dataset_name]`, optional `session_id`, `top_k`, `include_references=True`, and optional LLM/embedding config. The adapter also offers `dataset_name`, but live Cognee 1.2.1 does not need that kwarg, and `_supported_kwargs()` filters unsupported kwargs.
- `_real_improve()` calls Cognee `improve(dataset_name, session_ids=[...], run_in_background=False, build_global_context_index=False)`.
- `_real_forget()` calls Cognee `forget(dataset=dataset_name, data_id=parsed_data_id)`.

Lifecycle API usage:

- `remember()` is used when creating proposed memories and when creating merged memories.
- `recall()` is used for conflict candidate lookup, user recall, decision verification, and forget verification.
- `improve()` is used when accepting new memory, keeping old memory if it was not already approved, and approving merged memory.
- `forget()` is used by `DELETE /api/memories/{memory_id}` through `MemoryService.forget_memory()`.

Storage model:

- In real mode, memory content is intended to be stored in Cognee; SQLite stores ForkMind workflow metadata and Cognee IDs.
- In fallback mode, real memory content is stored in `backend/data/fallback_memory.json`; SQLite still stores workflow metadata.
- In the current environment, the adapter health reports fallback mode because real Cognee configuration is missing.

Individual deletion:

- Real path attempts item-level deletion with Cognee `data_id`.
- Fallback path marks the item as `forgotten` in JSON and excludes it from fallback recall; it does not physically remove the JSON item.
- Real item-level deletion is not genuinely verified until a real Cognee run proves the deleted memory is absent after recall and restart.

Dataset and session separation:

- ForkMind dataset names are derived by `backend/app/services/project_service.py` as `forkmind_<slug>`.
- VegasPay currently derives to `forkmind_vegaspay`.
- The intended application dataset from the prep note is `forkmind-vegas-pay`; this requires an after-start decision/change if exact naming matters.
- Default sessions are derived by `stable_session_id(project_name, agent_name)`, for example `session_vegaspay_product_agent`.
- Codex development memory must use a separate dataset, `forkmind-codex-development`, and must not share the ForkMind application dataset.

## Fallback risks

- `COGNEE_MODE=auto` falls back when real config is missing.
- `COGNEE_MODE=auto` also falls back if Cognee import fails.
- The health endpoint returns `ok=true` when fallback is available, so a demo can look healthy without real Cognee.
- Fallback status strings such as `fallback_session_stored`, `fallback_ok`, `fallback_improved`, and `fallback_forgotten` can still make the lifecycle appear complete.
- Backend tests force fallback mode in `backend/tests/conftest.py`.
- The acceptance script can pass against fallback mode.
- `demo/reset` deletes fallback store state but does not reset a real Cognee dataset.
- Recall service can fall back from Cognee recall items to SQLite claim lookup, which may hide weak real retrieval.
- The UI/API can present useful results from SQLite governance metadata even when Cognee is not real-ready.

## Security risks

- `ENABLE_BACKEND_ACCESS_CONTROL=false` disables Cognee backend access control for local demo use.
- FastAPI routes have no application authentication or authorization.
- `POST /api/demo/reset` can delete all workflow metadata in the active database.
- `DELETE /api/memories/{memory_id}` can forget any memory by ID without auth.
- Memory content, fallback JSON, SQLite databases, and audit records may contain sensitive text if real secrets are entered.
- `.env.example` is safe, but real `.env` must never be committed.
- Local logs and generated Cognee data directories should be treated as sensitive runtime artifacts.
- CORS is limited to localhost origins in the template, but production deployment would need stricter environment-specific review.

## Configuration risks

- Python 3.14.3 is the active system and venv runtime; Python 3.11 is preferred for real Cognee.
- `.venv` contains Cognee 1.2.1 but is not the preferred Python version.
- System `python` cannot import Cognee.
- Docker CLI and Compose are installed, but the daemon is unavailable.
- PowerShell blocks `npm` through `npm.ps1`; `npm.cmd` works.
- `DATABASE_URL=sqlite:///./forkmind.db` is relative to the process working directory.
- Cognee data, system, cache, and logs directories are also relative unless environment variables are absolute.
- `LLM_PROVIDER=openai` with blank `LLM_API_KEY` makes fallback the default in `auto` mode.
- For Ollama, current `has_real_cognee_config` also requires `LLM_API_KEY`, which may need an explicit placeholder strategy if a local provider is used.
- Docker uses named volumes for backend data/logs, so local files and container state can diverge.

## `.env.example` audit

Required placeholders were checked. Missing required variables: none.

Present required variables:

- `COGNEE_MODE`
- `LLM_PROVIDER`
- `LLM_MODEL`
- `LLM_API_KEY`
- `LLM_ENDPOINT`
- `EMBEDDING_PROVIDER`
- `EMBEDDING_MODEL`
- `EMBEDDING_DIMENSIONS`
- `EMBEDDING_ENDPOINT`
- `EMBEDDING_API_KEY`
- `DATA_ROOT_DIRECTORY`
- `SYSTEM_ROOT_DIRECTORY`
- `CACHE_ROOT_DIRECTORY`
- `COGNEE_LOGS_DIR`
- `DATABASE_URL`
- `CORS_ORIGINS`
- `VITE_API_BASE_URL`

Additional useful variables present:

- `APP_NAME`
- `ENVIRONMENT`
- `COGNEE_TESTED_VERSION`
- `FALLBACK_STORE_PATH`
- `ENABLE_BACKEND_ACCESS_CONTROL`
- `LLM_TIMEOUT_SECONDS`
- `HUGGINGFACE_TOKENIZER`
- `MEMORY_MAX_LENGTH`
- `API_TIMEOUT_SECONDS`

## Duplicated or unnecessary files

- `.venv/`, `.pytest_cache/`, `frontend/node_modules/`, `frontend/dist/`, `frontend/.vite-cache/`, `backend/data/`, and `backend/logs/` are generated or local runtime artifacts.
- `forkmind.db` and `backend/test_forkmind.db` are SQLite artifacts and should not be committed.
- `backend/data/fallback_memory.json` is local fallback memory state and should not be submission source evidence.
- Existing ignored logs include Cognee preflight/lifecycle output; a new ignored log was generated during today's venv preflight.
- No obvious duplicate source modules were found.

## Files that will need changes after hackathon start

- `backend/app/services/cognee_memory.py` - disable or hard-gate silent fallback for judged real mode; adjust response normalization if real Cognee response objects require it.
- `backend/app/core/config.py` - tighten real-mode validation, Python 3.11/runtime assumptions, provider config, and possibly local-provider key handling.
- `backend/app/services/project_service.py` - align application dataset naming to `forkmind-vegas-pay` if the final required dataset must be exact.
- `backend/scripts/cognee_real_preflight.py` - rerun and update only if real Cognee config exposes new blockers.
- `backend/scripts/cognee_lifecycle_probe.py` - run under real mode and adjust only if real API behavior requires it.
- `backend/tests/test_cognee_adapter.py` - extend the optional real test to cover improve, restart recall, and forget.
- `backend/tests/test_api_flow.py` - add a guarded real-mode API acceptance path once real Cognee is configured.
- `demo/run_acceptance.ps1` - optionally fail fast if `cognee.real_ready` is false for the final judged run.
- `docker-compose.yml` and `backend/Dockerfile` - verify Python 3.11 container path and provider env wiring once Docker daemon is running.
- `README.md` - update with verified real-Cognee claims only, screenshots, and remove the trailing encoded artifact.
- `IMPLEMENTATION_STATUS.md` - update with post-start verified results only.
- `AI_USAGE_DISCLOSURE.md` - complete final disclosure after post-start implementation and verification.

## Eligibility evidence

Git evidence observed before creating the prep reports:

- Current branch: `main`
- Current commit: `e0f39493bc5a4f24501bdacae8525aad7838f80c`
- Latest commit date: `2026-06-26T22:32:38+05:30`
- Existing tags: none
- Remote: `origin https://github.com/Richy-coder171/Forkmind-.git`
- Uncommitted files before writing prep docs: none

Expected uncommitted files after this prep task:

- `PRE_HACKATHON_AUDIT.md`
- `ENVIRONMENT_STATUS.md`
- `CODEX_COGNEE_PLUGIN_SETUP.md`
- `HACKATHON_START_CHECKLIST.md`

Suggested transparent pre-hackathon snapshot commands, not run today:

```powershell
git status
git add .
git commit -m "Pre-hackathon ForkMind learning prototype"
git tag pre-hackathon-prototype
git push origin --all
git push origin --tags
```
