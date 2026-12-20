# Contract: `AnalysisLogView` und Einbindung

## `analysis_log_view.AnalysisLogView(QWidget)`

```python
EMPTY_MESSAGE = "Noch keine Datei geöffnet"
COLUMNS = ("Nr.", "Stufe", "Schritt", "Anzeigen in", "Werte")

target_activated = Signal(object)   # LogTarget

def set_log(self, log: AnalysisLog) -> None
def clear(self) -> None
def log(self) -> AnalysisLog | None
def copy_to_clipboard(self) -> None
def save_to_file(self, path: str | Path | None = None) -> bool   # None → Dateidialog
```

- `set_log`: Die Kopfzeile zeigt Dateiname, Pfad, Zeitpunkt und „n Hinweise, m Fehler“. Jeder Schritt wird ein Top-Level-Item und jeder Eintrag ein Kind. Spalte „Stufe“ enthält Icon, Text und Farbe. Ein Schritt mit Kindern zeigt hinter dem Titel „(2 Hinweise, 1 Fehler)“, sofern ungleich null. Schritte mit `severity == ERROR` sind aufgeklappt, alle anderen zugeklappt.
- Tooltip eines Items: die Erklärungen (Glossar) und bei `target` zusätzlich „Doppelklick: anzeigen“.
- Erkennbarkeit der Sprungziele: Spalte „Anzeigen in“ mit „→ DevBlock“ (slot/field), „→ Partitionen“ (partition) bzw. „→ Grafik“ (disk) in Link-Farbe, unterstrichen; Hand-Mauszeiger über solchen Einträgen (`itemEntered`); Hinweiszeile `JUMP_HINT` über der Liste; Schaltfläche „Anzeigen“ (`show_selected`) nur aktiv, wenn der gewählte Eintrag ein Ziel hat.
- Doppelklick oder Kontextmenü „Anzeigen“ auf ein Item mit `target` löst `target_activated(target)` aus. Ohne `target` passiert nichts, und der Menüpunkt ist deaktiviert.
- `clear`: Liste leer, Kopfzeile `EMPTY_MESSAGE`, „Kopieren“ und „Speichern …“ deaktiviert.
- `copy_to_clipboard`: `QGuiApplication.clipboard().setText(log_to_text(log))`. Strg+C bei fokussierter Liste ruft dasselbe auf.
- `save_to_file`: Der Vorschlag ist `<Ordner der DHD>/<stem>_analyse.md` (Filter „Markdown-Dateien (*.md)“, fehlende Endung wird zu `.md`), geschrieben wird `log_to_markdown(log)` in UTF-8. Bei `OSError` erscheint `QMessageBox.warning(self, "Analyse speichern", "Die Datei … konnte nicht gespeichert werden: <Grund>")` und der Rückgabewert ist `False`. Ein abgebrochener Dialog liefert `False` ohne Meldung.

## `DevBlockView` (erweitert)

```python
def select_slot(self, slot: int) -> None
def select_field(self, offset: int) -> None
```

- `select_slot`: wählt die Zeile des Slots, scrollt dorthin und hebt die Bytes hervor. Gehört ein Datenträger dazu, wird `disk_selected(index)` ausgelöst, sonst `disk_selected(None)`.
- `select_field`: wählt das erste Feld (nicht Gruppe, nicht Zusammenfassung), dessen `byte_offsets` `offset` enthält, klappt die Gruppe auf, scrollt und hebt die Bytes hervor. Die Laufwerkswahl wird aufgehoben.

## `MainWindow`

- `top_tabs` erhält den dritten Reiter „Analyse“ (`self.analysis_log_view`). Der aktive Reiter ändert sich beim Öffnen nicht.
- `open_project_file`:
  - Abgebrochener Dialog: keine Änderung.
  - Fehlschlag: `analysis_log_view.set_log(build_failed_open_log(attempt, message, current_file_or_None, now))`, danach wie bisher `QMessageBox.warning`.
  - Erfolg: `_show_disk_set` baut nach dem Füllen der Ansichten `build_open_log(...)` aus denselben Objekten und ruft `set_log`.
- `close_project_file` ruft `analysis_log_view.clear()`.
- `_on_log_target(target)`:
  - `slot`/`field`: `top_tabs.setCurrentWidget(dev_block_view)`, dann `select_slot`/`select_field`. Ein ausgelöstes `disk_selected` markiert die Grafik über den bestehenden Weg.
  - `partition`: `top_tabs.setCurrentWidget(partition_table_view)`, `partition_table_view.select_partition_id(id)` und Grafik-Auswahl samt `ensure_key_visible` wie `_on_table_partition_selected`.
  - `disk`: `disk_view.mark_disk(index)` und `dev_block_view.select_disk_index(index)`, kein Reiterwechsel.
  - Ziele, die nicht mehr existieren (z. B. Partition ohne gültige Tabelle), bewirken nichts.
