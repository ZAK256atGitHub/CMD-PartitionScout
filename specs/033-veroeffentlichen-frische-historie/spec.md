# Feature Specification: Veröffentlichen mit frischer Historie

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-20

**Status**: Implemented

**Input**: User description: "Entwicklerwerkzeug zum Veröffentlichen mit frischer Historie (offene Punkte, Punkt „Mit frischer Historie veröffentlichen“): Ein Python-Werkzeug unter tools/ (z. B. python -m tools.publish, nur Standardbibliothek, läuft unter Linux, Windows und macOS) erzeugt lokal aus dem aktuellen Commit von master ein neues, eigenständiges Git-Repo mit genau einem Commit, das später nach https://github.com/ZAK256atGitHub/CMD-PartitionScout gepusht werden kann. Es pusht selbst nie und legt kein Remote mit Push an. Inhalt: nur eingecheckte Dateien des Commits (keine ungetrackten oder ignorierten wie .venv, mutants/, .coverage), ohne .claude/skills/projekt-sicherung/ (eigenes Werkzeug, sichert Claude-Gesprächsverläufe); die Liste der Ausnahmen steht an einer Stelle und ist begründet. Bricht ab, wenn der Arbeitsbaum nicht sauber ist. Vor dem Commit Prüfung auf private Daten nach dem Muster der Prüfung vom 18.12.2026 (lokaler Benutzername und Home-Pfade, E-Mail-Adressen außer erlaubten wie noreply, Zugangsdaten/Schlüssel, Klarnamen, auch in den mit xz gepackten Testabbildern); Funde werden mit Datei und Zeile gemeldet und verhindern den Commit, bekannte erlaubte Fundstellen (z. B. ZAK256) sind in einer Erlaubnisliste. Git-Identität des Commits wird nur im neuen Repo gesetzt (nicht global), z. B. ZAK256 mit GitHub-No-Reply-Adresse, als Argument oder Einstellung außerhalb des Repos; der Platzhalter „Your Name <you@example.com>“ wird abgelehnt. Commit-Nachricht englisch. Ausgabe und Meldungen deutsch. Ergebnis: Zielordner außerhalb des Projektordners, Zusammenfassung (Anzahl Dateien, Größe, ausgelassene Dateien, Commit-Hash). Tests ohne Netz. Analyse-Log nicht betroffen (die Anwendung ändert sich nicht)."

## Clarifications

### Session 2026-12-20

- Q: Soll das Werkzeug nur die erste Veröffentlichung können oder auch spätere Stände als neuen Commit auf das veröffentlichte Repo legen? → A: Nur die erste Veröffentlichung; spätere Stände bleiben ein eigener offener Punkt.
- Q: Wie genau gibt ein Eintrag der Erlaubnisliste eine Fundstelle frei? → A: Wert plus Datei(en): ein Eintrag gilt nur in den genannten Dateien; ausdrücklich als „überall“ markierte, ungefährliche Werte (z. B. ZAK256, Repo-Adresse) gelten in allen Dateien.
- Q: Was passiert, wenn die Einstellungsdatei fehlt oder keine persönlichen Suchbegriffe enthält? → A: Das Erzeugen des Repos bricht ab; die reine Prüfung läuft und weist auf die fehlenden Suchbegriffe hin.
- Q: Soll das Werkzeug die E-Mail-Adresse aus der Git-Konfiguration des Benutzers selbst auslesen und suchen (bisher FR-008 f)? → A: Nein (ein Datenschutz-Plugin blockiert das Auslesen). Fundart (f) entfällt.
- Q: Sollen private E-Mail-Adressen als persönliche Suchbegriffe in der Einstellungsdatei stehen? → A: Nein, die private E-Mail-Adresse des Entwicklers wird nirgends eingetragen, auch nicht lokal. Jede nicht erlaubte E-Mail-Adresse im Repo meldet ohnehin Fundart (c).
- Q: Bekommt der Commit im neuen Repo einen Versions-Tag? → A: Nein, kein Tag; Tags und Releases kommen mit dem späteren Release-Workflow.
- Q (Nachtrag nach der Umsetzung): Wie verhält sich `build`, wenn der Entwickler bewusst keine Suchbegriffe angeben will? → A: Nur mit dem ausdrücklichen Argument `--no-search-terms`; ohne bricht `build` weiter ab (FR-016a)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Veröffentlichungsfertiges Repo mit einem Commit erzeugen (Priority: P1)

Als Entwickler möchte ich mit einem einzigen Befehl aus dem aktuellen, eingecheckten Stand des Projekts ein neues, eigenständiges Repo erzeugen, das genau einen Commit enthält. Die lokale Historie mit allen Zwischenständen bleibt dabei unberührt. Das neue Repo kann ich danach selbst prüfen und von Hand nach GitHub pushen.

**Why this priority**: Kern des Features. Die Entscheidung vom 18.12.2026 verlangt, dass die Historie nicht veröffentlicht wird. Ohne Werkzeug müsste der Endstand jedes Mal von Hand zusammengestellt werden, und Fehler (eine vergessene Ausnahme, eine falsche Git-Identität) fielen erst nach dem Push auf.

**Independent Test**: In einem sauberen Projekt den Befehl mit einem leeren Zielordner außerhalb des Projekts aufrufen. Danach enthält der Zielordner ein Repo mit genau einem Commit, dessen Dateien den eingecheckten Dateien des Ausgangscommits entsprechen, abzüglich der Ausnahmen. Kein Remote ist eingetragen, und das Projekt selbst ist unverändert.

**Acceptance Scenarios**:

1. **Given** ein sauberer Arbeitsbaum auf `master`, **When** der Entwickler das Werkzeug mit Zielordner und Git-Identität aufruft, **Then** entsteht im Zielordner ein Repo mit genau einem Commit auf dem Branch `master`, der alle eingecheckten Dateien des aktuellen Commits enthält, außer denen auf der Ausnahmeliste.
2. **Given** im Projektordner liegen ungetrackte oder ignorierte Dateien (z. B. `.venv/`, `mutants/`, `.coverage`), **When** das Werkzeug läuft, **Then** sind sie im neuen Repo nicht enthalten.
3. **Given** das Werkzeug ist fertig, **When** der Entwickler die Ausgabe liest, **Then** nennt sie Anzahl und Gesamtgröße der übernommenen Dateien, die ausgelassenen Dateien samt Grund, den Commit-Hash, die Git-Identität des Commits und den Zielordner.
4. **Given** das Werkzeug ist fertig, **When** der Entwickler das neue Repo untersucht, **Then** ist dort kein Remote eingetragen, und das Werkzeug hat nichts übertragen.
5. **Given** das Werkzeug ist fertig, **When** der Entwickler das Projekt ansieht, **Then** sind Historie, Branches, Arbeitsbaum und Git-Einstellungen des Projekts unverändert.

---

### User Story 2 - Keine privaten Daten veröffentlichen (Priority: P1)

Als Entwickler möchte ich, dass das Werkzeug den zu veröffentlichenden Inhalt vor dem Commit auf private Daten prüft, genau wie die Prüfung vom 18.12.2026: lokaler Benutzername und Pfade ins Home-Verzeichnis, E-Mail-Adressen, Zugangsdaten und Schlüssel, Klarnamen. Auch die gepackten Testabbilder werden dafür entpackt und durchsucht. Gibt es Funde, entsteht kein Commit, und ich sehe, wo genau sie stehen.

**Why this priority**: Gleich wichtig wie US1. Ein einmal gepushter Inhalt lässt sich praktisch nicht mehr zurückholen. Die Veröffentlichung soll pseudonym (ZAK256) bleiben.

**Independent Test**: In einer Testkopie eine Datei mit einem verbotenen Muster einchecken (z. B. eine private E-Mail-Adresse oder einen Pfad ins Home-Verzeichnis, auch versteckt in einem gepackten Abbild) und das Werkzeug aufrufen. Es meldet den Fund mit Datei und Zeile bzw. Stelle, beendet sich mit Fehler und legt keinen Commit an. Ohne das Muster läuft es durch.

**Acceptance Scenarios**:

1. **Given** eine eingecheckte Textdatei enthält den lokalen Benutzernamen in einem Pfad (z. B. `/home/<name>/…`), **When** das Werkzeug läuft, **Then** meldet es den Fund mit Datei, Zeilennummer und der Art des Fundes, und es entsteht kein Commit.
2. **Given** eine eingecheckte Datei enthält eine E-Mail-Adresse, die nicht erlaubt ist, **When** das Werkzeug läuft, **Then** wird sie gemeldet. GitHub-No-Reply-Adressen, `noreply@anthropic.com` aus den Co-Author-Zeilen und Adressen unter den reservierten Beispiel-Domains (`example.com`, `example.org`, `example.net`) gelten als erlaubt (FR-008 c).
3. **Given** ein mit xz gepacktes Testabbild enthält nach dem Entpacken ein verbotenes Muster, **When** das Werkzeug läuft, **Then** meldet es den Fund mit dem Namen der gepackten Datei und der Stelle (Byte-Offset) im entpackten Inhalt.
4. **Given** eine Datei enthält etwas, das wie ein Zugangsschlüssel aussieht (z. B. ein privater SSH- oder PGP-Schlüssel oder ein GitHub-Token), **When** das Werkzeug läuft, **Then** wird der Fund gemeldet, ohne dass das Werkzeug den vollständigen Wert ausgibt.
5. **Given** eine Fundstelle steht auf der Erlaubnisliste (z. B. das Kürzel „ZAK256“), **When** das Werkzeug läuft, **Then** gilt sie nicht als Fund.
6. **Given** die Prüfung findet etwas, **When** das Werkzeug endet, **Then** listet es alle Funde auf einmal (nicht nur den ersten), endet mit einem Exit-Code ungleich 0, und im Zielordner liegt kein Commit.

---

### User Story 3 - Fehlbedienung früh abfangen (Priority: P2)

Als Entwickler möchte ich, dass das Werkzeug abbricht, bevor es etwas anlegt, wenn die Voraussetzungen nicht stimmen. Dazu gehören ein nicht sauberer Arbeitsbaum, eine fehlende oder als Platzhalter gesetzte Git-Identität und ein ungeeigneter Zielordner. So kann ich nicht versehentlich einen Zwischenstand oder einen Commit mit falscher Identität veröffentlichen.

**Why this priority**: Schützt vor den typischen Fehlern. Das Werkzeug ist aber auch ohne diese Prüfungen schon nutzbar, wenn man sorgfältig ist.

**Independent Test**: Das Werkzeug nacheinander mit geändertem Arbeitsbaum, ohne Git-Identität, mit der Platzhalter-Identität, mit einem Zielordner im Projekt und mit einem nicht leeren Zielordner aufrufen. Jedes Mal erscheint eine deutsche Fehlermeldung mit dem Grund, und es wird nichts angelegt.

**Acceptance Scenarios**:

1. **Given** der Arbeitsbaum hat geänderte, gestagte oder ungetrackte, nicht ignorierte Dateien, **When** das Werkzeug läuft, **Then** bricht es ab, nennt die betroffenen Dateien und legt nichts an.
2. **Given** keine Git-Identität ist angegeben (weder als Argument noch in der Einstellungsdatei), **When** das Werkzeug läuft, **Then** bricht es ab und sagt, wie die Identität anzugeben ist. Die Identität aus der Git-Konfiguration des Projekts oder des Benutzers wird nicht stillschweigend übernommen.
3. **Given** die Identität ist der Platzhalter „Your Name“ bzw. `you@example.com`, **When** das Werkzeug läuft, **Then** bricht es ab.
4. **Given** die E-Mail-Adresse der Identität ist keine GitHub-No-Reply-Adresse, **When** das Werkzeug läuft, **Then** bricht es ab, weil GitHub den Push sonst ablehnt („Block command line pushes that expose my email“) und die Adresse öffentlich würde.
5. **Given** der Zielordner liegt im Projektordner oder ist nicht leer, **When** das Werkzeug läuft, **Then** bricht es ab und legt nichts an.
6. **Given** der aktuelle Branch ist nicht `master`, **When** das Werkzeug läuft, **Then** bricht es ab.
7. **Given** die Einstellungsdatei fehlt oder enthält keine persönlichen Suchbegriffe, **When** das Werkzeug ein Repo erzeugen soll, **Then** bricht es ab und sagt, wo die Datei liegen muss. **When** stattdessen nur geprüft wird, **Then** läuft die Prüfung und weist auf die fehlenden Suchbegriffe hin.

---

### Edge Cases

- Das Werkzeug wird mitten im Lauf abgebrochen (Strg+C) oder scheitert nach dem Anlegen des Zielordners: Es bleibt kein halbfertiges Repo mit Commit zurück. Einen Zielordner, den das Werkzeug selbst angelegt hat, räumt es wieder weg. Ein vorher leerer Zielordner ist danach wieder leer.
- Ein gepacktes Testabbild ist beschädigt und lässt sich nicht entpacken: Das gilt als Fund („nicht prüfbar“) und verhindert den Commit, denn ungeprüfter Inhalt wird nicht veröffentlicht.
- Binärdateien (z. B. das Bildschirmfoto im PNG-Format): Sie werden byteweise durchsucht. Gemeldet wird der Byte-Offset statt einer Zeilennummer.
- Der lokale Benutzername ist sehr kurz oder ein häufiges Wort und würde viele Fehlalarme erzeugen: Gesucht wird er nur in Pfaden (z. B. `/home/<name>`, `C:\Users\<name>`, `/Users/<name>`) und als ganzes Wort mit eigener Fundart. Eindeutige Treffer lassen sich mit der Erlaubnisliste freigeben.
- Eine Datei auf der Ausnahmeliste gibt es im Ausgangscommit nicht (mehr): Das Werkzeug weist darauf hin, damit die Liste aktuell bleibt, und läuft weiter.
- Dateinamen mit Leerzeichen oder Umlauten (z. B. `CMD PartitionScout.code-workspace`): Sie werden unverändert übernommen.
- Ausführbarkeitsbits und symbolische Links aus dem Ausgangscommit bleiben im neuen Repo erhalten.
- Die Suchbegriffe für Klarnamen gehören selbst zu den privaten Daten: Sie stehen nie im Repo, sondern nur in einer Einstellungsdatei außerhalb des Projektordners. Das Werkzeug gibt bei einem Fund die Fundart und die Stelle aus, wiederholt den Suchbegriff aber nicht.

## Requirements *(mandatory)*

### Functional Requirements

**Erzeugen des neuen Repos**

- **FR-001**: Das Werkzeug MUST lokal aus dem aktuellen Commit (`HEAD`) des Projekts ein neues, eigenständiges Git-Repo in einem angegebenen Zielordner erzeugen, das genau einen Commit ohne Vorgänger auf dem Branch `master` enthält. Weitere Branches oder Tags MUST NOT angelegt werden; Tags und Releases kommen mit dem späteren Release-Workflow.
- **FR-002**: Der Inhalt MUST genau aus den im Ausgangscommit eingecheckten Dateien bestehen, abzüglich der Ausnahmeliste. Ungetrackte und ignorierte Dateien des Arbeitsbaums MUST NOT übernommen werden. Inhalt, Pfade, Ausführbarkeitsbits und symbolische Links MUST byte-gleich zum Ausgangscommit sein.
- **FR-003**: Die Ausnahmeliste MUST an genau einer Stelle im Werkzeug stehen, je Eintrag mit Begründung. Anfangs enthält sie `.claude/skills/projekt-sicherung/` (eigenes Werkzeug, sichert u. a. Claude-Gesprächsverläufe; Entscheidung vom 18.12.2026). Einträge können Dateien oder ganze Ordner sein.
- **FR-004**: Das Werkzeug MUST NOT pushen, MUST NOT ein Remote im neuen Repo eintragen und MUST NOT auf das Netz zugreifen.
- **FR-005**: Das Werkzeug MUST das Projekt unverändert lassen: keine neuen Commits, Branches, Tags oder Stashes, keine Änderung an Arbeitsbaum, Index oder Git-Einstellungen des Projekts.
- **FR-006**: Die Commit-Nachricht MUST englisch sein und den Ausgangscommit nicht verraten, der nicht veröffentlicht wird. Vorgabe: „Initial public release“, durch ein Argument änderbar. Der Hash des Ausgangscommits erscheint nur in der Ausgabe, nicht im neuen Repo.

**Prüfung auf private Daten**

- **FR-007**: Vor dem Commit MUST das Werkzeug jede zu veröffentlichende Datei durchsuchen, ihren Inhalt und ihren Pfad im Repo. Mit xz gepackte Dateien (`*.xz`) MUST es dafür zusätzlich entpackt durchsuchen.
- **FR-008**: Die Prüfung MUST mindestens diese Fundarten erkennen:
  - (a) Pfade in ein Home-Verzeichnis mit dem lokalen Benutzernamen, unter Linux, macOS und Windows. Den Benutzernamen ermittelt das Werkzeug selbst.
  - (b) den lokalen Benutzernamen als ganzes Wort.
  - (c) E-Mail-Adressen, außer GitHub-No-Reply-Adressen (`…@users.noreply.github.com`), `noreply@anthropic.com`, Adressen unter den für Beispiele reservierten Domains (`example.com`, `example.org`, `example.net`, RFC 2606) und Einträgen der Erlaubnisliste.
  - (d) private Schlüssel (z. B. Blöcke `-----BEGIN … PRIVATE KEY-----`) und gängige Token-Formate (z. B. GitHub-Tokens, AWS-Zugangsschlüssel).
  - (e) persönliche Suchbegriffe wie Klarnamen oder Anschriften aus der Einstellungsdatei außerhalb des Projekts. Das Werkzeug liest keine E-Mail-Adresse aus der Git-Konfiguration aus, und private E-Mail-Adressen werden auch nicht als Suchbegriffe eingetragen (Klärung vom 20.12.2026); sie fallen über Fundart (c) auf.
- **FR-009**: Jeder Fund MUST mit Dateipfad, Zeilennummer (bei Textdateien) bzw. Byte-Offset (bei Binärdateien und entpackten Inhalten) und Fundart gemeldet werden. Bei Schlüsseln, Tokens und persönlichen Suchbegriffen MUST der Fundwert ganz oder teilweise unkenntlich gemacht werden.
- **FR-010**: Die Prüfung MUST alle Funde sammeln und gemeinsam ausgeben. Gibt es mindestens einen Fund, MUST das Werkzeug ohne Commit und mit einem Exit-Code ungleich 0 enden.
- **FR-011**: Eine Erlaubnisliste MUST bekannte, gewollte Fundstellen freigeben können. Jeder Eintrag besteht aus einem Wert und den Dateien, in denen er erlaubt ist (z. B. die Adresse des VICE-Autors nur in `docs/VICE_HAENGER_CMD_HD.md`). Steht derselbe Wert in einer anderen Datei, MUST er weiter als Fund gelten. Nur ausdrücklich als „überall“ gekennzeichnete, ungefährliche Werte (z. B. das Kürzel „ZAK256“, die Repo-Adresse) gelten in allen Dateien. Ein Eintrag, der beim Lauf nichts freigibt, MUST als veraltet gemeldet werden (Hinweis, kein Fund). Allgemeine Einträge (Muster, die nichts Privates verraten) stehen im Werkzeug, persönliche Einträge in der Einstellungsdatei außerhalb des Projekts.
- **FR-012**: Lässt sich eine Datei nicht prüfen (z. B. ein beschädigtes xz-Archiv), MUST das als Fund gelten.
- **FR-013**: Die Prüfung MUST auch einzeln aufrufbar sein, ohne ein Repo zu erzeugen. Dann kann man das Projekt jederzeit vorab prüfen. Sie prüft immer den Ausgangscommit; ist der Arbeitsbaum nicht sauber oder der Branch nicht `master`, weist sie darauf hin, bricht aber nicht ab (FR-014 gilt nur für das Erzeugen).

**Voraussetzungen und Identität**

- **FR-014**: Beim Erzeugen des Repos MUST das Werkzeug abbrechen, bevor es etwas anlegt, wenn der Arbeitsbaum nicht sauber ist (geänderte, gestagte oder ungetrackte, nicht ignorierte Dateien) oder der aktuelle Branch nicht `master` ist. Die Meldung MUST die betroffenen Dateien bzw. den Branch nennen.
- **FR-015**: Die Git-Identität (Name und E-Mail) des Commits MUST als Argument oder in der Einstellungsdatei außerhalb des Projekts angegeben werden. Das Argument geht vor. Sie MUST nur im neuen Repo gesetzt werden, nie global und nie im Projekt. Die Git-Konfiguration des Projekts oder des Benutzers MUST NOT als Ersatz dienen.
- **FR-016**: Das Werkzeug MUST eine Identität ablehnen, deren Name „Your Name“ oder deren E-Mail `you@example.com` ist oder deren E-Mail keine GitHub-No-Reply-Adresse ist (`<Nummer>+<Benutzername>@users.noreply.github.com` oder `<Benutzername>@users.noreply.github.com`).
- **FR-016a**: Fehlt die Einstellungsdatei oder enthält sie keine persönlichen Suchbegriffe, MUST das Erzeugen des Repos abbrechen, bevor etwas angelegt wird, außer der Entwickler bestätigt mit dem Argument `--no-search-terms` ausdrücklich, ohne persönliche Suchbegriffe zu erzeugen (Nachtrag 20.12.2026); die Zusammenfassung vermerkt das. Die reine Prüfung (FR-013) MUST dann trotzdem laufen und deutlich darauf hinweisen, dass persönliche Suchbegriffe nicht geprüft wurden.
- **FR-017**: Der Zielordner MUST außerhalb des Projektordners liegen und darf entweder noch nicht existieren oder MUST leer sein. Sonst bricht das Werkzeug ab.
- **FR-018**: Scheitert das Werkzeug nach dem Anlegen des Zielordners oder wird es abgebrochen, MUST es seine Spuren beseitigen: Einen selbst angelegten Zielordner entfernt es, einen vorher leeren Zielordner leert es wieder.

**Ausgabe und Umgebung**

- **FR-019**: Alle Meldungen und Ausgaben MUST deutsch sein. Bei Erfolg MUST die Zusammenfassung enthalten: Zielordner, Anzahl und Gesamtgröße der Dateien, ausgelassene Dateien mit Grund, Hinweise auf veraltete Einträge der Ausnahmeliste, Hash des neuen Commits, Git-Identität, Hash des Ausgangscommits. Dazu kommt ein Hinweis auf die nächsten Schritte von Hand (Remote eintragen, pushen), die das Werkzeug selbst nicht ausführt.
- **FR-020**: Das Werkzeug MUST nur die Standardbibliothek von Python und das Kommandozeilenprogramm `git` verwenden. Es MUST unter Linux, Windows und macOS laufen und über `python -m` aus dem Projektordner aufrufbar sein.
- **FR-021**: Die Exit-Codes MUST unterscheiden: 0 bei Erfolg, ein eigener Code für Funde der Prüfung und ein eigener Code für nicht erfüllte Voraussetzungen oder Bedienfehler.
- **FR-022**: Das Analyse-Log der Anwendung ist nicht betroffen. Das Werkzeug ändert nichts an der Anwendung, an ihrer Auswertung oder an ihren Ansichten (geprüft gemäß CLAUDE.md, Abschnitt „Analyse-Log“).

### Key Entities

- **Ausgangscommit**: der aktuelle Commit (`HEAD`) auf `master` des Projekts. Seine eingecheckten Dateien sind die Grundlage des neuen Repos.
- **Ausnahmeliste**: Dateien und Ordner, die nicht veröffentlicht werden, je mit Begründung. Sie steht an einer Stelle im Werkzeug.
- **Fund**: eine Stelle mit möglicherweise privaten Daten. Ein Fund hat Dateipfad, Zeile oder Byte-Offset, Fundart und den (ggf. unkenntlich gemachten) Wert.
- **Erlaubnisliste**: Fundstellen, die bewusst veröffentlicht werden dürfen; je Eintrag Wert, erlaubte Dateien (oder „überall“) und Begründung. Der allgemeine Teil steht im Werkzeug, der persönliche Teil in der Einstellungsdatei.
- **Einstellungsdatei**: liegt außerhalb des Projektordners und wird nie veröffentlicht. Sie enthält die Git-Identität für den Commit, persönliche Suchbegriffe und persönliche Einträge der Erlaubnisliste.
- **Veröffentlichungs-Repo**: das neue Repo im Zielordner mit genau einem Commit, ohne Remote.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Ein Lauf auf dem aktuellen Projekt (rund 650 eingecheckte Dateien, davon rund 80 gepackte Testabbilder) braucht samt Prüfung höchstens 2 Minuten auf dem Entwicklungsrechner.
- **SC-002**: Das erzeugte Repo hat in 100 % der Läufe genau einen Commit. Seine Dateiliste entspricht genau den eingecheckten Dateien des Ausgangscommits abzüglich der Ausnahmeliste, jede Datei byte-gleich.
- **SC-003**: Jede Fundart aus FR-008 wird in den Tests mindestens einmal in einer Textdatei und, wo sinnvoll, in einem gepackten Abbild nachgewiesen. In keinem dieser Fälle entsteht ein Commit.
- **SC-004**: Auf dem aktuellen Projektstand (nach Erlaubnisliste) meldet die Prüfung 0 Funde. Andernfalls sind die Funde vor der Veröffentlichung behoben oder bewusst freigegeben.
- **SC-005**: Nach jedem Lauf, ob erfolgreich, abgebrochen oder gescheitert, sind Historie, Branches, Arbeitsbaum und Git-Einstellungen des Projekts nachweislich unverändert.
- **SC-006**: Die Tests des Werkzeugs laufen ohne Netz, ohne VICE und ohne die echte Einstellungsdatei des Entwicklers, mit Testkopien in temporären Ordnern.

## Assumptions

- Das Werkzeug deckt nur die **erste** Veröffentlichung ab (Klärung vom 20.12.2026). Wie spätere Stände ins öffentliche Repo kommen (z. B. ein neuer Commit auf dem veröffentlichten Stand statt eines neuen Repos), ist nicht Teil dieses Features. Dafür gibt es den offenen Punkt „Spätere Stände veröffentlichen“ in `docs/OFFENE_PUNKTE.md`, der mit dem Punkt „Projekt aufteilen in `master`- und `developer`-Branch“ zusammenhängt.
- Die Einstellungsdatei liegt wie beim Testdaten-Generator unter `~/.config/cmd-partitionscout/` (unter Windows und macOS im entsprechenden Benutzerordner). Ohne sie (oder ohne persönliche Suchbegriffe darin) erzeugt das Werkzeug kein Repo (FR-016a); die Git-Identität kann trotzdem auch als Argument kommen.
- Die Fundarten (a) und (b) leitet das Werkzeug aus der Umgebung ab (Benutzername, Home-Verzeichnis). Deshalb müssen diese Werte nirgends im Repo stehen.
- Neben den gepackten Testabbildern (xz) gibt es keine weiteren Archive im Repo. Andere Packformate werden nur byteweise durchsucht, nicht entpackt.
- Alles Übrige aus dem Repo wird veröffentlicht, auch `.claude/skills/speckit-*`, `.specify/`, `.vscode/`, `CLAUDE.md`, `specs/` und `docs/` (Ergebnis der Prüfung vom 18.12.2026). Ändert sich das, wird die Ausnahmeliste erweitert.
- Der Push nach GitHub, das Anlegen des Repos auf GitHub und dessen Einstellungen (z. B. „Collaborators only“ für Pull Requests) erledigt der Entwickler von Hand. Das sind eigene offene Punkte.
- Stand 20.12.2026 enthält das Repo genau zwei E-Mail-Adressen: den Platzhalter `you@example.com` in `docs/OFFENE_PUNKTE.md` (reservierte Domain, erlaubt) und die öffentliche Adresse des VICE-Autors in `docs/VICE_HAENGER_CMD_HD.md` (steht im Dateikopf von `cmdhd.c`). Ob diese freigegeben oder entfernt wird, entscheidet sich beim ersten Lauf der Prüfung (SC-004). Entschieden am 20.12.2026: Sie wurde aus der Doku entfernt.
- `git` ist installiert und im Suchpfad. Eine bestimmte Mindestversion wird nicht verlangt, solange die üblichen Befehle verfügbar sind.
