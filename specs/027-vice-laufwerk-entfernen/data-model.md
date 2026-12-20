# Data Model: Laufwerk entfernen (Spec 027)

Grundlage: `specs/024-vice-mehrere-luns/data-model.md`. Hier steht nur, was neu ist.

## ScenarioRemoval (neu, `scenario.py`)

Ein Eintrag aus `[[remove_drive]]`.

| Feld | Typ | Bedeutung |
|---|---|---|
| `scsi_id` | int | SCSI-ID 0–6 des zu entfernenden Laufwerks |
| `lun` | int | LUN 0–7 |

## Scenario (erweitert)

| Feld | Typ | Bedeutung |
|---|---|---|
| `removed_drives` | `tuple[ScenarioRemoval, ...]` | Entfernungen in Dateireihenfolge; Vorgabe `()` |

Abgeleitet:

- `final_drive_order` → `((0, 0),) + ` ID/LUN der Laufwerke mit `in_table` in Szenarioreihenfolge, ohne die entfernten Laufwerke. Das ist die Tabelle, die „add drive“ am Ende zeigen muss (FR-005).

### Prüfung beim Laden

Fehler mit Datei, Feld (`remove_drive[i].id` usw.) und Grund, bevor VICE startet:

- `[[remove_drive]]` ohne `[[drive]]`
- unbekannte Schlüssel (erlaubt sind nur `id`, `lun`)
- ID oder LUN außerhalb des Bereichs oder kein Ganzzahlwert
- ID 0/LUN 0 („das Systemlaufwerk lässt sich nicht entfernen“, research R1)
- Laufwerk steht nicht im Szenario oder hat `in_table = false`
- dasselbe Laufwerk zweimal

## Ablauf beim Bauen

1. HD-DOS installieren, Laufwerke eintragen, Partitionsschritte, ggf. weitere Laufwerke (wie Spec 024).
2. Für jeden Eintrag in `removed_drives` ein Durchgang mit frischem VICE im Konfigurationsmodus:
   - Platz *p* = Index des Laufwerks in der aktuell erwarteten Tabelle (Platz 0 = System).
   - „add drive“: RETURN, `R`, `Y` (Warnung), *p*-mal CRSR runter, RETURN.
   - Rückfrage „REMOVE DEV. *d* LUN. *l*“ prüfen; bei Abweichung `N` und Abbruch, sonst `Y`.
   - Auf „DRIVE HAS BEEN REMOVED.“ und `READY.` warten, Tabelle lesen, mit der Erwartung vergleichen.
3. Die Datei des entfernten Laufwerks bleibt neben der DHD-Datei (research D1).
4. Laufwerksstatus und `$=P` vom fertigen Satz, Scrubben und Ablage wie bisher.

### Zustände der erwarteten Tabelle

Für `luns_entfernt`: nach dem Eintragen `(0,0) (1,0) (0,1)` → nach dem Entfernen von (1,0) `(0,0) (0,1)`.

## Sollwerte `expected.json` (erweitert)

| Schlüssel | Wann | Inhalt |
|---|---|---|
| `c64.drives` | wie bisher bei `[[drive]]` | Tabelle nach dem **letzten** Durchgang, also nach dem Entfernen |
| `scenario_values.drives` | wie bisher | alle Laufwerke des Szenarios, unverändert |
| `scenario_values.removed_drives` | nur bei `[[remove_drive]]` | Liste `{"id": …, "lun": …}` in Dateireihenfolge |

Bisherige `expected.json` bleiben byte-gleich.

## Auswertung der Anwendung (unverändert, Sollwerte für die Tests)

`luns_entfernt` mit `.s10`:

| Datenträger | ID/LUN | Start | Blöcke | Hinweis |
|---|---|---|---|---|
| `luns_entfernt.dhd` | 0/0 | 0 | 8192 | – |
| `luns_entfernt.s01` | 0/1 | 8192 | 4096 | – |
| `luns_entfernt.s10` | 1/0 | 12288 | 6144 | nicht in Laufwerkstabelle |

Ohne `.s10`: die ersten beiden Datenträger; Partition 3 und 4 mit „reicht über das Ende der vorhandenen Dateien hinaus“.
