# Implementation Plan: Lesbare Tooltips der Partitionsblöcke

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/011-fix-partition-tooltip/spec.md`

## Summary

Die Tooltips der Partitionsblöcke sind schwarz, weil Qt für `QToolTip.showText(..., widget)` die Stylesheets des Widgets und seiner Vorfahren auf das Tooltip-Label (`QTipLabel`) anwendet. Sowohl `DiskPlaceholderWidget` (`background-color: #d8d8d8; border: …`) als auch `PartitionBarWidget` (`background: transparent; border: none;`) setzen Stylesheets **ohne Selektor**. Damit wird der Tooltip-Hintergrund transparent und auf dem nicht transparenten Tooltip-Fenster schwarz; der schwarze Text ist unsichtbar (reproduziert: 100 % der Pixel `#000000`).

Korrektur: Das Stylesheet des Platzhalters wird per Objektnamen-Selektor (`#diskPlaceholder`) auf den Platzhalter selbst begrenzt. Das Stylesheet des Partitionsbalkens entfällt, da es nur die Vererbung des Platzhalter-Stylesheets neutralisieren sollte. Der Tooltip erhält so das Standard-Aussehen des Systems (Palette `ToolTipBase`/`ToolTipText`).

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6 (QToolTip, Qt Style Sheets)

**Storage**: Keine

**Testing**: pytest mit Qt-offscreen-Backend; Tooltip-Label wird per `grab()` gerendert und farblich geprüft

**Target Platform**: Linux, Windows, macOS (Qt-Desktop)

**Project Type**: Desktop-Anwendung

**Performance Goals**: Keine Auswirkungen

**Constraints**: Aussehen der Datenträgeransicht (grauer Block, Rahmen, Partitionsblöcke, Marker, Legende) bleibt pixelgleich; Tooltip-Inhalt und -Verhalten aus Spec 010 bleiben unverändert

**Scale/Scope**: 2 Zeilen in `disk_view.py`, 1 Zeile in `partition_bar.py`, neue Tests in `tests/test_partition_bar.py`

## Constitution Check

Die Projektverfassung (`.specify/memory/constitution.md`) enthält nur Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS — kleine, lokale Korrektur ohne Datenänderung.

**Nach dem Entwurf:** PASS — keine neue Abhängigkeit, kein neues Modul; Regressionstest deckt den Fehler ab.

## Project Structure

### Documentation (this feature)

```text
specs/011-fix-partition-tooltip/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── partition-tooltip.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── disk_view.py        # DiskPlaceholderWidget: Stylesheet mit Selektor #diskPlaceholder
└── partition_bar.py    # PartitionBarWidget: Stylesheet ohne Selektor entfernt

tests/
└── test_partition_bar.py  # Regressionstests: Tooltip-Farben, Kontrast, unverändertes Aussehen
```

**Structure Decision**: Bestehende Struktur; nur Änderungen in den zwei betroffenen Widgets und den zugehörigen Tests.

## Complexity Tracking

Keine Verstöße, keine zusätzliche Komplexität.
