# Implementation Plan: Mutationstests auf Basis echter Abbilder

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/025-mutationstests/spec.md`

## Summary

Die Testsuite beschädigt Kopien der eingecheckten VICE-Abbilder gezielt und prüft, dass die Auswertung (gleiche Reihenfolge wie die Anwendung, Nachbildung `analyse()`) nie abstürzt oder hängt, das erwartete Ergebnis liefert und jeden Hinweis der Ansichten auch im Analyse-Log zeigt.

Drei Teile:

1. **Katalog**: ca. 50 benannte Beschädigungen über sechs Szenarien (`klein`, `folgesektoren`, `alle_typen`, `hinter_dateiende`, `luns_grenze`, `viele_luns` als DHD-Datei allein). Jede hat eine Stelle relativ zu einer Struktur (aus der Auswertung des Originals ermittelt) und ein erwartetes Ergebnis: Schritt, Ergebnis des Schritts, Stufe, Stichwort.
2. **Systematischer Durchlauf**: jedes Byte von Konfigurationsblock und den ersten zwei Tabellensektoren von `folgesektoren`, je drei feste Ersatzwerte, auf einer Kopie an Ort und Stelle (research R1). Geprüft werden nur Absturzfreiheit und Laufzeit.
3. **Stichprobe im Hauptfenster**: sechs Beschädigungen, je Art eine, nur auf Absturzfreiheit (R7).

Die Vorversuche (research R4) fanden keine Abstürze, aber Lücken: Kürzere Dateien eines Laufwerks und fehlende Laufwerke in der Mitte der Tabelle erzeugen keinen Hinweis (B1, B2), und „nicht gespeicherte“ Bereiche der Grafik stehen nicht im Log. Diese werden nach FR-010 behoben (kleine Log-Ergänzungen) oder als offene Punkte eingetragen.

## Technical Context

**Language/Version**: Python ≥ 3.10 für Tests und Testhilfen (wie `tests/real_images.py`), Anwendung wie bisher.

**Primary Dependencies**: nur Standardbibliothek und das, was die Testsuite schon nutzt (pytest, PySide6 für die Stichprobe). Neu genutzt: `faulthandler` (Standardbibliothek) gegen Hänger (R2).

**Storage**: keine neuen eingecheckten Daten. Beschädigte Kopien nur in `tmp_path`; Ausgangsabbilder einmal je Testlauf in einen sitzungsweiten Ordner entpackt (R5).

**Testing**: pytest.

- neu `tests/mutations.py`: Testhilfe ohne pytest-Abhängigkeit: Strukturen eines Abbilds ermitteln, Arten von Beschädigungen, Katalog, Erwartungen.
- neu `tests/log_coverage.py`: Abdeckungsregel als Hilfsfunktion (R6), genutzt von `tests/test_analysis_log.py` und den Mutationstests.
- neu `tests/test_mutations.py`: Originale ohne Fehler, Katalog (parametrisiert, Name als Test-ID), systematischer Durchlauf, Prüfung des Katalogs selbst (Arten, Anzahl, Szenarien; SC-001).
- neu `tests/test_mutations_gui.py`: Stichprobe im Hauptfenster.
- `tests/test_analysis_log.py`: Abdeckungstest auf `log_coverage` umstellen; Tests für ergänzte Log-Einträge.

**Target Platform**: wie die Testsuite (Linux, macOS, Windows). Keine Symlinks, kein `signal.alarm`.

**Project Type**: Desktop-Anwendung; dieses Feature ändert vor allem Tests, `src/` nur durch Behebungen nach FR-010.

**Performance Goals**: Testsuite höchstens 15 s langsamer (SC-004). Schätzung: Entpacken ca. 1,5 s, Katalog ca. 50 × 20 ms = 1 s, Durchlauf ca. 3,5 s, Stichprobe ca. 1–2 s, zusammen ca. 8 s. Jede einzelne Auswertung höchstens 0,5 s.

**Constraints**:

- `test_data/` wird nie verändert (SC-006): `prepare` verweigert Ziele unter `test_data/` (wie `real_images.unpack`), und T030 prüft nach dem Lauf mit `git status`, dass dort nichts geändert oder hinzugekommen ist.
- deterministisch: feste Werte, keine Zufallszahlen (FR-005)
- Behebungen folgen CLAUDE.md: Analyse-Log, `GLOSSARY`, Nachbildungen `tools/vice_testdata/evaluate.py` und `analyse()`

**Scale/Scope**: ca. 50 Katalogeinträge, ca. 3.000 Varianten im Durchlauf, 6 Stichproben im Hauptfenster.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist noch die unausgefüllte Vorlage; es gelten die Regeln aus `CLAUDE.md`:

| Regel | Erfüllt |
|---|---|
| Neues Feature mit vollem Spec-Kit-Durchlauf | ja (specify, clarify, plan; tasks und implement folgen) |
| Analyse-Log mitziehen bei Änderungen der Auswertung | ja, research R8; Aufgaben für Log, `GLOSSARY`, Nachbildungen |
| Nur lokal arbeiten, nicht pushen, direkt auf `master` | ja |
| Offene Punkte in `docs/OFFENE_PUNKTE.md` | ja, FR-015 |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/025-mutationstests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── mutation-catalog.md
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
tests/
├── mutations.py            # neu: Strukturen, Arten, Katalog, Erwartungen (ohne pytest)
├── log_coverage.py         # neu: assert_view_hints_in_log (aus test_analysis_log.py herausgelöst)
├── test_mutations.py       # neu: Originale, Katalog, Durchlauf, Katalogprüfung
├── test_mutations_gui.py   # neu: Stichprobe im Hauptfenster
├── test_analysis_log.py    # Abdeckungstest auf log_coverage; Tests für ergänzte Einträge
└── conftest.py             # ggf. sitzungsweites Entpacken für Mutationen (R5)

src/cmd_partitionscout/
├── analysis_log.py         # nur bei Behebungen nach FR-010 (B1: nicht gespeicherte Bereiche)
└── disk_set.py             # nur falls B1/B2 als kleine Behebung umgesetzt werden

tools/vice_testdata/evaluate.py   # nur falls sich die Reihenfolge der Auswertung ändert
docs/OFFENE_PUNKTE.md             # Punkt abhaken, neue Punkte aus Befunden
```

**Structure Decision**: Die Mutationslogik liegt als normales Python-Modul in `tests/` neben `real_images.py` und `lun_fixtures.py`, damit sie ohne pytest importierbar ist und die Tests schlank bleiben. Der Katalog ist eine Liste von Datenobjekten (data-model.md), kein TOML, weil Stellen relativ zu Strukturen berechnet werden.

## Complexity Tracking

Keine Verstöße.
