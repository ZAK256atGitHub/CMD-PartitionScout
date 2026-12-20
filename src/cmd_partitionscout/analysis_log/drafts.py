"""Drafts of steps and entries, their numbering and the formatting helpers shared by the steps.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Sequence

from cmd_partitionscout.dev_block import (
    DevBlock,
    DevBlockField,
)
from cmd_partitionscout.disk_layout import format_size
from cmd_partitionscout.disk_set import BLOCK_SIZE
from cmd_partitionscout.analysis_log.model import INFO, LogEntry, LogStep, LogTarget
from cmd_partitionscout.analysis_log.glossary import explain


# --- formatting helpers ----------------------------------------------------

def plural(count: int, singular: str, plural: str) -> str:
    return f"{count} {singular if count == 1 else plural}"


def file_offset(offset: int) -> str:
    return f"Datei ${offset:06X}"


def cmd_offset(offset: int, length: int = 1) -> str:
    if length <= 1:
        return f"${offset:04X}"
    return f"${offset:04X}–${offset + length - 1:04X}"


def raw_text(raw: bytes) -> str:
    if len(raw) == 1:
        return f"Byte ${raw[0]:02X}"
    return "Bytes " + " ".join(f"${value:02X}" for value in raw)


def join_values(*parts: str) -> str:
    return " · ".join(part for part in parts if part)


def blocks_text(count: int) -> str:
    return f"{plural(count, 'Block', 'Blöcke')} ({format_size(count * BLOCK_SIZE)})"


# --- drafts ----------------------------------------------------------------

@dataclass
class EntryDraft:
    severity: str
    text: str
    values: str = ""
    target: LogTarget | None = None


@dataclass
class StepDraft:
    title: str
    result: str
    values: str = ""
    severity: str = INFO
    entries: list[EntryDraft] = field(default_factory=list)
    skipped: bool = False

    def add(self, severity: str, text: str, values: str = "", target: LogTarget | None = None) -> None:
        self.entries.append(EntryDraft(severity, text, values, target))


def finish(drafts: Sequence[StepDraft]) -> tuple[LogStep, ...]:
    """Number the steps and entries and attach the glossary explanations."""
    explained: set[str] = set()
    steps = []
    for number, draft in enumerate(drafts, start=1):
        step_explanations = explain(f"{draft.title} {draft.result}", explained)
        entries = tuple(
            LogEntry(
                number=f"{number}.{index}",
                severity=entry.severity,
                text=entry.text,
                values=entry.values,
                target=entry.target,
                explanations=explain(entry.text, explained),
            )
            for index, entry in enumerate(draft.entries, start=1)
        )
        steps.append(LogStep(
            number=number,
            title=draft.title,
            result=draft.result,
            values=draft.values,
            own_severity=draft.severity,
            entries=entries,
            skipped=draft.skipped,
            explanations=step_explanations,
        ))
    return tuple(steps)


def skipped_step(title: str, reason: str) -> StepDraft:
    return StepDraft(title, f"Übersprungen: {reason}", skipped=True)


# --- step titles -----------------------------------------------------------

STEP_TITLES = (
    "Datei prüfen",
    "Zugehörige LUN-Dateien suchen",
    "Dateien sperren",
    "CMD-HD-Signatur suchen",
    "Konfigurationsblock lesen",
    "Laufwerkstabelle auswerten",
    "Partitionstabelle lesen",
    "Datenträger anordnen",
    "Partitionen den Datenträgern zuordnen",
    "Ergebnis",
)


# --- shared by several steps ----------------------------------------------

# Offset of the signature relative to X*$200 (steps 4 and 5).
SIGNATURE_OFFSET = 0x5F0


def config_field(dev_block: DevBlock, offset: int) -> DevBlockField | None:
    return next((item for item in dev_block.fields if item.offset == offset and not item.summary), None)


def deleted_count(count: int) -> str:
    """Spec 029: „1 Rest einer gelöschten Partition“ / „n Reste gelöschter Partitionen“."""
    return "1 Rest einer gelöschten Partition" if count == 1 else f"{count} Reste gelöschter Partitionen"
