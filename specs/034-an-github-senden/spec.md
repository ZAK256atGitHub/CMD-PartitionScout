# Feature Specification: Spätere Stände an GitHub senden

**Feature Branch**: `nicht erstellt`

**Created**: 2026-12-21

**Status**: Implemented

**Input**: User description: "Entwicklerwerkzeug: neuer Befehl `python -m tools.publish an_GitHub_senden "Nachricht"` (Name genau so, vom Entwickler festgelegt) für spätere Veröffentlichungen nach der ersten (Spec 033, offener Punkt „Spätere Stände veröffentlichen“). Arbeitsweise (entschieden am 21.12.2026): Gearbeitet wird künftig in einem Klon des öffentlichen Repos https://github.com/ZAK256atGitHub/CMD-PartitionScout. Nur `master` ist öffentlich. Entwickelt wird auf einem lokalen Branch `develop`, der nie gepusht wird. Der Befehl überträgt den Stand von `develop` als genau einen Squash-Commit nach `master`, mit der übergebenen Nachricht (englisch) statt der von Git vorgeschlagenen Liste der einzelnen develop-Commits; Autor und Committer ist die No-Reply-Identität (wie bei build, aus publish.toml oder --author), die Zeit steht in UTC. Danach läuft die Prüfung auf private Daten (wie check) auf dem neuen master-Stand; nur bei 0 Funden wird `master` nach GitHub gepusht, sonst wird der Squash-Commit zurückgenommen und nichts gepusht. Nach erfolgreichem Push wird `master` zurück in `develop` gemergt, damit der nächste Squash keine Konflikte bringt. Bricht vorher ab bei nicht sauberem Arbeitsbaum, falschem Branch, fehlendem develop, Konflikten beim Squash oder wenn develop nichts Neues gegenüber master enthält. Zusätzlich ein Pre-Push-Hook als Schutz gegen versehentliches Pushen: lässt nur Pushs nach master zu und führt vorher die Prüfung auf private Daten aus; der Befehl richtet ihn ein bzw. prüft, ob er eingerichtet ist. Ohne Suchbegriffe wie bei build nur mit --no-search-terms. Nur Standardbibliothek, Linux/Windows/macOS, Ausgaben deutsch, Tests ohne Netz (Push gegen ein lokales Bare-Repo). Zu klären bzw. mit aufzunehmen: Anleitung für den einmaligen Umzug in den Klon (Klonen, develop anlegen, lokale Git-Identität, projekt-sicherung außerhalb des Repos), Anpassung der Regel „niemals pushen“ in CLAUDE.md. Analyse-Log nicht betroffen (die Anwendung ändert sich nicht)."

## Clarifications

### Session 2026-12-21

- Q: Soll der Befehl vor dem Senden eine Zusammenfassung zeigen und auf Bestätigung warten? → A: Ja, Rückfrage „Senden? [j/N]“; mit `--yes` ohne Rückfrage (FR-006)
- Q: Kommt der einmalige Umzug in den Klon als Anleitung oder als eigener Befehl? → A: Als Anleitung in `docs/VEROEFFENTLICHEN.md`, ohne eigenen Code (US4, FR-015)
- Q: Was tut der Befehl, wenn der Pre-Push-Schutz fehlt oder verändert ist? → A: Fehlt er, richtet der Befehl ihn ein und meldet das; ist an seiner Stelle ein anderer Inhalt, bricht er ab und überschreibt nichts (FR-012)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Fertigen Stand von `develop` als einen Commit veröffentlichen (Priority: P1)

Als Entwickler arbeite ich lokal auf `develop` mit beliebig vielen Zwischen-Commits. Ist ein Stand fertig, möchte ich ihn mit einem Befehl und einer kurzen Nachricht als genau einen neuen Commit auf `master` legen und nach GitHub senden. Die einzelnen Zwischen-Commits, ihre Nachrichten und Zeiten bleiben lokal.

**Why this priority**: Kern des Features. Die erste Veröffentlichung (Spec 033) ist erledigt; ohne diesen Befehl wären alle weiteren Stände Handarbeit mit mehreren Fallen (von Git vorgeschlagene Nachricht mit allen Zwischen-Commits, falsche Identität, lokale Zeitzone, vergessener Rück-Merge).

**Independent Test**: In einem Test-Klon mit lokalem Bare-Repo als „GitHub“ auf `develop` zwei Commits anlegen und den Befehl mit einer Nachricht aufrufen. Danach hat das Bare-Repo auf `master` genau einen neuen Commit mit dieser Nachricht, der No-Reply-Identität und einer Zeit in UTC; sein Dateistand entspricht `develop` (abzüglich der Ausnahmeliste). `develop` ist im Bare-Repo nicht vorhanden.

**Acceptance Scenarios**:

1. **Given** ein sauberer Arbeitsbaum auf `develop`, das neue Änderungen gegenüber `master` enthält, **When** der Entwickler `an_GitHub_senden "Add hex view"` aufruft und bestätigt, **Then** entsteht auf `master` genau ein neuer Commit mit der Nachricht „Add hex view“, dessen einziger Vorgänger der bisherige `master` ist, und `master` wird nach GitHub gesendet.
2. **Given** auf `develop` liegen mehrere Commits mit eigenen Nachrichten, **When** der Befehl läuft, **Then** enthält der neue `master`-Commit nur die übergebene Nachricht, keine der einzelnen Nachrichten.
3. **Given** der Befehl läuft, **When** der neue Commit entsteht, **Then** sind Autor und Committer die No-Reply-Identität aus der Einstellungsdatei oder aus `--author`, und beide Zeiten stehen in UTC (`+0000`).
4. **Given** der Push war erfolgreich, **When** der Befehl endet, **Then** ist `master` zurück in `develop` übernommen, der Entwickler steht wieder auf `develop`, und ein sofort folgender zweiter Aufruf meldet „nichts Neues“.
5. **Given** der Befehl ist fertig, **When** der Entwickler die Ausgabe liest, **Then** nennt sie den neuen Commit, die Zahl der geänderten, neuen und gelöschten Dateien gegenüber dem bisherigen `master`, das Ergebnis der Prüfung und das Ergebnis des Pushs.

---

### User Story 2 - Keine privaten Daten und keine lokalen Stände nach außen (Priority: P1)

Als Entwickler möchte ich, dass vor jedem Senden dieselbe Prüfung auf private Daten läuft wie bei `check`, und zwar auf genau dem Stand, der gesendet wird. Bei einem Fund wird nichts gesendet und `master` bleibt, wie er war. Außerdem soll `develop` (oder ein anderer lokaler Branch) nie aus Versehen nach GitHub gelangen, auch nicht durch ein von Hand eingegebenes `git push`.

**Why this priority**: Gleich wichtig wie US1. Was einmal gepusht ist, gilt als veröffentlicht. `develop` enthält Zwischenstände, deren Inhalt und Nachrichten nie geprüft wurden.

**Independent Test**: Auf `develop` eine Datei mit einer nicht erlaubten E-Mail-Adresse einchecken und den Befehl aufrufen: Fund wird gemeldet, Exit-Code ungleich 0, `master` lokal und im Bare-Repo unverändert. Getrennt davon im eingerichteten Klon `git push origin develop` von Hand versuchen: Der Push wird abgelehnt.

**Acceptance Scenarios**:

1. **Given** der Stand von `develop` enthält einen Fund (eine der Fundarten aus Spec 033), **When** der Befehl läuft, **Then** werden alle Funde wie bei `check` gemeldet, es wird nichts gesendet, und `master` zeigt lokal wie auf GitHub auf denselben Commit wie vorher.
2. **Given** der Pre-Push-Schutz ist eingerichtet, **When** der Entwickler von Hand einen anderen Branch als `master`, einen Tag oder `--all` pusht, **Then** wird der Push abgelehnt, mit einer deutschen Meldung, warum.
3. **Given** der Pre-Push-Schutz ist eingerichtet, **When** der Entwickler von Hand `master` pusht, **Then** läuft vorher die Prüfung auf private Daten auf dem Commit, der gesendet werden soll; bei einem Fund wird der Push abgelehnt.
4. **Given** der Pre-Push-Schutz ist eingerichtet, **When** jemand versucht, `master` auf GitHub zu löschen oder mit Gewalt zu überschreiben (Force-Push), **Then** wird der Push abgelehnt.
5. **Given** der Pre-Push-Schutz fehlt, **When** der Befehl aufgerufen wird, **Then** richtet er ihn ein und meldet das, bevor irgendetwas gesendet wird; liegt an seiner Stelle ein anderer Inhalt, bricht er ab, ohne ihn zu überschreiben.
6. **Given** keine persönlichen Suchbegriffe sind eingetragen, **When** der Befehl ohne `--no-search-terms` aufgerufen wird, **Then** bricht er ab, bevor etwas angelegt wird (wie `build`, FR-016a aus Spec 033).

---

### User Story 3 - Fehlbedienung früh und verständlich abfangen (Priority: P2)

Als Entwickler möchte ich, dass der Befehl vor jeder Änderung prüft, ob die Lage passt, und sonst mit einer klaren deutschen Meldung abbricht, ohne etwas zu verändern.

**Why this priority**: Schützt vor halben Zuständen (Commit auf `master`, aber nicht gesendet; gesendet, aber nicht zurück nach `develop`), die von Hand schwer aufzuräumen sind.

**Independent Test**: Jeden Fehlerfall einzeln in einem Test-Klon herbeiführen; jedes Mal Exit-Code 2, eine deutsche Meldung und unveränderte Branches lokal wie im Bare-Repo.

**Acceptance Scenarios**:

1. **Given** der Arbeitsbaum ist nicht sauber, **When** der Befehl läuft, **Then** bricht er ab und nennt die betroffenen Dateien.
2. **Given** ausgecheckt ist nicht `develop`, **When** der Befehl läuft, **Then** bricht er ab.
3. **Given** es gibt keinen Branch `develop` oder keinen Branch `master`, **When** der Befehl läuft, **Then** bricht er ab.
4. **Given** `develop` enthält gegenüber `master` keine Änderung am Dateistand, **When** der Befehl läuft, **Then** meldet er „nichts Neues“ und endet ohne Commit.
5. **Given** der aktuelle `master` ist nicht in `develop` enthalten (der Rück-Merge fehlt), **When** der Befehl läuft, **Then** bricht er ab und sagt, wie das behoben wird.
6. **Given** das Remote `origin` fehlt oder zeigt nicht auf die Repo-Adresse des Projekts, **When** der Befehl läuft, **Then** bricht er ab.
7. **Given** die Nachricht fehlt oder ist leer, **When** der Befehl läuft, **Then** bricht er ab.
8. **Given** der Push scheitert (z. B. kein Netz, Anmeldung abgelehnt, GitHub hat einen neueren `master`), **When** der Befehl das erkennt, **Then** nimmt er den lokalen Commit auf `master` zurück, lässt `develop` unverändert, meldet den Grund und endet mit Exit-Code ungleich 0.

---

### User Story 4 - Einmaliger Umzug in den Klon (Priority: P2)

Als Entwickler möchte ich eine Anleitung, mit der ich vom bisherigen Arbeits-Repo (mit voller, nicht veröffentlichbarer Historie) in einen Klon des öffentlichen Repos umziehe und danach nur noch dort arbeite.

**Why this priority**: Voraussetzung, damit US1 bis US3 überhaupt greifen. Nur einmal nötig, deshalb als Anleitung und nicht als Befehl.

**Independent Test**: Die Anleitung Schritt für Schritt in einem Testordner durchgehen; am Ende gibt es einen Klon mit `master` (gleich GitHub), `develop` mit dem neuesten Stand des alten Repos, lokaler No-Reply-Identität und eingerichtetem Pre-Push-Schutz; das alte Repo ist unverändert.

**Acceptance Scenarios**:

1. **Given** das öffentliche Repo auf GitHub und das alte Arbeits-Repo, **When** der Entwickler der Anleitung folgt, **Then** hat er einen Klon, in dem `develop` von `master` abzweigt und den neuesten Stand des alten Repos enthält (Änderungen seit dem veröffentlichten Ausgangsstand), ohne dessen Historie.
2. **Given** der Umzug ist fertig, **When** der Entwickler `git config user.email` im Klon abfragt, **Then** ist dort die No-Reply-Adresse gesetzt, und zwar nur für diesen Klon.
3. **Given** der Umzug ist fertig, **When** der Entwickler den Klon untersucht, **Then** ist `projekt-sicherung` nicht im Repo (ungetrackt, nie committet), aber an seinem Ort weiter nutzbar.
4. **Given** der Umzug ist fertig, **When** der Entwickler `CLAUDE.md` liest, **Then** erlaubt die Git-Regel Pushs nur noch von `master` über diesen Befehl bzw. den Pre-Push-Schutz; `develop` wird nie gepusht.

---

### Edge Cases

- Der Push scheitert, nachdem der Commit auf `master` angelegt ist: Der Commit wird lokal zurückgenommen (US3 Szenario 8). Scheitert schon das Zurücknehmen, nennt die Meldung die Befehle, mit denen der Entwickler den alten Stand von Hand wiederherstellt.
- GitHub hat einen neueren `master` als der lokale (z. B. eine Änderung im Web): Der Push wird abgelehnt (kein Force-Push), der lokale Commit zurückgenommen; die Meldung empfiehlt, `master` zu aktualisieren und in `develop` zu übernehmen.
- Der Rück-Merge nach dem Push scheitert (sollte nicht vorkommen, weil `master` dann denselben Stand wie `develop` hat): Der Push bleibt gültig; die Meldung nennt den Befehl für den Rück-Merge von Hand.
- `develop` enthält Dateien von der Ausnahmeliste (z. B. `projekt-sicherung`): Sie werden nicht nach `master` übernommen und bleiben auf `develop` erhalten; die Ausgabe nennt sie.
- Strg+C während des Befehls: vor dem Push wie ein Abbruch (lokaler Commit wird zurückgenommen); während oder nach dem Push zählt, was auf GitHub angekommen ist, und die Meldung sagt, welcher Schritt fehlt.
- Die Nachricht enthält mehrere Zeilen: erlaubt; die erste Zeile ist die Überschrift.
- Der Entwickler ruft den Befehl im alten Arbeits-Repo auf (ohne `origin` auf die Repo-Adresse oder ohne `develop`): Abbruch nach US3 Szenario 3 bzw. 6, es wird nichts gesendet.
- Der Pre-Push-Schutz wird mit `git push --no-verify` umgangen: Das lässt sich in Git nicht verhindern; die Anleitung weist darauf hin, dass `--no-verify` nie benutzt werden darf.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Der Befehl MUST `an_GitHub_senden` heißen (genau diese Schreibweise) und als weiterer Befehl des bestehenden Veröffentlichungswerkzeugs aufrufbar sein, mit der Commit-Nachricht als Pflichtangabe.
- **FR-002**: Vor jeder Änderung MUST der Befehl prüfen und bei Verstoß ohne Änderung mit Exit-Code 2 abbrechen: Projekt ist ein Git-Repo; Arbeitsbaum sauber; ausgecheckt ist `develop`; `master` existiert; `master` ist vollständig in `develop` enthalten; `origin` zeigt auf die Repo-Adresse des Projekts; Nachricht nicht leer; Identität gültig (No-Reply-Adresse, wie Spec 033 FR-016); persönliche Suchbegriffe vorhanden oder `--no-search-terms` angegeben; Pre-Push-Schutz eingerichtet (FR-011).
- **FR-003**: Unterscheidet sich der Dateistand von `develop` (abzüglich der Ausnahmeliste) nicht von `master`, MUST der Befehl „nichts Neues“ melden und mit Exit-Code 0 ohne Commit enden.
- **FR-004**: Der Befehl MUST den zu sendenden Stand vor dem Anlegen des Commits mit derselben Prüfung wie `check` (Spec 033, FR-007 bis FR-012, gleiche Erlaubnisliste und Einstellungsdatei) prüfen. Bei Funden MUST er alle Funde melden, nichts anlegen und mit Exit-Code 1 enden.
- **FR-005**: Der neue Commit auf `master` MUST genau einen Vorgänger haben (den bisherigen `master`), den Dateistand von `develop` abzüglich der Ausnahmeliste aus Spec 033 enthalten, die übergebene Nachricht und keine weitere tragen und als Autor und Committer die No-Reply-Identität mit Zeiten in UTC haben.
- **FR-006**: Vor dem Senden MUST der Befehl die geplante Änderung zusammenfassen (Zahl der neuen, geänderten und gelöschten Dateien, Nachricht, Identität) und eine Bestätigung „Senden? [j/N]“ verlangen; nur „j“ (oder „ja“) sendet, jede andere Eingabe und ein leeres Enter brechen ab; mit `--yes` entfällt die Rückfrage. Ohne Bestätigung MUST der lokale Commit zurückgenommen werden.
- **FR-007**: Der Befehl MUST ausschließlich `master` nach `origin` senden, ohne Force-Push, ohne Tags und ohne andere Branches.
- **FR-008**: Scheitert das Senden, MUST der Befehl `master` lokal auf den vorherigen Commit zurücksetzen, `develop` unverändert lassen, den Grund nennen und mit einem Exit-Code ungleich 0 enden.
- **FR-009**: Nach erfolgreichem Senden MUST der Befehl `master` in `develop` übernehmen und wieder `develop` auschecken, sodass FR-002 („`master` in `develop` enthalten“) für den nächsten Aufruf erfüllt ist.
- **FR-010**: Die Ausgabe MUST deutsch sein und am Ende nennen: neuen Commit (Hash und Nachricht), Identität, Zeit in UTC, Dateizahlen nach FR-006, ausgelassene Dateien der Ausnahmeliste, Prüfergebnis, Ergebnis von Senden und Rück-Merge.
- **FR-011**: Das Werkzeug MUST einen Pre-Push-Schutz für den Klon einrichten können, der jeden Push ablehnt, außer einem Fast-Forward von `master` auf `master` des Remotes, und der vor einem solchen Push die Prüfung auf private Daten auf dem zu sendenden Commit ausführt. Abgelehnt werden insbesondere: andere Branches, Tags, Löschen, Force-Push. Sind keine persönlichen Suchbegriffe eingetragen, prüft der Schutz wie `check` mit dem Vorhandenen und gibt einen Hinweis; er lehnt deswegen nicht ab. Kann der Schutz selbst nicht laufen (z. B. Python oder Werkzeug fehlt), MUST der Push abgelehnt werden.
- **FR-012**: Fehlt der Pre-Push-Schutz, MUST `an_GitHub_senden` ihn einrichten, bevor etwas angelegt wird, und das in der Ausgabe melden. Liegt an seiner Stelle ein anderer Inhalt (z. B. ein eigener Hook), MUST der Befehl mit Exit-Code 2 und einem Hinweis abbrechen und darf den Inhalt nicht überschreiben. Ein eigener Befehl `schutz_einrichten` MUST den Schutz auch ohne Senden einrichten können (für den Umzug, US4).
- **FR-013**: Der Befehl MUST Git-Einstellungen außerhalb des Klons (global, System) unverändert lassen und darf im Klon nur `master`, `develop` und den Pre-Push-Schutz verändern.
- **FR-014**: Tests MUST ohne Netz laufen; als „GitHub“ dient ein lokales Bare-Repo.
- **FR-015**: Eine deutsche Anleitung in `docs/VEROEFFENTLICHEN.md` MUST den einmaligen Umzug beschreiben (kein eigener Befehl): Klonen des öffentlichen Repos, `develop` von `master` anlegen, neuesten Stand des alten Repos (Änderungen seit dem veröffentlichten Ausgangsstand) in `develop` übernehmen, lokale No-Reply-Identität setzen, Pre-Push-Schutz einrichten, `projekt-sicherung` aus dem Repo nehmen (an seinem Ort ungetrackt und lokal ausgeschlossen, research R9), alte Repo als Archiv behalten.
- **FR-016**: Die Git-Regel in `CLAUDE.md` MUST zur neuen Arbeitsweise passen: Gearbeitet wird auf `develop`, `develop` wird nie gepusht, nach GitHub gelangt ein Stand nur über `an_GitHub_senden` auf ausdrücklichen Wunsch des Entwicklers.
- **FR-017**: Das Werkzeug MUST weiterhin nur die Standardbibliothek und `git` brauchen und unter Linux, Windows und macOS laufen; der Pre-Push-Schutz MUST auf allen drei Systemen wirken.

### Key Entities

- **Arbeitsstand (`develop`)**: lokaler Arbeits-Branch mit beliebig vielen Commits; wird nie gesendet.
- **Veröffentlichter Stand (`master`)**: Folge von Squash-Commits, je einer pro Aufruf; identisch mit `master` auf GitHub.
- **Squash-Commit**: ein Commit auf `master`; Dateistand von `develop` ohne Ausnahmen, Nachricht des Entwicklers, No-Reply-Identität, Zeiten in UTC.
- **Pre-Push-Schutz**: im Klon eingerichtete Sperre, die nur geprüfte Fast-Forward-Pushs von `master` durchlässt.
- **Einstellungsdatei, Erlaubnisliste, Ausnahmeliste, Fund**: wie in Spec 033, unverändert wiederverwendet.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Ein fertiger Stand von `develop` gelangt mit einem einzigen Befehl und einer Bestätigung nach GitHub; der ganze Ablauf dauert ohne Netzlaufzeit höchstens 2 Minuten (die Prüfung braucht heute rund 15 s).
- **SC-002**: In 100 % der Testfälle mit Fund, gescheitertem Senden oder abgelehnter Bestätigung sind `master` lokal und im Bare-Repo danach unverändert.
- **SC-003**: Kein Commit, keine Commit-Nachricht und kein Branch von `develop` erscheint je im Bare-Repo; geprüft für Senden per Befehl und für alle von Hand versuchten Pushs aus US2.
- **SC-004**: Jeder neue Commit auf `master` hat genau einen Vorgänger, genau die übergebene Nachricht, die No-Reply-Identität und die Zeitzone `+0000`.
- **SC-005**: Zwei Aufrufe hintereinander mit Änderungen dazwischen laufen ohne Konflikt und ohne Handarbeit zwischen den Aufrufen.
- **SC-006**: Jeder Fehlerfall aus US3 endet mit Exit-Code 2 (Senden gescheitert: ungleich 0) und einer deutschen Meldung, die sagt, was zu tun ist.

## Assumptions

- Grundlage ist das Werkzeug aus Spec 033 (`tools/publish/`): Prüfung, Fundarten, Erlaubnisliste, Ausnahmeliste, Einstellungsdatei, Identitätsprüfung und `--no-search-terms` werden wiederverwendet und nicht verändert. `check` und `build` bleiben bestehen.
- Der Entwickler ist der einzige, der nach GitHub sendet; Änderungen direkt auf GitHub (z. B. im Web) sind die Ausnahme und werden nach Edge Case „neuerer `master`“ behandelt.
- Die Anmeldung bei GitHub (Token, Passwortspeicher oder SSH) richtet der Entwickler selbst ein; das Werkzeug fragt keine Zugangsdaten ab und speichert keine.
- Umgesetzt wird das Feature noch im bisherigen Arbeits-Repo; beim Umzug (US4) kommt es mit dem neuesten Stand nach `develop` des Klons und wird mit dem ersten Aufruf von `an_GitHub_senden` veröffentlicht.
- Der Befehlsname weicht bewusst von den englischen Namen `check` und `build` ab (Entscheidung des Entwicklers vom 21.12.2026); Argumente wie `--author`, `--yes` und `--no-search-terms` bleiben englisch.
- Tags und GitHub-Releases sind nicht Teil dieses Features (Release-Workflow ist ein eigener offener Punkt); der Pre-Push-Schutz lehnt Tags deshalb vorerst ab.
- Der CI-Workflow ist ein eigener offener Punkt; er kann später zusätzlich auf GitHub prüfen, ersetzt aber nicht die Prüfung vor dem Senden.
- Analyse-Log nicht betroffen: Die Anwendung ändert sich nicht.
