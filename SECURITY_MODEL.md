# Security model

AI Development Studio is local orchestration, not a hostile-code sandbox. Commands are argv arrays and trusted executables are allowlisted, workspaces are contained below the configured workspace root, protected names and database/key files are rejected, and Git changes are inspected before checkpointing.

The current implementation does not provide kernel/container isolation. It therefore must not be pointed at production directories, credentials, or unrelated process control. Unrestricted execution requires explicit operator approval and remains disabled by default. Windows verification should run only against a disposable repository.

No paid provider fallback exists. Ollama/OpenCode availability is reported rather than silently substituted.
