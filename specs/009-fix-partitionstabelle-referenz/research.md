# Research: Partitionstabelle an Referenz angleichen

## R1 – Quelle der angezeigten Partitionsnummer

- **Decision**: Die Spalte „Partitions-ID“ zeigt `PartitionEntry.partition_number`.
- **Rationale**: Laut [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440) ist die Partitionsnummer die Position in der Tabelle: 8 Einträge pro Sektor, Partition 0 ist die Systempartition, gelöschte Einträge lassen die übrigen an ihrem Platz. DirMaster zeigt für beide Testdateien genau diese Nummern (0, 1 bzw. 0–3). Der Parser berechnet `partition_number = sector_index * 8 + entry_slot` bereits korrekt, und bestehende Tests sichern das ab (`[0, 1, 8, 255]`, `[0, 3]`).
- **Alternatives considered**:
  - `PartitionIdGenerator` auf 0 starten lassen: verworfen. Das ergibt bei gelöschten Einträgen falsche Nummern, weil keine Lücke entsteht.
  - `partition_id` entfernen: verworfen. Spec 008 FR-012 nutzt die ID als interne Referenz (UserRole), und das soll ohne Not nicht wegfallen.

## R2 – Partitionen hinter dem Dateiende

- **Decision**: Die Prüfung `scsi_blocks_to_bytes(start + size) > file_size → continue` entfällt. Stattdessen wird `extends_beyond_file_end = True` gesetzt und `logger.warning(...)` mit Partitionsnummer, Ende in Bytes und Dateigröße protokolliert.
- **Rationale**: Gemessen an `test_data/empty_x64sc_.dhd`:
  - Dateigröße 34.094.080 Bytes (66.590 Blöcke).
  - Slot 3 „1581“: Typ 0x04, Start 65.808, Größe 1.600 Blöcke, Ende 34.512.896 Bytes, also 818 Blöcke hinter dem Dateiende.

  Die Tabelle selbst ist intakt: Sektoren 0–31 sind korrekt verkettet, der letzte Link ist `00 FF`. Das Image ist am Ende gekürzt, wie es bei Emulator-Images üblich ist, und DirMaster listet die Partition. Die Tabelleneinträge sind die maßgebliche Struktur, die physische Dateilänge nicht.
- **Alternatives considered**:
  - Nur Einträge zulassen, deren Start vor dem Dateiende liegt: verworfen. Das ist nicht referenzkonform und willkürlich.
  - Einen sichtbaren Hinweis in der Tabelle anzeigen: verworfen. Die Spec fordert ihn nicht (Assumptions), und die Spalten aus Spec 008 bleiben unverändert.

## R3 – Unveränderte Einleseregeln

- **Decision**: Folgende Regeln bleiben wie bisher:
  - Tabellenposition außerhalb der Datei → `invalid_location`.
  - Tabellensektor hinter dem Dateiende → `unexpected_end_of_file`.
  - Schleife oder ungültiger Link → `invalid_chain`.
  - Systempartition nur in Slot 0 und nur am CMD-HD-Start.
- **Rationale**: Die Spec verlangt das ausdrücklich (FR-006).

## R4 – Überlappungs-Warnung

- **Decision**: Die Warnung „Überlappende Partitionen erkannt“ nennt künftig die Partitionsnummern statt der internen IDs.
- **Rationale**: Die Spec (Edge Cases) verlangt konsistente Nummern in Anzeige und Log.

## R5 – Testdaten im Repository

- **Decision**: `test_data/drive56.dhd` ist bereits versioniert. Hinzu kommen nur `test_data/drive56.png` und `test_data/empty_x64sc_.png`. `test_data/empty_x64sc_.dhd` wird **nicht** eingecheckt und in `.gitignore` eingetragen. Der Test mit der echten Datei nutzt `pytest.skip`, wenn sie fehlt. Ein synthetischer Test baut die Partitionsstruktur von `empty_x64sc_.dhd` gekürzt in `tmp_path` nach: Slots 0–3 mit identischen Typen, Namen, Starts und Größen, Dateiende vor dem Ende von Slot 3.
- **Rationale**: So hat der Benutzer entschieden (ca. 32,5 MiB sollen nicht ins Repository). Der synthetische Test deckt das Verhalten auch ohne die lokale Datei vollständig ab.
- **Alternatives considered**: Datei per Git LFS einchecken: verworfen, der Benutzer will das nicht. Eine gekürzte Kopie einchecken: verworfen, weil der synthetische Test dieselbe Abdeckung ohne Binärdatei bietet.
