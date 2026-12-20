"""Severities, jump targets and the data classes of the analysis log (Spec 017).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path



# --- severities ------------------------------------------------------------

INFO = "info"
HINT = "hint"
ERROR = "error"
_RANK = {INFO: 0, HINT: 1, ERROR: 2}
SEVERITY_TEXTS = {INFO: "Info", HINT: "Hinweis", ERROR: "Fehler"}


def max_severity(*severities: str) -> str:
    return max(severities, key=lambda severity: _RANK[severity], default=INFO)


# --- targets ---------------------------------------------------------------

TARGET_SLOT = "slot"
TARGET_FIELD = "field"
TARGET_PARTITION = "partition"
TARGET_DISK = "disk"
# Spec 029: remnant of a deleted partition; value = its number in the table.
TARGET_DELETED = "deleted"

SIGNATURE_SEARCH_LIMIT = 100
MAX_SCSI_ID = 6
MAX_LUN = 7


@dataclass(frozen=True)
class LogTarget:
    kind: str
    value: int


# --- model -----------------------------------------------------------------

@dataclass(frozen=True)
class LogEntry:
    number: str
    severity: str
    text: str
    values: str = ""
    target: LogTarget | None = None
    explanations: tuple[str, ...] = ()


@dataclass(frozen=True)
class LogStep:
    number: int
    title: str
    result: str
    values: str = ""
    own_severity: str = INFO
    entries: tuple[LogEntry, ...] = ()
    skipped: bool = False
    explanations: tuple[str, ...] = ()

    @property
    def severity(self) -> str:
        return max_severity(self.own_severity, *(entry.severity for entry in self.entries))

    @property
    def hint_count(self) -> int:
        return sum(1 for entry in self.entries if entry.severity == HINT)

    @property
    def error_count(self) -> int:
        return sum(1 for entry in self.entries if entry.severity == ERROR)

    @property
    def expanded_initially(self) -> bool:
        return self.severity == ERROR


@dataclass(frozen=True)
class AnalysisLog:
    file_name: str
    file_path: Path
    opened_at: datetime
    success: bool
    steps: tuple[LogStep, ...] = ()

    @property
    def entry_count(self) -> int:
        return len(self.steps) + sum(len(step.entries) for step in self.steps)

    @property
    def hint_count(self) -> int:
        return sum(step.hint_count + (step.own_severity == HINT) for step in self.steps)

    @property
    def error_count(self) -> int:
        return sum(step.error_count + (step.own_severity == ERROR) for step in self.steps)
