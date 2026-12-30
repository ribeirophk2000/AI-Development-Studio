import json
import sys
import shutil
import tempfile
from pathlib import Path

from aidev.store import TaskStore
from aidev.worker import Worker

root = Path(tempfile.mkdtemp(prefix="aidev-live-"))
source = root / "source"
source.mkdir()

(source / "calculator.py").write_text(
    "def add(a, b):\n    return 0\n",
    encoding="utf-8"
)

config = {
    "$schema": "https://opencode.ai/config.json",
    "enabled_providers": ["ollama"],
    "model": "ollama/studio-agent",
    "small_model": "ollama/studio-agent",
    "provider": {
        "ollama": {
            "npm": "@ai-sdk/openai-compatible",
            "name": "Local Ollama",
            "options": {
                "baseURL": "http://127.0.0.1:11434/v1"
            },
            "models": {
                "studio-agent": {
                    "name": "Studio Agent 4B",
                    "tool_call": True,
                    "limit": {
                        "context": 32768,
                        "output": 4096
                    }
                }
            }
        }
    },
    "permission": {
        "*": "deny",
        "read": "allow",
        "glob": "allow",
        "grep": "allow",
        "edit": {
            "*": "deny",
            "calculator.py": "allow"
        }
    }
}

(source / "opencode.json").write_text(
    json.dumps(config, indent=2),
    encoding="utf-8"
)

store = TaskStore(root / "state" / "studio.sqlite")
store.initialize()

executable = shutil.which("opencode.exe") or shutil.which("opencode.cmd")

if not executable:
    raise RuntimeError("OpenCode executable not found")

assignment = store.add({
    "title": "Live local AI calculator repair",
    "command": [sys.executable, "-c", "pass"],
    "agent": {
        "type": "opencode",
        "model": "ollama/studio-agent",
        "executable": executable,
        "timeout_seconds": 600
    },
    "payload": {
        "prompt": "Read calculator.py and fix the add function so it returns the sum of a and b. Edit only calculator.py. Do not use shell commands or modify other files."
    },
    "allowed_paths": ["calculator.py"],
    "validation": [
        [
            sys.executable,
            "-B",
            "-c",
            "from calculator import add; assert add(2,3)==5; assert add(-2,2)==0; assert add(0,0)==0; print('Independent validation passed')"
        ]
    ],
    "max_attempts": 1,
    "timeout_seconds": 600
})

print("Acceptance directory:", root, flush=True)
print("Assignment ID:", assignment, flush=True)
print("Starting local AI assignment. Allow up to 10 minutes.", flush=True)

worker = Worker(
    store,
    root / "workspaces",
    root / "reports",
    source
)

final = worker.run_one()

print(json.dumps(final, indent=2, default=str))
print("Original source:", (source / "calculator.py").read_text())
print("Reports:", root / "reports")

if final["status"] != "completed":
    raise SystemExit(1)

print("LIVE CODING ACCEPTANCE PASSED")
