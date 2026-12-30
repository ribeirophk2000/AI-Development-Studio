# AI Development Studio V1

AI Development Studio is a local orchestration service for deterministic software-development assignments. It uses SQLite for durable state, isolated workspaces, explicit Python commands, local OpenCode/Ollama providers, bounded retries, Git checkpoints, continuation links, and reports.

The V1 backend has no paid API dependency and does not execute arbitrary shell strings. Every assignment declares an executable and argument list, a workspace root, validation commands, retry/timeout limits, and whether a continuation assignment should be created.

    python -m aidev.cli init --database state/studio.sqlite --workspace-root workspaces
    python -m aidev.cli enqueue --database state/studio.sqlite --workspace-root workspaces --title "Run tests" --command python -m unittest discover -s tests -q
    python -m aidev.cli worker --database state/studio.sqlite --workspace-root workspaces

## Safety

- Local providers only; no credentials are stored or requested.
- Commands are argv arrays, never shell-evaluated strings.
- Workspaces are separate directories with a per-assignment Git checkpoint.
- Retries are bounded and persisted.
- Validation is independent of the provider response.
- Reports distinguish completed, failed, cancelled, and recovered work.

