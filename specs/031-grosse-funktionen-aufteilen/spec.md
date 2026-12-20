# Feature Specification: Große Funktionen aufteilen

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-17

**Status**: Implemented

**Input**: User description: "Codequalität: Große Funktionen aufteilen (offener Punkt in docs/OFFENE_PUNKTE.md). Betroffen: build_disk_layouts in src/cmd_partitionscout/disk_set.py (Komplexität heute 19, fachlicher Kern), src/cmd_partitionscout/analysis_log.py (über 1000 Zeilen, in Schritt-Bausteine aufteilen; _step_partition_table Komplexität 17), im Testdaten-Generator tools/vice_testdata build_scenario (Komplexität 49) und scenario_from_dict (28). Ziel: verhaltensneutrales Refactoring, Ausgaben (Ansichten, Analyse-Log, Generator-Meldungen) bleiben unverändert; ruff, mypy, pytest grün; Mutationstests (python -m tools.mutation) für disk_set weiterhin ohne Überlebende. Beobachtung aus einem Vorversuch: Nach dem Aufteilen von build_disk_layouts in Hilfsfunktionen meldete mutmut die Mutanten der neuen Hilfsfunktionen als „ohne Test“ – das ist zu klären (z. B. veraltete Testzuordnung im Ordner mutants/ oder neue Funktionen nicht von Tests erreicht). Analyse-Log prüfen: Änderungen an disk_set.py müssen das Log mitziehen, hier soll es aber unverändert bleiben."

Hintergrund: offener Punkt „Große Funktionen aufteilen“ in `docs/OFFENE_PUNKTE.md` (Abschnitt Codequalität). Spec 030 hat die Mutationstests für `disk_set.py`, `partition_table.py` und `dev_block.py` eingerichtet, ausdrücklich als Absicherung für dieses Refactoring. „Komplexität“ meint die Zahl, die ruff mit der Regel C901 (McCabe) je Funktion berechnet: jede Verzweigung, Schleife, jedes `and`/`or` und `except` zählt eins dazu.

Ausgangslage (17.12.2026, ruff C901):

| Funktion | Ort | Komplexität |
|---|---|---|
| `build_scenario` | `tools/vice_testdata/build.py` | 49 |
| `scenario_from_dict` | `tools/vice_testdata/scenario.py` | 28 |
| `_installs` | `tools/vice_testdata/scenario.py` | 20 |
| `build_disk_layouts` | `src/cmd_partitionscout/disk_set.py` | 19 |
| `assert_view_hints_in_log` | `tests/log_coverage.py` | 19 |
| `_step_partition_table` | `src/cmd_partitionscout/analysis_log.py` (1038 Zeilen) | 17 |
| `render`, `decode` | `tools/petspeed_decompiler/petspeed.py` | 74, 28 |

## Clarifications

### Session 2026-12-17

- Q: Wie wird nachgewiesen, dass der Generator nach dem Aufteilen von `build_scenario` gleich arbeitet? Heute prüfen ihn nur 17 Tests mit einer Attrappe statt VICE (`FakeSession` in `tests/test_vice_testdata_build.py`). → A: Beides. Vor dem Aufteilen werden die Attrappen-Tests ausgebaut, sodass sie Schritte und Meldungen des Generators festhalten. Nach dem Aufteilen werden zusätzlich alle Szenarien von Hand mit echtem VICE neu gebaut und mit den vorhandenen Testdaten verglichen.
- Q: Die 18 Vergleichsläufe des Generators machen `python -m tools.check` voraussichtlich 6–9 s langsamer, SC-006 erlaubte 5 s. Wie damit umgehen? → A: Grenze in SC-006 auf 10 s anheben, alle 18 Szenarien bekommen Vergleichsläufe und laufen in `python -m tools.check` mit (Befund P1 aus speckit-analyze).
- Q: (bei der Umsetzung, T023) Der Vergleichslauf für `viele_luns` (56 LUN-Dateien, 1,6 GB) dauert allein 25 s; mit ihm wird `python -m tools.check` ca. 30 s langsamer. Wie damit umgehen? → A: Immer mitlaufen lassen; SC-006 auf höchstens 35 s angehoben.
- Q: Soll ruff künftig eine Obergrenze für die Komplexität durchsetzen? → A: Ja, Regel C901 mit Grenze 15. `_installs` (20) kommt deshalb in den Umfang. Der Petspeed-Decompiler (`render`, `decode`) wird begründet ausgenommen, bis er ein eigenes Repo bekommt (geplantes Feature in `docs/OFFENE_PUNKTE.md`).

## User Scenarios & Testing *(mandatory)*

Akteur ist der **Entwickler**, der die Auswertung, das Analyse-Log oder den Testdaten-Generator ändert. Er will kleine, einzeln verständliche Funktionen statt langer Blöcke, ohne dass sich dabei für den Anwender oder in den erzeugten Testdaten etwas ändert.

### User Story 1 - Laufwerksanordnung in verständlichen Schritten (Priority: P1)

Als Entwickler möchte ich, dass `build_disk_layouts` (Anordnung der Datenträger im CMD-Blockraum) aus klar benannten Teilschritten besteht: Startblöcke festlegen, eigene Bereiche bestimmen, angezeigte Größe berechnen, Hinweise je Datenträger sammeln. So kann ich jeden Teil für sich lesen, ändern und prüfen.

**Why this priority**: Das ist der fachliche Kern der Auswertung und der Grund, warum Spec 030 die Mutationstests eingerichtet hat. Ein Fehler hier verfälscht Ansichten und Analyse-Log aller Abbilder mit mehreren Datenträgern.

**Independent Test**: Nach dem Aufteilen laufen alle Prüfungen grün, und ein Mutationslauf über `disk_set.py` meldet keinen Überlebenden und keinen Mutanten „ohne Test“ außer den begründeten Ausnahmen aus Spec 030.

**Acceptance Scenarios**:

1. **Given** die aufgeteilte Funktion, **When** die Testsuite läuft, **Then** liefert sie für jedes Test- und echte Abbild dieselben Laufwerke (Startblock, eigener Bereich, angezeigte Größe, Hinweise in derselben Reihenfolge und mit demselben Wortlaut) wie vorher.
2. **Given** die aufgeteilte Funktion, **When** der Mutationslauf für `disk_set.py` vollständig läuft, **Then** überlebt kein Mutant, und kein Mutant der neuen Teilfunktionen steht als „ohne Test“ da.
3. **Given** ruff mit der neuen Grenze, **When** `python -m tools.check` läuft, **Then** liegt keine Funktion in `disk_set.py` über 15.

---

### User Story 2 - Testdaten-Generator in Bausteinen (Priority: P2)

Als Entwickler möchte ich, dass `build_scenario` (Bau eines Abbilds mit VICE), `scenario_from_dict` und `_installs` (Einlesen einer Szenario-Datei) in benannte Teilschritte zerfallen, damit ich neue Szenario-Arten hinzufügen kann, ohne eine Funktion mit fast 50 Wegen verstehen zu müssen.

**Why this priority**: `build_scenario` ist mit Abstand die komplexeste Funktion des Projekts außerhalb des Decompilers. Sie betrifft aber nur das Entwicklerwerkzeug, nicht die Anwendung.

**Independent Test**: Vor dem Aufteilen halten erweiterte Attrappen-Tests fest, welche Schritte, Meldungen und Ergebnisse der Generator heute liefert. Diese Tests bleiben nach dem Aufteilen unverändert grün. Ein abschließender Lauf mit echtem VICE erzeugt dieselben Abbilder wie die in `test_data/`.

**Acceptance Scenarios**:

1. **Given** die erweiterten Attrappen-Tests vor dem Aufteilen, **When** sie gegen den aufgeteilten Generator laufen, **Then** sind sie ohne Änderung an den Tests grün: dieselben Schritte in derselben Reihenfolge, dieselben Meldungen, dieselben Warnungen, dieselben Fehlerwege.
2. **Given** eine Szenario-Datei mit Fehlern (fehlendes Feld, falscher Typ, unbekannter Schlüssel, widersprüchliche Angaben), **When** sie eingelesen wird, **Then** erscheint dieselbe deutsche Fehlermeldung wie vor dem Aufteilen.
3. **Given** der aufgeteilte Generator, **When** der Entwickler alle Szenarien von Hand mit echtem VICE neu baut, **Then** stimmen die Prüfsummen der erzeugten Abbilder und LUN-Dateien mit dem vorhandenen Manifest überein. Abweichungen, die nicht vom Refactoring kommen (z. B. das Erstellungsdatum im Manifest), sind benannt und begründet.

---

### User Story 3 - Analyse-Log in Schritt-Bausteinen (Priority: P2)

Als Entwickler möchte ich, dass das Analyse-Log nicht mehr in einer Datei mit über 1000 Zeilen steht, sondern in Bausteinen je Auswertungsschritt (z. B. Prüfung, Suche, Signatur, Konfigurationsblock, Laufwerkstabelle, Partitionstabelle, Anordnung, Ausgabe als Text und Markdown). Wenn ich nach CLAUDE.md einen Schritt der Auswertung ändere, finde ich so sofort die passende Stelle im Log.

**Why this priority**: CLAUDE.md verlangt, dass jede Änderung der Auswertung das Log mitzieht. Je leichter die richtige Stelle zu finden ist, desto seltener laufen Log und Ansichten auseinander.

**Independent Test**: Für jedes Test- und echte Abbild ist der Text des Analyse-Logs (Text- und Markdown-Ausgabe) vor und nach der Aufteilung gleich. Bestehende Aufrufer (Hauptfenster, Generator, Tests) brauchen keine Änderung außer an Importen.

**Acceptance Scenarios**:

1. **Given** ein beliebiges Test- oder echtes Abbild, **When** es vor und nach der Aufteilung ausgewertet wird, **Then** ist das Analyse-Log Zeichen für Zeichen gleich (Schritte, Einträge, Stufen, Sprungziele, Glossar-Erklärungen, Text- und Markdown-Ausgabe).
2. **Given** die Aufteilung, **When** jemand das Log von außen nutzt (Reiter „Analyse“, `tools/vice_testdata/evaluate.py`, `tests/test_analysis_log.py`), **Then** funktioniert das über dieselben öffentlichen Namen wie bisher.
3. **Given** die neue Grenze, **When** `python -m tools.check` läuft, **Then** liegt keine Funktion des Analyse-Logs über 15, auch `_step_partition_table` nicht.

---

### User Story 4 - Obergrenze für Komplexität (Priority: P3)

Als Entwickler möchte ich, dass `python -m tools.check` rot wird, sobald eine Funktion die Komplexität 15 überschreitet, damit nach diesem Aufräumen keine neuen großen Funktionen unbemerkt entstehen.

**Why this priority**: Sichert das Ergebnis der anderen Stories dauerhaft. Erst sinnvoll, wenn sie erledigt sind.

**Independent Test**: Eine absichtlich zu komplexe Testfunktion lässt die ruff-Prüfung fehlschlagen. Ohne sie ist `python -m tools.check` grün.

**Acceptance Scenarios**:

1. **Given** die Regel ist eingeschaltet, **When** eine Funktion in `src/`, `tools/` oder `tests/` die Grenze 15 überschreitet, **Then** meldet ruff sie, und `python -m tools.check` endet mit Fehler.
2. **Given** der Petspeed-Decompiler, **When** ruff läuft, **Then** sind nur dessen Funktionen ausgenommen, mit einer Begründung an der Ausnahme.

---

### Edge Cases

- Der Mutationslauf meldet nach dem Aufteilen Mutanten neuer Teilfunktionen als „ohne Test“ (beobachtet im Vorversuch). Die Ursache MUSS geklärt werden (z. B. veraltete Zuordnung von Tests zu Funktionen in `mutants/` oder Teilfunktionen, die kein Test erreicht). Ist es ein Problem des Werkzeugs, MUSS die Anleitung `docs/MUTATIONSTESTS.md` beschreiben, wie man es vermeidet. Ist es eine Testlücke, MUSS sie geschlossen werden.
- Eine aufgeteilte Funktion bekommt viele Parameter, weil sie vorher lokale Variablen teilte. Das ist zulässig, solange das Ergebnis lesbarer ist als vorher. Ob stattdessen ein kleines Zwischenobjekt sinnvoller ist, legt der Plan fest.
- Verschachtelte Hilfsfunktionen in `build_scenario` (`vice`, `install`, `open_hdtools_on` usw.) greifen auf gemeinsamen Zustand zu (laufende VICE-Sitzung, Warnungen). Beim Herauslösen DARF sich die Reihenfolge von Starten und Beenden von VICE nicht ändern, auch nicht im Fehlerfall und bei Neustarts wegen hängendem HD-Tools.
- Der Lauf mit echtem VICE weicht ab, z. B. weil ein Abbild von einer VICE- oder HD-Tools-Eigenheit abhängt, die nichts mit dem Refactoring zu tun hat. Jede Abweichung MUSS untersucht werden. Nur wenn sie vom Refactoring kommt, ist sie ein Fehler des Features.
- Ein Test oder Werkzeug importiert private Namen aus `analysis_log.py` (Unterstrich-Namen). Diese Stellen MÜSSEN nach der Aufteilung weiter funktionieren oder angepasst werden.
- Eine Funktion knapp unter der Grenze (z. B. `_paint_segment` mit 15) wird durch eine spätere Änderung zu komplex. Dann greift die Regel; das ist gewollt.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Das Feature DARF das Verhalten der Anwendung nicht ändern: Ansichten, Hinweise, Tooltips, Analyse-Log und Glossar bleiben für jedes Abbild gleich. Zeigt sich beim Aufteilen ein echter Fehler, wird er als eigener Bugfix behandelt (mit Analyse-Log nach CLAUDE.md) oder als offener Punkt in `docs/OFFENE_PUNKTE.md` eingetragen, nicht stillschweigend im Refactoring geändert.
- **FR-002**: `build_disk_layouts` MUSS in benannte Teilschritte aufgeteilt werden. Jede Funktion in `disk_set.py` MUSS danach eine Komplexität von höchstens 15 haben. Ergebnis (`DiskLayout`-Werte und Hinweise samt Reihenfolge) und öffentliche Schnittstelle bleiben gleich.
- **FR-003**: Nach dem Aufteilen MUSS ein vollständiger Mutationslauf über `disk_set.py` 0 Überlebende und 0 Mutanten „ohne Test“ melden; die in Spec 030 begründeten Ausnahmen bleiben unverändert. Die Ursache der im Vorversuch beobachteten Meldung „ohne Test“ MUSS in research.md festgehalten sein.
- **FR-004**: `analysis_log.py` MUSS in Bausteine je Auswertungsschritt bzw. Aufgabe aufgeteilt werden (Schritte, gemeinsame Hilfen und Glossar, Ausgabe als Text und Markdown). Die öffentlichen Namen (u. a. `build_open_log`, `build_failed_open_log`, `log_to_text`, `log_to_markdown`, `AnalysisLog`, Stufen, `GLOSSARY`) MÜSSEN unter dem bisherigen Importpfad erreichbar bleiben. Jede Funktion des Analyse-Logs MUSS danach höchstens Komplexität 15 haben.
- **FR-005**: Vor der Aufteilung des Analyse-Logs MUSS ein Test festhalten, dass das Log (Text- und Markdown-Ausgabe) für alle Test- und echten Abbilder gleich bleibt, z. B. über Vergleichsdateien wie in `tests/snapshots/`. Die Form legt der Plan fest.
- **FR-006**: Vor dem Aufteilen von `build_scenario` MÜSSEN die Attrappen-Tests (`FakeSession`) so erweitert werden, dass sie die Schritte, Meldungen, Warnungen und Fehlerwege des Generators festhalten, auch Neustarts wegen hängendem HD-Tools und das Beenden von VICE im Fehlerfall. Diese Tests DÜRFEN beim Aufteilen nicht geändert werden.
- **FR-007**: `build_scenario`, `scenario_from_dict` und `_installs` MÜSSEN so aufgeteilt werden, dass jede Funktion im Generator höchstens Komplexität 15 hat. Meldungen und Ausgaben des Generators bleiben deutsch und Wort für Wort gleich.
- **FR-008**: Nach dem Aufteilen des Generators MÜSSEN alle Szenarien einmal von Hand mit echtem VICE neu gebaut und mit dem vorhandenen Manifest verglichen werden (Prüfsummen von Abbild und LUN-Dateien; `build --all` vergleicht den Inhalt mit `test_data/real/` und meldet bei Gleichheit `UNVERÄNDERT`). Ergebnis, Laufzeit und jede Abweichung samt Ursache stehen in research.md. Die neu gebauten Dateien ersetzen die vorhandenen Testdaten nur, wenn sie inhaltlich gleich sind (Abweichung nur im Erstellungsdatum o. Ä.); sonst bleiben die vorhandenen Testdaten.
- **FR-009**: ruff MUSS die Regel C901 mit der Grenze 15 für `src/`, `tools/` und `tests/` prüfen, damit `python -m tools.check` bei Überschreitung fehlschlägt. Ausgenommen sind nur die Funktionen des Petspeed-Decompilers (`tools/petspeed_decompiler/`), mit Begründung an der Ausnahme.
- **FR-010**: Der geplante Punkt „Petspeed-Decompiler als eigenständiges Werkzeug veröffentlichen“ in `docs/OFFENE_PUNKTE.md` MUSS um das Aufteilen von `render` und `decode` ergänzt werden. Der Punkt „Große Funktionen aufteilen“ MUSS beim Abschluss abgehakt werden, mit Ergebnis (Komplexitäten vorher/nachher, Zahl neuer Tests, Ergebnis von Mutations- und VICE-Lauf).
- **FR-011**: Analyse-Log: Das Feature ändert die Auswertung nicht, Inhalt des Logs und `GLOSSARY` bleiben daher unverändert (FR-005 prüft das). Betroffen ist nur die Aufteilung des Codes. Verweise auf `analysis_log.py` in CLAUDE.md und den Docs MÜSSEN die neue Aufteilung nennen, damit die Regel „Jede Änderung an der Auswertung muss das Analyse-Log mitziehen“ auf die richtigen Dateien zeigt. Plan und Aufgaben MÜSSEN das für jeden Schritt erneut prüfen.
- **FR-012**: Weitere Funktionen zwischen 11 und 15 (z. B. `partition_placements`, `_paint_segment`, `build_expected`) sind nicht Teil dieses Features.
- **FR-013**: Die Testhilfe `assert_view_hints_in_log` (`tests/log_coverage.py`, Komplexität 19) MUSS ebenfalls unter die Grenze gebracht werden, weil die Regel auch für `tests/` gilt (FR-009). Sie prüft weiterhin dieselben Hinweise wie vorher (Abdeckungstest nach CLAUDE.md).

### Key Entities

- **Komplexität einer Funktion**: Zahl der Wege durch eine Funktion nach ruff C901 (McCabe). Grenze in diesem Feature: 15.
- **Teilschritt**: eine aus einer großen Funktion herausgelöste, benannte Funktion mit einer Aufgabe (z. B. „Startblöcke festlegen“, „Hinweise eines Datenträgers sammeln“, „Installation ausführen“).
- **Ausnahme von der Grenze**: eine Funktion, die die Grenze überschreiten darf, mit Begründung. Hier nur der Petspeed-Decompiler.
- **Vergleichsdaten**: festgehaltene Ausgaben (Analyse-Log je Abbild, Schritte und Meldungen des Generators, Prüfsummen im Manifest), die vor und nach dem Refactoring gleich sein müssen.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Außerhalb des Petspeed-Decompilers hat keine Funktion eine Komplexität über 15 (heute: 6 Funktionen, höchste 49).
- **SC-002**: `analysis_log.py` ist in mehrere Bausteine aufgeteilt; keiner hat mehr als 400 Zeilen.
- **SC-003**: Für 100 % der Test- und echten Abbilder ist das Analyse-Log vor und nach dem Feature gleich.
- **SC-004**: Der vollständige Mutationslauf über `disk_set.py` meldet 0 Überlebende und 0 „ohne Test“; die Ausnahmen aus Spec 030 bleiben unverändert.
- **SC-005**: Der Lauf mit echtem VICE erzeugt für 100 % der Szenarien Abbilder und LUN-Dateien mit denselben Prüfsummen wie im Manifest, oder jede Abweichung ist begründet und kommt nicht vom Refactoring.
- **SC-006**: `python -m tools.check` ist grün und höchstens 35 Sekunden langsamer als vorher.
- **SC-007**: Nach Abschluss der Absicherung einer Story (tasks.md T013 bzw. T027) wurde kein Test inhaltlich geändert. Erlaubt sind nur geänderte Importe.

## Assumptions

- Reihenfolge: zuerst `build_disk_layouts` (abgesichert durch Spec 030), dann Analyse-Log und Generator, zuletzt die ruff-Regel, sobald alle Funktionen außer dem Decompiler unter der Grenze liegen.
- Der Lauf mit echtem VICE erfolgt einmal von Hand auf dem Entwicklungsrechner unter Linux (Einrichtung siehe `~/.config/cmd-partitionscout/vice_testdata.toml`). Er gehört nicht zu `python -m tools.check`.
- Die Mutationstests bleiben auf `partition_table.py`, `disk_set.py` und `dev_block.py` beschränkt (Spec 030). Analyse-Log und Generator werden nicht mutiert. Sie sind über Vergleichsdaten (FR-005, FR-006, FR-008) abgesichert.
- Kein Feature-Branch, Arbeit auf `master` (CLAUDE.md). Keine neue Anwenderfunktion, keine neuen Texte in der Oberfläche.
- Kommentare und Docstrings im neuen Code sind englisch, Meldungen des Generators bleiben deutsch (CLAUDE.md, „Sprache“).
