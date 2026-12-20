# Recherche: Automatische Fenstervergrößerung

**Feature**: Datenträgerfenster-Fix

**Date**: 2026-12-09

## Decision 1: Platzhalter darf keinen festen Layoutanspruch erzeugen

**Decision**: Der Platzhalter erhält kein ungebremstes `setFixedWidth`; stattdessen wird die aktuelle Geometrie innerhalb des verfügbaren Bereichs begrenzt.

**Rationale**: Qt kann feste Child-Größen als Größenhinweis in den Gesamtlayoutbaum übernehmen. Das kann zu Fenstergrößenansprüchen führen.

**Alternatives considered**:

- `setFixedSize`: verworfen, da es Window-Hints stärker beeinflussen kann.
- Nur `resizeEvent` begrenzen: verworfen, da Opening und Widget-Neuerstellung vor dem ersten Resize ebenfalls Layoutgrößen beeinflussen können.

## Decision 2: Mindestbreite begrenzen

**Decision**: Die Mindestbreite darf niemals größer als die verfügbare Grafikbreite werden.

**Rationale**: Aktuell kann `calculate_pixel_width` 20 Pixel zurückgeben, obwohl der gesamte rechte Bereich kleiner als 20 Pixel ist; das führt zu einem Überlauf.

**Alternatives considered**:

- Mindestbreite aus Platzhalter entfernen: verworfen, da sehr kleine sichtbare Platzhalter weiterhin nutzbar dargestellt werden sollen.

## Decision 3: Windowgröße nicht durch Datenträgerview propagieren

**Decision**: `MainWindow` ruft beim Öffnen oder Schließen weder `resize`, `adjustSize` noch `fitSize` auf.

**Rationale**: Fenstergröße und Inhaltbreite müssen entkoppelt sein. Der Inhalt passt sich ausschließlich an den bereits vergebenen MainWindow-Bereich an.

**Alternatives considered**:

- Fenster `adjustSize` nach Datenträgerwechsel: verworfen, da genau die unerwünschte kumulative Vergrößerung entsteht.

## Decision 4: Öffnen-/Schließen-Hints bleiben unverändert

**Decision**: Projektdateiverwaltung, Sperre und Titelleiste werden nicht geändert.

**Rationale**: Die Fehlerquelle liegt in der UI-Geometrie, nicht in Dateiverwaltung oder DHD-Logik.

**Alternatives considered**:

- Dateiverwaltungsänderungen zur Umgehung: verworfen, da die Ursache nicht dort liegt und Mehrfachupdates vertuschen würde.

## Verified Local Facts

- Das Hauptfenster startet in der aktuellen Konfiguration mit 1000 × 700 Pixel.
- `DiskRowWidget` verwendet eine feste Informationsbreite von 220 Pixel.
- `DiskPlaceholderWidget` erhält aktuell einen festen Platzhalterbreitenwert.
- `_rebuild()` erstellt die Zeilen bei jeder Aktualisierung erneut.
- `calculate_pixel_width` setzt eine Mindestbreite von 20 Pixel unabhängig von der tatsächlichen verfügbaren Breite.
