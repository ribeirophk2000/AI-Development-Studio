"""Coding-agent adapters. OpenCode is invoked as a real CLI, never as text-only generation."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json
from .executor import ExecutionController
from .safety import validate_command, inspect_changes

@dataclass
class AgentResult:
    status: str
    command: list[str]
    output: str
    changed_files: list[str]
    error: str | None = None

class OpenCodeCLI:
    def __init__(self, model="ollama/qwen3.5:9b", executable="opencode", timeout=900):
        self.model=model; self.executable=executable; self.timeout=timeout

    def command(self, prompt):
        # These flags are documented by OpenCode's `run --help`: run is
        # non-interactive, --model is explicit, --format json is scriptable,
        # --auto permits the coding tools, and --standalone avoids shared state.
        return [self.executable, "run", "--standalone", "--auto", "--format", "json",
                "--model", self.model, "--agent", "build", str(prompt)]

    def run(self, workspace, prompt, allowed_paths=None, cancel=None, heartbeat=None):
        command=validate_command(self.command(prompt), {self.executable})
        result=ExecutionController(self.timeout).run(workspace, command, heartbeat, cancel)
        changed=[]
        if result["status"] == "completed": changed=inspect_changes(workspace, allowed_paths)
        return AgentResult(result["status"], command, result.get("output", ""), changed, result.get("error"))

class FixtureCodingAgent:
    """Deterministic test adapter with the same edit-and-inspect contract."""
    def __init__(self, command, timeout=30): self.command=command; self.timeout=timeout
    def run(self, workspace, prompt="", allowed_paths=None, cancel=None, heartbeat=None):
        command=validate_command(self.command)
        result=ExecutionController(self.timeout).run(workspace, command, heartbeat, cancel)
        changed=[]
        if result["status"] == "completed": changed=inspect_changes(workspace, allowed_paths)
        return AgentResult(result["status"], command, result.get("output", ""), changed, result.get("error"))

def agent_for(spec):
    config=spec.get("agent") or {}
    if config.get("type") == "fixture": return FixtureCodingAgent(config["command"], config.get("timeout_seconds", 30))
    if config.get("type") == "opencode": return OpenCodeCLI(config.get("model", "ollama/qwen3.5:9b"), config.get("executable", "opencode"), config.get("timeout_seconds", spec.get("timeout_seconds", 900)))
    return None
