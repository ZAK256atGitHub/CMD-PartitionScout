# Research: Partitionen in der grafischen Datenträgerdarstellung

## R1 – Bezugsgröße für Startposition

- **Decision**: `start_scsi_blocks` ist absolut ab Dateianfang (512-Byte-Blöcke); Gesamtlänge = Dateigröße / 512.
- **Rationale**: `drive56.dhd`: System 384 + 144 = 528 = Start NATIVE#01; 528 + 7664 = 8192 Blöcke = 4 MiB = Dateigröße. Systempartition beginnt bei `x_blocks` (384).
- **Alternatives considered**: Relativ zum CMD-HD-Start – widerspricht den Messwerten.

## R2 – Zeichnen per QPainter statt Kind-Widgets

- **Decision**: Ein `PartitionBarWidget` mit `paintEvent`, Tooltip über `event(QEvent.ToolTip)` und Treffertest per `mousePressEvent`.
- **Rationale**: Bis zu 254 Partitionen + Lücken; ein Widget hält Layout, Zeichnung und Treffertest konsistent und vermeidet Layout-Rückwirkungen auf die Fensterbreite.
- **Alternatives considered**: Ein QFrame pro Block (mehr Objekte, Stylesheet-Kosten), QGraphicsView (überdimensioniert).

## R3 – Mindestbreite ohne Überlappung

- **Decision**: Water-Filling mit kumulativer Rundung, `MIN_BLOCK_WIDTH = 6`.
- **Rationale**: Garantiert Summe = Balkenbreite, keine Überlappung, Reihenfolge stabil; große Blöcke bleiben weitgehend proportional.
- **Alternatives considered**: Kleine Blöcke einfach verbreitern und Nachbarn verschieben (Balken läuft über); Überlappen lassen (verboten).

## R4 – Farbpalette

- **Decision** (helle Töne, schwarzer Text lesbar):

| Typ | Farbe |
|---|---|
| Systempartition (0xFF) | `#9db4d8` |
| Native (0x01) | `#a8d5a2` |
| 1541 (0x02) | `#f3d38a` |
| 1571 (0x03) | `#f0b07a` |
| 1581 (0x04) | `#e59a9a` |
| 1581CPM (0x05) | `#c9a6e0` |
| Print Queue (0x06) | `#8fd3d0` |
| Foreign (0x07) | `#d9c7a8` |
| Unbekannt | `#c8c8c8` |
| Nicht zugeordnet | `#f4f4f4` + Diagonalschraffur `#9a9a9a` |

- **Rationale**: Gut unterscheidbar, gleicher Helligkeitsbereich, keine Kollision mit dem roten Marker und der roten Warnumrandung.

## R5 – Auswahlsynchronisation

- **Decision**: Zustand in `DiskView`; Tabelle `SingleSelection` + `SelectRows`; Verknüpfung über `partition_id` (UserRole). `_syncing`-Flag gegen Rekursion.
- **Rationale**: Eine Quelle der Wahrheit; Partitions-ID ist bereits in der Tabelle hinterlegt (Spec 008 FR-012).

## R6 – Esc

- **Decision**: `QShortcut(QKeySequence(Qt.Key_Escape), main_window)` mit `Qt.WindowShortcut`.
- **Rationale**: Tabelle hat `NoFocus`, Balken ist nicht fokussierbar; ein Fenster-Shortcut greift unabhängig vom Fokus.

## R7 – Balkenhöhe

- **Decision**: `PLACEHOLDER_HEIGHT` von 64 auf 72 px.
- **Rationale**: Drei Textzeilen (~3 × 16 px) plus Rand passen; Zeilenmindesthöhe 110 px bleibt ausreichend.
