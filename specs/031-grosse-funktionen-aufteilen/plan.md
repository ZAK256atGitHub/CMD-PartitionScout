# Implementation Plan: Große Funktionen aufteilen

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/031-grosse-funktionen-aufteilen/spec.md`

## Summary

Sechs Funktionen über der Komplexität 15 werden ohne Änderung des Verhaltens in benannte Teilschritte zerlegt: `build_disk_layouts` (19), `_step_partition_table` (17) samt Aufteilung von `analysis_log.py` in ein Paket, `build_scenario` (49), `scenario_from_dict` (28), `_installs` (20) und die Testhilfe `assert_view_hints_in_log` (19). Danach setzt ruff die Grenze 15 durch (Regel C901), nur der Petspeed-Decompiler ist ausgenommen.

Vorgehen je Teil: **erst absichern, dann umbauen**. `disk_set.py` ist durch die Mutationstests aus Spec 030 abgesichert. Die Meldung „ohne Test“ im Vorversuch war eine veraltete Testzuordnung von mutmut, keine Testlücke (research R1). Analyse-Log und Generator bekommen vor dem Umbau Vergleichsdateien, die den gesamten sichtbaren Inhalt festhalten (R4, R5), sowie Tests für die bisher ungetesteten Zweige. Am Ende baut der Generator alle Szenarien mit echtem VICE neu und meldet für jedes `UNVERÄNDERT` (R7).

## Technical Context

**Language/Version**: Python ≥ 3.10 für App und Tests, ≥ 3.11 für den Testdaten-Generator (tomllib). Entwickelt mit Python 3.14.

**Primary Dependencies**: keine neuen. ruff (Regel C901 kommt dazu), mypy, pytest, pytest-cov, mutmut 3.10.

**Storage**: neue eingecheckte Vergleichsdateien unter `tests/snapshots/` (`analysis_log-*.json`, `build-*.json`, `scenarios.json`). `test_data/real/` bleibt unverändert.

**Testing**: pytest. Neu: `tests/test_analysis_log_snapshots.py`, `tests/test_vice_testdata_build_snapshots.py`; Ergänzungen in `tests/test_vice_testdata_build.py`, `tests/test_vice_testdata_units.py`, `tests/test_check.py`, `tests/test_mutation_tool.py`, `tests/test_analysis_log.py` (Teilprüfungen der Abdeckungsregel).

**Target Platform**: Entwicklungsrechner unter Linux. Die App bleibt plattformunabhängig.

**Project Type**: Desktop-Anwendung (PySide6) mit Entwicklerwerkzeugen.

**Performance Goals**: `python -m tools.check` höchstens 35 s langsamer (heute 35,8 s für pytest; Grenze nach speckit-analyze P1 und bei T023 wegen `viele_luns` angehoben). Laufzeit der App unverändert.

**Constraints**:
- Kein Unterschied in Ansichten, Analyse-Log, Glossar und Generator-Meldungen (FR-001, FR-005, FR-007).
- Absicherungstests entstehen vor dem jeweiligen Umbau und werden danach nicht geändert, außer an Importen (FR-006, SC-007).
- Kommentare und Docstrings englisch, Meldungen deutsch (CLAUDE.md).
- `python -m tools.check` ist nach jedem Teil grün; die ruff-Regel kommt erst zum Schluss.

**Scale/Scope**: 6 Funktionen, 1 Datei → Paket mit 9 Modulen, ca. 4 neue Testdateien bzw. -gruppen, 18 Szenarien in den Vergleichsdateien.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist nur die unausgefüllte Vorlage. Maßgeblich sind die Regeln in CLAUDE.md:

| Regel (CLAUDE.md) | Prüfung | Ergebnis |
|---|---|---|
| Neue Features mit Spec-Kit-Durchlauf | Spec 031, auf Wunsch des Anwenders, obwohl Refactoring | ✅ |
| Nur lokal, kein Push, Arbeit auf `master` | keine Remote-Schritte geplant | ✅ |
| Kommentare englisch, Oberfläche/Meldungen deutsch | neue Module englisch kommentiert; Texte werden verschoben, nicht geändert | ✅ |
| Analyse-Log mitziehen | Auswertung ändert sich nicht; Log-Inhalt per Vergleichsdateien gesichert (R4); Verweise in CLAUDE.md werden auf das Paket angepasst (R9) | ✅ geprüft, Inhalt nicht betroffen |
| Reihenfolge der Auswertung nur in `analyse_disk_set` | bleibt unberührt | ✅ |
| Offene Punkte in `docs/OFFENE_PUNKTE.md` | Abhaken und Decompiler-Punkt ergänzen (FR-010) | ✅ |

**Nach Phase 1**: unverändert erfüllt. Das Paket `analysis_log/` behält den Importpfad ([contracts/analysis-log-package.md](contracts/analysis-log-package.md)), daher keine Änderung an `disk_set_analysis.py`, `main_window.py` oder `tools/vice_testdata/evaluate.py`.

## Project Structure

### Documentation (this feature)

```text
specs/031-grosse-funktionen-aufteilen/
├── spec.md
├── plan.md              # diese Datei
├── research.md          # R1–R10
├── data-model.md        # Zwischenobjekte, Vergleichsdateien
├── quickstart.md        # Prüfschritte
├── contracts/
│   └── analysis-log-package.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── disk_set.py                  # build_disk_layouts → _place_disks, _owned_ends, _display_extent, _disk_notes (R2)
└── analysis_log/                # vorher analysis_log.py (R3)
    ├── __init__.py              # öffentliche Namen, __all__
    ├── model.py
    ├── glossary.py
    ├── drafts.py
    ├── steps_open.py            # Schritte 1–4
    ├── steps_config.py          # Schritte 5–6
    ├── steps_partitions.py      # Schritt 7, _step_partition_table aufgeteilt
    ├── steps_layout.py          # Schritte 8–10
    ├── build.py                 # build_open_log, build_failed_open_log
    └── export.py                # log_to_text, log_to_markdown

tools/
├── mutation.py                  # Hinweis bei „ohne Test“ (R1)
└── vice_testdata/
    ├── build.py                 # build_scenario → _ScenarioBuild (R6)
    └── scenario.py              # scenario_from_dict, _installs in Teilprüfungen (R6)

tests/
├── log_coverage.py              # assert_view_hints_in_log in Teilprüfungen (R10)
├── test_analysis_log_snapshots.py        # neu (R4)
├── test_vice_testdata_build_snapshots.py # neu (R5)
├── test_vice_testdata_build.py  # Pipeline mit Aufzeichnung, Tests für Fehlerwege (R5)
├── test_vice_testdata_units.py  # alle Meldungen von scenario_from_dict/_installs (R5)
├── test_check.py                # Test der Grenze 15 (R8)
├── test_mutation_tool.py        # Hinweis bei „ohne Test“ (R1)
└── snapshots/                   # analysis_log-*.json, build-*.json, scenarios.json

pyproject.toml                   # C90, max-complexity = 15, Ausnahme Decompiler (R8)
CLAUDE.md, docs/OFFENE_PUNKTE.md, docs/MUTATIONSTESTS.md
```

**Structure Decision**: bestehende Struktur, einzige strukturelle Änderung ist `analysis_log.py` → Paket `analysis_log/` mit gleichem Importpfad.

## Reihenfolge der Umsetzung

1. **US1 `disk_set.py`** (P1): `mutants/` löschen, Ausgangslauf `disk_set*` (erwartet 0/0), aufteilen nach R2, Lauf wiederholen nach frischer Zuordnung. Hinweis in `tools/mutation.py` und `docs/MUTATIONSTESTS.md` (R1).
2. **US3 Analyse-Log** (P2): Vergleichsfälle und -dateien anlegen und auf 100 % Zweige bringen (R4) → einchecken → Paket bilden (R3) → `_step_partition_table` aufteilen → `assert_view_hints_in_log` aufteilen (R10) → CLAUDE.md (R9).
3. **US2 Generator** (P2): Lückentests und Vergleichsdateien (R5) → einchecken → `scenario_from_dict`, `_installs` aufteilen → `build_scenario` aufteilen (R6) → Lauf mit echtem VICE (R7).
4. **US4 ruff-Regel** (P3): Regel und Ausnahme (R8), Test in `tests/test_check.py`.
5. **Abschluss**: `docs/OFFENE_PUNKTE.md` (FR-010), Nachträge in research.md (R1, R7), quickstart.md durchgehen.

Zwischen den Schritten bleibt `python -m tools.check` grün. Absichern und Umbauen sind getrennte Schritte, damit sichtbar bleibt, dass die Tests vor dem Umbau entstanden sind (FR-006).

## Complexity Tracking

Keine Verstöße gegen die Regeln aus CLAUDE.md.

| Abweichung | Warum nötig | Einfachere Alternative verworfen, weil |
|---|---|---|
| Ausnahme von C901 für den Petspeed-Decompiler | `render` (74) und `decode` (28) aufzuteilen wäre ein eigenes Vorhaben; der Decompiler soll ohnehin ein eigenes Repo bekommen | Grenze ohne Ausnahme würde den Umfang verdoppeln (Entscheidung des Anwenders, spec.md Clarifications) |
