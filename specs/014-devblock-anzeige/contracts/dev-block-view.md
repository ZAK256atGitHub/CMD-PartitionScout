# Contract: DevBlock-Tab und Verknüpfung mit der Grafik (UI)

## DevBlockView (`cmd_partitionscout.dev_block_view`)

```python
class DevBlockView(QWidget):
    disk_selected = Signal(object)        # int Datenträgerindex | None

    field_tree: QTreeWidget               # Spalten: Feld, Offset, Roh, Wert
    drive_table: QTableWidget             # 12 Spalten, s. u.
    hex_view: QPlainTextEdit              # nur lesen, feste Zeichenbreite
    message_label: QLabel                 # Hinweis ohne Konfigurationsblock

    def set_dev_block(self, dev_block: DevBlock, layouts: Sequence[DiskLayout]) -> None
    def show_missing(self) -> None        # Hinweis „Kein CMD-HD-Konfigurationsblock gefunden“
    def clear(self) -> None               # leer, kein Hinweis
    def select_disk_index(self, index: int | None) -> None   # sendet kein Signal
    def highlighted_offsets(self) -> tuple[int, ...]          # für Tests
```

- Aufbau: horizontaler Splitter [links: vertikaler Splitter (field_tree, drive_table) | rechts: hex_view]. Ohne Block zeigt ein `QStackedWidget` nur `message_label` bzw. nichts.
- `field_tree`: Wurzelgruppen „System-Header“ (Kinder OS 0–3, leere Einträge zugeklappt), „Laufwerkstabelle“ (Zusammenfassung), „Geräteparameter“, „Signatur“. Offset-Spalte: „$05E1“ bzw. „$0402–$0403“; Roh: Hex mit Leerzeichen, ab 16 Byte gekürzt mit „…“ (Tooltip zeigt alle Bytes). Zustände `unknown` grau kursiv, `reserved_nonzero`/`error` rot.
- `drive_table` Spalten: Slot, Offset, Byte, ID, LUN, Start, Ende, Blöcke, Größe, Datei, Dateigröße, Status. Größen über `format_size`. `muted` = graue Schrift, `error` = rote Schrift. Tooltip auf allen Zellen. Einfachauswahl ganzer Zeilen, nicht editierbar, nicht sortierbar, kein Fokusrahmen (wie `PartitionTableView`).
- `hex_view`: 32 Zeilen `"$0400  94 6C 00 0E 26 05 00 00 00 00 00 00 00 00 00 00  .l..&..........."`. Bytes 0x20–0x7E werden als Zeichen dargestellt, sonst „.“.
- Hervorhebung: Bei jeder Auswahländerung werden `extraSelections` für jedes Byte aus `byte_offsets` gesetzt (Hex- und ASCII-Position); der Cursor springt zum kleinsten Offset. Eine Gruppe hebt die Vereinigung ihrer Kinder hervor, die Gruppe „Laufwerkstabelle“ $0500–$05DF. Keine Auswahl → keine Hervorhebung.
- Exklusivität: Eine Auswahl in `field_tree` hebt die Auswahl in `drive_table` auf und umgekehrt.
- `disk_selected`: wird nur bei einer Benutzerauswahl in `drive_table` gesendet (Index oder `None` bei einer Zeile ohne Datenträger) und mit `None`, wenn durch eine Feldauswahl ein Laufwerk abgewählt wird. Programmatische Änderungen (`set_dev_block`, `clear`, `select_disk_index`) senden nichts.
- `select_disk_index(i)`: wählt die erste Zeile mit `disk_index == i`, scrollt dorthin und aktualisiert die Hervorhebung. `None` hebt die Auswahl der Laufwerksliste auf.

## DiskView-Erweiterung (`cmd_partitionscout.disk_view`)

```python
class DiskView:
    disk_clicked = Signal(int)
    marked_disk_index: int | None          # Property
    def mark_disk(self, index: int | None, scroll: bool = True) -> None
```

- `DiskInformationFrame` sendet bei einem Klick mit der linken Maustaste `clicked`; `DiskView` markiert diese Zeile und sendet `disk_clicked(index)`.
- Markierung: sichtbarer Rahmen (2 px, Palette-Farbe `Highlight`) um die Infobox; höchstens eine Zeile ist markiert. `mark_disk` scrollt bei `scroll=True` mit `ensureWidgetVisible`. Ein Index außerhalb der Zeilen hebt die Markierung auf.
- Unabhängig von `select_key`/`selected_key`; `_rebuild` (Öffnen/Schließen) hebt die Markierung auf.

## MainWindow

- `self.top_tabs: QTabWidget` mit Tab 0 „Partitionen“ (`partition_table_view`) und Tab 1 „DevBlock“ (`dev_block_view`); `top_tabs.setMaximumHeight(320)`; nach dem Start ist Tab 0 aktiv.
- `_show_disk_set`: Ist die Signatur gefunden und `read_config_block` liefert Daten → `dev_block_view.set_dev_block(parse_dev_block(raw), layouts)`, sonst `show_missing()`.
- `close_project_file`: `dev_block_view.clear()`, die Markierung wird über `disk_view.clear()` aufgehoben.
- Verdrahtung, geschützt durch `_syncing_selection`: `dev_block_view.disk_selected → disk_view.mark_disk(index)`, `disk_view.disk_clicked → dev_block_view.select_disk_index(index)`. Der aktive Tab wechselt nicht.
- Escape (`clear_partition_selection`) bleibt unverändert und betrifft die Markierung nicht.
