# Implementation Plan: Dunkler Grafikbereich

**Branch**: `nicht erstellt` (Arbeit auf `develop`) | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/041-dark-graphic-area/spec.md`

## Summary

Alle Farben des Grafikbereichs ziehen in ein Modul mit einem hellen und einem dunklen Farbsatz (R2). Welcher gilt, entscheidet dieselbe Regel wie bei den Tabellen (R1). Die Stylesheets des Grafikbereichs werden durch Zeichnen und Palette ersetzt, weil sie den Wechsel im laufenden Betrieb verhindern (R3). `DiskView` reagiert auf den Wechsel der Palette, ohne Zeilen neu zu bauen (R4).

## Technical Context

**Language/Version**: Python ≥ 3.10 (Anwendung), ≥ 3.11 (`tools/`)

**Primary Dependencies**: PySide6 ≥ 6.8, < 7 (geprüft mit 6.12.1); keine neue Abhängigkeit

**Storage**: N/A

**Testing**: pytest mit Plattform `offscreen`, Pixelprüfungen an gezeichneten Widgets; ruff und mypy über `tools.check`

**Target Platform**: Linux, Windows 10/11

**Project Type**: Desktop-Anwendung

**Performance Goals**: Designwechsel in höchstens 1 s vollständig sichtbar (SC-004)

**Constraints**: heller Modus pixelgleich; Zustand bleibt beim Wechsel erhalten; Kontraste nach FR-010 und FR-011

**Scale/Scope**: 1 neues und 4 geänderte Module, 1 neue und etwa 4 geänderte Testdateien, 3 Dokumente

## Constitution Check

`.specify/memory/constitution.md` ist nur die Vorlage; Prüfsteine sind die Regeln aus CLAUDE.md:

| Regel | Status |
|---|---|
| Kompletter Spec-Kit-Durchlauf | ✅ Specify, Plan; danach Tasks, Analyze, Implement |
| Commits und Senden nur auf Wunsch | ✅ |
| Sprache: Code und Kommentare englisch, Docs deutsch | ✅ |
| Analyse-Log mitziehen | ✅ geprüft, nicht betroffen (R7) |
| Offene Punkte pflegen | ✅ Punkt „Dunkler Grafikbereich“ nach dem Handtest abhaken |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/041-dark-graphic-area/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/graphic-colors.md
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── graphic_colors.py      # new: GraphicColors, LIGHT, DARK, without Qt
├── partition_layout.py    # colours of special areas per colour set
├── partition_bar.py       # bar and legend read the colours while painting
├── disk_view.py           # no style sheets, changeEvent, palette of the rows
└── disk_model.py          # CmdHdMarker without color
tests/
├── test_graphic_colors.py # new: fixed light values, contrasts
└── test_disk_view.py, test_partition_bar.py, test_partition_layout.py, test_main_window.py
docs/SPEC_ABDECKUNG.md, docs/OFFENE_PUNKTE.md, specs/020-grafik-windows-stil/spec.md
```

**Structure Decision**: Ein eigenes Modul für die Farben, sonst bleibt alles an seinem Ort. `is_dark` bleibt in `item_delegate.py`.

## Umsetzungsreihenfolge

1. Referenzbilder des hellen Modus erzeugen, vor jeder Codeänderung (R6).
2. Farben nach `graphic_colors.py` verschieben, nur `LIGHT` benutzen; Bilder vergleichen.
3. Stylesheets durch Zeichnen und Palette ersetzen; Bilder vergleichen.
4. `DARK` und die Auswahl nach Palette (US1, US2) mit Kontrast- und Pixeltests.
5. Wechsel im laufenden Betrieb (US3) mit Tests für Zustand und beide Richtungen.
6. Dokumente nachziehen, Handtest, offenen Punkt abhaken.

Die Schritte 2 und 3 ändern nichts Sichtbares. So lässt sich eine Abweichung im hellen Modus eindeutig einem Schritt zuordnen.

## Complexity Tracking

Keine Verstöße.
