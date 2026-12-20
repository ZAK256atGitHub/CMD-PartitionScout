# Feature Specification: Mutationstests am Code

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-17

**Status**: Implemented

**Input**: User description: "Mutationstests als Entwicklerwerkzeug: Ein Werkzeug (z. B. mutmut) verändert den Code der Auswertung gezielt (Mutanten) und prüft, ob die bestehenden Tests jede Veränderung bemerken. Zunächst für src/cmd_partitionscout/partition_table.py, disk_set.py und dev_block.py. Ziel: Testlücken sichtbar machen, die die Zeilenabdeckung von 98 % verdeckt (jede Zeile läuft, aber ein Fehler darin fällt nicht unbedingt auf), und die gefundenen Lücken durch neue oder schärfere Tests schließen, bevor build_disk_layouts in disk_set.py aufgeteilt wird. Das Werkzeug soll mit einem Befehl unter Linux, Windows und macOS laufen, fest in den Entwicklungsabhängigkeiten stehen (Bereich mit Obergrenze in pyproject.toml, genaue Version in requirements-lock.txt) und nicht Teil von python -m tools.check werden, weil es lange läuft. Überlebende Mutanten, die keinen fachlichen Unterschied machen (äquivalente Mutanten), werden begründet ausgenommen. Das Analyse-Log ist voraussichtlich nicht betroffen, weil sich die Auswertung nicht ändert; nur Tests kommen hinzu. Hintergrund: offener Punkt „Mutationstests am Code“ in docs/OFFENE_PUNKTE.md."

Hintergrund: offener Punkt „Mutationstests am Code“ in `docs/OFFENE_PUNKTE.md` (Abschnitt Codequalität). Abgrenzung zu Spec 025 („Mutationstests auf Basis echter Abbilder“): Spec 025 verändert die **Abbilder** und prüft, ob die Auswertung robust bleibt. Dieses Feature verändert den **Code** der Auswertung und prüft, ob die Tests das bemerken. Die Zeilen- und Zweigabdeckung von 98 % (`docs/SPEC_ABDECKUNG.md`) sagt nur, dass jede Zeile ausgeführt wird, nicht, dass ein Fehler darin einen Test fehlschlagen lässt.

## Clarifications

### Session 2026-12-17

- Q: Muss das Werkzeug unter Windows nativ laufen? → A: Ja, wie in der Beschreibung. Geprüft am Paket: mutmut 3.10.0 läuft laut Beschreibung unter Linux, macOS und Windows. Unter Windows startet es je Mutant einen neuen Prozess, das ist langsamer.
- Q: Wann gilt das Feature als fertig, wie wird mit überlebenden Mutanten umgegangen? → A: Jeder überlebende Mutant in den drei Modulen wird entweder durch einen neuen oder schärferen Test getötet oder als äquivalent mit Begründung festgehalten. Eine Prozentschwelle allein reicht nicht.

## User Scenarios & Testing *(mandatory)*

Akteur ist der **Entwickler**, der die Auswertung ändert (als Nächstes: `build_disk_layouts` aufteilen) und sich darauf verlassen will, dass die Testsuite einen dabei eingebauten Fehler meldet.

### User Story 1 - Mutationslauf mit einem Befehl (Priority: P1)

Als Entwickler möchte ich mit einem Befehl einen Mutationslauf über `partition_table.py`, `disk_set.py` und `dev_block.py` starten und danach sehen, welche Mutanten überlebt haben, also welche Veränderungen am Code keinen Test fehlschlagen ließen.

**Why this priority**: Ohne den Lauf gibt es keine Aussage über die Schärfe der Tests. Alle anderen Stories bauen darauf auf.

**Independent Test**: In einer frischen Entwicklungsumgebung (Installation mit Lock-Datei) den dokumentierten Befehl ausführen. Er endet mit einer Übersicht aus getöteten, überlebenden und ausgenommenen Mutanten je Modul. Zu jedem überlebenden Mutanten lässt sich die Veränderung als Diff anzeigen.

**Acceptance Scenarios**:

1. **Given** eine Entwicklungsumgebung, die nach README bzw. `pyproject.toml` mit der Lock-Datei installiert wurde, **When** der Entwickler den dokumentierten Befehl ausführt, **Then** werden nur die drei Module mutiert, und die bestehende Testsuite läuft gegen jeden Mutanten.
2. **Given** ein abgeschlossener Lauf, **When** der Entwickler sich die Ergebnisse ansieht, **Then** sieht er je Modul die Zahl der getöteten, überlebenden und ausgenommenen Mutanten und kann zu jedem überlebenden Mutanten die Codeänderung anzeigen.
3. **Given** der Arbeitsordner vor dem Lauf, **When** der Lauf endet oder abgebrochen wird, **Then** sind `src/`, `tests/` und `test_data/` unverändert. Arbeitsdateien des Werkzeugs liegen nur in einem Ordner, den git ignoriert.
4. **Given** derselbe Befehl unter Windows oder macOS, **When** er ausgeführt wird, **Then** läuft er ebenfalls durch (unter Windows ggf. langsamer).

---

### User Story 2 - Überlebende Mutanten werden getötet (Priority: P1)

Als Entwickler möchte ich, dass jede gefundene Testlücke in den drei Modulen durch einen neuen oder schärferen Test geschlossen wird, damit ein Fehler, den ich beim Aufteilen von `build_disk_layouts` einbaue, sicher auffällt.

**Why this priority**: Das ist der eigentliche Nutzen. Ein Bericht über Lücken ohne geschlossene Lücken sichert das anstehende Refactoring nicht ab.

**Independent Test**: Nach dem Ergänzen der Tests einen neuen Lauf starten. Kein Mutant überlebt, außer denen, die als äquivalent festgehalten sind.

**Acceptance Scenarios**:

1. **Given** ein überlebender Mutant, der einen fachlichen Unterschied macht (z. B. falsche Grenze, falscher Hinweis, falsche Zuordnung zu einem Datenträger), **When** der Entwickler einen Test ergänzt oder verschärft, **Then** stirbt dieser Mutant im nächsten Lauf, und der Test prüft fachliches Verhalten, nicht die Implementierung.
2. **Given** ein neuer Test, **When** die normale Testsuite läuft (`python -m tools.check`), **Then** ist er grün und verlangsamt die Suite nur geringfügig.
3. **Given** ein Mutant zeigt einen echten Fehler im Code statt einer Testlücke, **When** er gefunden wird, **Then** wird der Fehler als Bugfix behoben (mit Analyse-Log, falls die Auswertung sich ändert) oder als offener Punkt in `docs/OFFENE_PUNKTE.md` eingetragen.

---

### User Story 3 - Äquivalente Mutanten sind begründet ausgenommen (Priority: P2)

Als Entwickler möchte ich, dass Mutanten, die keinen beobachtbaren Unterschied machen, mit Begründung festgehalten sind, damit sie mich in späteren Läufen nicht erneut beschäftigen und jeder neue Überlebende sofort als echte Lücke erkennbar ist.

**Why this priority**: Ohne festgehaltene Ausnahmen muss jeder spätere Lauf von Hand neu bewertet werden. Wichtig, aber nachrangig gegenüber dem Schließen der Lücken.

**Independent Test**: Für jeden ausgenommenen Mutanten steht eine Begründung an einer festen Stelle. Ein Lauf meldet ausgenommene Mutanten getrennt von überlebenden.

**Acceptance Scenarios**:

1. **Given** ein äquivalenter Mutant (z. B. `<` statt `<=` an einer Stelle, an der der Gleichheitsfall nicht vorkommen kann), **When** er ausgenommen wird, **Then** steht an der Ausnahme eine Begründung, warum kein Test ihn töten kann.
2. **Given** eine spätere Änderung an den drei Modulen, **When** der Lauf wiederholt wird, **Then** zeigt er neue Überlebende getrennt von den begründet ausgenommenen.

---

### Edge Cases

- Ein Mutant erzeugt eine Endlosschleife (z. B. in der Verkettung der Tabellensektoren): Der Lauf MUSS ihn nach einer Zeitgrenze abbrechen und als getötet oder Zeitüberschreitung werten, statt zu hängen.
- Tests, die Qt (Hauptfenster, Ansichten) brauchen: Der Lauf MUSS auch ohne Bildschirm laufen, oder diese Tests werden für den Lauf gezielt ausgelassen, sofern die übrigen Tests die drei Module abdecken.
- Tests, die echte Abbilder aus `test_data/real/` oder Pfade relativ zum Projektordner nutzen, MÜSSEN im Lauf dieselben Dateien finden.
- Mutanten in Code, der nur Texte für Anzeige oder Log liefert (z. B. Wortlaut einer Meldung): Sie sind keine Ausnahme, wenn die Texte in der Oberfläche oder im Log sichtbar sind. Ob Wortlaute in den Tests festgehalten werden sollen oder Mutanten darin ausgenommen werden, legt der Plan fest.
- Ein Lauf wird abgebrochen (Strg+C): Der Arbeitsordner bleibt unverändert (siehe US1, Szenario 3), ein neuer Lauf kann beginnen.
- Ein Mutant endet im Gesamtlauf mit Absturz oder „verdächtig“, einzeln wiederholt aber anders: Das Ergebnis eines Mutanten MUSS reproduzierbar sein. Abstürze, die nicht vom Mutanten kommen (z. B. Qt nach `fork`), DÜRFEN nicht als getötet zählen.
- Tests, die Dateien außerhalb von `src/` und `tests/` lesen (z. B. `docs/OFFENE_PUNKTE.md`, `requirements-lock.txt`) oder den Quelltext der Module untersuchen, MÜSSEN im Lauf entweder ihre Dateien finden oder gezielt ausgelassen werden.
- Der Platz für Temp-Ordner: Jeder Mutant startet eine eigene Testsitzung mit eigenen Kopien der Abbilder. Der Lauf DARF dabei nicht am Platz in `/tmp` scheitern (unter Linux oft ein RAM-Dateisystem).
- Die Testsuite ist bereits vor dem Lauf rot: Der Lauf MUSS das melden, statt alle Mutanten als getötet zu zählen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Das Projekt MUSS ein Werkzeug für Mutationstests als Entwicklungsabhängigkeit führen, mit Versionsbereich samt Obergrenze in `pyproject.toml` und genauer Version in `requirements-lock.txt`. `tests/test_requirements_lock.py` MUSS es wie die anderen direkten Abhängigkeiten prüfen.
- **FR-002**: Ein Mutationslauf über `src/cmd_partitionscout/partition_table.py`, `disk_set.py` und `dev_block.py` MUSS mit einem einzigen dokumentierten Befehl starten, unter Linux, Windows und macOS. Die Konfiguration (Module, Tests, Zeitgrenzen) steht im Repository, nicht nur auf der Kommandozeile.
- **FR-003**: Der Mutationslauf DARF NICHT Teil von `python -m tools.check` werden. `python -m tools.check` bleibt unverändert schnell.
- **FR-004**: Der Lauf DARF `src/`, `tests/` und `test_data/` nicht verändern. Arbeitsdateien und Ergebnisse des Werkzeugs MÜSSEN in einem von git ignorierten Ordner liegen, und ruff, mypy und pytest DÜRFEN diesen Ordner nicht mitprüfen.
- **FR-005**: Nach dem Lauf MUSS je Modul erkennbar sein, wie viele Mutanten getötet wurden, überlebt haben, wegen Zeitüberschreitung abgebrochen wurden und ausgenommen sind. Zu jedem überlebenden Mutanten MUSS sich die Codeänderung anzeigen lassen.
- **FR-006**: Jeder überlebende Mutant in den drei Modulen MUSS am Ende des Features entweder durch einen neuen oder verschärften Test getötet oder als äquivalent ausgenommen sein. Die neuen Tests MÜSSEN fachliches Verhalten prüfen (Ergebnisobjekte, Hinweise, Entscheidungen der Auswertung) und DÜRFEN die drei Module nicht verändern, außer bei einem Bugfix nach FR-008 oder beim Entfernen von Code ohne Wirkung (Refactoring ohne Verhaltensänderung): Code, den nichts aufruft (Mutant ohne Test, z. B. `DevBlock.byte`), ein Zweig, der dasselbe tut wie der übrige Code, oder eine Prüfung, die nie zutrifft oder von einer späteren Prüfung mit gleichem Ergebnis schon abgedeckt ist. Ebenso erlaubt ist ein kleines Refactoring ohne Verhaltensänderung, das einen äquivalenten Mutanten an einer Stelle bündelt, damit eine einzige Ausnahme genügt und die übrigen Mutanten der betroffenen Zeilen prüfbar bleiben (z. B. eine Hilfsfunktion für `int.from_bytes(…, "big")`). Jede solche Änderung steht in research.md unter „Befunde“.
- **FR-007**: Jeder ausgenommene Mutant MUSS mit einer Begründung festgehalten sein, warum er keinen beobachtbaren Unterschied macht. Ausnahmen MÜSSEN so festgehalten sein, dass ein späterer Lauf sie wiedererkennt und neue Überlebende getrennt davon zeigt. Ort und Form (Markierung im Code oder eigene Liste) legt der Plan fest.
- **FR-008**: Zeigt ein Mutant einen echten Fehler im Code, MUSS er als Bugfix behoben werden, wenn die Änderung klein ist, sonst als offener Punkt in `docs/OFFENE_PUNKTE.md` eingetragen werden. Ändert ein Bugfix die Auswertung, MÜSSEN Analyse-Log, Glossar und `tests/test_analysis_log.py` nach CLAUDE.md mitgezogen werden.
- **FR-009**: Die Dokumentation MUSS beschreiben, wie man den Lauf startet, die Ergebnisse liest, einen Überlebenden bewertet und einen äquivalenten Mutanten ausnimmt, sowie die Laufzeit des vollständigen Laufs unter Linux nennen. Ort (README, eigenes Dokument unter `docs/` oder `quickstart.md`) legt der Plan fest.
- **FR-010**: Die Zahl der neuen Tests, das Ergebnis des abschließenden Laufs (getötet, ausgenommen, Laufzeit) und die Liste der behobenen Fehler MÜSSEN in `docs/OFFENE_PUNKTE.md` beim abgehakten Punkt „Mutationstests am Code“ stehen. `docs/SPEC_ABDECKUNG.md` MUSS die neue Testzahl nachführen.
- **FR-011**: Analyse-Log: Das Feature ändert die Auswertung nicht, das Analyse-Log ist daher nicht betroffen. Ausnahme sind Bugfixes nach FR-008. Plan und Aufgaben MÜSSEN das für jeden Bugfix erneut prüfen.
- **FR-012**: Die Erweiterung auf weitere Module (z. B. `dhd_analysis.py`, `analysis_log.py`, `project_file.py`) ist nicht Teil dieses Features. Die Konfiguration MUSS sie aber durch das Ergänzen der Modulliste erlauben.

### Key Entities

- **Mutant**: eine einzelne, automatisch erzeugte Veränderung an einer Stelle in einem der drei Module (z. B. Operator, Konstante, Vergleich, Rückgabewert). Zustand nach dem Lauf: getötet, überlebt, Zeitüberschreitung oder ausgenommen.
- **Ausnahme (äquivalenter Mutant)**: ein Mutant, der keinen beobachtbaren Unterschied macht, mit Begründung. Er wird in späteren Läufen wiedererkannt.
- **Mutationslauf**: ein Durchgang über alle Mutanten der konfigurierten Module mit der Testsuite. Ergebnis: Zahlen je Modul und die Liste der Überlebenden.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Im abschließenden Lauf überleben in den drei Modulen 0 Mutanten, die nicht begründet ausgenommen sind.
- **SC-002**: Der Anteil ausgenommener Mutanten bleibt gering (Richtwert: höchstens 5 % aller Mutanten eines Moduls). Jeder Ausnahme ist eine Begründung zugeordnet (100 %).
- **SC-003**: Ein Entwickler, der das Projekt nach der Dokumentation neu einrichtet, startet den Lauf mit einem Befehl und findet die Überlebenden ohne weitere Hilfe.
- **SC-004**: Der vollständige Lauf über die drei Module dauert unter Linux auf dem Entwicklungsrechner höchstens 30 Minuten.
- **SC-005**: `python -m tools.check` wird durch die neuen Tests um höchstens 5 Sekunden langsamer und bleibt grün.
- **SC-006**: Nach dem Lauf zeigt `git status` keine Änderungen außer denen, die der Entwickler selbst gemacht hat.

## Assumptions

- Werkzeug: Ausgangspunkt ist mutmut (aktuell 3.10.0). Laut Paketbeschreibung läuft es unter Linux, macOS und Windows und verlangt Python ≥ 3.10 wie die Anwendung. Die endgültige Wahl und Version legt der Plan fest.
- Getestet wird der vollständige Lauf unter Linux. Windows und macOS werden nur nach der Dokumentation des Werkzeugs unterstützt und hier nicht ausprobiert. Das Ausprobieren gehört zum offenen Punkt „Lock-Datei für die Release-Builds prüfen“ bzw. zum späteren GitHub-Actions-Workflow.
- Der Mutationslauf läuft nicht automatisch (kein CI, kein Hook). Er wird von Hand vor größeren Änderungen an den drei Modulen gestartet, als Nächstes vor dem Aufteilen von `build_disk_layouts`.
- Die Tests, die die drei Module abdecken, laufen ohne Bildschirm (Qt im Offscreen-Modus wie in der bestehenden Suite).
- Mutiert werden nur die drei Module. Die Tests selbst und der Testdaten-Generator werden nicht mutiert.
- Kein Feature-Branch, Arbeit auf `master` (CLAUDE.md). Keine neue Anwenderfunktion, daher keine Texte in der Oberfläche.
