---

description: "Task list for Spec 039: Linux-Release zusätzlich als tar.gz und für arm64"
---

# Tasks: Linux-Release zusätzlich als tar.gz und für arm64

**Input**: Design documents from `/specs/039-release-linux-targz-arm64/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (release-workflow.md, archive.md), quickstart.md

**Tests**: Verlangt von FR-013 (Workflow, Aufbau des tar.gz, Skript zum Einbinden); Umfang nach research R11. PyInstaller, AppImage und tar.gz entstehen nicht in `tools.check`, sondern im lokalen Probebau und im Workflow (quickstart.md 2–4).

**Organization**: Nach User Stories. US1 (arm64) und US2 (tar.gz) sind P1 und lassen sich lokal getrennt umsetzen und testen; US3 (Workflow) verbindet beide, US4 ist Dokumentation. Der arm64-Bau selbst lässt sich nur im Probebau auf GitHub prüfen (T024), der ein vom Entwickler ausdrücklich gewünschtes `an_GitHub_senden` voraussetzt.

**Sprache**: Code und Kommentare englisch, Meldungen und Texte für Anwender deutsch; Skript und `README.txt` deutsch und englisch (CLAUDE.md, plan.md Constitution Check). Analyse-Log nicht betroffen (R12); Snapshots `tests/snapshots/analysis_log-*.json` bleiben unverändert.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallel möglich (andere Datei, keine offene Abhängigkeit)
- **[Story]**: US1–US4 aus spec.md

---

## Phase 1: Setup

- [X] T001 Prüfsummen der aarch64-Werkzeuge gegen das Feld `digest` der GitHub-API prüfen (`appimagetool` Release 1.9.1, Datei `appimagetool-aarch64.AppImage`; `type2-runtime` Release 20251108, Datei `runtime-aarch64`) und mit Datum als Nachtrag in `specs/039-release-linux-targz-arm64/research.md` festhalten (R3); ebenso, dass `ubuntu-24.04-arm` als Runner-Name gilt (R1)

---

## Phase 2: Foundational (blockiert alle Stories)

- [X] T002 Architekturen als Daten in `tools/release/notes.py`: `Architecture` mit `machine`, `min_system_de`, `min_system_en` (data-model.md Architecture.machine, Architecture.min_system_de, Architecture.min_system_en), `ARCHITECTURES` für `x86_64` (glibc 2.35, Beispiele wie bisher) und `aarch64` (glibc 2.39, z. B. Ubuntu 24.04, Debian 13, Fedora 40 und neuer), `architecture(machine)`, die bei unbekannter Architektur `ValueError` mit deutscher Meldung auslöst (die CLI fängt `ValueError` schon ab); `appimage_name(version, arch, probe=False)` und neu `archive_name(version, arch, probe=False)` nach data-model.md Package (R9). `ARCHITECTURE`, `MIN_SYSTEM_DE`, `MIN_SYSTEM_EN` entfallen; Aufrufer anpassen
- [X] T003 [P] Tests in `tests/test_release_tool.py`: Dateinamen beider Formate je Architektur mit und ohne Probe (z. B. `CMD-PartitionScout-0.1.0-probe-aarch64.tar.gz`), `architecture("armv7l")` scheitert mit Meldung; bestehenden Test `test_appimage_name` auf die neue Signatur umstellen

**Checkpoint**: Namen und Architekturen stehen an einer Stelle; US1 und US2 können beginnen.

---

## Phase 3: User Story 1 – Anwender mit ARM-Rechner startet die Anwendung (Priority: P1) 🎯 MVP

**Goal**: `bauen` läuft auf aarch64 genauso wie auf x86_64 und erzeugt das AppImage mit den passenden Werkzeugen.

**Independent Test**: Tests in `tests/test_release_tool.py` grün; auf GitHub baut der aarch64-Eintrag ein AppImage, das den Selbsttest besteht (T024).

- [X] T004 [P] [US1] Tests in `tests/test_release_tool.py`: `build.tools_for("x86_64")` liefert die bisherigen Downloads, `tools_for("aarch64")` die aus T001 (Name enthält Version und `aarch64`, URL und Prüfsumme), unbekannte Architektur scheitert; `make_appimage` setzt `ARCH` auf die übergebene Architektur (mit einem Ersatzprogramm statt appimagetool, das seine Umgebung in eine Datei schreibt)
- [X] T005 [US1] `tools/release/build.py`: Downloads je Architektur (`TOOLS = {"x86_64": (APPIMAGETOOL, RUNTIME), "aarch64": (…)}` nach data-model.md BuildTools), `tools_for(machine)`, Architektur in `build()` aus `platform.machine()` über `notes.architecture`; `make_appimage(appdir, target, tool, runtime, arch)` mit `ARCH=arch`; Dateiname über `notes.appimage_name(version, arch, probe)`; Modul-Docstring anpassen (R3)
- [X] T006 [P] [US1] Docstring von `tools/release/elf.py`: 64-Bit little endian gilt für x86_64 und aarch64 (R10)
- [X] T007 [P] [US1] `packaging/licenses/inventory.json`: Versionsangaben „aus Ubuntu 22.04“ zu „aus Ubuntu 22.04 (x86_64) bzw. 24.04 (aarch64)“ (R8); `tests/test_release_inventory.py` und `tests/test_about_info.py` anpassen, falls sie diese Texte prüfen

**Checkpoint**: Bau-Werkzeug kann arm64; lokal unverändert lauffähig auf x86_64.

---

## Phase 4: User Story 2 – Anwender nutzt das tar.gz statt des AppImage (Priority: P1)

**Goal**: `bauen` schreibt zusätzlich das tar.gz nach contracts/archive.md; das Skript bindet die Anwendung ins Menü ein und entfernt sie wieder.

**Independent Test**: `tests/test_install_menu_entry.py` und die Archiv-Tests in `tests/test_release_tool.py` grün; lokaler Probebau nach quickstart.md 2–3.

### Tests für User Story 2

- [X] T008 [P] [US2] Neu `tests/test_install_menu_entry.py` (nur Linux, sonst `skipif`): Skript aus `packaging/linux/install-menu-entry.sh` mit Vorlage, Symbolen und einem Ersatz-Startprogramm in einen Ordner `tmp_path / "mit Leerzeichen $x"` kopieren, `sh` mit `HOME` und `XDG_DATA_HOME` in `tmp_path` und einem `PATH` ohne `update-desktop-database` aufrufen. Prüfen nach contracts/archive.md und data-model.md MenuEntry: angelegte Dateien, `Exec=`/`TryExec=` mit absolutem, korrekt maskiertem Pfad, übrige Schlüssel aus der Vorlage; zweiter Aufruf erzeugt keinen zweiten Eintrag; Aufruf aus verschobenem Ordner ersetzt `Exec`; `--remove` hinterlässt keine Datei und lässt fremde Dateien im selben Ordner stehen; Vorgabe `~/.local/share` ohne `XDG_DATA_HOME`; Meldungen deutsch bei `LANG=de_DE.UTF-8`, englisch bei `LANG=C`, `LC_ALL` hat Vorrang; Exit 0/1/2 und `--help`; fehlende Vorlage → Exit 1
- [X] T009 [P] [US2] Archiv-Tests in `tests/test_release_tool.py`: `build.make_archive` mit einem kleinen Ersatz-PyInstaller-Ordner (ausführbares Startprogramm, `_internal/` mit einer Datei und einem relativen Symlink) nach contracts/archive.md: genau ein oberster Ordner gleich dem Dateinamen ohne `.tar.gz`, `share/applications/…desktop`, alle Symbolgrößen und SVG, `install-menu-entry.sh` und Startprogramm mit 0755, `README.txt`, Symlink bleibt Symlink, `uid`/`gid` 0 und leere Namen, keine absoluten Pfade oder `..`

### Umsetzung für User Story 2

- [X] T010 [P] [US2] `packaging/linux/install-menu-entry.sh` nach contracts/archive.md und research R5 (POSIX-`sh`, `set -eu`, englische Kommentare, Meldungen deutsch/englisch, `--remove`, `--help`, Maskierung nach Desktop-Entry-Spezifikation, optionale Cache-Werkzeuge), Dateimodus 0755 im Repo (`git update-index --chmod=+x`)
- [X] T011 [P] [US2] `packaging/linux/README.txt`: kurze Anleitung deutsch und englisch (entpacken mit `tar -xzf`, starten, einbinden, entfernen, Mindestanforderung je Architektur, Lizenzen im „Über“-Fenster, Link zur README)
- [X] T012 [US2] `tools/release/build.py`: `make_archive(frozen, target, desktop, icons, script, readme)` nach contracts/archive.md mit `tarfile` (Filter für Eigentümer, Rechte übernehmen), Symbol-Ordner wie in `make_appdir` (gemeinsame Hilfsfunktion für `share/icons/hicolor`); `build()` schreibt nach dem AppImage das Archiv `notes.archive_name(version, arch, probe)` und gibt beide Größen aus; `Paths` um Skript und README ergänzen (R4)
- [X] T013 [US2] `packaging/licenses/inventory.json`: Eintrag für `install-menu-entry.sh` (`shown: false`, Lizenz des Projekts MIT, `files: ["install-menu-entry.sh"]`) nach research R7; Test in `tests/test_release_inventory.py`, dass `check_folder` einen Archiv-Ordner mit Skript ohne unbedeckte Dateien prüft

**Checkpoint**: Lokaler Probebau (quickstart.md 2–3) liefert AppImage und tar.gz; Bestandsprüfung und Selbsttest am entpackten Archiv bestehen, Menüeintrag lässt sich anlegen und entfernen.

---

## Phase 5: User Story 3 – Entwickler veröffentlicht alle vier Pakete mit demselben Befehl (Priority: P2)

**Goal**: Workflow mit zwei Architekturen, Prüfungen je Paket, eine gemeinsame `SHA256SUMS`, Release-Text für vier Pakete.

**Independent Test**: `tests/test_release_workflow.py` und `tests/test_release_tool.py` grün; Probebau auf GitHub (T024).

### Tests für User Story 3

- [X] T014 [P] [US3] `tests/test_release_workflow.py` nach contracts/release-workflow.md (Zusicherungen): genau zwei Matrix-Einträge (`x86_64`/`ubuntu-22.04`, `aarch64`/`ubuntu-24.04-arm`), `fail-fast: false`, Artefaktname mit `matrix.system` und `matrix.arch`, Entpacken des tar.gz und `bestand_pruefen` auf den entpackten Ordner, zwei Starttests mit `CMD_PS_SELBSTTEST` und `timeout 60`, `pruefsummen` im Job `veroeffentlichen` vor `gh release create`, kein `pruefsummen` in `bauen`; bestehende Tests mit „genau einem Eintrag“ umstellen
- [X] T015 [P] [US3] Tests in `tests/test_release_tool.py`: `bauen` schreibt keine `SHA256SUMS` mehr (Aufruf von `write_checksums` nicht in `build`), CLI `pruefsummen ORDNER` schreibt die Datei über alle anderen Dateien (Exit 0) und scheitert bei fehlendem oder leerem Ordner (Exit 1); `release_notes` nennt alle vier Dateinamen, beide Mindestanforderungen, `uname -m`, `tar -xzf`, `install-menu-entry.sh` und `sha256sum -c SHA256SUMS`, deutsch und englisch

### Umsetzung für User Story 3

- [X] T016 [US3] `tools/release/cli.py`: Befehl `pruefsummen ORDNER` (deutsche Hilfe, nutzt `build.write_checksums`, Meldung mit Anzahl der Dateien); Modul-Docstring ergänzen; `build()` ruft `write_checksums` nicht mehr auf (R6, data-model.md Checksums)
- [X] T017 [US3] `tools/release/notes.py`: `release_notes(version)` nach research R9 – Tabelle Datei/Architektur/Format für alle vier Pakete, Start des AppImage (mit FUSE-Hinweis wie bisher), Start und Einbinden des tar.gz, `uname -m`, Mindestanforderung je Architektur, Prüfsumme; deutsch und englisch
- [X] T018 [US3] `.github/workflows/release.yml` nach contracts/release-workflow.md: Matrix mit `arch` und `runs-on` für beide Einträge (Kommentar zu glibc 2.39 und R1), Schritte Entpacken nach `$RUNNER_TEMP`, `bestand_pruefen` auf den entpackten Ordner, Starttest des Archiv-Programms, Artefaktname `release-${{ matrix.system }}-${{ matrix.arch }}`; im Job `veroeffentlichen` `python3 -m tools.release pruefsummen dist/release` vor dem Veröffentlichen; Kopfkommentar auf Spec 039 verweisen

**Checkpoint**: `python -m tools.check` grün; Workflow bereit für den Probebau.

---

## Phase 6: User Story 4 – Dokumentation passt zum neuen Stand (Priority: P3)

**Goal**: README (beide Sprachen), `docs/VEROEFFENTLICHEN.md` und `docs/OFFENE_PUNKTE.md` beschreiben die vier Pakete.

**Independent Test**: Die Dateien lesen; Dateinamen, Mindestanforderungen und Ablauf stimmen überein (US4 Szenarien 1–2).

- [X] T019 [P] [US4] `README.md` und `README.de.md` gemeinsam: Abschnitt Linux mit Wahl der Architektur (`uname -m`), Tabelle der vier Dateien, AppImage wie bisher, tar.gz entpacken/starten/`install-menu-entry.sh`/`--remove`, Mindestanforderung je Architektur, 32-Bit nicht unterstützt, Hinweis auf doppelte Menüeinträge mit Gear Lever o. Ä., Prüfsummen (R12)
- [X] T020 [P] [US4] `docs/VEROEFFENTLICHEN.md`: ein Lauf baut vier Pakete auf zwei Runnern, Prüfsummen erst beim Veröffentlichen, bei rotem Lauf einer Architektur kein Release (Lauf neu starten oder neue Version), arm64-Befunde der Bestandsliste beheben (R8, R12)
- [X] T021 [P] [US4] `docs/OFFENE_PUNKTE.md`: erledigter Punkt für Spec 039 (tar.gz und arm64, Mindestanforderung arm64 glibc 2.39 und warum) beim Release-Punkt eintragen

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T022 `python -m tools.check` und `python -m tools.publish check` ohne Funde (FR-015); Snapshots des Analyse-Logs unverändert (`git status tests/snapshots`)
- [X] T023 Lokaler Probebau auf x86_64 nach quickstart.md 2–3 in einer frischen venv: AppImage und tar.gz, Bestandsprüfung und Selbsttest am entpackten Archiv (Pfad mit Leerzeichen), Menüeintrag einmal im echten Startmenü anlegen, starten, entfernen; Größen festhalten (SC-006); Ergebnis als Nachtrag in `specs/039-release-linux-targz-arm64/research.md`
- [ ] T024 Probebau auf GitHub nach quickstart.md 4 – **nur nach ausdrücklichem Wunsch des Entwicklers zum Senden** (`python -m tools.publish an_GitHub_senden`): beide `bauen`-Jobs grün, Laufzeit festhalten (SC-005); meldet `bestand_pruefen` auf aarch64 fehlende Bibliotheken, Einträge mit Lizenztexten aus den Copyright-Dateien der Ubuntu-24.04-Pakete in `packaging/licenses/` ergänzen (R8) und erneut senden; Befunde als Nachtrag in `research.md`
- [ ] T025 Prüfung von Hand nach quickstart.md 5 (x86_64 auf dem Entwicklungsrechner, arm64 auf einem System mit glibc ≥ 2.39, soweit verfügbar; SC-003); Ergebnis in `research.md` und, falls arm64 nicht prüfbar, als offener Punkt in `docs/OFFENE_PUNKTE.md`
- [ ] T026 Abweichungen vom Plan als Nachtrag in `research.md`; Status in `spec.md` aktualisieren. Das nächste Release (Version erhöhen, `release_erstellen`, quickstart.md 6) nur auf ausdrücklichen Wunsch des Entwicklers

---

## Dependencies & Execution Order

- **Phase 1 (T001)** → T005 (Prüfsummen der aarch64-Werkzeuge).
- **Phase 2 (T002–T003)** blockiert US1–US3 (Namen, Architekturen).
- **US1 (T004–T007)** und **US2 (T008–T013)** unabhängig voneinander; beide ändern `tools/release/build.py` (T005, T012) → nacheinander, T005 zuerst.
- **US3 (T014–T018)** nach US1 und US2 (Workflow prüft AppImage und Archiv beider Architekturen; T016 ändert `build()` nach T012).
- **US4 (T019–T021)** jederzeit nach Phase 2; Inhalte am besten nach US3 abgleichen.
- **Polish**: T022 → T023 → T024 (Senden nur auf Wunsch) → T025 → T026.

### Parallel Opportunities

- Phase 2: T003 parallel zu T002 (Test zuerst schreiben).
- US1: T004, T006, T007 parallel; T005 danach.
- US2: T008, T009, T010, T011 parallel; dann T012, T013.
- US3: T014, T015 parallel; T016–T018 nacheinander (T018 unabhängig von T016/T017 möglich).
- US4: T019, T020, T021 parallel.

## Parallel Example: User Story 2

```text
T008 tests/test_install_menu_entry.py
T009 Archiv-Tests in tests/test_release_tool.py
T010 packaging/linux/install-menu-entry.sh
T011 packaging/linux/README.txt
```

## Implementation Strategy

- **MVP**: Phase 1–3 (arm64-fähiges Bau-Werkzeug) plus US3-Matrix wäre der kleinste Gewinn für ARM-Anwender; da beide P1-Stories klein sind, werden US1 und US2 zusammen umgesetzt, bevor der Workflow (US3) und die Dokumentation (US4) folgen.
- Nach jeder Phase `python -m tools.check`.
- Der Probebau auf GitHub (T024) ist der einzige Weg, den aarch64-Bau und die Bestandsliste für arm64 zu prüfen; er braucht ein Senden, das nur der Entwickler anstößt.
