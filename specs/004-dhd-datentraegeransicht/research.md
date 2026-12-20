# Research: DHD-Datenträgeransicht

**Feature**: DHD-Datenträgeransicht

**Date**: 2026-12-09

## Decision 1: Qt-Container mit Datenträgerzeilen

**Decision**: Die Darstellung verwendet eine vertikale Qt-Containerliste mit einer wiederverwendbaren Zeilenkomponente.

**Rationale**: Diese Struktur zeigt in der aktuellen Ausgabe höchstens einen Eintrag und kann später mehrere Datenträger untereinander darstellen.

**Alternatives considered**:

- Feste Einzelanzeige: verworfen, da sie keine spätere Mehrfachdarstellung unterstützt.
- Direktes Zeichnen in einem Canvas: verworfen, da Zeilen und Platzhalter nicht als wiederverwendbare Widgets testbar wären.

## Decision 2: Modell-/Layout-/View-Trennung

**Decision**: Datenträgerdaten werden in `disk_model`, proportionale Berechnung in `disk_layout` und Qt-Darstellung in `disk_view` getrennt.

**Rationale**: So können Größen- und Leerlaufregeln isoliert getestet werden, ohne Qt oder Dateiinhalte einzubeziehen.

**Alternatives considered**:

- Berechnung direkt im Widget: verworfen, da das Fenster keine wiederverwendbare Layoutlogik erhalten würde.

## Decision 3: Größe aus Dateimetadaten

**Decision**: Die angezeigte Größe wird über Dateisystemmetadaten ermittelt.

**Rationale**: Das Feature darf keine DHD-Dateiinhalte lesen und benötigt nur die tatsächliche Dateigröße.

**Alternatives considered**:

- Inhaltlänge oder explizite Dateiformatfelder: verworfen, da Inhaltlesen und Validierung ausdrücklich ausgeschlossen sind.

## Decision 4: Relative Breite gegenüber größter Datei

**Decision**: Die größte dargestellte Dateigröße erhält 100 Prozent; jede kleinere Datei wird auf diesen Maximalwert skaliert.

**Rationale**: Damit bleiben relative Größenverhältnisse unabhängig von Fensterbreite nachvollziehbar.

**Alternatives considered**:

- Absolute feste Pixelbreite: verworfen, da sie bei anderen Dateigrößen oder Fenstergrößen keine automatische Anpassung liefert.
- Proportionale Werte relativ zur Summe aller Dateigrößen: verworfen, da die Spezifikation die größte Einzeldatei als 100-Prozent-Basis vorgibt.

## Decision 5: Erweiterbarer Platzhalterblock

**Decision**: Jeder Datenträger besitzt zunächst eine Platzhalterfläche, aber keine Partitionsdatenstruktur. Die Zeilenkomponente hält optional Platz für eine spätere Liste von Unterbereichen.

**Rationale**: Dieses Feature bleibt ohne Partitionen, hindert eine spätere Erweiterung aber nicht daran, die Platzhalterfläche durch Partitionselemente zu ersetzen.

**Alternatives considered**:

- Bereits Partitionenmodell implementieren: verworfen, da dies ausdrücklich außerhalb des Features liegt.
