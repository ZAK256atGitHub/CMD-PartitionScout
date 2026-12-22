---

description: "Task list for Spec 038: Release für Linux"
---

# Tasks: Release für Linux

**Input**: Design documents from `/specs/038-release-linux/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (release-command.md, release-workflow.md, inventory.md), quickstart.md

**Tests**: Verlangt von FR-017 (Release-Befehl, Pre-Push-Schutz) und FR-018 (Workflow); weitere Tests nach research R14. PyInstaller und AppImage laufen nicht in `tools.check`, sondern im lokalen Probebau und im Workflow (quickstart.md 2–5).

**Organization**: Nach User Stories. US1 (Auslösen, Workflow, Veröffentlichen) und US2 (AppImage bauen) sind beide P1; der echte Lauf auf GitHub braucht US1–US3 zusammen, jede Story ist aber lokal mit ihren Tests prüfbar.

**Sprache**: Code und Kommentare englisch, Meldungen und Ausgaben deutsch (CLAUDE.md). Analyse-Log nicht betroffen (R15); Snapshots `tests/snapshots/analysis_log-*.json` bleiben unverändert.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallel möglich (andere Datei, keine offene Abhängigkeit)
- **[Story]**: US1–US4 aus spec.md

---

## Phase 1: Setup

- [X] T001 Ordner anlegen: `packaging/`, `packaging/linux/`, `packaging/licenses/`, `tools/release/` mit `__init__.py` (englischer Docstring, Verweis auf Spec 038) und `__main__.py` (wie `tools/publish/__main__.py`) (plan.md Project Structure)
- [X] T002 [P] Aktuelle Versionen ermitteln und festhalten: PyInstaller und `pyinstaller-hooks-contrib` (`pip index versions`), Python 3.14 für `ubuntu-22.04` im Manifest von `actions/python-versions` (`versions-manifest.json`), Hauptversionen von `actions/upload-artifact` und `actions/download-artifact` (GitHub-API), `appimagetool`: gibt es feste Releases mit Versionsnummer oder nur „continuous“, sonst feste Release-Datei der `type2-runtime` (R5); Ergebnis mit Datum als Nachtrag in `specs/038-release-linux/research.md` (R1, R2, R5)
- [X] T003 `packaging/requirements-build.txt` mit den in T002 ermittelten festen Versionen (`pyinstaller==…`, `pyinstaller-hooks-contrib==…`), Kopfkommentar englisch mit Zweck und Datum (R1)

---

## Phase 2: Foundational (blockiert alle Stories)

- [X] T004 Gemeinsames Modul `tools/publish/versioning.py`: Konstante `VERSION_TAG_PATTERN` (data-model.md Version.text, Tag-Muster), `VERSION_TAG_GLOB = "v[0-9]+.[0-9]+.[0-9]+"`, Funktionen `is_valid_version(text)`, `tag_for(version)`, `version_from_pyproject(text)` (mit `tomllib`, `[project] version`) (R7, R12, R13)
- [X] T005 [P] Tests `tests/test_publish_versioning.py`: gültige/ungültige Versionen („0.1.0“ und „10.20.30“ gültig; „0.1“, „0.1.0-beta“, „v0.1.0“, „“ ungültig) nach data-model.md Version.text, `tag_for`, Lesen aus einer TOML-Zeichenkette, Fehler bei fehlendem Feld

**Checkpoint**: Versionsregeln stehen; US1–US3 können beginnen.

---

## Phase 3: User Story 1 – Entwickler veröffentlicht ein Release mit einem Befehl (Priority: P1) 🎯 MVP

**Goal**: `release_erstellen` setzt und sendet den Versions-Tag geprüft; der Pre-Push-Schutz lässt nur solche Tags durch; der Workflow prüft, baut (Schritte aus US2/US3) und legt das Release nur vollständig an.

**Independent Test**: `python -m pytest -q tests/test_publish_release.py tests/test_publish_guard.py tests/test_release_workflow.py tests/test_release_tool.py` grün (Bare-Repo, ohne Netz); quickstart.md 6 im Klon.

### Tests for User Story 1

- [X] T006 [P] [US1] Tests `tests/test_publish_release.py` mit Bare-Repo nach dem Muster von `tests/publish_helpers.py` (contracts/release-command.md, data-model.md ReleasePlan): Erfolg mit `--yes` → kommentierter Tag `v<Version>` auf `master` im Bare-Repo, Tagger-Name/-Adresse aus der Einstellungsdatei und **nicht** aus `git config user.email` (Test setzt eine abweichende Adresse in der Git-Konfiguration); Abbrüche mit Exit 2 und ohne Tag: `master` ≠ `origin/master` (lokal voraus, GitHub voraus), ungültige Version (data-model.md Version.text), Tag lokal vorhanden, Tag nur auf GitHub vorhanden, Identität fehlt; Rückfrage verneint/EOF → Exit 0, kein Tag; Push scheitert (Bare-Repo nicht beschreibbar oder Hook lehnt ab) → Exit 3, lokaler Tag entfernt; nur der Tag wurde gesendet (Branches im Bare-Repo unverändert). Test muss zunächst fehlschlagen
- [X] T007 [P] [US1] Tests in `tests/test_publish_guard.py` ergänzen (data-model.md PushUpdate-Tabelle, R13): Einheitstests für `check_updates` mit Tag-Updates (neu und auf `origin/master` → erlaubt; Name `foo`, `v1.2`, `v1.2.3-rc1` → abgelehnt; `remote_sha` nicht null → abgelehnt; Löschen → abgelehnt; Commit nicht Vorfahr von `origin/master` → abgelehnt; annotierter Tag wird auf seinen Commit zurückgeführt) und echte `git push`-Tests gegen den eingerichteten Hook: `git push origin v0.1.0` (erlaubt), `git push origin test-tag`, Tag auf `develop`-Commit, `git push origin :refs/tags/v0.1.0`, `--force` auf bestehenden Tag → abgelehnt, Bare-Repo unverändert; bestehende Fälle aus Spec 034 bleiben grün
- [X] T008 [P] [US1] Tests `tests/test_release_workflow.py` nach contracts/release-workflow.md „Zusicherungen“ (Textprüfung wie `tests/test_ci_workflow.py`, YAML mit `yaml.safe_load`, falls PyYAML in der Lock-Datei verfügbar ist, sonst Text): Auslöser genau `push.tags == [VERSION_TAG_GLOB]` und `workflow_dispatch` mit optionaler Eingabe `tag`; kein `branches`, `schedule`, `pull_request`; Top-Level `permissions: contents: read`, `contents: write` nur in `veroeffentlichen`; `veroeffentlichen` hat die `if`-Bedingung gegen Probebau; Job `pruefen` enthält die Installations- und Prüfbefehle aus `.github/workflows/check.yml` wörtlich und dieselbe Python-Version; Job `bauen` hat eine Matrix mit genau einem Eintrag `runs-on: ubuntu-22.04` und ruft `python -m tools.release bauen`, `bestand_pruefen` und den Starttest mit `CMD_PS_SELBSTTEST=1` und `APPIMAGE_EXTRACT_AND_RUN=1` auf; `gh release create` mit `--draft` und `--verify-tag`; alle `uses:` beginnen mit `actions/`; kein `secrets.` (Zugang nur über `github.token`). Zusätzlich: `VERSION_TAG_GLOB` und `VERSION_TAG_PATTERN` akzeptieren/ablehnen dieselben Beispiel-Tags
- [X] T009 [P] [US1] Tests `tests/test_release_tool.py` für `version_pruefen` und `notizen` (contracts/release-workflow.md Tabelle): passender Tag → 0; Tag ≠ Version, Tag ohne `v`, ungültige Version → 1 mit deutscher Meldung; `notizen 0.1.0` enthält Version, Dateinamen `CMD-PartitionScout-0.1.0-x86_64.AppImage`, `chmod +x`, `--appimage-extract-and-run`, Mindestanforderung, deutschen und englischen Teil, Link zur README

### Implementation for User Story 1

- [X] T010 [US1] `tools/publish/release.py`: `ReleasePlan` (data-model.md ReleasePlan.version, .tag, .commit, .subject, .identity), `check_release_preconditions(repo, settings, config)` mit `fetch`, Abgleich `master`/`origin/master`, Version aus `git show master:pyproject.toml` über `versioning`, Tag lokal (`rev-parse`) und auf GitHub (`ls-remote --tags origin`), Identität über `send`-Logik (`validate_identity`); `create_tag(plan)` mit `GIT_COMMITTER_NAME/EMAIL/DATE` aus der Identität; `push_tag(repo, tag)` ohne Force, nur `refs/tags/<tag>:refs/tags/<tag>`; `delete_tag` (R12)
- [X] T011 [US1] Befehl `release_erstellen` in `tools/publish/cli.py`: Parser (`--yes`, `--config`), Hilfe in der Übersicht und im `metavar`, `run_release` nach contracts/release-command.md (Schutz auffrischen, Prüfungen, Anzeige, Rückfrage „Release v0.1.0 erstellen? [j/N]“ vor dem Anlegen, Tag, Push, Zurücknehmen bei Fehler/Strg+C, Exit-Codes 0/2/3/130), Modul-Docstring um den Befehl ergänzen
- [X] T012 [US1] Pre-Push-Schutz in `tools/publish/guard.py` erweitern (R13, data-model.md PushUpdate): Tag-Regel mit `VERSION_TAG_PATTERN`, Zurückführen auf den Commit (`<sha>^{commit}`), Vorfahr von `refs/remotes/origin/master`, Meldungen aus contracts/release-command.md; Modul-Docstring anpassen; in `tools/publish/cli.py` `run_pre_push` so ändern, dass die Erfolgsmeldung bei Tags „Tag v0.1.0 (1a2b3c4) geprüft“ lautet
- [X] T013 [US1] `tools/release/cli.py` mit Parser und den Befehlen `version_pruefen TAG` und `notizen VERSION` (Text in `tools/release/notes.py` oder als Funktion, deutsch und englisch, R10); Befehle `bauen`, `bestand_pruefen`, `qt_hinweise` als Unterbefehle anlegen, Umsetzung folgt in US2/US3
- [X] T014 [US1] Workflow `.github/workflows/release.yml` nach contracts/release-workflow.md: Auslöser (R11), `permissions`, `concurrency`; Job `pruefen` mit den Schritten aus `check.yml` plus `version_pruefen` (nur mit Tag); Job `bauen` (Matrix, `ubuntu-22.04`, `timeout-minutes: 30`, Checkout des Tags bzw. `master`, `setup-python` 3.14 mit pip-Cache auf `requirements-lock.txt` und `packaging/requirements-build.txt`, Systembibliotheken für Qt wie in `check.yml`, `python -m tools.release bauen --installieren` (mit `--probe` ohne Tag; kein eigener pip-Schritt, contracts/release-workflow.md Tabelle), `bestand_pruefen`, Starttest mit `timeout 60`, `upload-artifact` `release-<system>`); Job `veroeffentlichen` (`if` gegen Probebau, `contents: write`, `download-artifact`, `notizen`, `gh release view/delete/create --draft --verify-tag/edit --draft=false`, `GH_TOKEN: ${{ github.token }}`); englische Kommentare, Kopfkommentar mit Verweis auf Spec 038
- [X] T015 [US1] T006–T009 grün; `python -m tools.check` grün

**Checkpoint**: Auslösen und Veröffentlichen fertig und getestet; der Bau selbst folgt in US2.

---

## Phase 4: User Story 2 – Anwender lädt das AppImage herunter und startet es (Priority: P1)

**Goal**: `python -m tools.release bauen` erzeugt ein lauffähiges AppImage mit Symbol, Desktop-Eintrag und richtiger Version; der Selbsttest prüft es.

**Independent Test**: `python -m pytest -q tests/test_selbsttest.py tests/test_release_tool.py` grün; lokaler Probebau nach quickstart.md 2 (Selbsttest bestanden, Fenster startet, „Über“ zeigt 0.1.0, ≤ 200 MB).

### Tests for User Story 2

- [X] T016 [P] [US2] Tests `tests/test_selbsttest.py` (R8): mit `CMD_PS_SELBSTTEST=1` und `QT_QPA_PLATFORM=offscreen` liefert `app.main()` Exit 0 und gibt „Selbsttest bestanden: CMD PartitionScout <Version>, N Lizenzhinweise“ aus; mit per Monkeypatch erzwungener Version „unbekannt“ bzw. fehlender Lizenzdatei Exit 1 und Grund in der Ausgabe; mit `sys.frozen` und einem Test-Plugin-Ordner ohne Wayland-Anbindung Exit 1 mit Nennung der fehlenden Anbindung; ohne Variable unverändert (Fenster wird nicht beendet – nur prüfen, dass der Selbsttest-Zweig nicht läuft). Test muss zunächst fehlschlagen
- [X] T017 [P] [US2] Tests in `tests/test_release_tool.py` ergänzen für die reinen Teile von `bauen` (ohne PyInstaller): Lesen der Versionen von `PySide6_Essentials` und `shiboken6` aus `requirements-lock.txt`; Dateiname aus Version und Architektur (data-model.md Version.text, Probebau mit Zusatz `-probe`); Aufbau des AppDir aus einem erfundenen PyInstaller-Ordner (`AppRun`-Verweis, Desktop-Datei, Symbole aller Größen aus `src/cmd_partitionscout/icons/` unter `usr/share/icons/hicolor/`, `.DirIcon`); `SHA256SUMS` im Format von `sha256sum`; Prüfsummenvergleich des Downloads lehnt eine falsche Summe ab
- [X] T018 [P] [US2] Test in `tests/test_release_tool.py`: `packaging/linux/cmd-partitionscout.desktop` hat `Name=CMD PartitionScout`, `Exec=cmd-partitionscout`, `Icon=cmd-partitionscout`, `Type=Application`, `Categories=` gesetzt, und der Dateiname ohne `.desktop` ist gleich `DESKTOP_FILE_NAME` aus `src/cmd_partitionscout/app_icon.py`

### Implementation for User Story 2

- [X] T019 [US2] Selbsttest in `src/cmd_partitionscout/app.py` (ggf. Hilfsfunktion in neuem `src/cmd_partitionscout/self_test.py`): bei `CMD_PS_SELBSTTEST=1` Prüfungen nach R8 (Version ≠ „unbekannt“, `license_text` für jeden Eintrag aus `about_info.license_notices()`, Symbol nicht leer; bei `sys.frozen` zusätzlich: im Plugin-Ordner von Qt (`QLibraryInfo`) liegen unter `platforms/` die Anbindungen für xcb und Wayland), Hauptfenster aufbauen, nach dem ersten Durchlauf der Ereignisschleife beenden, Ausgabe deutsch, Exit 0/1
- [X] T020 [P] [US2] `packaging/linux/cmd-partitionscout.desktop` (Desktop-Eintrag nach T018; `Comment` deutsch, `Comment[en]` englisch; Kategorien z. B. `Utility;System;`)
- [X] T021 [US2] PyInstaller-Spec `packaging/cmd-partitionscout.spec` (R1, R7): Einstieg `cmd_partitionscout.app:main` über ein kleines Startskript, Modus onedir, Name `cmd-partitionscout`, `copy_metadata("cmd-partitionscout")`, Paketdaten `licenses/*.txt` und `icons/*`, `copy_metadata("PySide6_Essentials")` (für die Qt-Version in `bestand_pruefen`), Ausschluss nicht genutzter Qt-Module, aber **nicht** von `QtWaylandClient`, `QtDBus` und den Plattform-Plugins (`xcb`, `wayland`, `offscreen`), kein UPX; englische Kommentare
- [X] T022 [US2] `tools/release/build.py` und Befehl `bauen [--probe]` (R3, R5, R6): Bau-Umgebung nach contracts/release-workflow.md (Tabelle, `bauen`): ohne `--installieren` nur prüfen und bei Abweichung mit Hinweis abbrechen, mit `--installieren` selbst einrichten (`PySide6_Essentials`/`shiboken6` aus der Lock-Datei mit `--no-deps`, `pip install --no-deps .`, `packaging/requirements-build.txt`); lädt `appimagetool` bzw. `type2-runtime` nach T002 mit Prüfsumme nach `build/tools/`; PyInstaller nach `dist/pyinstaller/`; AppDir nach `build/appdir/`; AppImage und `SHA256SUMS` nach `dist/release/`; deutsche Fortschritts- und Fehlermeldungen
- [X] T023 [US2] Lokaler Probebau nach quickstart.md 2 in einer frischen venv (Scratchpad-Ordner): Bau mit `--installieren`, Selbsttest des AppImage, Fenster von Hand unter Wayland und unter X11 (`QT_QPA_PLATFORM=wayland` bzw. `xcb`), „Über“ mit Version 0.1.0, Größe ≤ 200 MB (SC-006); Austauschbarkeit nach FR-016: nach `./…AppImage --appimage-extract` liegen die `libQt6*.so*` als einzelne Dateien in `squashfs-root/`, und der Start über `squashfs-root/AppRun` funktioniert; Abweichungen in Spec-Datei bzw. `build.py` beheben; Ergebnis (Größe, Dauer) in `specs/038-release-linux/research.md` nachtragen
- [X] T024 [US2] T016–T018 grün; `python -m tools.check` grün

**Checkpoint**: Das AppImage lässt sich lokal bauen und starten.

---

## Phase 5: User Story 3 – Lizenzhinweise für alles Mitgelieferte (Priority: P2)

**Goal**: Bestandsliste vollständig und geprüft; im Paket zeigt der Reiter „Lizenzen“ alle mitgelieferten Bestandteile, aus dem Quelltext unverändert.

**Independent Test**: `python -m pytest -q tests/test_release_inventory.py tests/test_about_info.py tests/test_release_tool.py` grün; `python -m tools.release bestand_pruefen dist/pyinstaller/cmd-partitionscout` grün nach dem Probebau; im AppImage „Über“ → „Lizenzen“ (quickstart.md 2).

### Tests for User Story 3

- [X] T025 [P] [US3] Tests `tests/test_release_inventory.py` (contracts/inventory.md Regeln, data-model.md InventoryEntry.name, .version, .license_name, .source_url, .text_file, .files, .shown): `shown` bei jedem Eintrag gesetzt, `text_file` leer genau bei `shown: false`, `packaging/licenses/inventory.json` lädt, Namen eindeutig, jede `text_file` mit `shown: true` existiert und ist UTF-8, `source_url` beginnt mit `https://`, Platzhalter nur `{python}`/`{qt}`, Kopfwert `qt_version_of_third_party_text` gleich der Qt-Version (`PySide6_Essentials`) in `requirements-lock.txt`
- [X] T026 [P] [US3] Tests in `tests/test_release_tool.py` für `bestand_pruefen` mit erfundenem Dateibaum (data-model.md Bestandsprüfung): alle abgedeckt → 0; unbedeckte `.so` → 1 mit Liste; Qt-Version im Baum ≠ Kopfwert → 1 mit Hinweis auf `qt_hinweise`, ermittelt aus einer erfundenen `pyside6_essentials-*.dist-info/METADATA`, ersatzweise aus `libQt6Core.so.6.x.y`, keins von beiden → 1 (data-model.md Bestandsprüfung `qt_mismatch`); fehlende `libqwayland*.so` oder `libqxcb.so` → 1 (`missing_platforms`); Muster ohne Treffer → nur Hinweis
- [X] T027 [P] [US3] Tests in `tests/test_about_info.py` ergänzen (data-model.md LicenseNotice): ohne `sys.frozen` ist `license_notices()` unverändert (gleiche Namen und Reihenfolge wie vorher); mit `sys.frozen` (Monkeypatch) und einer Test-Bestandsliste unter einem Test-`bundle_licenses`-Ordner kommen die Einträge mit `shown: true` nach den festen Einträgen, Platzhalter ersetzt, `license_text()` liest aus `bundle_licenses`; `shown: false` erscheint nicht
- [X] T028 [P] [US3] Test für `qt_hinweise` in `tests/test_release_tool.py`: aus zwei kleinen erfundenen `qt_attribution.json` (einzeln und als Liste) entsteht ein Text mit Name, Lizenz, Copyright und Lizenztext je Eintrag, sortiert und ohne Doppelte

### Implementation for User Story 3

- [X] T029 [US3] `tools/release/inventory.py`: Laden und Prüfen der Liste nach data-model.md InventoryEntry.name, InventoryEntry.version, InventoryEntry.license_name, InventoryEntry.source_url, InventoryEntry.text_file, InventoryEntry.files und InventoryEntry.shown (Pflichtfelder, Platzhalter, Regel für `text_file` abhängig von `shown`); `check_folder(folder, inventory)` nach data-model.md Bestandsprüfung (`uncovered`, `qt_mismatch`, `missing_platforms`, `unused_patterns`); Befehl `bestand_pruefen` in `tools/release/cli.py` mit Ausgaben aus contracts/inventory.md
- [X] T030 [US3] Befehl `qt_hinweise QTQUELLEN` in `tools/release/` (R9): liest `qt_attribution.json` aus den entpackten Qt-Quellen (`qtbase`, `qtsvg`, `qtwayland`), schreibt `packaging/licenses/qt-third-party.txt` mit Kopfzeile zur Qt-Version
- [X] T031 [US3] `about_info.py` erweitern (R9): neues Feld nach data-model.md LicenseNotice.text_folder (Vorgabe `licenses`), Anzeige nur der Einträge mit data-model.md InventoryEntry.shown wahr, Einträge aus `bundle_licenses/inventory.json` nur bei `sys.frozen`, Platzhalter ersetzen; `license_text()` liest aus `text_folder`; Spec-Datei `packaging/cmd-partitionscout.spec` legt Liste und Texte unter `cmd_partitionscout/bundle_licenses/` ab
- [X] T032 [US3] Bestandsliste und Lizenztexte erstellen: Qt-Quellen 6.12.1 (Version aus der Lock-Datei) herunterladen (Scratchpad), `python -m tools.release qt_hinweise` ausführen; Texte für Python (PSF, samt Hinweisen der von Python gebündelten Bibliotheken), PyInstaller-Bootloader (GPL v2 mit Ausnahme), AppImage-Laufzeit samt squashfuse/libfuse, Systembibliotheken aus Ubuntu 22.04 (aus `/usr/share/doc/<paket>/copyright`, im Workflow-Probebau bzw. in einem Ubuntu-22.04-Container ermitteln) in `packaging/licenses/`; `packaging/licenses/inventory.json` mit Mustern so lange ergänzen, bis `bestand_pruefen` auf dem Probebau aus T023 grün ist; Muster für die festen Einträge (Anwendung, PySide6/Shiboken, Qt) mit `shown: false`
- [X] T033 [US3] Erneuter Probebau (quickstart.md 2): `bestand_pruefen` grün, Selbsttest meldet die höhere Zahl der Lizenzhinweise, „Über“ → „Lizenzen“ zeigt Python und die Drittbestandteile; T025–T028 grün; `python -m tools.check` grün

**Checkpoint**: US1–US3 vollständig; das Paket ist rechtlich verteilbar.

---

## Phase 6: User Story 4 – Dokumentation und Regeln (Priority: P3)

**Goal**: README, VEROEFFENTLICHEN, CLAUDE.md und OFFENE_PUNKTE beschreiben Release und Tags übereinstimmend.

**Independent Test**: Dateien lesen nach spec.md US4 Szenarien 1–4.

- [X] T034 [P] [US4] `README.md` und `README.de.md` gemeinsam: Abschnitt „Installation“ beginnt mit dem AppImage (Link `…/releases/latest`, `chmod +x`, Start, Prüfsumme, Mindestanforderung glibc 2.35/Ubuntu 22.04, ohne FUSE `--appimage-extract-and-run`, optional Einbinden ins Menü, ein Satz zur LGPL: die Qt-Bibliotheken lassen sich nach `--appimage-extract` austauschen, FR-016), danach wie bisher aus dem Quelltext (R15, US4 Szenario 1)
- [X] T035 [P] [US4] `docs/VEROEFFENTLICHEN.md`: Befehlstabelle um `release_erstellen`; neuer Abschnitt „Release“ (Version in `pyproject.toml` erhöhen, senden, Probebau optional, `release_erstellen`, Lauf ansehen, roter Lauf → beheben und neue PATCH-Version, Tags nie ändern); Aussagen „ohne Tags“/„keine Tags“ und die Beschreibung des Pre-Push-Schutzes anpassen (US4 Szenario 2)
- [X] T036 [P] [US4] `CLAUDE.md`, Abschnitt Git: „keine Tags“ ersetzen durch „Tags nur mit `python -m tools.publish release_erstellen` und nur auf ausdrücklichen Wunsch des Entwicklers; keine Tags von Hand“ (US4 Szenario 3)
- [X] T037 [P] [US4] `docs/OFFENE_PUNKTE.md`: Release-Punkt – Linux erledigt mit Spec 038 (AppImage, Datum), Windows/macOS offen (Matrix vorbereitet, `.ico`/`.icns`); Lock-Datei-Punkt – Release-Bau mit Python 3.14 auf ubuntu-22.04 (bzw. Ergebnis aus T002); neuer Punkt „Ablösung von ubuntu-22.04 durch GitHub beobachten“ (R2); beim Punkt „Wiedererkennung“ `.desktop` als erledigt vermerken (US4 Szenario 4)

---

## Phase 7: Polish & Abschluss

- [X] T038 `python -m tools.check` grün; `python -m tools.publish check` ohne Funde (FR-020); `python -m tools.mutation` für die geänderten Module in `tools/publish/` laufen lassen, falls sie zum Mutationsumfang gehören (Spec 030)
- [X] T039 Spec-Status in `specs/038-release-linux/spec.md` auf „Implemented (lokal)“ setzen; Abweichungen vom Plan in `research.md` nachtragen
- [X] T040 Nur auf ausdrücklichen Wunsch des Entwicklers: committen auf `develop`, mit `python -m tools.publish an_GitHub_senden "Add Linux release workflow"` senden, Probebau auf GitHub nach quickstart.md 3 (Workflow ohne Tag starten, AppImage aus den Artefakten in Ubuntu 22.04 prüfen)
- [X] T041 Nur auf ausdrücklichen Wunsch des Entwicklers: `python -m tools.publish release_erstellen` für `v0.1.0`; Lauf und Release nach quickstart.md 4–5 abnehmen (SC-001 bis SC-003); Ablehnungen nach quickstart.md 6 (SC-005); danach Spec-Status „Implemented“ und Vermerk in `docs/OFFENE_PUNKTE.md`

---

## Dependencies & Execution Order

- **Setup (T001–T003)** → **Foundational (T004–T005)** → US1, US2, US3 können danach beginnen.
- **US1** (T006–T015): unabhängig lokal prüfbar; der Workflow (T014) ruft Befehle aus US2/US3 auf, der Texttest T008 braucht sie aber nicht.
- **US2** (T016–T024): braucht T013 (Parser von `tools.release`); T023 braucht T019–T022.
- **US3** (T025–T033): T031 ändert die Spec-Datei aus T021; T032/T033 brauchen den Probebau aus T023.
- **US4** (T034–T037): jederzeit nach dem Plan, sinnvoll nach US3 (Zahlen, Mindestanforderung).
- **Polish** (T038–T039) nach allen Stories; **T040/T041** nur auf ausdrücklichen Wunsch, T041 nach T040.

## Parallel Example

```text
# Nach Phase 2, Tests aller Stories parallel schreiben:
T006 tests/test_publish_release.py
T007 tests/test_publish_guard.py
T008 tests/test_release_workflow.py
T016 tests/test_selbsttest.py
T025 tests/test_release_inventory.py
T027 tests/test_about_info.py

# Docs parallel:
T034 README.md/README.de.md   T035 docs/VEROEFFENTLICHEN.md   T036 CLAUDE.md   T037 docs/OFFENE_PUNKTE.md
```

## Implementation Strategy

1. **MVP lokal**: Phase 1–2, dann US1 (Tag-Weg geprüft) und US2 (AppImage lokal lauffähig).
2. **Verteilbar**: US3 (Lizenzen vollständig, `bestand_pruefen` grün).
3. **Dokumentiert**: US4, Polish.
4. **Auf GitHub** (nur auf Wunsch): Senden, Probebau ohne Release (T040), dann erstes Release `v0.1.0` (T041).
