# Quickstart: Große Funktionen aufteilen prüfen

**Feature**: [spec.md](spec.md) · **Plan**: [plan.md](plan.md)

Voraussetzung: Entwicklungsumgebung nach README mit Lock-Datei (`pip install -e ".[dev]" -c requirements-lock.txt`). Für Schritt 5 zusätzlich VICE wie in `tools/vice_testdata/README.md` eingerichtet.

## 1. Alle Prüfungen (SC-001, SC-006, SC-007)

```bash
python -m tools.check
```

Erwartet: ruff, mypy und pytest `OK`. ruff prüft jetzt auch C901 mit Grenze 15 ([research.md](research.md) R8). Die Laufzeit von pytest liegt höchstens 35 s über dem Wert vor dem Feature (17.12.2026: 35,8 s).

Komplexität zur Kontrolle einzeln anzeigen:

```bash
ruff check --select C901 --config 'lint.mccabe.max-complexity=10' --output-format concise src tools tests
```

Erwartet: nur Funktionen bis 15 und die beiden des Petspeed-Decompilers (`render`, `decode`), die in der Projektkonfiguration ausgenommen sind.

## 2. Analyse-Log unverändert (SC-003)

```bash
python -m pytest tests/test_analysis_log_snapshots.py -q
```

Erwartet: alle Fälle grün, `git status tests/snapshots` ohne Änderung. Vollständigkeit der Fälle:

```bash
python -m pytest tests/test_analysis_log_snapshots.py tests/test_mutations.py -q --cov=cmd_partitionscout.analysis_log --cov-branch --cov-report=term-missing
```

Erwartet: 100 % Zeilen und Zweige im Paket. `tests/test_mutations.py` gehört dazu, weil es die Vergleichsdateien der 55 beschädigten Abbilder prüft.

## 3. Generator unverändert ohne VICE (FR-006)

```bash
python -m pytest tests/test_vice_testdata_build.py tests/test_vice_testdata_build_snapshots.py tests/test_vice_testdata_units.py -q
```

Erwartet: grün, Vergleichsdateien `tests/snapshots/build-*.json` und `scenarios.json` unverändert. `git log -p` zeigt, dass diese Tests vor dem Aufteilen entstanden und danach nicht mehr geändert wurden.

## 4. Mutationstests `disk_set.py` (SC-004)

```bash
rm -rf mutants          # frische Testzuordnung nach neuen Funktionen (research.md R1)
python -m tools.mutation "cmd_partitionscout.disk_set*"
```

Erwartet: Zeile `disk_set` mit 0 in „überlebt“, „ohne Test“, „verdächtig“; Rückgabewert 0. Dauer einige Minuten.

## 5. Lauf mit echtem VICE (SC-005)

```bash
python -m tools.vice_testdata build --all
git status test_data
```

Erwartet: alle 18 Szenarien `UNVERÄNDERT`, `git status` ohne Änderung. Dauer ca. 25 min. Bei Abweichung: `git restore test_data/real`, Ursache untersuchen ([research.md](research.md) R7).

## 6. Dokumente

- `docs/OFFENE_PUNKTE.md`: Punkt „Große Funktionen aufteilen“ abgehakt mit Ergebnis; Decompiler-Punkt um `render`/`decode` ergänzt.
- `CLAUDE.md`: Abschnitt „Analyse-Log“ nennt das Paket `src/cmd_partitionscout/analysis_log/`.
- `docs/MUTATIONSTESTS.md`: Abschnitt zu „ohne Test“ nach neuen Funktionen.
