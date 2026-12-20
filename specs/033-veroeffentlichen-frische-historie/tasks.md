---

description: "Task list for feature 033"
---

# Tasks: Veröffentlichen mit frischer Historie

**Input**: Design documents from `/specs/033-veroeffentlichen-frische-historie/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/publish-command.md, quickstart.md

**Tests**: Ja. Wie in den bisherigen Features gibt es automatische Tests mit pytest. Sie werden vor der jeweiligen Umsetzung geschrieben und müssen zunächst fehlschlagen. Alle Tests arbeiten mit temporären Git-Repos und eigener Git-Konfiguration, ohne Netz und ohne die echte Einstellungsdatei (SC-006, research.md R11).

**Analyse-Log (Spec 017)**: geprüft, nicht betroffen (spec.md FR-022, research.md R12). Es gibt keine Aufgabe für `src/cmd_partitionscout/analysis_log/` oder `tests/test_analysis_log.py`. T034 prüft, dass unter `src/` nichts geändert wurde.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: kann parallel laufen (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1, US2, US3)

## Phase 1: Setup

**Purpose**: Paket, Prüfwerkzeuge und Testhilfen anlegen (plan.md „Project Structure“).

- [X] T001 Paket `tools/publish/` anlegen:
  - `__init__.py` mit Docstring (Zweck, Verweis auf Spec 033)
  - `__main__.py`, das `cli.main()` aufruft und dessen Rückgabe an `sys.exit` weitergibt
  - Gerüst `tools/publish/cli.py` mit `main(argv: list[str] | None = None) -> int` und den Unterbefehlen `check` und `build` laut contracts/publish-command.md, vorerst mit Exit 2 „noch nicht umgesetzt“
- [X] T002 [P] In `pyproject.toml` unter `[tool.mypy]` den Eintrag `"tools/publish"` zu `files` hinzufügen; prüfen, dass `ruff check .` und `mypy` das neue Paket ohne Fund prüfen
- [X] T003 [P] Testhilfe `tests/publish_helpers.py`:
  - `make_repo(tmp_path, files: dict[str, bytes | tuple[str, bytes]], branch="master") -> Path` legt ein Git-Repo mit einem Commit an; Modus `100755` über das Tupel
  - Fixture `git_env` (per `monkeypatch`): `GIT_CONFIG_GLOBAL` zeigt auf eine Datei in `tmp_path` mit einer festen Test-Identität, dazu `GIT_CONFIG_NOSYSTEM=1`
  - `xz_bytes(data: bytes) -> bytes`
  - Fixture `publish_settings`: Test-Einstellungsdatei in `tmp_path` mit Test-Identität (erfundene No-Reply-Adresse) und einem erfundenen Suchbegriff, über `CMD_PS_PUBLISH_CONFIG` eingebunden; alle Tests von `build` verwenden sie, damit FR-016a erfüllt ist
  - `snapshot_repo(path) -> tuple` mit HEAD, Branches, Tags, Stash, `git status --porcelain`, Inhalt von `.git/config` und mtime von `.git/index`, für den Vergleich vorher/nachher (SC-005)

**Checkpoint**: `python -m tools.publish --help` zeigt beide Unterbefehle, `python -m tools.check` ist grün.

## Phase 2: Foundational (Voraussetzung für alle Stories)

**Purpose**: lesender Zugriff auf das Projekt, Ausnahmeliste und Einstellungsdatei. Alle drei Stories brauchen das.

### Tests

- [X] T004 [P] Tests in `tests/test_publish_build.py` (Abschnitt `source`):
  - `read_source(repo)` liefert für jede Datei von `HEAD` eine `SourceFile` mit Pfad, Modus, Blob-Hash und Inhalt (data-model.md `SourceFile.path`, `SourceFile.mode`, `SourceFile.blob`, `SourceFile.data`), auch für Pfade mit Leerzeichen und Umlauten, für `100755` und für einen Symlink (`120000`, Inhalt = Linkziel; unter Windows per `skipif` ausgelassen)
  - ein Submodul (`160000`) ergibt einen Bedienfehler
  - `current_branch` und `dirty_paths`: geändert, gestaged und ungetrackt zählen, ignoriert nicht
  - nach allen Aufrufen ist `snapshot_repo` unverändert (FR-005)
- [X] T005 [P] Tests in `tests/test_publish_rules.py` (Abschnitt Ausnahmen):
  - `apply_exclusions(files)` lässt Dateien unter `.claude/skills/projekt-sicherung/` weg und liefert sie mit Begründung zurück
  - ein Eintrag mit `/` am Ende trifft einen Ordner, ohne `/` genau eine Datei (data-model.md `Exclusion.path`)
  - ein Eintrag ohne Treffer erscheint als veraltet
  - `EXCLUSIONS` ist die einzige Ausnahmeliste, und jeder Eintrag hat eine nicht leere Begründung (FR-003, data-model.md `Exclusion.reason`)
- [X] T006 [P] Tests in `tests/test_publish_settings.py`:
  - `settings_from_dict` mit allen Abschnitten (data-model.md `Settings.identity`, `Settings.terms`, `Settings.allow`); fehlende Abschnitte ergeben `identity=None`, `terms=()`, `allow=()`
  - unbekannte Schlüssel und falsche Typen ergeben einen Bedienfehler mit Schlüsselnamen
  - `[[allow]]` ohne `files` oder mit leerer Liste ist ein Fehler, `files = ["*"]` heißt überall (data-model.md `AllowEntry.files`)
  - Auswahl der Datei: `--config` vor `CMD_PS_PUBLISH_CONFIG` vor `~/.config/cmd-partitionscout/publish.toml` (research.md R7); eine fehlende Datei ergibt `Settings(source=None)`
  - Tests, die `load_settings` und damit `tomllib` brauchen, per `skipif(sys.version_info < (3, 11))`; `settings_from_dict` wird auch unter Python 3.10 getestet
  - `parse_identity("Name <Adresse>")` und die Prüfung laut research.md R8 (data-model.md `Identity.name`, `Identity.email`): No-Reply-Adressen mit und ohne Nummer sind gültig; „Your Name“, `you@example.com`, ein leerer Name und andere Adressen sind ungültig

### Umsetzung

- [X] T007 [P] `tools/publish/source.py` (research.md R1, R2):
  - `GitError` und `run_git(repo, *args, input=None) -> bytes`, ohne Shell, Fehler mit stderr
  - `current_branch`, `head_commit`, `dirty_paths` über `git --no-optional-locks status --porcelain=v1 -z --untracked-files=normal`
  - `read_source(repo) -> list[SourceFile]` über `ls-tree -r -z --full-tree HEAD` und einen einzigen `cat-file --batch`
  - Submodul → Bedienfehler (data-model.md `SourceFile.mode`)
- [X] T008 [P] `tools/publish/rules.py`, Teil Ausnahmen: Dataclass `Exclusion`, Liste `EXCLUSIONS` mit `.claude/skills/projekt-sicherung/` und englischer Begründung, `apply_exclusions(files) -> (kept, skipped, stale)` (FR-003, data-model.md `Exclusion.path`, `Exclusion.reason`)
- [X] T009 [P] `tools/publish/settings.py` (research.md R7, R8; data-model.md `Settings.*`, `Identity.*`, `AllowEntry.*`):
  - Dataclasses `Identity`, `AllowEntry`, `Settings`
  - `settings_from_dict(data, source)` ohne `tomllib`
  - `config_path(arg, env)`
  - `load_settings(path)` mit `tomllib`; unter Python 3.10 Bedienfehler mit Grund
  - `parse_identity`, `validate_identity`

**Checkpoint**: T004–T006 grün; das Projekt bleibt bei allen Aufrufen unverändert.

## Phase 3: User Story 1 – Veröffentlichungsfertiges Repo mit einem Commit erzeugen (P1) 🎯 MVP

**Goal**: `build ZIELORDNER --author …` erzeugt ein neues Repo mit genau einem Commit auf `master`:
- alle Dateien von `HEAD` außer den Ausnahmen, byte-gleich
- Zeit in UTC, kein Remote, kein Tag
- Projekt unverändert
- Zusammenfassung laut Contract

**Independent Test**: In einem Test-Repo mit Unterordnern, einer ausführbaren Datei, einer ignorierten und einer Datei unter `.claude/skills/projekt-sicherung/` `build` aufrufen. Danach gilt im Ziel:
- `rev-list --count HEAD` = 1
- `ls-tree` gleich dem Ausgangscommit ohne Ausnahmen (Pfad, Modus, Blob)
- kein Remote, kein Tag, Datum `+0000`, Arbeitsbaum sauber

Im Projekt ist `snapshot_repo` gleich geblieben.

### Tests für User Story 1

- [X] T010 [P] [US1] Tests in `tests/test_publish_build.py` (Abschnitt `build_repo`):
  - ein Commit ohne Vorgänger auf `refs/heads/master`, und `HEAD` zeigt darauf (FR-001)
  - Pfade, Modi und Blob-Hashes gleich den behaltenen `SourceFile` (FR-002, SC-002), auch für einen Symlink (`120000`, unter Windows per `skipif` ausgelassen)
  - alle Tests nutzen das Fixture `publish_settings` aus T003
  - ungetrackte und ignorierte Dateien fehlen
  - keine Remotes, keine Tags, keine weiteren Branches (FR-001, FR-004)
  - Autor und Committer gleich der Identität, Zeitzone `+0000` (research.md R3)
  - Name und Adresse der Identität sowie `core.autocrlf=false` stehen nur in `.git/config` des Ziels (FR-015, research.md R2)
  - Commit-Nachricht „Initial public release“ bzw. aus `--message`, ohne Hash des Ausgangscommits (FR-006)
  - Arbeitsbaum des Ziels sauber und gleich dem Commit
  - Projekt unverändert (SC-005)
- [X] T011 [US1] Tests in `tests/test_publish_build.py` (Abschnitt Aufräumen):
  - Fehler in `fast-import` (per `monkeypatch` erzwungen) und `KeyboardInterrupt` nach dem Anlegen: Ein selbst angelegter Zielordner ist danach weg, ein vorher leerer wieder leer (FR-018)
  - schreibgeschützte Dateien unter `.git/objects` werden mit entfernt (research.md R10)
- [X] T012 [P] [US1] Tests in `tests/test_publish_cli.py` (Abschnitt `build` Erfolg):
  - mit Fixture `publish_settings` aus T003: Exit 0
  - die Zusammenfassung auf stdout enthält Zielordner, Anzahl und Größe der Dateien, ausgelassene Dateien mit Begründung, Commit-Hash, Identität, Zeit, Ausgangsstand und die nächsten Schritte von Hand mit der Repo-Adresse (FR-019, contracts/publish-command.md)
  - eine veraltete Ausnahme erscheint als Zeile „Hinweis: …“
  - `python -m tools.publish --help` läuft als Unterprozess

### Umsetzung für User Story 1

- [X] T013 [US1] `tools/publish/build.py`, Funktion `build_repo(target, files, identity, message, now) -> str` (research.md R1–R3; data-model.md `SourceFile.mode`, `Identity.name`, `Identity.email`):
  - `git init --template=`, lokale Einstellungen
  - ein Datenstrom an `git fast-import`: `commit refs/heads/master`, `author`/`committer` mit Zeit in UTC, `M <mode> inline <path>` mit `data`
  - `git symbolic-ref HEAD refs/heads/master`, `git reset --hard`
  - Gegenprüfung: `ls-tree -r -z` gegen die erwarteten Pfade, Modi und Blobs (SC-002) und `rev-list --count` = 1
- [X] T014 [US1] `tools/publish/build.py`: Aufräumen laut research.md R10. `prepare_target(target) -> created: bool` und `cleanup_target(target, created)` mit `rmtree`-Handler für schreibgeschützte Dateien; `build_repo` läuft in `try`/`except BaseException`
- [X] T015 [US1] `tools/publish/cli.py`: Unterbefehl `build` mit `ZIELORDNER`, `--author`, `--message` und `--config` (contracts/publish-command.md):
  - Quelle lesen, Ausnahmen anwenden
  - Identität aus dem Argument oder den Einstellungen
  - `build_repo` aufrufen und die Zusammenfassung ausgeben
  - Exit-Codes laut research.md R9, Strg+C → 130

**Checkpoint**: US1 ist für sich nutzbar. Die Prüfung auf private Daten kommt in US2 dazu, die Schutzprüfungen in US3.

## Phase 4: User Story 2 – Keine privaten Daten veröffentlichen (P1)

**Goal**: `check` und `build` durchsuchen alle zu veröffentlichenden Dateien samt Pfaden und entpackten xz-Inhalten nach den sechs Fundarten aus research.md R5:
- Funde werden vollständig gemeldet, mit Stelle und, wo nötig, unkenntlich gemacht
- die Erlaubnisliste gilt je Wert und Datei
- bei Funden entsteht kein Repo

**Independent Test**: Test-Repo mit je einem Beispiel jeder Fundart, in einer Textdatei, einem Pfad und einem xz-Abbild. `check` meldet alle Funde mit Exit 1, `build` legt nichts an. Mit passenden Freigaben, bzw. ohne die Beispiele, liefern beide Exit 0.

### Tests für User Story 2

- [X] T016 [P] [US2] Tests in `tests/test_publish_rules.py` (Abschnitt Fundarten), je Fundart mindestens ein Treffer und ein Nicht-Treffer (SC-003, data-model.md `Finding.kind`):
  - `home-pfad`: `/home/<u>/`, `/Users/<u>`, `C:\Users\<u>`, `c:/users/<u>`; der Benutzername wird als Parameter übergeben, `/home/` allein ist kein Fund
  - `benutzername`: nur als ganzes Wort, ohne Unterscheidung von Groß- und Kleinschreibung
  - `email`: `noreply@anthropic.com`, `…@users.noreply.github.com` und `example.com/.org/.net` sind erlaubt
  - `schluessel`: PEM-Block, `ghp_…`, `github_pat_…`, `AKIA…`, `sk-ant-…`, `xoxb-…`
  - `suchbegriff`: als UTF-8 und als Latin-1, ohne Unterscheidung von Groß- und Kleinschreibung
- [X] T017 [US2] Tests in `tests/test_publish_rules.py` (Abschnitt `scan`):
  - eine Textdatei meldet die Zeile, eine Binärdatei den Byte-Offset, ein xz-Inhalt den Offset im entpackten Inhalt mit `packed=True`, ein Pfad `InPath` (data-model.md `Finding.where`, `Finding.packed`)
  - ein beschädigtes xz ergibt `nicht-pruefbar` und lässt sich nicht freigeben (FR-012)
  - `shown` zeigt bei `schluessel` nur die ersten 4 Zeichen, bei `suchbegriff` nur „Suchbegriff Nr. n“; der Suchbegriff steht nirgends in der Ausgabe (FR-009, data-model.md `Finding.shown`)
  - alle Funde werden gesammelt und nach Pfad und Stelle sortiert (FR-010)
- [X] T018 [US2] Tests in `tests/test_publish_rules.py` (Abschnitt Erlaubnisliste; FR-011, Klärung 2):
  - ein Eintrag gibt den Wert nur in seinen Dateien frei, in einer anderen Datei bleibt der Fund
  - `files = ["*"]` gilt überall
  - der Vergleich unterscheidet nicht zwischen Groß- und Kleinschreibung (data-model.md `AllowEntry.value`, `AllowEntry.files`)
  - persönliche und allgemeine Einträge wirken gleich
  - ein Eintrag ohne Wirkung erscheint in `ScanReport.stale_allow`
  - `ScanReport.allowed` zählt die Freigaben
- [X] T019 [P] [US2] Tests in `tests/test_publish_cli.py` (Abschnitt `check`/Funde):
  - `check` ohne Fund: Exit 0; mit Funden: Exit 1, alle Funde auf stderr im Format laut contracts/publish-command.md
  - `check` auf schmutzigem Arbeitsbaum prüft `HEAD` und gibt einen Hinweis aus
  - ohne Suchbegriffe läuft `check` mit deutlichem Hinweis (FR-013, FR-016a)
  - `build` mit Fund: Exit 1, Zielordner nicht angelegt bzw. weiter leer, Projekt unverändert (US2 Szenario 6)

### Umsetzung für User Story 2

- [X] T020 [US2] `tools/publish/rules.py`, Teil Muster:
  - kompilierte Byte-Muster je Fundart: `home_patterns(user)`, `KEY_PATTERNS`, `ALLOWED_EMAIL` (research.md R5)
  - allgemeine Erlaubnisliste `ALLOW` mit englischen Begründungen, darunter die Adresse des VICE-Autors nur für `docs/VICE_HAENGER_CMD_HD.md` (research.md R5, R6; data-model.md `AllowEntry.files`, `AllowEntry.personal`)
  - `mask(kind, value, term_index)` (data-model.md `Finding.shown`), je Wert von data-model.md `Finding.kind`
- [X] T021 [US2] `tools/publish/scan.py` (FR-007–FR-012; data-model.md `Finding.path`, `Finding.where`, `Finding.kind`, `Finding.value`, `Finding.shown`, `Finding.packed`, `ScanReport.findings`, `ScanReport.allowed`, `ScanReport.stale_allow`, `ScanReport.files`, `ScanReport.terms_checked`):
  - Dataclasses `Finding`, `Line`, `Offset`, `InPath`, `ScanReport`
  - `scan(files, user, terms, allow) -> ScanReport`: durchsucht Pfad, Inhalt und bei `*.xz` den entpackten Inhalt (`lzma`); Text oder binär nach NUL-Byte, Zeilennummer aus dem Offset
  - Freigaben anwenden, veraltete Einträge sammeln
- [X] T022 [US2] `tools/publish/cli.py`:
  - Unterbefehl `check`: Quelle lesen, Ausnahmen anwenden, den Benutzernamen über `getpass.getuser()` und `Path.home().name` ermitteln, `scan` aufrufen, Ausgabe und Exit-Code
  - in `build` die Prüfung vor `prepare_target` einbauen: bei Funden Exit 1, nichts angelegt
  - die Prüfzeile in die Zusammenfassung von `build` aufnehmen (contracts/publish-command.md)

**Checkpoint**: US1 und US2 zusammen erfüllen den Kern der Spec.

## Phase 5: User Story 3 – Fehlbedienung früh abfangen (P2)

**Goal**: `build` bricht vor dem Anlegen mit Exit 2 und deutscher Meldung ab. Die Gründe werden in dieser Reihenfolge geprüft (contracts/publish-command.md):
1. kein Git-Repo
2. Branch nicht `master`
3. schmutziger Arbeitsbaum
4. keine Suchbegriffe
5. Identität fehlt oder ist ungültig
6. Zielordner ungeeignet
7. Submodul

**Independent Test**: Jede Fehlbedienung einzeln in einem Test-Repo auslösen. Jedes Mal kommt Exit 2 mit Meldung samt Grund, der Zielordner bleibt unangelegt und das Projekt unverändert.

### Tests für User Story 3

- [X] T023 [P] [US3] Tests in `tests/test_publish_cli.py` (Abschnitt Voraussetzungen), je Fall Exit 2, Meldung mit Grund, nichts angelegt und Projekt unverändert:
  - Branch `develop`
  - geänderte, gestagte und ungetrackte Datei, mit Nennung der Dateien (FR-014)
  - Einstellungsdatei fehlt bzw. `terms = []`, mit Angabe, wo die Datei liegen muss (FR-016a, US3 Szenario 7)
  - Identität fehlt, obwohl die globale Test-Konfiguration eine Identität enthält (FR-015)
  - „Your Name <you@example.com>“ bzw. eine Adresse, die keine No-Reply-Adresse ist (FR-016)
  - Zielordner im Projekt, nicht leer bzw. eine Datei (FR-017)
  - Submodul im Ausgangscommit
  - kein Git-Repo bzw. `git` nicht im Suchpfad (`PATH` leer)
- [X] T024 [P] [US3] Test in `tests/test_publish_cli.py`: `--author` geht vor `[identity]` der Einstellungsdatei; die Identität erscheint nur in `.git/config` des Ziels, nicht im Projekt und nicht in der globalen Test-Konfiguration (FR-015)

### Umsetzung für User Story 3

- [X] T025 [US3] `tools/publish/cli.py`: `check_preconditions(project, target, settings, author) -> Identity`. Die Prüfungen laufen in der Reihenfolge aus contracts/publish-command.md, jede mit eigener deutscher Meldung (`UsageError` → Exit 2). Aufruf in `build` vor dem Lesen der Quelle (FR-014–FR-017; data-model.md `Settings.terms`, `Identity.email`)
- [X] T026 [US3] `tools/publish/build.py`: `check_target(target, project)`. Der Zielordner muss nach `resolve()` außerhalb des Projekts liegen und darf nicht existieren oder muss ein leerer Ordner sein (FR-017)

**Checkpoint**: Alle drei Stories erfüllt.

## Phase 6: Polish & Cross-Cutting

- [X] T027 [P] Test in `tests/test_publish_rules.py`: Das Paket `tools/publish/` importiert nur die Standardbibliothek und nichts aus `src/` oder `tools/vice_testdata/`, nach dem Muster von `test_tool_needs_only_the_standard_library` (FR-020)
- [X] T028 [P] Test in `tests/test_publish_rules.py`: Der echte Projektstand (`HEAD`) ohne Ausnahmen ergibt mit den allgemeinen Regeln, dem tatsächlichen Benutzernamen und ohne persönliche Suchbegriffe 0 Funde, ohne Entpacken der `.xz`-Dateien (research.md R11, SC-004). Bei einem Fund nennt der Test die Stelle
- [X] T029 [P] Test in `tests/test_publish_build.py`: Laufzeit von `scan` über alle Dateien von `HEAD` samt Entpacken messen und den Wert in research.md R4 ergänzen (SC-001). Ohne `CMD_PS_SLOW=1` ist der Test mit `@pytest.mark.skipif` abgeschaltet
- [X] T030 [P] `docs/VEROEFFENTLICHEN.md` (deutsch):
  - Zweck
  - Einstellungsdatei mit Muster (ohne echte Werte); E-Mail-Adressen gehören nicht hinein, die allgemeine E-Mail-Prüfung meldet jede nicht erlaubte Adresse
  - `check`, `build`, Exit-Codes
  - die Schritte von Hand bis zum Push: GitHub-Repo leer anlegen, „Collaborators only“, `git remote add`, `git push`
  - Hinweis auf UTC und die Ausnahmeliste
- [X] T031 [P] `README.md` und `README.de.md` gemeinsam: im Abschnitt Entwicklung bzw. Development je einen Satz zu `python -m tools.publish` mit Verweis auf `docs/VEROEFFENTLICHEN.md`
- [X] T032 `docs/OFFENE_PUNKTE.md`: Den Punkt „Mit frischer Historie veröffentlichen“ fortschreiben (Werkzeug aus Spec 033 vorhanden, Aufruf, Erlaubnisliste). Abgehakt wird er erst nach der echten Veröffentlichung
- [X] T033 `python -m tools.check` ausführen: ruff, mypy und pytest grün; die Laufzeit der Testsuite mit den bisherigen 63 s vergleichen (plan.md „Performance Goals“: höchstens etwa 5 s mehr)
- [X] T034 Prüfen, dass unter `src/`, `tests/test_analysis_log.py` und `tests/snapshots/` nichts geändert wurde (`git diff --stat`), Analyse-Log nicht betroffen (FR-022)
- [X] T035 Quickstart Schritt 3 am echten Projekt: `python -m tools.publish check` ohne persönliche Einstellungsdatei ausführen (Hinweis erwartet), Funde und Laufzeit festhalten; der Entwickler entscheidet über die Adresse des VICE-Autors. `build` am echten Projekt und den Push führt der Entwickler selbst aus (quickstart.md Schritt 4–6)
- [X] T036 Status in `specs/033-veroeffentlichen-frische-historie/spec.md` auf „Implemented“ setzen

## Dependencies & Execution Order

- **Phase 1** → **Phase 2** → Stories.
- **US1** (Phase 3) braucht `source.py`, `rules.py` (Ausnahmen) und `settings.py` (Identität).
- **US2** (Phase 4) braucht Phase 2. Die Tests T016–T018 und die Umsetzung T020–T021 gehen unabhängig von US1. T022 baut die Prüfung in `build` ein und braucht T015.
- **US3** (Phase 5) braucht T015 und T022, weil die Voraussetzungen vor Prüfung und Bau laufen.
- **Polish** nach allen Stories. T028 braucht T020–T021.

Innerhalb jeder Story kommen die Tests zuerst; sie müssen zunächst fehlschlagen.

## Parallel Example

```text
# Phase 2 – three modules, three test files:
T004 tests (source)      | T005 tests (exclusions)   | T006 tests (settings)
T007 source.py           | T008 rules.py exclusions  | T009 settings.py

# US2 – tests in parallel:
T016–T018 (one file, in order) | T019 CLI check
```

## Implementation Strategy

1. **MVP = Phase 1–3 (US1)**: Das Repo lässt sich erzeugen und gegenprüfen. Ohne US2 darf das Ergebnis aber noch nicht gepusht werden.
2. **US2** direkt danach. Erst damit ist das Werkzeug für die echte Veröffentlichung brauchbar.
3. **US3** schließt die typischen Fehlbedienungen.
4. **Polish**: Doku, Test am echten Repo, Gesamtprüfung. Der echte `build` und der Push bleiben beim Entwickler (CLAUDE.md: niemals pushen).
