# Implementation Plan: Mutationstests am Code

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/030-mutationstests-code/spec.md`

## Summary

mutmut 3.10 verändert den Code von `partition_table.py`, `disk_set.py` und `dev_block.py` und prüft, ob die Testsuite jede Veränderung bemerkt. Ein Befehl `python -m tools.mutation` startet den Lauf und fasst je Modul zusammen. Er gibt 0 nur zurück, wenn kein Mutant überlebt.

Die Probeläufe (research R3) zeigen: mutmut braucht hier getrennte Temp-Ordner je Testsitzung. Sonst räumen sich die parallelen Sitzungen gegenseitig die Ordner weg, und Mutanten gelten fälschlich als getötet. Mit der Trennung überleben heute 397 von 2529 Mutanten (R6), davon 254 in `dev_block.py` und etwa ein Drittel in Texten für den Anwender. Sie werden durch neue Tests getötet: Vergleichsdateien für Textlisten (R7), gezielte Tests für Grenzen, Zahlen und Werte. Wirklich äquivalente Mutanten kommen mit Begründung als `# pragma: no mutate (equivalent: …)` aus der Wertung (R8).

## Technical Context

**Language/Version**: Python ≥ 3.10 (App, Tests, `tools/mutation.py`). Entwickelt und gemessen mit Python 3.14.

**Primary Dependencies**: neu als Entwicklungsabhängigkeit `mutmut>=3.10,<3.11` (zieht `click`, `libcst`, `textual`, `setproctitle` nach). Sonst unverändert (PySide6, pytest, ruff, mypy).

**Storage**: Arbeitsordner `mutants/` im Projektordner (git-ignoriert, nicht eingecheckt). Neu eingecheckt sind Vergleichsdateien `tests/snapshots/*.json`.

**Testing**: pytest. Neu: `tests/test_mutation_tool.py` (Skript und Ausnahmeregeln), `tests/snapshots.py` (Hilfe für Vergleichsdateien), Ergänzungen in `tests/test_partition_table.py`, `tests/test_disk_set.py`, `tests/test_dev_block.py` und bei Bedarf weiteren Testdateien.

**Target Platform**: Entwicklungsrechner unter Linux (gemessen), Windows und macOS laut mutmut unterstützt (nicht ausprobiert, Spec Assumptions).

**Project Type**: Desktop-Anwendung, hier nur Entwicklerwerkzeug und Tests.

**Performance Goals**: vollständiger Lauf ≤ 30 min unter Linux (SC-004, heute ~20 min). `python -m tools.check` ≤ 5 s langsamer (SC-005).

**Constraints**:
- `src/`, `tests/`, `test_data/` bleiben durch den Lauf unverändert (FR-004).
- Der normale Testlauf verhält sich wie bisher. Die Änderungen an `conftest.py` greifen nur, wenn `MUTANT_UNDER_TEST` gesetzt ist.
- Kommentare englisch, Ausgaben des Skripts deutsch (CLAUDE.md).

**Scale/Scope**: 3 Module, 2529 Mutanten, 397 Überlebende als Ausgangslage. Erwartet werden einige Dutzend neue Tests und 3 bis 6 Vergleichsdateien.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist nur die Vorlage ohne Grundsätze. Als Prüfsteine gelten die Regeln aus CLAUDE.md:

| Regel | Status |
|---|---|
| Neues Entwicklerwerkzeug mit komplettem Spec-Kit-Durchlauf | ✅ Spec, Plan, danach Tasks und Implement |
| Nur lokal, kein Push, Commit nur auf Wunsch, auf `master` | ✅ |
| Kommentare und Docstrings englisch, Ausgaben und Docs deutsch | ✅ Begründungen der Ausnahmen englisch (R8), Ausgabe von `tools/mutation.py` deutsch |
| Analyse-Log bei Änderungen an der Auswertung mitziehen | ✅ nicht betroffen (R10). Für jeden Bugfix aus einem Überlebenden erneut prüfen |
| Offene Punkte in `docs/OFFENE_PUNKTE.md` pflegen | ✅ Punkt abhaken, Befunde eintragen (FR-010) |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/030-mutationstests-code/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── mutation-command.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
pyproject.toml                  # mutmut in dev, [tool.mutmut], ruff extend-exclude "mutants"
requirements-lock.txt           # mutmut und transitive Abhängigkeiten
.gitignore                      # mutants/
tools/
└── mutation.py                 # neu: python -m tools.mutation (R9)
src/cmd_partitionscout/
├── partition_table.py          # nur Ausnahmen (pragma) und ggf. Bugfixes
├── disk_set.py                 # nur Ausnahmen (pragma) und ggf. Bugfixes
└── dev_block.py                # DevBlock.byte entfernen (R11), Ausnahmen
tests/
├── conftest.py                 # Trennung/Aufräumen unter mutmut (R3), copy_sparse nutzen
├── real_images.py              # copy_sparse (R3)
├── mutations.py                # copy_sparse statt shutil.copyfile
├── test_mutations.py           # copy_sparse statt copyfile/write_bytes
├── snapshots.py                # neu: Vergleich mit tests/snapshots/*.json (R7)
├── snapshots/                  # neu: Vergleichsdateien
├── test_mutation_tool.py       # neu: Skript, Zusammenfassung, Ausnahmeregeln
├── test_partition_table.py     # neue Tests
├── test_disk_set.py            # neue Tests
└── test_dev_block.py           # neue Tests
docs/
├── MUTATIONSTESTS.md           # neu: Anleitung (FR-009)
├── OFFENE_PUNKTE.md            # Punkt abhaken, Ergebnis (FR-010)
└── SPEC_ABDECKUNG.md           # Testzahl nachführen (FR-010)
README.md                       # ein Verweis auf docs/MUTATIONSTESTS.md
```

**Structure Decision**: Das Skript liegt neben `tools/check.py` und ist wie dieses gebaut. Die Testinfrastruktur bleibt in `tests/`. Vergleichsdateien liegen unter `tests/snapshots/` und werden mit `also_copy` nicht extra kopiert, weil mutmut `tests/` ohnehin kopiert.

## Vorgehen

1. **Einrichtung** (FR-001 bis FR-004): Abhängigkeit und Lock-Datei, `[tool.mutmut]`, `.gitignore`, ruff. Dazu die Testinfrastruktur aus R3 (`copy_sparse`, Trennung je Sitzung, Aufräumen je Test). Prüfung: `python -m tools.check` grün und nicht langsamer, ein Lauf liefert die Ausgangslage aus R6.
2. **Skript** `tools/mutation.py` mit Tests (FR-005, R9), Contract in [contracts/mutation-command.md](contracts/mutation-command.md).
3. **Toter Code**: `DevBlock.byte` entfernen (R11).
4. **Überlebende töten**, je Modul nacheinander, kleinstes zuerst (`partition_table.py` → `disk_set.py` → `dev_block.py`). Je Modul:
   - Vergleichsdateien für Textlisten (R7);
   - gezielte Tests für Grenzen, Zahlen, `None`-Werte;
   - Ausnahmen nur für nachweislich äquivalente Mutanten (R8);
   - Lauf nur für das Modul (`python -m tools.mutation "cmd_partitionscout.<modul>*"`), bis keiner überlebt.
   - Findet sich ein echter Fehler: Bugfix mit Analyse-Log-Prüfung oder offener Punkt (FR-008).
5. **Gegenprobe** der Zählung (Spec, Edge Cases): Stichprobe von 10 getöteten Mutanten je Modul von Hand in eine Kopie einbauen (`mutmut apply` in einem Wegwerf-Klon) und prüfen, dass die Suite rot wird. So ist ausgeschlossen, dass wie in R3 Infrastrukturfehler als getötet zählen.
6. **Abschluss**: vollständiger Lauf mit Laufzeit, `docs/MUTATIONSTESTS.md`, README-Verweis, `docs/OFFENE_PUNKTE.md`, `docs/SPEC_ABDECKUNG.md`.

## Complexity Tracking

Keine Verstöße. Die Ergänzungen in `tests/conftest.py` (R3) sind nötig, damit die Ergebnisse stimmen. Sie greifen nur unter mutmut.
