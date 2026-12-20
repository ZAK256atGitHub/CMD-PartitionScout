# Quickstart: Zweizeilige Legende mit Tooltips

## Automatische Tests

```bash
.venv/bin/python -m pytest -q
```

Neue und angepasste Tests: `tests/test_partition_layout.py`, `tests/test_partition_bar.py` (Schnittstelle siehe [contracts/legend.md](contracts/legend.md)).

## Szenarien

1. Legende 1200 px breit: `entry_rects()` liefert 9 Einträge in Zeile 1 und 4 in Zeile 2; Höhe = 2 Zeilen (US1).
2. `sizeHint().width()` ist höchstens 65 % der früheren einzeiligen Breite (SC-002).
3. `entry_at` auf Farbfeld und auf Text jedes Eintrags liefert seine Bezeichnung; im Abstand zwischen zwei Einträgen und rechts neben dem letzten `None` (US2).
4. `legend_tooltip(label)` beginnt für alle 13 Bezeichnungen mit der Bezeichnung und enthält die Beschreibung aus spec.md FR-005 (SC-003).
5. Legende 200 px breit: bleibt 2 Zeilen hoch, `minimumSizeHint().width() == 0` (US1, Szenario 3).

## Manuelle Prüfung

```bash
.venv/bin/cmd-partitionscout
```

- `test_data/empty_x64sc_.dhd` öffnen: Legende in 2 Zeilen, bei 800 px Fensterbreite vollständig sichtbar (SC-001).
- Maus auf jeden Punkt: Tooltip mit Bezeichnung und Beschreibung; zwischen den Punkten keiner.
