# Implementation Plan: Partitionen in der grafischen Datenträgerdarstellung

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/010-partitionen-grafikansicht/spec.md`

## Summary

Der graue Datenträger-Platzhalter erhält statt des leeren `partition_slots`-Containers ein selbst zeichnendes `PartitionBarWidget`. Eine reine Python-Schicht (`partition_layout.py`) zerlegt die Datei in Belegungsabschnitte (Partitionen und „Nicht zugeordnet“) und berechnet daraus überlappungsfreie Pixelbereiche mit Mindestbreite. Das Widget zeichnet farbige, beschriftete Blöcke, liefert Tooltips und meldet Klicks. `MainWindow` verbindet die Auswahl beidseitig mit der nun einfach auswählbaren `PartitionTableView` über die Partitions-ID; Esc hebt die Auswahl auf. Eine nicht interaktive `PartitionLegendWidget` unter der Datenträgeransicht zeigt alle Typfarben. Der rote CMD-HD-Marker bleibt oberstes Kind-Widget; seine Pixelposition wird relativ zu dem Block berechnet, der seine Byteposition enthält.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6 (QPainter, QFontMetrics, Signal, QShortcut); bestehende `PartitionEntry`, `PartitionTableResult`, `VirtualDisk`, `DiskView`, `PartitionTableView`, `format_size`

**Storage**: Keine; nur Laufzeitdaten aus `VirtualDisk.partition_table_result`

**Testing**: pytest mit Qt-offscreen-Backend; reine Layoutfunktionen ohne Qt testbar

**Target Platform**: Linux, Windows, macOS (Qt-Desktop)

**Project Type**: Desktop-Anwendung

**Performance Goals**: Neuberechnung beim Resize in O(n) für n ≤ 254 Partitionen; flüssig ohne spürbare Verzögerung

**Constraints**: Rein lesend; keine Änderung an DHD-Datei oder Partitionsdaten; Platzhalter darf das Fenster nicht vergrößern (Verhalten aus 004/005 bleibt); keine Überlappung von Blöcken

**Scale/Scope**: 1 neues Layoutmodul, 1 neues Balken-Widget, 1 Legenden-Widget, Erweiterungen in `disk_view.py`, `partition_table_view.py`, `main_window.py`

## Constitution Check

Die Projektverfassung (`.specify/memory/constitution.md`) enthält nur Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS

- Keine Änderung an DHD-Dateien oder Partitionsdaten
- Bestehende Konventionen (deutsche UI-Texte, pytest offscreen, strikte ResourceWarnings) werden eingehalten

**Nach dem Entwurf:** PASS

- Layoutlogik ist Qt-frei und separat testbar
- Auswahlzustand liegt an einer Stelle (`DiskView`), Tabelle und Grafik werden nur synchronisiert
- Breitenberechnung aus 004 bleibt unverändert; Marker wird blockrelativ positioniert (ohne Partitionen wie bisher)

## Project Structure

### Documentation (this feature)

```text
specs/010-partitionen-grafikansicht/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── partition-bar.md
│   └── selection-sync.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── partition_layout.py      # NEU: Abschnitte, Pixel-Layout, Farben, Beschriftung/Tooltip-Texte
├── partition_bar.py         # NEU: PartitionBarWidget (Zeichnen, Tooltip, Klick) + PartitionLegendWidget
├── disk_view.py             # Platzhalter nutzt PartitionBarWidget; Auswahl-API + Signal
├── partition_table_view.py  # SingleSelection, select_partition_id(), Signal
└── main_window.py           # Legende, Synchronisation, Esc-Shortcut

tests/
├── test_partition_layout.py # NEU: reine Layout-/Abschnittstests
├── test_partition_bar.py    # NEU: Widget-Tests (Geometrie, Tooltip, Klick, Legende)
├── test_main_window.py      # Anpassung: partition_slots-/NoSelection-Tests; Auswahl-Sync, Esc
└── test_partition_table_view.py
```

**Structure Decision**: Qt-freie Berechnung (`partition_layout.py`) getrennt von der Darstellung (`partition_bar.py`), analog zu `disk_layout.py`/`disk_view.py`.

## Design Overview

1. **Abschnitte** (`build_segments`): Partitionen nach Startblock sortieren; Partitionen mit Start ≥ Dateiende werden verworfen; Überlappungen werden auf das Ende des Vorgängers geklemmt (Abschnitt behält Partitionsbezug, Breite kann 0 werden → Mindestbreite). Lücken (vorne, zwischen, hinten) werden zu „Nicht zugeordnet“-Abschnitten. Abschnitte über das Dateiende werden auf das Dateiende gekürzt und `truncated=True`.
2. **Pixel-Layout** (`layout_segments`): Water-Filling: Abschnitte, deren proportionale Breite < `MIN_BLOCK_WIDTH` (6 px) ist, erhalten 6 px; die übrigen teilen sich die Restbreite proportional zur Blockgröße. Grenzen werden kumulativ gerundet, sodass Blöcke lückenlos und überlappungsfrei sind und genau die Balkenbreite füllen. Reicht die Breite nicht für n × 6 px, wird gleichmäßig verteilt (`width // n`, Rest an die ersten).
3. **Zeichnen**: Pro Block Füllfarbe des Typs, 1-px-Rahmen; „Nicht zugeordnet“ mit diagonaler Schraffur; abgeschnittene Partitionen mit 2-px-roter, gestrichelter Umrandung und „⚠“; Auswahl mit 3-px-Rahmen in Systemhervorhebungsfarbe plus heller Schraffur. Text in drei Zeilen, per `QFontMetrics.elidedText` gekürzt und auf den Block geclippt.
4. **Auswahl**: `DiskView` hält `selected_key` (`None`, `("partition", id)`, `("free", start_block)`), emittiert `selection_changed(object)`. `MainWindow` synchronisiert mit der Tabelle; ein `_syncing`-Flag verhindert Rückkopplung. Esc via `QShortcut` mit `WindowShortcut`-Kontext.
5. **Marker**: `marker_pixel_in_segments` sucht den Abschnitt mit `start ≤ Markerblock < start + size` und setzt den Marker auf `x + (Markerblock − start) / size · width`, begrenzt auf den Block. Kein Treffer → bisherige Berechnung `calculate_marker_pixel`.
6. **Legende**: Feste Reihenfolge der 10 Einträge; sichtbar, wenn der aktuelle Datenträger eine erfolgreiche Partitionstabelle hat.

## Test Strategy

- Layout: `drive56` (System + Native + vorderer Freibereich), `empty_x64sc_` (abgeschnittene Partition 3), Lücken, Überlappung, Start hinter Dateiende, Mindestbreite, sehr schmale Breite, Summe = Breite, keine Überlappung.
- Widget: Blockanzahl, Farben, Tooltiptexte, Klick → Signal, Marker oben und im richtigen Block (auch bei Mindestbreite), Resize.
- Integration: Öffnen/Schließen/Ersetzen leeren Grafik, Legende, Auswahl; Tabelle ↔ Grafik beidseitig; Freibereich hebt Tabellenauswahl auf; Esc.
- Regression: bestehende Fenstergrößen-, Marker- und Tabellentests; Anpassung der Tests, die `NoSelection` bzw. einen leeren `partition_slots`-Container erwarten.

## Complexity Tracking

Keine Verfassungsverletzungen. Abweichung von Spec 008 (Tabelle auswählbar) ist in Spec 010 FR-018 ausdrücklich gefordert.
