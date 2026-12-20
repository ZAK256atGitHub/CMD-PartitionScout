# Data Model: Mutationstests am Code

Keine Daten der Anwendung. Beschrieben sind die Daten des Werkzeugs und der Tests.

## Mutant

Erzeugt von mutmut, nicht eingecheckt (`mutants/`).

| Feld | Bedeutung |
|---|---|
| Name | z. B. `cmd_partitionscout.disk_set.x_deleted_ranges__mutmut_2`, enthält Modul und Funktion. Die Nummer verschiebt sich, wenn sich die Funktion ändert |
| Modul | `partition_table`, `disk_set` oder `dev_block` (zweiter Teil des Namens) |
| Exit-Code | aus `mutants/src/cmd_partitionscout/<modul>.py.meta`, Feld `exit_code_by_key`. `null`, solange er nicht geprüft ist |
| Status | aus dem Exit-Code mit `mutmut.stats.status_by_exit_code` |

### Status und Wertung in `tools/mutation.py`

| Status mutmut | Spalte der Zusammenfassung | gilt als Erfolg |
|---|---|---|
| `killed` | getötet | ja |
| `caught by type check` | getötet | ja (nicht konfiguriert, nur der Vollständigkeit halber) |
| `timeout` | Zeitüberschreitung | ja |
| `survived` | überlebt | nein |
| `no tests` | ohne Test | nein |
| `suspicious`, `segfault`, sonstige | verdächtig | nein |
| `not checked`, `skipped`, `check was interrupted by user` | ungeprüft | nein |

## Ausnahme (äquivalenter Mutant)

Eingecheckt im Quelltext der drei Module.

| Feld | Regel |
|---|---|
| Ort | Zeilenende einer Codezeile in einem der Module aus `only_mutate` |
| Form | `# pragma: no mutate (equivalent: <reason>)` |
| Begründung | englisch, nicht leer, erklärt, warum kein Test den Unterschied sehen kann |
| Verboten | `# pragma: no mutate block`, `start`, `end` sowie `no mutate` ohne Begründung |

Zählung: Zahl der Zeilen mit `pragma: no mutate` je Modul.

## Vergleichsdatei

Eingecheckt unter `tests/snapshots/<name>.json`, UTF-8, eingerückt, Schlüssel sortiert, Zeilenende `\n`.

| Feld | Regel |
|---|---|
| Name | `<bereich>-<szenario>`, z. B. `dev_block-alle_typen` |
| Inhalt | JSON-Abbild der fachlichen Ergebnisse (Listen von Feldern und Zeilen mit allen sichtbaren Texten und Werten), keine Pfade, keine Zeitstempel |
| Neu schreiben | nur, wenn die Datei fehlt oder `CMD_PS_UPDATE_SNAPSHOTS=1` gesetzt ist. Der Test schlägt dann fehl und nennt die Datei |

## Zusammenfassung eines Laufs

Ausgabe von `tools/mutation.py`, nicht gespeichert. Je Modul: getötet, Zeitüberschreitung, überlebt, ohne Test, verdächtig, ungeprüft, ausgenommen. Dazu eine Summenzeile und die Namen aller nicht erfolgreichen Mutanten.
