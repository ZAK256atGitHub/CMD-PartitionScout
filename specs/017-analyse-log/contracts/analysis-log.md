# Contract: `analysis_log.py` (Qt-frei)

```python
INFO: str; HINT: str; ERROR: str
GLOSSARY: dict[str, str]

def build_open_log(
    attempt: OpenAttempt,
    cmd_hd_result: CmdHdSearchResult | None,
    dev_block: DevBlock | None,
    drive_map: DriveMap | None,
    partition_table_result: PartitionTableResult | None,
    layouts: Sequence[DiskLayout],
    parts_by_disk: dict[int, Sequence[PartitionPart]],
    opened_at: datetime,
) -> AnalysisLog

def build_failed_open_log(
    attempt: OpenAttempt,
    error_message: str,
    still_open: Path | None,
    opened_at: datetime,
) -> AnalysisLog

def log_to_text(log: AnalysisLog) -> str        # Zwischenablage
def log_to_markdown(log: AnalysisLog) -> str    # gespeicherte Datei
```

## Zusicherungen

- Reine Funktionen: kein Dateizugriff, keine Qt-Abhängigkeit, deterministisch bei gleichem `opened_at`.
- `build_open_log` setzt `success=True`, die Schritte erscheinen in der Reihenfolge aus data-model.md, und die Nummern sind lückenlos ab 1 (übersprungene Schritte zählen mit).
- Für jede `DiskNote` jedes Layouts, jeden roten Slot, jede Partition mit `extends_beyond_file_end` und jedes Paar aus `overlapping_pairs` gibt es genau einen Eintrag mit gleicher Aussage (SC-003).
- Schritt 6 hat bei vorhandenem `dev_block` genau 56 Einträge mit `number` „6.1“ … „6.56“ für Slot 0–55, jeweils mit `LogTarget("slot", n)`.
- Signatursuche: Bei ≤ 100 erfolglosen Stellen erscheint je Stelle ein Eintrag, sonst ein Sammeleintrag „X = 0 bis X = m (k Stellen) geprüft – keine Signatur“, gefolgt vom Treffer.
- Texte sind deutsch und vollständige Sätze. Die 55-Geräte-Grenze wird nicht erwähnt. Werte stehen in `values`, nicht im `text`. Im `text` erlaubt sind nur Dateinamen, Anzahlen, Slot-/Partitions-/Datenträgernummern, ID/LUN, Blocknummern (dezimal) und Größen in benutzerfreundlicher Einheit; Offsets und Hex-Rohwerte (alles mit „$“) stehen ausschließlich in `values`.
- Schreibweise der Offsets in `values`: relativ zum Beginn der CMD-HD (X·$200) vierstellig „$05F0“, Bereiche „$05E6–$05E7“; Offsets in der Datei mit Präfix „Datei“ und mindestens sechs Hex-Stellen, z. B. „Datei $0005F0“. Rohbytes als „Byte $03“ bzw. „Bytes $00 $0E“, Blocknummern als „Block 3160064“, Dateigrößen in Byte als „1612709888 Byte“; mehrere Werte mit „ · “ getrennt.
- Jeder Glossarbegriff erscheint höchstens einmal als Erklärung, beim ersten Eintrag in Lesereihenfolge (Schritt vor seinen Einträgen).

## `log_to_text`

```text
Analyse: drive56.dhd
Datei: /…/test_data/drive56.dhd
Geöffnet: 12.12.2026 14:03:27
Ergebnis: erfolgreich – 3 Hinweise, 0 Fehler

1  [Info]  Datei prüfen: Die Datei hat die Endung .dhd und ist 1,5 GB groß.  |  1612709888 Byte
4  [Info]  CMD-HD-Signatur suchen: Die Signatur „CMD HD“ wurde bei X = 0 gefunden.  |  Datei $0005F0 · $05F0
6  [Fehler]  Laufwerkstabelle auswerten: 55 Laufwerke übernommen; Tabellenende bei Block 3160064.  |  $0500–$05DF
  6.1  [Info]  Slot 0: ID 0 / LUN 0, Start bei Block 0 – übernommen.  |  $0500 · Byte $00 · Block 0
  …
    (Slot: Ein Platz in der Laufwerkstabelle; …)
```

- Eine Zeile je Schritt bzw. Eintrag, unabhängig vom Aufklappzustand, mit zwei Leerzeichen Einrückung je Ebene. Leere `values` entfallen samt „|“.
- Die Zeilenanzahl ohne Kopf und Erklärungen entspricht `AnalysisLog.entry_count` (SC-007).

# Contract: Erweiterungen bestehender Module

- `project_file.ProjectFileManager.last_attempt -> OpenAttempt | None`, gesetzt bei jedem `open`. `open` ändert sonst nichts an seinem Verhalten oder Rückgabewert.
- `dhd_analysis.signature_candidates(file_size: int, found_x: int | None) -> tuple[int, ...]`: alle X-Werte in Prüfreihenfolge; `find_cmd_hd_signature` prüft genau diese.
- `partition_table.entry_decision(...)`, `partition_table.overlapping_pairs(...)`: siehe data-model.md. `read_partition_table` verwendet beide, das Ergebnis bleibt bei `success` unverändert.
- `PartitionTableResult.stop_offset`; `location`/`sectors` auch bei Abbruch.

## `log_to_markdown`

- Kopf `# Analyse: <Name>` mit Liste Datei/Geöffnet/Ergebnis, Abschnitt `## Übersicht` (Tabelle Nr./Stufe/Schritt/Ergebnis, Schritt als Link auf `#schritt-<n>`), je Schritt Anker, `## <n>. <Titel>`, Zeile mit Stufe/Hinweisen/Fehlern/Werten, Ergebnis (übersprungen kursiv) und Tabelle Nr./Stufe/Eintrag/Werte; am Ende `## Begriffe` mit allen Glossar-Erklärungen.
- Stufen als „ℹ️ Info“, „⚠️ Hinweis“, „❌ Fehler“; Werte in Backticks; `|` und Zeilenumbrüche in Zellen werden maskiert.
- Die Zahl der Eintragszeilen entspricht der Zahl der Einträge (SC-007).
