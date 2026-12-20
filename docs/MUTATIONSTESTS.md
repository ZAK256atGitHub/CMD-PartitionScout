# Mutationstests am Code

Spec 030 (`specs/030-mutationstests-code/`). Werkzeug: [mutmut](https://github.com/boxed/mutmut) 3.10.

## Wozu

Die Zeilenabdeckung der Tests (98 %) sagt nur, dass jede Zeile einmal läuft. Ob ein Fehler in einer Zeile auch auffällt, sagt sie nicht. mutmut baut deshalb kleine Fehler in den Code ein, die **Mutanten**: Es macht z. B. aus `<` ein `<=`, aus `0` eine `1` oder aus einem Text `None`. Für jeden Mutanten startet es die Tests. Schlägt mindestens ein Test fehl, ist der Mutant **getötet**. Bleiben alle grün, hat er **überlebt**, und an dieser Stelle hat die Testsuite eine Lücke.

Abgrenzung: Spec 025 („Mutationstests auf Basis echter Abbilder“, `tests/test_mutations.py`) beschädigt die **Abbilder** und prüft, dass die Auswertung robust bleibt. Hier wird der **Code** verändert.

Mutiert werden die Module mit der fachlichen Auswertung:

- `src/cmd_partitionscout/partition_table.py`
- `src/cmd_partitionscout/disk_set.py`
- `src/cmd_partitionscout/dev_block.py`

Weitere Module kommen dazu, indem man sie in `pyproject.toml` unter `[tool.mutmut] only_mutate` einträgt.

## Aufruf

```bash
python -m tools.mutation
```

Ein Teil genügt, wenn man an einem Modul arbeitet:

```bash
python -m tools.mutation "cmd_partitionscout.disk_set*"
python -m tools.mutation "cmd_partitionscout.disk_set.x_split_partitions*"
```

Mit Muster zählt die Tabelle nur die ausgewählten Mutanten, die übrigen Module stehen dann mit Nullen darin. So endet auch ein Lauf über ein einzelnes Modul mit 0, wenn darin alles getötet ist.

Der Lauf gehört nicht zu `python -m tools.check`, weil er lange dauert (siehe „Laufzeit“). Man startet ihn von Hand vor größeren Änderungen an den mutierten Modulen, z. B. vor einem Refactoring.

mutmut merkt sich die Ergebnisse im Ordner `mutants/`, den git ignoriert. Ein späterer Lauf prüft nur Mutanten in Funktionen, die sich geändert haben, oder deren Tests sich geändert haben. Für einen vollständigen Neubeginn löscht man den Ordner:

```bash
rm -rf mutants
```

## Ergebnis lesen

Am Ende steht eine Tabelle je Modul:

```text
=== Ergebnis ===
Modul               getötet       Zeit   überlebt  ohne Test verdächtig  ungeprüft  ausgenommen
partition_table         ...
```

| Spalte | Bedeutung |
|---|---|
| getötet | Ein Test schlägt fehl. Gut |
| Zeit | Der Test lief in eine Zeitüberschreitung, z. B. durch eine Endlosschleife. Zählt als getötet |
| überlebt | Alle Tests grün. Lücke |
| ohne Test | Kein Test ruft die Funktion auf. Meist toter Code, nach einem Refactoring aber oft eine veraltete Testzuordnung (siehe „Mutanten ohne Test nach einem Refactoring“) |
| verdächtig | mutmut konnte den Lauf nicht auswerten (Absturz, unerwarteter Exit-Code). Einzeln wiederholen |
| ungeprüft | Noch nicht gelaufen, z. B. nach Abbruch mit Strg+C |
| ausgenommen | Zeilen mit begründeter Ausnahme (siehe unten). mutmut erzeugt dort keine Mutanten |

Der Befehl gibt 0 nur zurück, wenn kein Mutant überlebt, ohne Test, verdächtig oder ungeprüft ist. Darunter stehen die Namen aller übrigen Mutanten.

Einen Mutanten ansehen:

```bash
mutmut show cmd_partitionscout.disk_set.x_split_partitions__mutmut_17
mutmut browse        # interaktive Übersicht, r = Mutant neu prüfen
```

## Mutanten ohne Test nach einem Refactoring

mutmut merkt sich in `mutants/`, welche Tests welche Funktion aufrufen. Bei einem späteren Lauf sammelt es diese Zuordnung nur für neue oder geänderte **Tests** neu, nicht für neue Funktionen im Code. Teilt man eine Funktion in Hilfsfunktionen auf, ohne die Tests zu ändern, kennt mutmut für die neuen Funktionen keinen Test. Ihre Mutanten stehen dann in der Spalte „ohne Test“, obwohl die Tests sie über die aufrufende Funktion erreichen (Spec 031, research.md R1).

Abhilfe: nach neuen oder umbenannten Funktionen den Ordner löschen und neu starten:

```bash
rm -rf mutants
python -m tools.mutation "cmd_partitionscout.disk_set*"
```

`python -m tools.mutation` weist darauf hin, sobald Mutanten ohne Test übrig bleiben. Bleiben sie auch nach einem Lauf mit frischem Ordner, ruft wirklich kein Test die Funktion auf.

## Vorgehen bei einem Überlebenden

1. Mit `mutmut show <Name>` die Änderung ansehen.
2. Ändert sie etwas, das Anwender, Analyse-Log oder ein Ergebnisobjekt zeigt, kommt ein Test mit fachlicher Erwartung dazu. Am besten an einem echten Abbild aus `test_data/real/` oder an den synthetischen Abbildern aus `tests/lun_fixtures.py`. Meist geht es um Grenzwerte (genau an der Grenze und eins daneben), um vollständige Ergebnisobjekte statt einzelner Felder oder um genaue Texte.
3. Ist die Stelle Code ohne Wirkung, z. B. ein Zweig, der dasselbe tut wie der übrige Code, oder eine Prüfung, die eine spätere schon abdeckt, wird er ohne Verhaltensänderung entfernt.
4. Ist der Mutant nachweislich gleichwertig zum Original (**äquivalent**) und lässt sich die Stelle nicht sinnvoll vereinfachen, bekommt die Zeile eine Ausnahme (siehe unten).
5. Zeigt der Mutant einen echten Fehler, wird er behoben. Dabei gilt CLAUDE.md „Analyse-Log“. Oder er kommt als offener Punkt nach `docs/OFFENE_PUNKTE.md`.
6. Das Modul erneut laufen lassen, bis nichts mehr überlebt.

## Ausnahmen

Format, am Ende genau einer Codezeile, Begründung englisch:

```python
return int.from_bytes(data, "big")  # pragma: no mutate (equivalent: byteorder defaults to "big" from Python 3.11 on)
```

- Ohne Begründung, als Block (`block`) oder als Bereich (`start`/`end`) sind Ausnahmen nicht erlaubt. `tests/test_mutation_tool.py` prüft das.
- mutmut nimmt **alle** Mutanten der Zeile aus, nicht nur den äquivalenten. Ausnahmen kommen deshalb nur an Zeilen, deren übrige Mutanten von Tests erfasst sind. Besser ist, den äquivalenten Teil auf eine eigene kleine Zeile oder Hilfsfunktion zu legen (z. B. `_big_endian` in `partition_table.py` und `dev_block.py`).
- Richtwert: höchstens 5 % der Mutanten eines Moduls.

## Vergleichsdateien

Lange Listen mit Texten für den Anwender (Felder und Zeilen des Konfigurationsblocks) prüfen Vergleichsdateien unter `tests/snapshots/` (Hilfe: `tests/snapshots.py`). Ändert sich ein Text absichtlich, schreibt man die Dateien neu und prüft den Diff:

```bash
CMD_PS_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_dev_block.py
git diff tests/snapshots/
python -m pytest tests/test_dev_block.py
```

Der erste Aufruf schlägt absichtlich fehl. Erst der Blick in den Diff macht die neue Datei gültig.

## Warum die Tests unter mutmut eigene Temp-Ordner bekommen

mutmut startet je Mutant eine eigene pytest-Sitzung, mehrere gleichzeitig. Teilen sie sich den Temp-Ordner von pytest, räumen sie sich gegenseitig die Ordner weg. Dann schlagen Tests aus diesem Grund fehl, und mutmut zählt den Mutanten fälschlich als getötet. In den ersten Probeläufen überlebten so nur 7 statt 397 Mutanten. `tests/conftest.py` gibt deshalb jeder Sitzung unter mutmut (Umgebungsvariable `MUTANT_UNDER_TEST`) einen eigenen Temp-Ordner und löscht den Ordner jedes Tests gleich nach dem Test. Echte Abbilder werden mit `real_images.copy_sparse` ohne Null-Blöcke kopiert. So bleibt der Platz in `/tmp` klein (unter 1 GB statt über 10 GB). Ohne mutmut ändert sich am Testlauf nichts.

Aus demselben Grund stehen in `[tool.mutmut]`:

- `also_copy`: Die Tests brauchen in `mutants/` auch `test_data/`, `tools/`, `docs/` und `requirements-lock.txt`.
- ein `--deselect` für `test_tool_needs_only_the_standard_library`: Der Test liest den Quelltext der App-Module und fände dort den Import, den mutmut einbaut.

## Laufzeit

Vollständiger Lauf über die drei Module unter Linux (12 Kerne): gut 10 Minuten (612 s für 2287 Mutanten, Stand 17.12.2026). Ein Lauf über ein Modul oder eine Funktion ist entsprechend kürzer. Unter Windows startet mutmut je Mutant einen neuen Python-Prozess (`spawn`) und ist deutlich langsamer. Unter Windows und macOS ist der Lauf bisher nicht ausprobiert.
