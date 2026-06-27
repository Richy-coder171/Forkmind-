# ForkMind environment status

Date: 2026-06-27

| Tool | Installed | Version | Suitable | Action needed |
| ---- | --------: | ------- | -------: | ------------- |
| Git | Yes | `2.54.0.windows.1` | Yes | None. |
| Python | Yes | `3.14.3` | No | Install/use Python 3.11 for real Cognee runtime. |
| Python 3.11 | No | `py -3.11` reports no suitable runtime | No | Install Python 3.11 and create a fresh venv after hackathon start. |
| pip | Yes | `25.3` on Python 3.14 | Partial | Use Python 3.11 pip after creating the real Cognee venv. |
| Node.js | Yes | `v22.22.2` | Yes | None. |
| npm | Yes | `10.9.7` via `npm.cmd` | Yes | Use `npm.cmd`; PowerShell blocks `npm.ps1` by execution policy. |
| Docker | Yes | `29.5.2` | Partial | Start Docker Desktop/daemon before container verification. |
| Docker Compose | Yes | `v5.1.4` | Partial | Compose config works, but daemon is unavailable for running containers. |
| Codex CLI | Yes | `codex-cli 0.142.2` | Yes | None for CLI; plugin installation still needs confirmation. |

## Additional verification

- Workspace `.venv` exists and is Python `3.14.3`.
- Workspace `.venv` has `cognee==1.2.1` installed.
- System `python` does not have Cognee installed.
- Cognee preflight from `.venv` inspected live signatures for `remember`, `recall`, `improve`, and `forget`.
- Active adapter mode is fallback because `LLM_API_KEY` is missing.
- Backend tests: `12 passed, 1 skipped, 43 warnings` with `.venv` Python 3.14.3.
- Frontend build: passed with `npm.cmd run build` when run outside the sandbox.
- Docker daemon check: failed because `dockerDesktopLinuxEngine` pipe was not available.
- `codex features list` shows `hooks` as stable and enabled.
- `codex plugin`, `codex plugin marketplace add`, and `codex plugin add` commands are available.

