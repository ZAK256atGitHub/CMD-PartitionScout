# Research: DevBlock-Anzeige

## R1 – Lesen des Konfigurationsblocks

- **Decision**: Neue Funktion `read_config_block(path, cmd_hd_start_bytes)` in `dev_block.py`, die genau 512 Byte ab `X*$200 + $400` liest. Gibt `None` zurück, wenn der Bereich nicht vollständig in der Datei liegt oder ein `OSError`/`ValueError` auftritt.
- **Rationale**: Dieselbe Fehlerbehandlung wie `read_drive_map` (Spec 013). Ein einziger Lesezugriff je Öffnen, der Aufwand ist vernachlässigbar (SC-005).
- **Alternatives considered**: Die Bytes aus `read_drive_map` mitliefern – abgelehnt, weil dort nur $0500–$05FF gelesen wird und die Funktion für die Anordnung zuständig bleiben soll.

## R2 – Trennung Rohdekodierung / Auswertung

- **Decision**: `parse_dev_block(raw)` dekodiert die Rohbytes Qt-frei zu Feldern und 56 Slots mit Status (Endmarke, hinter Endmarke, ungültig, doppelt, Ende vor Start, keine Endmarke). Die Zuordnung zu Datenträgern (Datei, Dateigröße, „Datei fehlt“, Zusatzzeilen, Hinweise) erledigt die Funktion `build_drive_rows(dev_block, layouts)`. Sie arbeitet mit den `DiskLayout`-Objekten aus `build_disk_layouts`, die `main_window` ohnehin erzeugt.
- **Rationale**: Die Liste zeigt Rohwerte, die Grafik die Auswertung (Spec FR-013). Die Datenträgerindizes stimmen dadurch mit der Grafik überein (Index in `layouts` = `disk_number`), und Zusatzzeilen übernehmen die angeordneten Starts.
- **Alternatives considered**: `read_drive_map` um die verworfenen Slots erweitern – abgelehnt, weil das die Semantik von Spec 013 ändert und bestehende Tests berührt.

## R3 – Feldkatalog

- **Decision**: Eine statische Tabelle beschreibt die Felder (Gruppe, Name, Offset, Länge, Art). Die Dekodierung arbeitet sie ab. Arten: `hex`, `dec`, `word_msb`, `ascii`, `unknown`, `reserved`, `device_mode` ($05E4), `host_mask` ($05E5), `table_location` ($05E6–$05E7), `signature`. Die OS-Einträge entstehen viermal aus einer Vorlage mit Basis `$0400 + n*$40`.
- **Rationale**: Mit einer Tabelle lässt sich SC-003 (jedes Byte erreichbar) automatisch prüfen: Die Felder decken $0400–$04FF und $05E0–$05FF lückenlos ab, die Slots $0500–$05DF.
- **Quellen**: [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440) (Tabellen), Forum-Zusammenfassung Kap. 4.2 (System-Header) und Kap. 5 ($05E0–$05FF). Bei Widersprüchen gilt: $05E3 heißt laut DHD-Doku „Default partition“, laut Forum „Partitionsnummer?“ → angezeigt als „Partitionsnummer (vermutlich)“. $05E4 wird laut Forum bei Swap zu $88/$89 → „Swap 8/9 (vermutlich)“, sonst Geräteadresse.

## R4 – Ende eines Slots

- **Decision**: Für die Slots 0–54 ist das Ende der Start von Slot k + 1, unabhängig davon, ob dieser gültig ist. Für Slot 55, für die Endmarke und für Slots dahinter bleibt es leer. Ist das Ende ≤ Start, lautet der Status „Ende vor Start“, und Blöcke/Größe bleiben leer.
- **Rationale**: Entspricht AddDrive.bas (`nb` wird in Slot i+1 geschrieben, Forum Kap. 5.2) und der Spec (FR-013).

## R5 – Statusreihenfolge

- **Decision**: Die Prüfung folgt der Reihenfolge aus FR-012. „doppelt“ bezieht sich nur auf frühere Slots vor der Endmarke, die selbst gültig sind (gleiche Regel wie in `read_drive_map`). „Datei fehlt“ ergibt sich erst in `build_drive_rows`.
- **Rationale**: Gleiche Lesart wie `read_drive_map`, sodass genau die Slots „ok“ oder „Datei fehlt“ sind, die auch in der Grafik erscheinen.

## R6 – Widgets

- **Decision**: `DevBlockView(QWidget)` mit horizontalem `QSplitter`: links ein vertikaler `QSplitter` aus `QTreeWidget` (4 Spalten) und `QTableWidget` (12 Spalten), rechts ein `QPlainTextEdit` (nur lesen, `QFontDatabase.systemFont(FixedFont)`, kein Zeilenumbruch). Für den Hinweis ohne Signatur ein `QStackedWidget` mit `QLabel`.
- **Hervorhebung**: Über `QPlainTextEdit.setExtraSelections` mit Hintergrundfarbe aus der Palette (`Highlight` mit Alpha). Zeilenformat: `"$0400  94 6C 00 …  ASCII"`. Die Zeichenposition eines Bytes wird berechnet (Hex: `7 + 3*i`, ASCII: `7 + 48 + 1 + i`). Gescrollt wird mit `setTextCursor` + `ensureCursorVisible` auf das erste Byte.
- **Rationale**: Standard-Widgets ohne eigenes Zeichnen; testbar über `extraSelections()`.
- **Alternatives considered**: Eigenes Hex-Widget mit `paintEvent` – unnötig aufwendig.

## R7 – Exklusive Auswahl Feldliste/Laufwerksliste

- **Decision**: Wird in einer Liste etwas ausgewählt, löscht die View die Auswahl der anderen (mit `_updating`-Sperre). `disk_selected` wird nur bei einer Auswahl in der Laufwerksliste gesendet. Eine Auswahl in der Feldliste sendet `disk_selected(None)`, wenn vorher ein Laufwerk gewählt war.
- **Rationale**: FR-018 und FR-019.

## R8 – Datenträgermarkierung in der Grafik

- **Decision**: `DiskInformationFrame` bekommt ein Signal `clicked` (`mousePressEvent`, linke Taste) und eine Methode `set_marked(bool)`. Die Markierung ist ein 2-px-Rahmen in der Palette-Farbe `Highlight` per Stylesheet auf dem `objectName`. `DiskView` erhält `marked_disk_index`, `mark_disk(index|None)` (markiert und scrollt) und das Signal `disk_clicked(int)`. `_rebuild` hebt die Markierung auf.
- **Rationale**: Unabhängig von der Partitionsauswahl (FR-021); `ensureWidgetVisible` wird wie in `ensure_key_visible` genutzt.

## R9 – Einbindung im Hauptfenster

- **Decision**: `self.top_tabs = QTabWidget()` mit „Partitionen“ (`partition_table_view`) und „DevBlock“ (`dev_block_view`); `setMaximumHeight(320)` auf dem Tab-Widget statt 220 auf der Tabelle. Synchronisiert wird über das vorhandene `_syncing_selection`. `close_project_file` leert die View und hebt die Markierung auf.
- **Rationale**: FR-001 bis FR-003 und FR-019 bis FR-021; die bestehenden Tests der Partitionstabelle bleiben gültig, weil `partition_table_view` als Attribut erhalten bleibt.
- **Risiko**: Tests, die auf `partition_table_view.maximumHeight()` prüfen – werden in den Tasks angepasst, falls vorhanden.

## R10 – Tests

- **Decision**: `tests/lun_fixtures.build_dhd` bekommt einen optionalen Parameter `config: dict[int, bytes]` zum Überschreiben einzelner Bytes im Bereich $0400–$05FF (für den System-Header, $05E1 usw.). Dazu `raw_slots`, mit dem sich Slots frei mit Rohbytes belegen lassen (doppelt, ungültig, Ende vor Start). Echte Testdateien (`drive56.dhd`, `empty_x64sc_.dhd`) werden für die Erfolgskriterien SC-001/SC-002 verwendet und übersprungen, wenn sie fehlen.
