---

description: "Task list for Spec 036: App-Symbol"
---

# Tasks: App-Symbol

**Input**: Design documents from `/specs/036-app-symbol/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/app-icon.md, quickstart.md

**Tests**: Verlangt von FR-008 und den Akzeptanzszenarien (Symbol gesetzt, Fallback, „Über“-Fenster, Kopiertext unverändert).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Ordner `src/cmd_partitionscout/icons/` anlegen und den gewählten Entwurf `/tmp/claude-1000/s/138519938557/scratchpad/icon-drafts/a_scheibe.svg` als `src/cmd_partitionscout/icons/app-icon.svg` übernehmen (Titel „CMD PartitionScout“, englischer Kommentar zur Herkunft; Farben nach data-model.md Vektordatei / FR-001)
- [X] T002 `pyproject.toml`: `package-data` um `icons/*.svg` und `icons/*.png` ergänzen; `tools/app_icon.py` in die mypy-Dateiliste aufnehmen

## Phase 2: Foundational

- [X] T003 Entwicklerbefehl `tools/app_icon.py` nach contracts/app-icon.md und research R1: `render(svg_path, size) -> QImage`, `main()` schreibt `app-icon-<n>.png` für alle `ICON_SIZES` (aus `cmd_partitionscout.app_icon`), Ausgabe „geschrieben: …“ deutsch; Aufruf `python -m tools.app_icon`
- [X] T004 Modul `src/cmd_partitionscout/app_icon.py` nach contracts/app-icon.md: `ICON_SIZES`, `DESKTOP_FILE_NAME`, `icon_dir()`, `app_icon()` (research R3, leer bei fehlenden Dateien), `configure_application(app)` (research R4)
- [X] T005 PNGs erzeugen: `python -m tools.app_icon` → `src/cmd_partitionscout/icons/app-icon-<n>.png` (data-model.md Rastergröße)

---

## Phase 3: User Story 1 – Die Anwendung ist an ihrem Symbol erkennbar (P1) 🎯 MVP

**Independent Test**: `tests/test_app_icon.py` grün; App unter XFCE starten, Symbol in Titel- und Taskleiste.

- [X] T006 [US1] Tests in `tests/test_app_icon.py`: `app_icon()` enthält alle neun Größen (`availableSizes`); `configure_application` setzt `QApplication.windowIcon()` (nicht leer) und `desktopFileName() == "cmd-partitionscout"`; leeres Icon ohne Fehler, wenn `icon_dir` auf einen leeren Ordner zeigt (monkeypatch); `DESKTOP_FILE_NAME` gleich dem Skriptnamen in `pyproject.toml` `[project.scripts]`
- [X] T007 [US1] `src/cmd_partitionscout/app.py`: nach dem Anlegen der `QApplication` `configure_application(app)` aufrufen

---

## Phase 4: User Story 2 – Symbol im „Über“-Fenster (P2)

**Independent Test**: `tests/test_about_dialog.py` grün; Dialog zeigt Symbol links neben dem Namen.

- [X] T008 [US2] Tests in `tests/test_about_dialog.py`: `icon_label` sichtbar, Pixmap 64×64 (logisch), steht links von `name_label` in derselben Zeile; Kopiertext gleich `copy_text(info)` wie bisher
- [X] T009 [US2] `src/cmd_partitionscout/about_dialog.py`: `icon_label` nach research R5 (HBox mit `name_label`, 12 px Abstand, ausgeblendet bei leerem Icon)

---

## Phase 5: User Story 3 – Symbol-Dateien reproduzierbar und belegt (P2)

**Independent Test**: Gegenproben aus quickstart.md.

- [X] T010 [P] [US3] Tests in `tests/test_app_icon.py`: alle neun PNGs vorhanden, n×n, mit Alphakanal; SVG enthält nur die drei Farben (Regex auf `#[0-9A-Fa-f]{6}`); jede PNG entspricht dem Neurastern innerhalb der Toleranz aus research R2 (Meldung nennt `python -m tools.app_icon`); `package-data` in `pyproject.toml` enthält `icons/*.svg` und `icons/*.png`
- [X] T011 [P] [US3] `README.md` und `README.de.md` gemeinsam: Herkunftsvermerk im Abschnitt Lizenz (research R6)
- [X] T012 [P] [US3] `LICENSE`: Absatz zum App-Symbol (MIT, mit Claude erstellt, Pfad `src/cmd_partitionscout/icons/`; research R6)
- [X] T013 [P] [US3] `docs/OFFENE_PUNKTE.md`: beim Punkt „Wiedererkennung“ App-Symbol als erledigt vermerken (Motiv A, Spec 036, V2 wegen Copilot-Bedingungen nicht verwendet); offen bleiben laut FR-010

---

## Phase 6: Polish

- [X] T014 Gegenproben aus quickstart.md (PNG löschen, Nabenfarbe ändern → Tests rot, danach zurücksetzen)
- [X] T015 `python -m tools.check` grün
- [X] T016 Sichtprüfung (nach Phase 7, mit Motiv E2 und Klein-Fassung): App starten (X11/XFCE) und „Über“-Fenster ansehen; Bildschirmfoto des „Über“-Fensters mit `QT_QPA_PLATFORM=offscreen` zur Kontrolle
- [X] T017 Status in `specs/036-app-symbol/spec.md` auf „Implemented“; Commit auf `develop` nur nach Freigabe

## Phase 7: Motivwechsel auf E2 mit Klein-Fassung (Klärung vom 22.12.2026)

- [X] T018 `src/cmd_partitionscout/icons/app-icon.svg` durch Entwurf E2 ersetzen (`/tmp/claude-1000/s/138519938557/scratchpad/icon-drafts/e2_blau.svg`, Titel und englischer Herkunftskommentar; Farben nach FR-001)
- [X] T019 Pixel-Fassungen `src/cmd_partitionscout/icons/app-icon-16.svg`, `app-icon-22.svg`, `app-icon-24.svg` nach research R8 (Runde 2, Variante mit Partitionsgrenze; ein Rechteck je Pixellauf)
- [X] T020 `tools/app_icon.py`: `source_svg(size, source_dir)` nach contracts/app-icon.md; `write_pngs(folder, source_dir)` rastert jede Größe aus ihrer Quelle
- [X] T021 `tests/test_app_icon.py`: Farbtest für alle SVGs (Teilmenge der FR-001-Farben, große SVG nutzt alle), Quelle je Größe, Pixel-Fassungen nur volle/leere Pixel, Aktualität exakt für 16–24 px (research R2, R8)
- [X] T022 PNGs neu erzeugen: `python -m tools.app_icon`
- [X] T023 Spezifikation, Plan, research (R1, R2, R8), Vertrag, Datenmodell und Quickstart auf E2 und Klein-Fassung umstellen
- [X] T024 `LICENSE` (und `src/cmd_partitionscout/licenses/MIT.txt`) sowie `docs/OFFENE_PUNKTE.md` auf E2 mit Klein-Fassung umstellen
- [X] T025 Gegenproben aus quickstart.md (PNG löschen, Nabe schwarz, ein Pixel der 16er-Fassung ändern → rot; zurücksetzen) und `python -m tools.check` grün

## Dependencies & Execution Order

- T001 → T002 → T004 → T003 → T005 (Werkzeug nutzt `ICON_SIZES` aus dem Modul)
- US1 (T006–T007), US2 (T008–T009), US3 (T010–T013) nach T005; T011–T013 parallel
- Polish zuletzt; Analyse-Log nicht betroffen (research R7)
- Phase 7 nach T015; T016 und T017 danach

## Implementation Strategy

MVP: T001–T007 (Symbol in Fenster und Taskleiste). Danach US2 und US3; alles in einem Commit.
