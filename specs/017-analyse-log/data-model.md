# Data Model: Analyse-Log

Alle Klassen außer der View sind Qt-frei und `@dataclass(frozen=True)`.

## OpenAttempt (`project_file.py`, neu)

Ergebnis eines Aufrufs von `ProjectFileManager.open` (R2).

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| `selected_path` | `Path` | gewählte Datei, wie übergeben |
| `resolved_path` | `Path \| None` | aufgelöster Pfad (`None` bei falscher Endung) |
| `extension_ok` | `bool` | Endung `.dhd` |
| `exists` | `bool \| None` | existiert (`None`: nicht geprüft, nur bei falscher Endung) |
| `is_file` | `bool \| None` | ist eine Datei (`None`: nicht geprüft) |
| `file_size_bytes` | `int \| None` | Größe der DHD-Datei (`None`: nicht ermittelt) |
| `already_open` | `bool` | dieselbe Datei war schon offen (keine neue Suche, keine neue Sperre) |
| `found_files` | `tuple[LunFile, ...]` | Ergebnis von `find_lun_files` (DHD zuerst); bei `already_open` die weiterverwendeten `current_files` |
| `locked_files` | `tuple[Path, ...]` | der Reihe nach in diesem Versuch gesperrt; bei `already_open` leer |
| `result` | `LockResult` | Gesamtergebnis |
| `failed_path` | `Path \| None` | Datei, an der es scheiterte |

`ProjectFileManager.last_attempt: OpenAttempt | None` wird von `close()` nicht verändert.

**Erneutes Öffnen derselben Datei** (`already_open=True`): `open` sucht und sperrt nicht erneut. Dann gilt `exists=True`, `is_file=True`, `file_size_bytes = current_files[0].size_bytes`, `found_files = current_files`, `locked_files = ()`, `result = SUCCESS`, `failed_path = None`. Im Log sagt Schritt 2 „Die Datei ist bereits geöffnet; die beim ersten Öffnen gefundenen Dateien werden weiterverwendet“ (Einträge je Datei wie sonst), und Schritt 3 sagt „Die Dateien sind bereits gesperrt; es wird nichts neu gesperrt“ (INFO, Einträge je Datei „bereits gesperrt“). Die Schritte 4–10 laufen wie bei einem neuen Öffnen.

## PartitionTableResult (`partition_model.py`, erweitert)

- `location`, `sectors` werden jetzt auch bei `invalid_chain`, `unexpected_end_of_file` und `invalid_table` gefüllt (soweit gelesen).
- neu: `stop_offset: int | None = None`: Datei-Offset des Sektors bzw. Verweises, an dem abgebrochen wurde.

## EntryDecision (`partition_table.py`, neu)

`entry_decision(raw_entry, partition_number, location) -> EntryDecision`

| Feld | Typ | Werte |
|------|-----|-------|
| `kind` | `str` | `"empty"` (Typ $00), `"accepted"`, `"rejected_system"` |
| `reason` | `str` | einfacher Satz bei `rejected_system`, sonst leer |

`overlapping_pairs(partitions) -> tuple[tuple[PartitionEntry, PartitionEntry], ...]`: dieselbe Prüfung wie die bisherige Logger-Warnung.

## Severity (`analysis_log.py`)

`INFO = "info"`, `HINT = "hint"`, `ERROR = "error"`; Rangfolge INFO < HINT < ERROR. Anzeigetexte: „Info“, „Hinweis“, „Fehler“.

## LogTarget

| Feld | Typ | Werte |
|------|-----|-------|
| `kind` | `str` | `"slot"`, `"field"`, `"partition"`, `"disk"` |
| `value` | `int` | Slot 0–55, Offset $0400–$05FF, `partition_id`, Datenträgerindex |

## LogEntry

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| `number` | `str` | „6“, „6.12“ (Hauptschritt.Laufnummer) |
| `severity` | `str` | Severity |
| `text` | `str` | Satz in einfacher Sprache |
| `values` | `str` | technische Werte, z. B. „$0503 · Byte $03 · Start 172032“ |
| `target` | `LogTarget \| None` | Sprungziel |
| `explanations` | `tuple[str, ...]` | Glossar-Erklärungen beim ersten Auftreten (R7) |

## LogStep (Hauptschritt)

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| `number` | `int` | 1 … n, fortlaufend in Ausführungsreihenfolge |
| `title` | `str` | z. B. „Laufwerkstabelle auswerten“ |
| `result` | `str` | Ergebnissatz |
| `values` | `str` | technische Werte des Schritts |
| `own_severity` | `str` | Stufe des Schritts selbst (z. B. ERROR bei Abbruch) |
| `entries` | `tuple[LogEntry, ...]` | Einzeleinträge |
| `skipped` | `bool` | übersprungen; `result` nennt Grund und entfallene Schritte |
| `explanations` | `tuple[str, ...]` | wie bei `LogEntry` |

Abgeleitet: `severity` = max(`own_severity`, Stufen der `entries`); `hint_count`, `error_count`; `expanded_initially` = `severity == ERROR` (FR-020).

## AnalysisLog

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| `file_name` | `str` | Name der gewählten Datei |
| `file_path` | `Path` | voller Pfad |
| `opened_at` | `datetime` | Zeitpunkt des Versuchs |
| `success` | `bool` | Öffnen erfolgreich |
| `steps` | `tuple[LogStep, ...]` | Hauptschritte |

Abgeleitet: `entry_count` (Schritte + Einträge, für SC-007), `hint_count`, `error_count`.

## Hauptschritte und Quellen

| Nr. | Titel | Quelle | Einträge | Ziel |
|-----|-------|--------|----------|------|
| 1 | Datei prüfen | `OpenAttempt` | – | – |
| 2 | Zugehörige LUN-Dateien suchen | `OpenAttempt.found_files` | je gefundene Datei; Sammeleintrag „n Namen geprüft, nicht vorhanden“ | `disk` (nur bei Erfolg) |
| 3 | Dateien sperren | `OpenAttempt.locked_files`, `failed_path` | je Datei | – |
| 4 | CMD-HD-Signatur suchen | `CmdHdSearchResult`, `signature_candidates` | je Stelle (Zusammenfassung > 100) | `field` $05F0 beim Treffer |
| 5 | Konfigurationsblock lesen | `DevBlock` | OS 0/1-Version+Datum, Geräteadresse, Standardpartition, Lage der Partitionstabelle, Signatur, reservierte Felder ≠ $00 (Hinweis) | `field` |
| 6 | Laufwerkstabelle auswerten | `DevBlock.slots`, `DriveMap` | je Slot 0–55 | `slot` |
| 7 | Partitionstabelle lesen | `PartitionTableResult`, `entry_decision`, `overlapping_pairs` | je Sektor; je belegter Eintrag; „n leere Einträge übersprungen“ je Sektor; Überlappungen | `partition` (übernommen) |
| 8 | Datenträger anordnen | `DiskLayout`s | je Datenträger, Hinweise als Stufe HINT/ERROR | `disk` |
| 9 | Partitionen den Datenträgern zuordnen | `parts_by_disk` | je mehrteilige Partition | `partition` |
| 10 | Ergebnis | alle | – | – |

Fehlt die Signatur, sind die Schritte 5–7 und 9 als `skipped` mit Grund aufgeführt; 8 läuft trotzdem (Datenträger ohne Laufwerkstabelle). Scheitert das Öffnen, endet das Log nach Schritt 1, 2 oder 3 mit einem Schritt „Öffnen abgebrochen“ (ERROR), dessen Text der Meldung von `MainWindow._open_error_message` entspricht, und bei bereits geöffneter Datei ein INFO-Eintrag „Weiterhin wird <Name> angezeigt“.

## Zuordnung der Stufen (FR-019)

| Sachverhalt | Stufe |
|-------------|-------|
| Öffnen gescheitert, keine Signatur, Partitionstabelle ungültig/abgebrochen | ERROR |
| Slot `invalid_id_lun`, `duplicate`, `end_before_start`, `no_end_marker` | ERROR (wie rot in DevBlock) |
| Slot `behind_end` | INFO („ignoriert“) |
| `DiskNote` mit `warning=True` (Datei fehlt, nicht in Laufwerkstabelle, kein Vielfaches von 512, keine Endmarke) | HINT; „Datei fehlt“ ERROR |
| `DiskNote` `shortened` (`warning=False`) | INFO |
| Partition `extends_beyond_file_end`, Überlappung, verworfene Systempartition | HINT |
| reserviertes Feld ≠ $00 | HINT |
