"""The log as plain text (research R8) and as Markdown (saved file, Spec 017 FR-026).
"""

from __future__ import annotations

from cmd_partitionscout.analysis_log.model import AnalysisLog, ERROR, HINT, INFO, SEVERITY_TEXTS
from cmd_partitionscout.analysis_log.drafts import plural


# --- plain text (research R8) ----------------------------------------------

TIME_FORMAT = "%d.%m.%Y %H:%M:%S"


def _line(indent: int, number: str, severity: str, text: str, values: str) -> str:
    line = f"{'  ' * indent}{number}  [{SEVERITY_TEXTS[severity]}]  {text}"
    return f"{line}  |  {values}" if values else line


def log_to_text(log: AnalysisLog) -> str:
    outcome = "erfolgreich" if log.success else "fehlgeschlagen"
    lines = [
        f"Analyse: {log.file_name}",
        f"Datei: {log.file_path}",
        f"Geöffnet: {log.opened_at.strftime(TIME_FORMAT)}",
        f"Ergebnis: {outcome} – {plural(log.hint_count, 'Hinweis', 'Hinweise')}, "
        f"{plural(log.error_count, 'Fehler', 'Fehler')}",
        "",
    ]
    for step in log.steps:
        lines.append(_line(0, str(step.number), step.severity, f"{step.title}: {step.result}", step.values))
        lines.extend(f"    ({text})" for text in step.explanations)
        for entry in step.entries:
            lines.append(_line(1, entry.number, entry.severity, entry.text, entry.values))
            lines.extend(f"      ({text})" for text in entry.explanations)
    return "\n".join(lines) + "\n"


# --- Markdown (saved file) -------------------------------------------------

SEVERITY_MARKS = {INFO: "ℹ️ Info", HINT: "⚠️ Hinweis", ERROR: "❌ Fehler"}


def _cell(text: str) -> str:
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def _code(values: str) -> str:
    return f"`{values}`" if values else ""


def log_to_markdown(log: AnalysisLog) -> str:
    """The log as a structured Markdown document (saved file, Spec 017 FR-026)."""
    outcome = "erfolgreich" if log.success else "fehlgeschlagen"
    lines = [
        f"# Analyse: {log.file_name}",
        "",
        f"- **Datei:** `{log.file_path}`",
        f"- **Geöffnet:** {log.opened_at.strftime(TIME_FORMAT)}",
        f"- **Ergebnis:** {outcome} – {plural(log.hint_count, 'Hinweis', 'Hinweise')}, "
        f"{plural(log.error_count, 'Fehler', 'Fehler')}",
        "",
        "## Übersicht",
        "",
        "| Nr. | Stufe | Schritt | Ergebnis |",
        "|----:|-------|---------|----------|",
    ]
    for step in log.steps:
        lines.append(f"| {step.number} | {SEVERITY_MARKS[step.severity]} | "
                     f"[{_cell(step.title)}](#schritt-{step.number}) | {_cell(step.result)} |")

    glossary: list[str] = []
    for step in log.steps:
        glossary.extend(step.explanations)
        lines += [
            "",
            f'<a id="schritt-{step.number}"></a>',
            "",
            f"## {step.number}. {step.title}",
            "",
        ]
        facts = [f"**Stufe:** {SEVERITY_MARKS[step.severity]}"]
        if step.hint_count or step.error_count:
            facts.append(f"**Hinweise:** {step.hint_count} · **Fehler:** {step.error_count}")
        if step.values:
            facts.append(f"**Werte:** {_code(step.values)}")
        lines += [" · ".join(facts), "", f"*{step.result}*" if step.skipped else step.result]
        if step.entries:
            lines += [
                "",
                "| Nr. | Stufe | Eintrag | Werte |",
                "|----:|-------|---------|-------|",
            ]
            for entry in step.entries:
                glossary.extend(entry.explanations)
                lines.append(f"| {entry.number} | {SEVERITY_MARKS[entry.severity]} | "
                             f"{_cell(entry.text)} | {_cell(_code(entry.values))} |")
    if glossary:
        lines += ["", "## Begriffe", ""]
        for text in glossary:
            term, _, explanation = text.partition(": ")
            lines.append(f"- **{term}:** {explanation}")
    return "\n".join(lines) + "\n"
