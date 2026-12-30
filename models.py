from dataclasses import dataclass, asdict
from typing import Any

@dataclass(frozen=True)
class Assignment:
    assignment_id: str
    title: str
    command: tuple[str, ...]
    validation: tuple[tuple[str, ...], ...] = ()
    continuation_title: str | None = None
    max_attempts: int = 2
    timeout_seconds: int = 300
    provider: str = "none"
    payload: dict[str, Any] | None = None
    priority: int = 0

    def to_dict(self):
        value = asdict(self)
        value["command"] = list(self.command)
        value["validation"] = [list(row) for row in self.validation]
        return value
