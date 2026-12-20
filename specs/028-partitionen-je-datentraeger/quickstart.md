# Quickstart: Lage der Partitionen je Datenträger prüfen

## Voraussetzungen

- Entwicklungsumgebung mit `.venv` (wie bisher), eingecheckte Abbilder unter `test_data/real/`
- Kein VICE nötig, außer für die optionale Gegenprüfung von `luns_entfernt`

## Prüfen

```bash
.venv/bin/python -m pytest -q
```

Erwartet: alle Tests grün. Ausdrücklich geprüft (siehe contracts/placement.md):

| Satz | Erwartung im Analyse-Log (Schritt „Partitionstabelle lesen“) |
|---|---|
| `hinter_dateiende` | `D81`: Hinweis „… reicht über das Ende der Datei hinter_dateiende.dhd hinaus (ab Block 2048).“ |
| `luns_entfernt` | `ZWEITE` ab 12288, `D41` ab 14416: „… auf luns_entfernt.s10, der nicht in der Laufwerkstabelle steht …“ |
| `luns_entfernt` ohne `.s10` | `ZWEITE`, `D41`: „… über das Ende der Laufwerkstabelle hinaus …“ |
| Mutation `luns_grenze-s10-fehlt` | `GRENZE`, `D81`, `ZWEITE`: „… auf dem fehlenden Datenträger luns_grenze.s10.“ |
| Mutation `luns_grenze-s01-fehlt` | `ZWEITE`, `D41`: „… auf dem fehlenden Datenträger luns_grenze.s01.“ |
| Mutation `luns_grenze-dhd-halbiert` | Partition 1 u. a.: „… über das Ende der Datei luns_grenze.dhd hinaus.“ |
| übrige echte Abbilder | keine neuen Hinweise |

Abdeckung: `tests/log_coverage.py` meldet keine Partition mit gestrichelter Umrandung ohne Hinweis und keinen Hinweis ohne Umrandung.

## Im Hauptfenster ansehen

```bash
.venv/bin/python -m cmd_partitionscout
```

`luns_entfernt.dhd` öffnen (vorher entpacken, z. B. aus einem Testlauf): `ZWEITE` und `D41` haben auf der Zeile von `.s10` eine gestrichelte rote Umrandung. Der Tooltip zeigt den Satz aus dem Log, ein Klick auf den Log-Eintrag springt zur Partition.

## Optional: Sollwerte gegen den Generator prüfen

```bash
.venv/bin/python -m tools.vice_testdata build luns_entfernt
```

Erwartet: `UNVERÄNDERT` (Szenariodatei und `expected.json` passen zueinander).
