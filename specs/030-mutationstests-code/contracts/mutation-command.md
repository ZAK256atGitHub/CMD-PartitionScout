# Contract: `python -m tools.mutation`

## Aufruf

```text
python -m tools.mutation [MUSTER ...]
```

- Aus dem Projektordner, mit der Python-Umgebung, in der `.[dev]` installiert ist.
- `MUSTER` (optional) gehen unverändert an `mutmut run`, z. B. `"cmd_partitionscout.dev_block*"` oder ein einzelner Mutantenname. Ohne Muster werden alle Mutanten der Module aus `[tool.mutmut] only_mutate` geprüft.
- Unter mutmut nicht ausgelassene Tests, Arbeitsordner und Module stehen ausschließlich in `pyproject.toml`.

## Ablauf

1. `python -m mutmut run [MUSTER ...]` mit `cwd` = Projektordner. Die Ausgabe von mutmut erscheint wie gewohnt.
2. Bricht mutmut mit einem Exit-Code ≠ 0 ab (z. B. „failed to collect stats“, rote Suite vor dem Lauf), endet das Skript mit diesem Code und der Meldung `mutmut ist abgebrochen (Exit-Code N).` und ohne Zusammenfassung.
3. Sonst liest es alle `mutants/**/*.py.meta` und gibt die Zusammenfassung aus. Mit Muster zählen nur die Mutanten, die die Muster auswählen (dieselbe `fnmatch`-Auswahl wie bei mutmut); die übrigen Module stehen dann mit Nullen in der Tabelle, und ihre ungeprüften Mutanten machen den Lauf nicht rot.

## Ausgabe (Beispiel)

```text
=== Ergebnis ===
Modul              getötet  Zeit  überlebt  ohne Test  verdächtig  ungeprüft  ausgenommen
partition_table        424     1         0          0           0          0            0
disk_set               962     0         0          0           0          0            2
dev_block             1139     0         0          0           0          0            0
zusammen              2525     1         0          0           0          0            2
```

Gibt es nicht erfolgreiche Mutanten, folgt:

```text
=== Nicht getötet ===
überlebt   cmd_partitionscout.disk_set.x_deleted_ranges__mutmut_2
...
Anzeigen mit: mutmut show <Name>   Übersicht: mutmut browse
```

Spaltenzuordnung siehe [data-model.md](../data-model.md).

## Exit-Code

| Code | Bedeutung |
|---|---|
| 0 | Alle geprüften Mutanten sind getötet oder liefen in eine Zeitüberschreitung, keiner ist ungeprüft |
| 1 | Mindestens ein Mutant überlebt, ist ohne Test, verdächtig oder ungeprüft |
| ≠ 0 von mutmut | mutmut selbst ist abgebrochen (Schritt 2) |

## Regeln für Ausnahmen (geprüft von `tests/test_mutation_tool.py`)

- Jedes `pragma: no mutate` in einem Modul aus `only_mutate` hat die Form `# pragma: no mutate (equivalent: <nicht leere Begründung>)`.
- Keine Block- oder Bereichsform (`block`, `start`, `end`).

## Nicht Teil des Contracts

- `python -m tools.check` ruft das Skript nicht auf (FR-003).
- Das Skript löscht `mutants/` nicht. Einen Neubeginn erzwingt man, indem man den Ordner von Hand löscht (siehe `docs/MUTATIONSTESTS.md`).
