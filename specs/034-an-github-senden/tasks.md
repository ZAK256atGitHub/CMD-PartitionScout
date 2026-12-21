---

description: "Task list for feature 034"
---

# Tasks: Spätere Stände an GitHub senden

**Input**: Design documents from `/specs/034-an-github-senden/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/publish-command.md, quickstart.md

**Tests**: Ja, mit pytest, vor der jeweiligen Umsetzung geschrieben und zuerst rot laufen lassen. Alle Tests arbeiten mit einem Test-Klon und einem Bare-Repo in `tmp_path`, eigener Git-Konfiguration und `insteadOf` auf die echte Repo-Adresse; kein Netz, keine echte Einstellungsdatei (FR-014, research.md R7).

**Analyse-Log (Spec 017)**: geprüft, nicht betroffen (research.md R11). T029 prüft, dass unter `src/` nichts geändert wurde.

**Push-Regel**: Bis zum Umzug gilt „niemals pushen“. Keine Aufgabe sendet nach GitHub; gesendet wird nur in Bare-Repos in `tmp_path`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: kann parallel laufen (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1–US4)

## Phase 1: Setup

- [X] T001 Leere Module `tools/publish/send.py` und `tools/publish/guard.py` mit englischem Docstring (Zweck, Verweis auf Spec 034) anlegen; in `tools/publish/cli.py` die Unterbefehle `an_GitHub_senden`, `schutz_einrichten` und `pre_push_pruefen` (ohne Eintrag in der Befehlsübersicht, `metavar` bleibt `{check,build,an_GitHub_senden,schutz_einrichten}`) mit den Argumenten aus contracts/publish-command.md anlegen, vorerst Exit 2 „noch nicht umgesetzt“; Exit-Konstanten `EXIT_SEND_FAILED = 3`, `EXIT_MERGE_FAILED = 4`
- [X] T002 [P] Testhilfen in `tests/publish_helpers.py`:
  - `make_clone(tmp_path, files) -> tuple[Path, Path]`: Bare-Repo plus Klon mit erstem Commit auf `master`, gesendet; `origin` = `REPOSITORY_URL + ".git"`; in der Test-Git-Konfiguration `url.<bare>.insteadOf` für die Adresse mit und ohne `.git`; im Klon `develop` angelegt und ausgecheckt
  - `commit_on(repo, branch, files, message)` für weitere Commits
  - `remote_log(bare) -> list[tuple[str, str, str]]` (Hash, Autor, Nachricht) und `remote_branches(bare)`
  - Fixture `answer(monkeypatch)`, die `builtins.input` mit einer festen Antwort ersetzt

**Checkpoint**: `python -m tools.publish --help` zeigt die neuen Befehle, `python -m tools.check` ist grün.

## Phase 2: Foundational

- [X] T003 [P] Tests in `tests/test_publish_build.py` (Abschnitt `source`): `read_source(repo, rev)` liest einen anderen Branch als `HEAD`; ohne `rev` unverändert `HEAD`; `is_ancestor`, `rev_parse` (fehlende Ref → `None`) und `remote_url` (liest `remote.origin.url` roh, ohne `insteadOf`, research.md R3)
- [X] T004 `tools/publish/source.py`: Parameter `rev: str = "HEAD"` für `read_source`; neue Hilfen `rev_parse(repo, ref) -> str | None`, `is_ancestor(repo, older, newer) -> bool`, `remote_url(repo, name="origin") -> str | None`; `check` und `build` bleiben unverändert

**Checkpoint**: alle bisherigen Tests aus Spec 033 grün.

## Phase 3: User Story 1 – Stand von `develop` als einen Commit senden (P1) 🎯 MVP

**Goal**: `an_GitHub_senden "Nachricht" --yes` legt genau einen Commit auf `master`, sendet ihn und mergt zurück.

**Independent Test**: Test-Klon, zwei Commits auf `develop`, Aufruf → Bare-Repo hat genau einen neuen Commit mit Nachricht, No-Reply-Identität, `+0000`; kein `develop` im Bare-Repo; zweiter Aufruf meldet „nichts Neues“.

### Tests

- [X] T005 [P] [US1] Tests in `tests/test_publish_send.py` (Abschnitt Plan, ohne Senden):
  - `make_plan` baut den Baum von `develop` ohne Ausnahmeliste über einen temporären Index; der echte Index und der Arbeitsbaum bleiben unverändert (data-model.md `SendPlan.tree`, `SendPlan.skipped`)
  - Zählung `added`, `modified`, `deleted` gegenüber `master` (data-model.md `SendPlan.added`, `SendPlan.modified`, `SendPlan.deleted`)
  - gleicher Baum → „nichts Neues“ (FR-003)
- [X] T006 [US1] Tests in `tests/test_publish_send.py` (Abschnitt Commit):
  - `commit_squash` erzeugt einen Commit mit genau einem Vorgänger `old_master`, genau der Nachricht, No-Reply-Identität als Autor und Committer, Zeiten `+0000` (data-model.md `SendPlan.old_master`, `SendPlan.message`, `SendPlan.identity`, `SendPlan.when`; FR-005, SC-004)
  - `rollback` setzt `master` zurück; steht `master` inzwischen woanders, schlägt `update-ref` fehl und nichts wird überschrieben
- [X] T007 [P] [US1] Ende-zu-Ende-Tests in `tests/test_publish_cli.py` (Abschnitt `an_GitHub_senden`):
  - Aufruf mit `--yes` → Bare-Repo `master` hat einen Commit mehr, Nachricht, Identität, `+0000`; `remote_branches` nur `master` (US1 Szenarien 1–3, SC-003)
  - die Nachrichten der einzelnen `develop`-Commits stehen nicht im neuen Commit (US1 Szenario 2)
  - danach ist `develop` ausgecheckt, `master` Vorfahr von `develop`, Arbeitsbaum sauber; zweiter Aufruf → „nichts Neues“, Exit 0 (US1 Szenario 4, data-model.md `SendResult.merged`)
  - zwei Runden mit Änderungen dazwischen laufen ohne Konflikt (SC-005)
  - Ausgabe enthält Commit, Identität, Zeit, Dateizahlen, Ausgelassenes, Prüfergebnis, „Gesendet“ und Rück-Merge (US1 Szenario 5, FR-010)
  - Rückfrage: `n`, leeres Enter und `EOFError` → nichts gesendet, `master` unverändert, Exit 0; `j` und `ja` → gesendet (FR-006, research.md R6)
  - Git-Einstellungen: Inhalt von `GIT_CONFIG_GLOBAL` und `.git/config` vorher/nachher gleich; geänderte Refs im Klon nur `refs/heads/master` und `refs/heads/develop` (FR-013)
  - ein lokaler Tag im Klon erscheint nach dem Senden nicht im Bare-Repo (FR-007)

### Umsetzung

- [X] T008 [US1] `tools/publish/send.py`: `SendPlan` (data-model.md), `make_plan(repo, message, identity, now)` mit temporärem Index (`GIT_INDEX_FILE`, `read-tree develop`, `update-index --force-remove` für die Ausnahmen aus `rules.apply_exclusions`, `write-tree`, `diff-tree -r --name-status -z`), research.md R1
- [X] T009 [US1] `tools/publish/send.py`: `commit_squash(repo, plan) -> str` (`commit-tree` mit `GIT_AUTHOR_*`/`GIT_COMMITTER_*`, Datum `…+0000`, `update-ref refs/heads/master neu alt`), `rollback(repo, plan, commit)` (`update-ref refs/heads/master alt neu`)
- [X] T010 [US1] `tools/publish/send.py`: `push(repo) -> bool` (`git push origin refs/heads/master:refs/heads/master`, stdin/stdout/stderr durchgereicht, research.md R3) und `merge_back(repo) -> bool` (`git merge --no-edit --no-ff master` auf `develop`, research.md R4)
- [X] T011 [US1] `tools/publish/cli.py`: `run_send` – Prüfung des Stands von `develop` mit `source.read_source(repo, "develop")`, `rules.apply_exclusions` und `scan.scan` vor dem Commit; Zusammenfassung; Rückfrage (`--yes`); Senden; Rück-Merge; Ausgabe nach contracts/publish-command.md; Exit 0/1/3/4; Strg+C vor dem Senden → `rollback`, Exit 130

**Checkpoint**: US1 vollständig, T005–T007 grün.

## Phase 4: User Story 2 – Keine privaten Daten, keine lokalen Stände nach außen (P1)

**Goal**: Prüfung vor jedem Senden; Pre-Push-Schutz lässt nur geprüfte Fast-Forwards von `master` durch.

**Independent Test**: Fund auf `develop` → Exit 1, `master` lokal und im Bare-Repo unverändert. `git push origin develop` von Hand im Test-Klon → abgelehnt.

### Tests

- [X] T012 [P] [US2] Tests in `tests/test_publish_guard.py` (Regeln ohne Git-Aufruf von außen): `check_updates` mit Zeilen nach data-model.md `PushUpdate.local_ref`, `PushUpdate.local_sha`, `PushUpdate.remote_ref`, `PushUpdate.remote_sha`:
  - `master`→`master` Fast-Forward und neue Ref (Null-sha) zulässig
  - anderer Branch, Tag, Ziel ≠ `refs/heads/master`, Löschen (Null-sha lokal), kein Vorfahr, unbekannter entfernter sha → abgelehnt mit deutscher Meldung (FR-011)
- [X] T013 [US2] Tests in `tests/test_publish_guard.py` (Einrichten): Hook fehlt → angelegt, enthält Kennzeile und den Python-Pfad, ausführbar (nicht unter Windows); Hook mit Kennzeile, aber altem Inhalt → aufgefrischt; fremder Hook → Bedienfehler, Datei unverändert; `core.hooksPath` wird beachtet; `hook_content` mit einem Windows-Pfad (`C:\…\python.exe`) ergibt `C:/…/python.exe` in Anführungszeichen (research.md R5, FR-012, FR-017, data-model.md `SendResult.guard_installed`)
- [X] T014 [US2] Tests mit echtem `git push` in `tests/test_publish_guard.py`: eingerichteter Hook im Test-Klon; `git push origin develop`, `git push origin --all`, `git push origin --tags` (mit einem Tag), `git push origin :master`, `git push --force origin <älterer Commit>:master` → abgelehnt, Bare-Repo unverändert; `git push origin master` mit sauberem Stand → durch; mit Fund auf `master` → abgelehnt (US2 Szenarien 2–4, SC-003). Der Push läuft mit `PYTHONPATH` auf den Projektordner, weil der Test-Klon kein `tools/` hat; jede Ablehnung wird an ihrer deutschen Meldung erkannt, nicht nur am Exit-Code. Zusätzlich: Hook mit nicht vorhandenem Python-Pfad → Push abgelehnt (sicheres Scheitern, research.md R5); keine Suchbegriffe → Push von `master` geht durch, mit Hinweis (FR-011)
- [X] T015 [P] [US2] Tests in `tests/test_publish_cli.py`: Fund auf `develop` (z. B. zur Laufzeit gebaute Adresse aus `publish_helpers.private_address`) → alle Funde gemeldet, Exit 1, kein Commit, `master` lokal und im Bare-Repo unverändert (US2 Szenario 1, FR-004, SC-002); ohne Suchbegriffe ohne `--no-search-terms` → Exit 2 (US2 Szenario 6); Hook fehlt → wird beim Aufruf eingerichtet und gemeldet (US2 Szenario 5)

### Umsetzung

- [X] T016 [US2] `tools/publish/guard.py`: `hook_path(repo)` über `git rev-parse --git-path hooks/pre-push`; `hook_content(python)` mit Kennzeile `# cmd-partitionscout publish guard v1` und `exec "<python>" -m tools.publish pre_push_pruefen "$@"`; `install(repo) -> bool` (neu/aufgefrischt) mit Bedienfehler bei fremdem Hook (research.md R5)
- [X] T017 [US2] `tools/publish/guard.py`: `PushUpdate`, `parse_updates(lines)`, `check_updates(repo, updates) -> list[str]` (Gründe für die Ablehnung)
- [X] T018 [US2] `tools/publish/cli.py`: `run_pre_push` (stdin lesen, Regeln, dann Prüfung auf private Daten für jeden zulässigen `local_sha` mit `read_source(repo, sha)`; Exit 0 oder 1 mit Meldungen nach contracts/publish-command.md; ohne Suchbegriffe nur Hinweis, kein Abbruch, FR-011); `run_guard` für `schutz_einrichten`; in `run_send` Schritt 9 der Vorbedingungen einbauen

**Checkpoint**: US2 vollständig, T012–T015 grün.

## Phase 5: User Story 3 – Fehlbedienung abfangen (P2)

**Goal**: Jede Vorbedingung aus contracts/publish-command.md bricht mit Exit 2 ab, ohne etwas zu verändern; gescheitertes Senden nimmt den Commit zurück.

**Independent Test**: jeden Fehlerfall einzeln herbeiführen; Exit 2 (bzw. 3), deutsche Meldung, Branches lokal und im Bare-Repo unverändert.

### Tests

- [X] T019 [P] [US3] Tests in `tests/test_publish_cli.py`, je ein Fall: Arbeitsbaum nicht sauber (Dateien genannt), anderer Branch ausgecheckt, `develop` fehlt, `master` fehlt, `master` nicht in `develop` (Hinweis `git merge master`), `origin` fehlt, `origin` mit anderer Adresse, leere Nachricht, ungültige Identität (US3 Szenarien 1–7, SC-006)
- [X] T020 [P] [US3] Tests in `tests/test_publish_cli.py`: Senden scheitert (Bare-Repo hat inzwischen einen neueren `master` aus einem zweiten Klon) → Exit 3, `master` lokal zurückgenommen, `develop` unverändert, Meldung mit Grund (US3 Szenario 8, FR-008); Rück-Merge scheitert (simuliert per `monkeypatch` von `send.merge_back`) → Exit 4 mit Hinweis
- [X] T021 [P] [US3] Tests für Edge Cases in `tests/test_publish_cli.py`: `develop` enthält `.claude/skills/projekt-sicherung/…` → nicht im neuen Commit, auf `develop` erhalten, in der Ausgabe genannt; Nachricht mit mehreren Zeilen; Strg+C bei der Rückfrage → zurückgenommen, Exit 130; Strg+C während des Sendens (per `monkeypatch` von `send.push`) → Meldung nennt den Stand und `git ls-remote origin master`; Rücknahme scheitert (per `monkeypatch`) → Meldung nennt die Befehle zum Wiederherstellen

### Umsetzung

- [X] T022 [US3] `tools/publish/send.py`: `check_send_preconditions(repo, settings, author, message, without_terms) -> Identity` in der Reihenfolge aus contracts/publish-command.md (FR-002), mit Wiederverwendung von `source.dirty_paths`, `settings.parse_identity`, `settings.validate_identity`
- [X] T023 [US3] `tools/publish/cli.py`: Exit 3 mit Grund und Rücknahme, Exit 4 mit Hinweis; Meldung, falls auch die Rücknahme scheitert (mit den Befehlen zum Wiederherstellen, Edge Case)

**Checkpoint**: US3 vollständig, T019–T021 grün.

## Phase 6: User Story 4 – Umzug in den Klon (P2)

**Goal**: Anleitung und neue Git-Regel, damit der Umzug von Hand gelingt.

**Independent Test**: quickstart.md Abschnitt 2 und 3 in einem Wegwerf-Ordner durchgehen.

- [X] T024 [US4] `docs/VEROEFFENTLICHEN.md`: Abschnitt „Umzug in den Klon“ (research.md R9, FR-015: Klonen, `develop`, lokale Identität, Stand des alten Repos per `git diff --binary c18a3fb HEAD` ohne `projekt-sicherung` und `git apply --index`, `projekt-sicherung` ungetrackt mit `.git/info/exclude`, `.venv`, `schutz_einrichten`, altes Repo als Archiv) und Abschnitt „Spätere Stände senden“ (Ablauf, Rückfrage, Exit-Codes, nie `--no-verify`, nie Force-Push)
- [X] T025 [P] [US4] `CLAUDE.md`, Abschnitt „Git“ nach research.md R10 (FR-016): Arbeit im Klon auf `develop`, `develop` nie pushen, nach GitHub nur mit `an_GitHub_senden` auf ausdrücklichen Wunsch, nie `--no-verify`, nie Force-Push; bisheriges Repo ist Archiv, dort nie pushen
- [X] T026 [P] [US4] `README.md` und `README.de.md` gemeinsam: im Abschnitt Entwicklung/Development ein Satz zu `an_GitHub_senden` mit Verweis auf `docs/VEROEFFENTLICHEN.md`

**Checkpoint**: Anleitung vollständig; quickstart.md Abschnitt 2 läuft im Wegwerf-Ordner.

## Phase 7: Polish & Cross-Cutting

- [X] T027 [P] Test in `tests/test_publish_rules.py`: die neuen Module importieren nur die Standardbibliothek (Erweiterung des bestehenden Tests)
- [X] T028 [P] `docs/OFFENE_PUNKTE.md`: „Spätere Stände veröffentlichen“ als entschieden und umgesetzt fortschreiben (Umzug und erstes Senden noch offen); „Projekt aufteilen in `master`- und `developer`-Branch“ mit der neuen Arbeitsweise (`develop` lokal, nur `master` öffentlich) fortschreiben
- [X] T029 Gesamtprüfung: `python -m tools.check` grün; `git diff --stat` zeigt nichts unter `src/` (Analyse-Log nicht betroffen); Laufzeit eines Ende-zu-Ende-Tests mit echtem Repo-Inhalt unter 2 min, gemessen mit `CMD_PS_SLOW=1` (SC-001)
- [X] T030 quickstart.md Abschnitt 2 von Hand in einem Wegwerf-Ordner unter `/tmp` bzw. dem Scratchpad durchgehen und das Ergebnis im Abschlussbericht nennen; Abschnitte 3 und 4 (echter Umzug, echtes Senden) macht der Entwickler

## Dependencies & Execution Order

- Phase 1 → Phase 2 → US1 → US2 → US3 → US4 → Polish
- US2 baut auf `run_send` (T011) auf; US3 auf den Vorbedingungen in `run_send`. US4 ist reine Doku und kann ab Phase 2 parallel laufen.
- Innerhalb jeder Story: Tests zuerst (rot), dann Umsetzung.

## Parallel Example

```text
US1 Tests:  T005 → T006 (test_publish_send.py) ∥ T007 (test_publish_cli.py)
US2 Tests:  T012 → T013 → T014 (test_publish_guard.py) ∥ T015 (test_publish_cli.py)
US4:        T025 ∥ T026 neben T024
Polish:     T027 ∥ T028
```

## Implementation Strategy

- **MVP**: Phase 1–3 (US1). Senden funktioniert, aber ohne Pre-Push-Schutz; echt genutzt wird es erst nach US2 und nach dem Umzug.
- Danach US2 (Schutz), US3 (Fehlbedienung), US4 (Anleitung, Regel).
- Erst wenn alles grün ist: Umzug und erstes echtes Senden durch den Entwickler.
