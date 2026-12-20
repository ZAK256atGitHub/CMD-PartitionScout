# Quickstart: Mutationstests am Code

Prüfanleitung für das Feature. Die Anleitung für Entwickler steht nach der Umsetzung in `docs/MUTATIONSTESTS.md`.

## Voraussetzungen

```bash
pip install -e ".[dev]" -c requirements-lock.txt
python -m tools.check          # muss grün sein
```

## 1. Ein Lauf mit einem Befehl (US1, FR-002, FR-005)

```bash
rm -rf mutants                 # nur für einen vollständigen Neubeginn
python -m tools.mutation
echo $?
```

Erwartet:
- Fortschritt von mutmut, danach die Tabelle je Modul wie in [contracts/mutation-command.md](contracts/mutation-command.md).
- Am Ende des Features: Spalten „überlebt“, „ohne Test“, „verdächtig“, „ungeprüft“ überall 0, Exit-Code 0 (SC-001).
- Laufzeit unter Linux ≤ 30 min (SC-004).

## 2. Arbeitsordner und Repository bleiben sauber (FR-004, SC-006)

```bash
git status --short             # keine Änderungen durch den Lauf
git check-ignore mutants       # gibt "mutants" aus
ruff check .                   # prüft mutants/ nicht
```

## 3. Ein Überlebender wird sichtbar und gezielt geprüft (US1, US2)

Probe, dass das Werkzeug wirklich anschlägt: In einer Wegwerf-Kopie eine Zeile in `src/cmd_partitionscout/partition_table.py` so ändern, dass kein Test sie bemerkt (z. B. eine neue, ungenutzte Hilfsfunktion mit `return 1`), dann:

```bash
python -m tools.mutation "cmd_partitionscout.partition_table*"
mutmut show <Name aus der Liste>
```

Erwartet: Exit-Code 1, Mutant in „überlebt“ bzw. „ohne Test“, Diff anzeigbar.

## 4. Ausnahmen haben eine Begründung (US3, FR-007)

```bash
grep -rn "pragma: no mutate" src/cmd_partitionscout/
python -m pytest tests/test_mutation_tool.py -q
```

Erwartet: Jede Fundstelle hat `(equivalent: …)`. Die Spalte „ausgenommen“ der Zusammenfassung stimmt mit der Zahl der Fundstellen je Modul überein. Richtwert: höchstens 5 % der Mutanten eines Moduls (SC-002).

## 5. Normale Prüfung unverändert (FR-003, SC-005)

```bash
time python -m tools.check
```

Erwartet: grün, höchstens 5 s langsamer als vorher, mutmut wird nicht aufgerufen.

## 6. Gegenprobe der Zählung (R3)

Für eine Stichprobe getöteter Mutanten in einem Wegwerf-Klon `mutmut apply <Name>` ausführen und `python -m pytest -q` starten. Erwartet: Die Suite wird rot. Damit ist ausgeschlossen, dass Fehler der Testinfrastruktur als getötet zählen.
