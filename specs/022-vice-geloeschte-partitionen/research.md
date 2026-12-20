# Research: Gelöschte Partitionen im Testdaten-Generator

Grundlage sind:

- der Vorversuch zum Löschen (`docs/OFFENE_PUNKTE.md`, Punkt „Reale Testdaten über VICE erzeugen“),
- das decompilierte Listing von HD-Tools 1.12 (ab `L3F6F`; nicht im Repo, weil die Rechte bei CMD liegen, lokal unter `~/.local/share/cmd-partitionscout/hd-tools/hd-tools-decompiliert.txt`, erzeugt mit `tools/petspeed_decompiler/`),
- der bestehende Generator aus Spec 021 (`tools/vice_testdata/`, `specs/021-vice-testdaten-generator/research.md` R8, R11, R13).

## R1 Schrittformat in der Szenariodatei

- **Decision**: Neue Szenarien beschreiben ihre Schritte als `[[step]]`-Tabellen mit dem Schlüssel `action = "create"` oder `action = "delete"`. Ein Anlegeschritt hat dieselben Schlüssel wie bisher `[[partition]]` (`number`, `name`, `type`, ggf. `blocks`). Ein Löschschritt hat nur `number`. Eine Datei enthält entweder `[[partition]]` oder `[[step]]`, nie beides. Bisherige Dateien mit `[[partition]]` gelten weiter als reine Folge von Anlegeschritten (FR-002).
- **Rationale**: In TOML behalten nur Einträge desselben Arrays ihre Reihenfolge untereinander. Getrennte Arrays `[[partition]]` und `[[delete]]` könnten die Abfolge anlegen → löschen → anlegen nicht ausdrücken. Die Schlüssel bleiben englisch wie die bestehenden (`number`, `name`, `type`). Den Namen einer zu löschenden Partition ermittelt das Werkzeug beim Laden aus den vorherigen Schritten. Er steht deshalb nicht in der Datei und kann ihr nicht widersprechen.
- **Alternatives**:
  - `[[partition]]` mit einem zusätzlichen Schlüssel `delete = true` wurde verworfen, weil „Partition“ dann zwei Bedeutungen hätte.
  - Eine Liste von Texten wie `steps = ["create 1 ...", "delete 2"]` wurde verworfen, weil sie eine eigene Syntax bräuchte.
  - Alle bisherigen Dateien auf `[[step]]` umzustellen wurde verworfen. Das ist unnötig, FR-002 verlangt ohnehin, dass sie gültig bleiben, und der Inhalt von `expected.json` bliebe dabei nicht gleich (siehe R5).

## R2 Ablauf „Delete“ in HD-Tools 1.12

Nachgelesen im Listing ab `L3F6F` und gegen den Vorversuch abgeglichen:

1. Im Hauptmenü `5` drücken. HD-Tools zeigt „DELETE PARTITION“ und liest die Partitionstabelle (`GOSUB L4375`, derselbe Lesevorgang wie bei „Create“).
2. Vorausgewählt ist die kleinste belegte Nummer ≥ 1, also die erste mit einem Typ-Byte ≠ 0. Ist keine belegt, erscheint „NO PARTITION AVAILABLE“.
3. Die Zeile der Auswahl zeigt Nummer (drei Stellen), Name (16 Zeichen), Größe in Blöcken und Typkürzel, wie beim Anlegen. Mit `+` und `-` wechselt HD-Tools zur nächsten bzw. vorigen **belegten** Nummer. Leere Einträge, also auch Reste mit Typ `00`, überspringt es. Am Ende springt es von 254 auf 1 und umgekehrt.
4. `RETURN` wählt aus. Darauf folgt „DELETE THIS PARTITION? (Y/N)“. Die Taste `N` führt ohne Änderung zurück ins Menü.
5. Mit `Y` erscheinen „DELETING PARTITION n“ und „PLEASE BE PATIENT...“. HD-Tools schickt dabei `P-D`+CHR$(n) und `P-H` an das Laufwerk (Gerät 30, aus HD-Tools heraus). Das Nachrücken der folgenden Partitionen samt Daten erledigt HD-DOS.
6. Danach erscheint „PARTITION DELETED.“, und `GOSUB L42C1` wartet auf eine Taste. Anschließend ist das Hauptmenü wieder da.

- **Decision**: `hdtools.delete_partition(session, number, name, used)` bildet den Ablauf so nach:
  - Bis die Zeile der Auswahl erscheint, gilt dieselbe Wartezeit wie beim Anlegen (`HANG_TIMEOUT`). Bleibt die Zeile aus, meldet die Funktion `HangError`.
  - Im Warp-Modus berechnet die Funktion die `+`/`-`-Tasten vorab. Gezählt werden die belegten Nummern zwischen der Vorauswahl und dem Ziel (`_used_steps`, das Gegenstück zu `_number_steps`). In Echtzeit drückt die Funktion wie beim Anlegen einzeln mit `_press_until`.
  - Vor `Y` prüft sie Nummer und Name in der angezeigten Zeile. Weichen sie ab, schickt sie `N` und wirft `HdToolsError` (FR-004).
  - Nach `Y` wartet sie auf „PARTITION DELETED.“, drückt eine Taste und wartet auf das Menü. Dafür gilt eine eigene Wartezeit `DELETE_TIMEOUT` (300 s), weil das Nachrücken Daten kopiert.
- **Rationale**: Der Ablauf entspricht dem bewährten `create_partition`, dieselben Bausteine werden wiederverwendet. Die Prüfung vor `Y` ist die einzige Stelle, an der ein falsch gewählter Eintrag noch ohne Schaden abgefangen werden kann.
- **Ergebnis des Probelaufs (T001, 15.12.2026)**: Drei Partitionen wurden angelegt (1 `EINS`, 2 `ZWEI`, 3 `DREI`), dann wurde `5` gedrückt.
  - Die Zeile im Löschdialog lautet `.  1.EINS.............  684.1541.`. Anders als beim Anlegen (`.001.WORK            .00512.NATV.`) steht die Nummer rechtsbündig mit Leerzeichen statt mit führenden Nullen, ebenso die Blöcke. Der Name ist mit `$A0` aufgefüllt, das als Bildschirmcode `$60` wie `.` erscheint.
  - `_ENTRY_ROW` erkennt deshalb jetzt beide Schreibweisen (Nummer `[ \d]{3}`, Blöcke `[ \d]{5}`). `delete_partition` vergleicht den Namen genau mit `name.ljust(16, ".")`.
  - Vorausgewählt war Nummer 1, also die kleinste belegte. Einmal `+` führte zu 2.
  - Die Rückfrage „DELETE THIS PARTITION? (Y/N)“ zeigt die Zeile der Auswahl weiter an. Die Prüfung vor `Y` liest deshalb diese Zeile.
  - Nach `N` erscheint „PRESS ANY KEY TO CONTINUE...“, das Hauptmenü kommt erst nach einer weiteren Taste (`GOSUB L42C1`). Beim Abbruch braucht das Werkzeug das nicht, weil VICE danach ohnehin beendet wird.

## R3 Hänger und Neustart beim Löschen

- **Decision**: Der Neustart nach einem Hänger gilt für alle Schritte, nicht nur für das Anlegen. `build.py` führt eine Liste der offenen Schritte statt der offenen Partitionen. `HangError` kann nur auftreten, solange HD-Tools die Tabelle liest, also bevor das Werkzeug `Y` gedrückt hat. Dann ist noch nichts geändert, und der Schritt wird mit frischem VICE wiederholt (FR-006). Ein Schritt gilt erst als erledigt und wird aus der Liste genommen, wenn das Menü nach „PARTITION DELETED.“ bzw. nach dem Schreiben wieder erscheint. Jede andere Zeitüberschreitung nach `Y` ist ein Fehler ohne Neustart, weil der Zustand der Platte dann unklar ist. So hält es schon das Anlegen.
- **Rationale**: Die Zustandsführung bleibt an einer Stelle: Die Liste der offenen Schritte und die Menge der belegten Nummern werden gemeinsam fortgeschrieben. Kein Schritt kann doppelt oder gar nicht laufen. `MAX_HANG_RESTARTS` (5) gilt weiter je Szenario.
- **Alternatives**: Einen eigenen Neustartzweig nur für das Löschen einzubauen wurde verworfen, weil die beiden Zweige auseinanderlaufen würden.

## R4 Belegte Nummern während der Schritte

- **Decision**: `build.py` führt die Menge `used` der belegten Nummern, beginnend mit `{0}`. Nach einem erfolgreichen Anlegen kommt die Nummer dazu, nach einem erfolgreichen Löschen fällt sie weg. Beim Anlegen braucht `_number_steps` diese Menge, weil HD-Tools belegte Nummern überspringt und eine gelöschte Nummer als frei gilt. Beim Löschen braucht `_used_steps` sie, weil HD-Tools dort umgekehrt die freien Nummern überspringt.
- **Rationale**: HD-Tools entscheidet in beiden Fällen nur über das Typ-Byte (`PEEK(...+2) = 0`, Listing `413E`/`4143`). Ein Rest mit Typ `00` ist für HD-Tools also frei. Dieselbe Regel steht in `partition_table.entry_decision`.

## R5 Sollwerte für Reste

- **Decision**:
  - `c64.partitions` stammt weiter allein aus `$=P`. Die Liste zeigt nur belegte Partitionen.
  - `scenario_values.partitions` enthält die Partitionen, die nach allen Schritten belegt sein sollen, in der Reihenfolge ihres Anlegens. Bei den bisherigen Szenarien ist das die unveränderte Liste.
  - Nur bei Szenarien mit `[[step]]` kommen zwei Schlüssel dazu:
    - `scenario_values.steps`: alle Schritte in Dateireihenfolge,
    - `scenario_values.deleted`: Nummer und Name jeder Nummer, die am Ende gelöscht und nicht wieder belegt ist, aufsteigend nach Nummer.
  - `format` bleibt `1`, weil die Erweiterung nur Schlüssel ergänzt.
  - `missing_or_extra` und `build_expected` vergleichen mit `scenario.partitions`, also mit dem Endzustand (FR-008).
- **Rationale**: Die bisherigen `expected.json` bleiben byte-gleich. Sonst würde `_store` für die vier bisherigen Szenarien `OK` statt `UNVERÄNDERT` melden (FR-013, SC-003). Start und Größe eines Rests sind keine Sollwerte (Annahme in spec.md). Die Tests lesen sie aus dem Abbild und prüfen nur Beziehungen, etwa „liegt in einer belegten Partition“.
- **Alternatives**: Die Reste vom C64 zu lesen, z. B. über `M-R` aus dem Laufwerksspeicher, wurde verworfen. Das wäre ein neuer Lesepfad über den Bus, der Gerät 30 berührt oder eine eigene Routine braucht. Nummer und Name aus den Schritten reichen für die Prüfung.

## R6 Was die Tests an den Resten prüfen können

- **Befund**: Die Auswertung (`partition_table.read_partition_table`) verwirft Einträge mit Typ `00` als `ENTRY_EMPTY`. Das Analyse-Log führt leere Einträge nicht einzeln auf, sondern zählt sie je Sektor: „n leere Einträge in Sektor s übersprungen.“ (`analysis_log.py`). Ein Rest und ein nie belegter Eintrag sehen im Log gleich aus.
- **Decision**:
  - Die Tests lesen die Rohbytes der Reste aus den Sektoren der Tabelle (`table.sectors[].raw_data`) und prüfen dort Typ `00` und den erhaltenen Namen (FR-011).
  - Im Log prüfen sie, dass die Zahl der übersprungenen leeren Einträge je Sektor genau zu den belegten Nummern laut `$=P` passt. Daraus folgt, dass die Reste dort mitgezählt werden (FR-012, US2 Szenario 4).
  - Außerdem prüfen sie: kein Fehler, nur die Hinweise aus `expected_hints` (für `geloescht` keine), also insbesondere kein Hinweis „überschneiden sich“.
  - Eigene Log-Einträge für Reste gehören nicht zu diesem Feature. Reste sichtbar zu machen ist laut spec.md ausdrücklich ausgeschlossen.
- **Rationale**: Die Anwendung unter `src/` ändert sich nicht. Deshalb ist auch keine Änderung am Analyse-Log nötig (CLAUDE.md). Zeigt ein Test einen Fehler der Auswertung, wird er als eigener Bugfix behandelt, und das Log wird dabei mitgezogen.

## R7 Lückenlose Lage und SC-005

- **Decision**: Für Szenarien mit Resten prüfen die Tests die Lage der belegten Partitionen. Nach Start sortiert, beginnt jede direkt am Ende der vorigen, die erste direkt hinter der Systempartition. Die Liste `overlapping_pairs` ist leer. Für `geloescht` prüft ein Test zusätzlich SC-005: Mindestens ein Rest hat einen Start, der innerhalb einer belegten Partition liegt.
- **Rationale**: So wird geprüft, dass HD-Tools nachgerückt ist, ohne dass absolute Blocknummern festgeschrieben werden. Die Prüfung der lückenlosen Lage wird auf Szenarien mit `deleted` beschränkt. Ob sie für alle Szenarien gilt, kann die Umsetzung nebenbei prüfen. Sie wird aber nicht zur Pflicht, damit `hinter_dateiende` und `volle_tabelle` keine neue Annahme bekommen.

## R8 Szenario `geloescht`

- **Decision**: Plattengröße 32 MiB, keine erwarteten Hinweise. Schritte:

  | Nr. | Schritt | Zweck |
  |---|---|---|
  | 1 | anlegen 1 `ERSTE` (1541) | |
  | 2 | anlegen 2 `MITTE` (native, 512 Blöcke) | wird in der Mitte gelöscht und danach neu belegt |
  | 3 | anlegen 3 `DRITTE` (1581) | wird in der Mitte gelöscht und bleibt Rest |
  | 4 | anlegen 4 `VIERTE` (1571) | rückt zweimal nach |
  | 5 | anlegen 5 `LETZTE` (1541) | wird als zuletzt angelegte gelöscht |
  | 6 | löschen 2 | Mitte: 3, 4 und 5 rücken nach |
  | 7 | löschen 5 | Ende: nichts rückt nach, der Rest zeigt auf freien Platz |
  | 8 | löschen 3 | Mitte: 4 rückt nach, der Rest-Start liegt danach in Partition 4 (SC-005) |
  | 9 | anlegen 2 `NEU2` (1581) | gelöschte Nummer wiederverwenden (Klärung, FR-009) |
  | 10 | anlegen 6 `NEU6` (native, 256 Blöcke) | nie belegte Nummer, HD-Tools muss dabei die belegte 4 überspringen |

  Endzustand: belegt sind 0, 1 `ERSTE`, 2 `NEU2`, 4 `VIERTE`, 6 `NEU6`. Reste sind 3 `DRITTE` und 5 `LETZTE`. Leer sind in Sektor 0 die Einträge 3, 5 und 7.
- **Rationale**:
  - Alle Fälle aus FR-009 und den Edge Cases kommen vor: Löschen in der Mitte, Löschen am Ende, Wiederverwenden einer Nummer, eine neue Nummer und Blättern über Lücken beim Anlegen wie beim Löschen.
  - Es gibt vier verschiedene Typen.
  - Alle Nummern liegen in Sektor 0, das hält die Prüfung im Log einfach.
  - Bei rund 3 s je Schritt (`volle_tabelle`: 254 Anlegevorgänge in 712 s) und rund 40 s für Installation und Auslesen liegt die Laufzeit bei etwa 1 min (SC-001: höchstens 2 min).
- **Alternatives**: Ein zweites Szenario mit Resten in mehreren Tabellensektoren wurde zurückgestellt, als Kandidat für den offenen Punkt „Weitere VICE-Szenarien“.

## R9 Laufzeit von `build --all`

- **Decision**: Es sind keine Maßnahmen nötig. `build --all` dauerte mit Patch 542 s. Dazu kommt rund 1 min für `geloescht`, zusammen also etwa 10 min (SC-002: höchstens 12 min). Gemessen wird bei der Umsetzung, festgehalten in `docs/OFFENE_PUNKTE.md`.
