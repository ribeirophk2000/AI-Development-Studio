# AI Development Studio V1 Progress

Branch: feat/autonomous-development-v1

## Milestone 1 — backend vertical slice

Implemented in the current workspace:

- Persistent SQLite assignment queue and append-only assignment events.
- Deterministic argv-only Python execution with timeout and cancellation.
- Local Ollama and OpenCode HTTP provider adapters with bounded payloads/timeouts.
- Per-assignment isolated workspaces and Git baseline/checkpoint commits.
- Independent validation commands, separate from provider output.
- Bounded automatic retries and restart recovery.
- Pause/cancel request persistence.
- Automatic continuation assignment creation.
- JSON execution reports.
- Standard-library regression tests.

Validated milestone:

    python -W error::ResourceWarning -m unittest discover -s tests -q
    python -m compileall -q .
    git diff --check

## Milestone 5 — local model and Windows acceptance tooling

Added an allowlisted `ModelManager` for `studio-agent` and `studio-agent-9b`, availability checks against Ollama `/api/tags`, and evidence-backed performance recording. Added PowerShell 5.1-compatible `Install.ps1`, `Verify-Studio.ps1`, `Accept-Studio.ps1`, and `Launch.cmd`. They detect tools, never download models automatically, run bounded tests, and use disposable acceptance workspaces.

Evidence: 13 regression tests passed, compilation passed, and whitespace validation passed. Live Windows execution remains owner-side verification.

Result: baseline implementation was committed at `4064d98689a8b260466e21f4c31de46f1b103dbe`.

## Milestone 2 — coding-agent execution and process supervision

Implemented:

- `aidev/agent.py` invokes OpenCode's documented non-interactive `opencode run` CLI with a fresh session, explicit `ollama/<model>`, `--format json`, `--agent build`, `--auto`, and `--standalone` arguments. Agent output is consumed as an execution result; it is not discarded.
- Deterministic fixture coding agent for independent tests, including actual file edits in an isolated Git workspace.
- Thread-drained subprocess output, bounded buffers, deadline enforcement while silent, responsive cancellation, process-group/tree termination, and reader cleanup in `aidev/executor.py`.
- Trusted executable checks, workspace containment, protected paths, allowed-path inspection, and rejection of unauthorized changes in `aidev/safety.py`.
- Durable per-attempt JSON reports under `reports/attempts/` plus the current assignment report.
- Validation and Git checkpoint remain independent and happen only after accepted changes.

Evidence:

    python -W error::ResourceWarning -m unittest discover -s tests -v
    # 10 tests passed in 1.701 seconds
    python -m compileall -q aidev tests
    git diff --check

The environment does not have `opencode` or `ollama` installed (`command -v` returned no executable), so live provider execution remains unverified. The deterministic fixture proves the complete edit → independent validation → checkpoint cycle. OpenCode CLI arguments were checked against the official CLI documentation; no `/v1/generate` endpoint is used by the coding-agent path.

## Milestone 3 — local API and admission controls

Implemented `aidev/api.py` with local-only health, capabilities, assignment listing/creation/detail, and cancellation endpoints. `aidev/resources.py` now provides conservative bounded concurrency admission. Added a Windows GitHub Actions workflow pinned to Python 3.13 and an owner-side `scripts/verify_windows.ps1` command.

Evidence:

    python -W error::ResourceWarning -m unittest discover -s tests -v
    # 12 tests passed in 2.429 seconds
    python -m compileall -q aidev tests

The API reports paper-only operation, no paid providers, argv-only execution, isolated workspaces, independent validation, and the explicit live-provider verification limitation.

## Milestone 4 — missions and persistent intelligence

Added additive SQLite tables for deadline-bound missions, mission assignment dependencies, and evidence-backed intelligence. Mission durations support 15m, 1h, 4h, 8h, and custom seconds. The worker checks absolute UTC mission deadlines independently of model output. Deterministic decomposition validates assignment shape and dependency ordering before enqueueing. Successful and failed outcomes can be recorded as intelligence findings with evidence and confidence; this stores retrieval context and does not retrain any model.

Added `API_CONTRACT.md`, `SECURITY_MODEL.md`, and `IMPLEMENTATION_REPORT.md` for frontend integration, explicit isolation limits, and verified evidence.

Evidence:

    python -W error::ResourceWarning -m unittest discover -s tests -v
    # 13 tests passed in 2.115 seconds
    python -m compileall -q aidev tests
    git diff --check

## Continuation instructions

1. Run the validation command above.
2. Commit this milestone and push it to feat/autonomous-development-v1.
3. Add the HTTP API and service process as the next milestone.
4. Preserve the SQLite schema with additive migrations only.
5. Never add credentials, paid providers, arbitrary shell execution, or changes to AI-Trading-Studio.

## Outstanding requirements

- HTTP API and local dashboard contract.
- Provider health/capability endpoints.
- Resource admission and process supervision.
- Master acceptance launcher and Windows PowerShell verification.
- More detailed checkpoint records and report exports.
