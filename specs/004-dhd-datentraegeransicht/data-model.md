# Data Model: DHD-Datenträgeransicht

## Overview

Die Darstellung verwendet eine Laufzeitliste von Datenträgerobjekten. Die Liste ist erweiterbar, enthält in dieser Feature-Ausgabe aber höchstens ein Objekt.

## Entities

### VirtualDisk

- `disk_number`: fortlaufende Nummer, erste Datei erhält `0`.
- `path`: vollständiger Pfad zur zugehörigen DHD-Datei.
- `size_bytes`: tatsächliche Dateigröße aus Dateimetadaten.
- `placeholder`: genau ein grafischer Platzhalter pro Datenträger.

### DiskList

- `disks`: geordnete Liste von `VirtualDisk`-Objekten.
- `maximum_size_bytes`: größte `size_bytes`-Angabe in der Liste.

### DiskPlaceholder

- `relative_width`: Verhältnis zur größten Dateigröße.
- `pixel_width`: berechnete Breite innerhalb der verfügbaren Grafikfläche.
- Keine Informationen zu Partitionen, Volumes oder Dateisystemen.

## Validation Rules

- `VirtualDisk.disk_number` beginnt bei `0`.
- `VirtualDisk.size_bytes` muss größer oder gleich `0` sein.
- `DiskList.disks` darf in dieser Feature-Ausgabe höchstens einen Eintrag enthalten.
- `DiskPlaceholder.relative_width` liegt zwischen `0` und `1`.
- `DiskPlaceholder.pixel_width` darf nicht negativ sein.
- Wenn `DiskList.maximum_size_bytes` `0` ist, erhält jede Platzhalterbreite `0`.

## State Transitions

- `Leere Liste` -> `Ein Datenträger`: erfolgreiche DHD-Dateiöffnung.
- `Ein Datenträger` -> `Leere Liste`: Schließen der DHD-Datei.
- `Datenträger A` -> `Datenträger B`: vorhandenes Objekt ersetzen und Nummer auf `0` zurücksetzen.
- Fenstergröße geändert: Datenträgerdaten unverändert, Platzhalterpixel neu berechnet.
