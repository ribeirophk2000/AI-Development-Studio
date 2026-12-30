"""Safety checks for commands and workspace changes produced by agents."""
from __future__ import annotations
from pathlib import Path
import shutil
import sys

DEFAULT_EXECUTABLES = frozenset({"python", "python3", "py", "opencode"})
PROTECTED_NAMES = frozenset({".git", ".env", "credentials.json"})
PROTECTED_SUFFIXES = frozenset({".sqlite", ".sqlite3", ".db", ".key", ".pem"})

def validate_workspace(workspace, root):
    path, base = Path(workspace).resolve(), Path(root).resolve()
    if path == base or base not in path.parents:
        raise PermissionError("workspace must be an isolated child of the workspace root")
    return path

def validate_command(argv, allowed=DEFAULT_EXECUTABLES):
    if not isinstance(argv, list) or not argv or any(not isinstance(x, str) or not x for x in argv):
        raise ValueError("command must be a non-empty argv list")
    executable = Path(argv[0]).name.lower()
    if executable not in {Path(str(x)).name.lower() for x in allowed} and not ("python" in allowed and Path(argv[0]).resolve() == Path(sys.executable).resolve()):
        raise PermissionError(f"executable is not trusted: {executable}")
    if not shutil.which(argv[0]) and not Path(argv[0]).is_file():
        raise FileNotFoundError(argv[0])
    return argv

def inspect_changes(workspace, allowed_paths=None):
    """Return changed paths and reject protected or out-of-policy changes."""
    import subprocess
    result = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=workspace,
                            capture_output=True, text=True, check=True)
    changed = []
    for line in result.stdout.splitlines():
        if len(line) < 4: continue
        name = line[3:].strip().split(" -> ")[-1]
        rel = Path(name)
        if rel.parts and (rel.parts[0] in PROTECTED_NAMES or rel.name in PROTECTED_NAMES or rel.suffix in PROTECTED_SUFFIXES):
            raise PermissionError(f"protected path modified: {name}")
        if allowed_paths and not any(rel == Path(p) or Path(p) in rel.parents for p in allowed_paths):
            raise PermissionError(f"unauthorized path modified: {name}")
        changed.append(name)
    return changed
