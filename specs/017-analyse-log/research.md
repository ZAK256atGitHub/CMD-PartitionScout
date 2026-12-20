# Research: Analyse-Log

## R1 – Woher kommen die Log-Einträge?

- **Decision**: Das Log wird nach der Auswertung aus den vorhandenen Ergebnisobjekten aufgebaut (`OpenAttempt`, `CmdHdSearchResult`, `DevBlock`, `DriveMap`, `PartitionTableResult`, `DiskLayout`s, `parts_by_disk`). Ein neues Qt-freies Modul `analysis_log.py` enthält dafür reine Funktionen (`build_open_log`, `build_failed_open_log`). Wo die Ergebnisobjekte heute zu wenig festhalten, werden sie minimal erweitert (R2, R3).
- **Rationale**: FR-004 verlangt, dass das Log genau die angezeigte Auswertung beschreibt und keine Datei ein zweites Mal liest. Aus denselben Objekten, mit denen die Ansichten gefüllt werden, können Log und Ansichten nicht voneinander abweichen. Die Analysefunktionen bleiben unverändert und ohne Log-Parameter testbar.
- **Alternatives considered**:
  - *Recorder-Objekt in jede Analysefunktion reichen* (`trace=None`): Das wäre sehr genau, würde aber sechs Funktionen und ihre Tests verändern und Text und Logik vermischen. Verworfen.
  - *Python-`logging` mitschneiden*: Die Meldungen sind technisch und englisch/uneinheitlich, ohne Struktur, Stufenzähler und Sprungziele. Verworfen.
  - *Eigene zweite Auswertung nur für das Log*: verstößt gegen FR-004. Verworfen.

## R2 – Öffnungsversuch festhalten (FR-005–FR-007, US 3)

- **Decision**: `ProjectFileManager.open` speichert zusätzlich `last_attempt: OpenAttempt` mit der gewählten und aufgelösten Datei, der Prüfung der Endung, Existenz und Größe, den gefundenen LUN-Dateien, den der Reihe nach gesperrten Dateien, dem `LockResult` und `failed_path`. Bei „dieselbe Datei ist schon offen“ wird `already_open=True` vermerkt; `found_files` sind dann die weiterverwendeten `current_files` und `locked_files` ist leer (data-model.md „Erneutes Öffnen derselben Datei“).
- **Rationale**: Bei einem Fehlschlag sind `current_files` und `current_file` absichtlich unverändert. Ohne diesen Datensatz wüsste das Log nicht, welche Dateien gefunden und gesperrt wurden.
- **Alternatives considered**: Die Sperrlogik in `MainWindow` duplizieren, was das Verhalten aus Spec 003/012 aufbrechen würde. Verworfen.

## R3 – Partitionstabelle bei Abbruch (FR-011)

- **Decision**: `PartitionTableResult` erhält bei jedem Status `location` (falls bekannt), die bis zum Abbruch gelesenen `sectors` und das neue Feld `stop_offset: int | None` (der Sektor, an dem abgebrochen wurde). Gelöschte Einträge, verworfene Systempartitionen und Überlappungen leitet `analysis_log` aus `sectors[*].raw_data` bzw. aus `partitions` ab, mit denselben Regeln wie `read_partition_table`. Dafür werden zwei kleine reine Hilfsfunktionen aus `partition_table.py` exportiert: `entry_decision(raw_entry, number, location)` und `overlapping_pairs(partitions)`. `read_partition_table` nutzt sie selbst, sodass die Regel nur an einer Stelle steht.
- **Rationale**: Bei `invalid_chain` und `unexpected_end_of_file` gibt das Ergebnis heute nichts zurück. FR-011 und die Edge Cases verlangen aber den Sektor des Abbruchs. Die gemeinsame Entscheidungsfunktion stellt sicher, dass „übernommen/verworfen“ im Log und in der Auswertung identisch sind.
- **Alternatives considered**: Die Gründe für verworfene Einträge als Liste in `PartitionTableResult` speichern. Das wäre möglich, mischt aber Text in das Modell. Verworfen zugunsten der gemeinsamen Hilfsfunktion.

## R4 – Signatursuche (FR-008)

- **Decision**: Die geprüften Stellen werden aus Dateigröße und Ergebnis berechnet: X = 0, 128, 256, …, bis zum gefundenen X bzw. bis die nächste Stelle nicht mehr in die Datei passt. Dafür gibt es eine reine Funktion `signature_candidates(file_size, found_x)` in `dhd_analysis.py`, und `find_cmd_hd_signature` verwendet sie für die Schrittweite. Bei mehr als 100 erfolglosen Stellen werden sie zusammengefasst (Edge Case).
- **Rationale**: Die Suche ist deterministisch, daher ist kein erneutes Lesen nötig. Die Dateigröße steht im `OpenAttempt`.
- **Alternatives considered**: Die Kandidatenliste im `CmdHdSearchResult` speichern. Das bläht das Ergebnis bei großen Dateien unnötig auf. Verworfen.

## R5 – Laufwerkstabelle (FR-010)

- **Decision**: Die Einträge je Slot stammen aus `DevBlock.slots` (Status wie im Reiter DevBlock). Das Tabellenende und der Hinweis „Ende liegt nicht hinter allen Starts – unbrauchbar“ stammen aus `DriveMap` (die Größe, die die Anordnung tatsächlich verwendet).
- **Rationale**: Gleiche Aussagen wie in der DevBlock-Ansicht (FR-019). Die Anordnung beruht auf `DriveMap`, deshalb muss das Log deren Tabellenende nennen.

## R6 – Darstellung

- **Decision**: `AnalysisLogView(QWidget)` mit Kopfzeile (`QLabel`), Werkzeugzeile („Alle aufklappen“, „Alle zuklappen“, „Kopieren“, „Speichern …“) und einem `QTreeWidget` mit den Spalten „Nr.“, „Stufe“, „Schritt“ und „Werte“. Text wird umbrochen (`setWordWrap(True)`, uniform row heights aus). Die Stufe wird als Text plus Standard-Icon (`QStyle.SP_MessageBoxInformation/Warning/Critical`) und Vordergrundfarbe (Fehler `#b00000` wie `ERROR_COLOR`, Hinweis `#c05800`) dargestellt.
- **Rationale**: Das Muster entspricht dem Feldbaum der DevBlock-Ansicht. Ein `QTreeWidget` bietet Aufklappen, Mehrspaltigkeit und Tooltips ohne eigenes Modell. Die Größenordnung (unter 500 Einträge) ist unkritisch.
- **Alternatives considered**: `QTextBrowser` mit HTML ist einfacher beim Kopieren, hat aber kein Aufklappen und keine Sprungziele pro Zeile. Verworfen.

## R7 – Fachbegriffe erklären (FR-016)

- **Decision**: Ein festes Glossar in `analysis_log.py` (`GLOSSARY`: Block, Signatur, Konfigurationsblock, Slot, Laufwerkstabelle, Endmarke, LUN, Partition, Partitionstabelle, Sektor, Datenträger). Beim Aufbau wird jeder Begriff beim ersten Eintrag, der ihn verwendet, als `explanation` angehängt. Die View zeigt sie als Tooltip, der Klartext-Export als eingerückte Zeile „(Begriff: …)“.
- **Rationale**: Testbar ohne GUI und unabhängig vom Aufklappzustand.

## R8 – Weitergabe (FR-025–FR-027)

- **Decision**: `log_to_text(log) -> str` (Qt-frei) liefert den Klartext mit 2 Leerzeichen Einrückung je Ebene und dem Format `Nr.  [Stufe]  Text  |  Werte`. Die View legt ihn über `QGuiApplication.clipboard()` in die Zwischenablage und speichert ihn über `QFileDialog.getSaveFileName` und `Path.write_text(encoding="utf-8")`. `OSError` führt zu `QMessageBox.warning`. Strg+C auf der Liste wird über `QShortcut` (Kontext Widget) auf dieselbe Funktion gelegt.

## R9 – Sprungziele (FR-021–FR-024)

- **Decision**: Ein Eintrag trägt optional ein `LogTarget(kind, value)` mit `kind` ∈ {`slot`, `field`, `partition`, `disk`}. `AnalysisLogView.target_activated(LogTarget)` wird bei Doppelklick oder über das Kontextmenü „Anzeigen“ ausgelöst. `MainWindow` setzt das Ziel um:
  - `slot`/`field` → Reiter DevBlock; dazu werden zwei neue Methoden `DevBlockView.select_slot(slot)` und `DevBlockView.select_field(offset)` eingeführt, die wie eine Benutzerauswahl Hervorhebung und `disk_selected` (Slot mit Datenträger → Grafik) auslösen.
  - `partition` → Reiter Partitionen, `partition_table_view.select_partition_id` und den bestehenden Sync zur Grafik.
  - `disk` → `disk_view.mark_disk(index)` und `dev_block_view.select_disk_index(index)`, ohne Reiterwechsel.
- **Rationale**: Die bestehenden Auswahlwege (Spec 010/014) werden wiederverwendet. Neu sind nur die zwei Auswahlmethoden der DevBlock-Ansicht.

## R10 – Zeitstempel und Testbarkeit

- **Decision**: `build_open_log(..., opened_at: datetime)` erhält den Zeitpunkt als Parameter. `MainWindow` übergibt `datetime.now()`. Die Anzeige erfolgt im lokalen Format (`QLocale().toString(..., QLocale.ShortFormat)`), der Klartext im Format `%d.%m.%Y %H:%M:%S`.
- **Rationale**: Deterministische Tests.
