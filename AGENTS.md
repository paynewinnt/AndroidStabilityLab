# AGENTS.md

## Project

Android Stability Lab is a local-first Python 3.12+ Android stability and ADB lab. Primary entry points are `python -m stability.cli` and `python -m stability.cli serve-web`.

## Setup

- Work from the repository root.
- Create the local environment with `python3 -m venv .venv`.
- Install development dependencies with `./.venv/bin/python -m pip install -r requirements-dev.txt`.
- Always set `PYTHONPATH=.` for local CLI and test commands.

## Commands

- CLI help: `PYTHONPATH=. ./.venv/bin/python -m stability.cli --help`
- Web portal: `PYTHONPATH=. ./.venv/bin/python -m stability.cli serve-web --host 127.0.0.1 --port 8030`
- Web assets: `npm install`, then `npm run build:web`
- Devices: `adb devices`, then `PYTHONPATH=. ./.venv/bin/python -m stability.cli list-devices --sync`
- Unit tests: `PYTHONPATH=. ./.venv/bin/python -m unittest discover -s tests -v`
- Focused pytest: `PYTHONPATH=. ./.venv/bin/python -m pytest tests/test_task_service.py`
- Lint: `./.venv/bin/python -m ruff check .`
- Format: `./.venv/bin/python -m ruff format .`
- Type check when relevant: `./.venv/bin/python -m pyright`

## Smoke

- Syntax-check edited shell scripts with `bash -n scripts/<script>.sh`.
- Non-device smoke: `bash scripts/verify_v1_acceptance.sh`, `bash scripts/verify_cli_query_smoke.sh`, `bash scripts/verify_web_portal_smoke.sh`.
- Real-device smoke requires explicit package, device, APK, or activity args and `adb` in `PATH`; verify with `adb devices` first.
- Device-facing changes should run the relevant smoke if a safe device is available; otherwise state why it was not run.

## Conventions

- Keep runtime data, reports, screenshots, bugreports, APKs, logs, device IDs, webhook secrets, and internal endpoints out of git.
- Put sanitized examples under `runtime.example/` or `tests/fixtures/`.
- Prefer service or runner tests that mirror changed behavior; keep CLI and Web output contracts stable.
- Use `time.monotonic()` for durations and make cleanup/retry behavior explicit.
- For long runs, log to `/tmp` or project runtime output and summarize artifacts plus the failing tail.
