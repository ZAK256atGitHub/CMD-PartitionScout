# Datenmodell: Gelöschte Partitionen im Testdaten-Generator

Erweitert das Datenmodell aus `specs/021-vice-testdaten-generator/data-model.md`. Nicht genannte Teile bleiben unverändert.

## ScenarioStep (neu, `tools/vice_testdata/scenario.py`)

| Feld | Typ | Regeln |
|---|---|---|
| `action` | `"create"` \| `"delete"` | Pflicht |
| `number` | int | 1–254 |
| `name` | str | Beim Anlegen aus der Datei, Regeln wie `ScenarioPartition.name`. Beim Löschen setzt der Loader den Namen der Partition, die zu diesem Zeitpunkt unter der Nummer belegt ist. |
| `type` | str \| None | Nur beim Anlegen. Werte wie `ScenarioPartition.type` |
| `blocks` | int \| None | Nur beim Anlegen von `native`, Regeln wie bisher |

Hilfsfunktion: `step.partition` liefert beim Anlegen die `ScenarioPartition`, die an `hdtools.create_partition` geht.

### Prüfung beim Laden (FR-003)

Der Loader spielt die Schritte der Reihe nach auf einer Menge belegter Nummern ab, beginnend mit `{0}`. Fehler gibt er als `ScenarioError(source, "step[i].<feld>", grund)` aus:

| Fall | Feld | Grund (sinngemäß) |
|---|---|---|
| `action` fehlt oder unbekannt | `step[i].action` | „create oder delete erwartet“ |
| unbekannte Schlüssel (beim Löschen: alles außer `action`, `number`) | `step[i]` | „unbekannte Schlüssel […]“ |
| Nummer außerhalb 1–254 | `step[i].number` | wie bisher |
| Löschen von 0 | `step[i].number` | „Systempartition 0 lässt sich nicht löschen“ |
| Löschen einer freien Nummer, auch beim zweiten Löschen derselben Nummer | `step[i].number` | „Partition n ist zu diesem Zeitpunkt nicht belegt“ |
| Anlegen einer belegten Nummer | `step[i].number` | „Partition n ist zu diesem Zeitpunkt schon belegt“ |
| `[[partition]]` und `[[step]]` in derselben Datei | `(Datei)` | „entweder [[partition]] oder [[step]]“ |
| `expect_beyond_end`, aber am Ende keine Partition belegt | `expect_beyond_end` | wie bisher |

## Scenario (erweitert)

| Feld | Typ | Bedeutung |
|---|---|---|
| `steps` | tuple[ScenarioStep, …] | alle Schritte in Dateireihenfolge. Bei `[[partition]]`-Dateien ist das je ein Anlegeschritt pro Eintrag. |
| `partitions` | tuple[ScenarioPartition, …] | **Bedeutung erweitert**: die nach allen Schritten belegten Partitionen, in der Reihenfolge ihres Anlegens. Bei `[[partition]]`-Dateien ist das die Liste wie bisher. |
| `deleted` | tuple[DeletedEntry, …] | Nummern, die nach allen Schritten gelöscht und nicht wieder belegt sind, aufsteigend nach Nummer |
| `uses_steps` | bool | Die Datei nutzt `[[step]]`. Nur dann schreibt `build_expected` die Schlüssel `steps` und `deleted` (research R5). |

`DeletedEntry(number: int, name: str)`: `name` ist der Name der zuletzt unter der Nummer gelöschten Partition.

Die bisherigen Verwender lesen weiter `scenario.partitions` und sehen so den Endzustand: `missing_or_extra`, `build_expected`, die Prüfung `expect_beyond_end` (letzte belegte Partition in Anlegereihenfolge).

## Build-Ablauf (geändert, `tools/vice_testdata/build.py`)

Der Zustand „angelegt“ aus Spec 021 heißt jetzt „Schritte ausgeführt“. Statt der offenen Partitionen führt `build.py` die offenen Schritte:

```text
pending = [(i, step) …], used = {0}, restarts = 0
solange pending:
  frisches VICE, Konfigurationsmodus, HD-Tools
  solange pending:
    step = pending[0]
    create → hdtools.create_partition(…, used); used.add(n)
    delete → hdtools.delete_partition(…, n, name, used); used.discard(n)
    pending.pop(0); Zeile mit Art, Nummer, Name, [i/gesamt], Dauer, Phasen ausgeben
  HD-Tools verlassen
bei HangError: restarts += 1 (höchstens MAX_HANG_RESTARTS), VICE neu, gleicher Schritt
```

`used` und `pending` ändern sich erst nach dem vollständigen Abschluss eines Schritts (research R3).

## Sollwerte `expected.json` (erweitert)

Neu sind die Schlüssel `scenario_values.steps` und `scenario_values.deleted`, nur bei `uses_steps`. Das Format steht in [contracts/files.md](contracts/files.md).

## Rest (gelöschter Eintrag) im Abbild

Ein Eintrag der Partitionstabelle mit Typ-Byte `00`. Name, Start und Größe stammen von der gelöschten Partition. Die Anwendung behandelt ihn als `ENTRY_EMPTY` und zählt ihn im Analyse-Log bei den übersprungenen leeren Einträgen seines Sektors mit (research R6). Die Tests leiten aus `scenario_values.deleted` ab, welche Einträge Reste sein müssen.
