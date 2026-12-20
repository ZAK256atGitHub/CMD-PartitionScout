# Quickstart: Laufwerk entfernen prüfen (Spec 027)

Voraussetzungen wie Spec 021–026: VICE 3.9, ROMs, HD-System-Disk mit „add drive“, Xvfb, Einstellungsdatei `~/.config/cmd-partitionscout/vice_testdata.toml`.

## 1. Ohne VICE

```bash
.venv/bin/python -m pytest -q tests/test_vice_testdata_units.py
```

Erwartet: grün, auch die neuen Tests für `[[remove_drive]]`, die Cursor-Markierung in der Tabelle und `removed_drives`.

## 2. Szenario bauen

```bash
.venv/bin/python -m tools.vice_testdata build luns_entfernt
.venv/bin/python -m tools.vice_testdata build luns_entfernt   # zweiter Lauf
.venv/bin/python -m tools.vice_testdata build luns_grenze     # Rückwärtsverträglichkeit
```

Erwartet:

- erster Lauf: „Laufwerk ID 1/LUN 0 entfernt“, danach `NEU` (ca. 1 min)
- zweiter Lauf: `UNVERÄNDERT`
- `luns_grenze`: `UNVERÄNDERT` (SC-003)
- `test_data/real/luns_entfernt.*` zusammen höchstens 1 MiB (SC-005)
- `luns_entfernt.expected.json`: `c64.drives` = `[[0,0],[0,1]]`, `$=P` mit allen fünf Partitionen, `scenario_values.removed_drives`

## 3. Tests mit dem echten Abbild

```bash
.venv/bin/python -m pytest -q --durations=10
```

Erwartet: alle Tests grün, höchstens 5 s langsamer als vor dem Feature (SC-006; Ausgangswert 30,5 s am 16.12.2026). Geprüft wird insbesondere:

- `luns_entfernt` mit `.s10`: drei Datenträger, `.s10` „nicht in Laufwerkstabelle“ ab Block 12288, Partitionen wie `$=P`, nur der erwartete Hinweis, keine Fehler, Abdeckungstest grün
- ohne `.s10`: Partition 3 und 4 „reicht über das Ende“, Abdeckungstest grün

## 4. Anwendung (Sichtprüfung, optional)

`luns_entfernt` entpacken und in CMD PartitionScout öffnen: Reiter „Analyse“ zeigt den Hinweis zu ID 1/LUN 0. Die Grafik zeigt `.s10` hinter `.s01`.
