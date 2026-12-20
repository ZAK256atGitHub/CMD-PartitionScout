# Quickstart: Gekürzt eingetragene Laufwerke

## Automatische Tests

```bash
.venv/bin/python -m pytest -q
```

Neue und angepasste Tests: `tests/test_disk_set.py`, `tests/test_partition_layout.py`, `tests/test_partition_bar.py`, `tests/test_disk_view.py`.

## Synthetische Szenarien (in Tests über `tests/lun_fixtures.py`)

1. Zwei Datenträger, Datei 0 hat 100 Blöcke, Eintrag 1 beginnt bei 60 → Zeile 0: frei 0–60, „Nicht genutzt“ 60–100, Hinweis „gekürzt eingetragen (40 Blöcke ungenutzt)“ ohne „⚠“ (US1).
2. Wie 1, aber Überstand 1 Block → „1 Block ungenutzt“ (US1, Szenario 5).
3. Ein Datenträger, Datei 100 Blöcke, Endmarke 60, Partition 50–80 → Partition mit „⚠“, Kreuzschraffur ab Block 60, Tooltip „⚠ Liegt hinter dem Ende laut Laufwerkstabelle“ (US2).
4. Datei 10000 Blöcke, Bereich 1000 → „≈ Nicht genutzt“ mit 25 % Breite (US3).

## Manuelle Prüfung

```bash
.venv/bin/cmd-partitionscout
```

- `test_data/drive56.dhd` und `test_data/empty_x64sc_.dhd` sehen aus wie vorher (SC-004).
- Legende zeigt „Nicht genutzt“ mit Kreuzschraffur.
