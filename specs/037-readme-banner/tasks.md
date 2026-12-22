---

description: "Task list for Spec 037: README-Banner und Vorschaubild"
---

# Tasks: README-Banner und Vorschaubild

**Input**: Design documents from `/specs/037-readme-banner/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/banner.md, quickstart.md

**Tests**: Verlangt von FR-008 und FR-009 (Vorhandensein, Maße, Dateigröße, Einbindung, Abbrüche).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 `pyproject.toml`: `tools/banner.py` und `tools/banner_font.py` in die mypy-Dateiliste aufnehmen

## Phase 2: Foundational

- [X] T002 Pixelschrift `tools/banner_font.py` nach contracts/banner.md und research R2: `GLYPHS` (Glyphen aus dem Entwurf `/tmp/claude-1000/s/138519938557/scratchpad/banner/font.py`, data-model.md Glyphe), `ADVANCE = 6`, `cells(text)` mit `ValueError` bei fehlendem Zeichen, `text_width(text)`
- [X] T003 Werkzeug `tools/banner.py` nach contracts/banner.md und research R1, R3, R4: `BANNERS` (data-model.md Bild), `render(width, height, slogan, layout)`, Schriftprüfung „Noto Sans“ mit Abbruch, Partitionsfarben aus `PARTITION_TYPE_COLORS`, `main()` schreibt nach `docs/images/` mit Ausgabe „geschrieben: …“; Vorlage `/tmp/claude-1000/s/138519938557/scratchpad/banner/draw2.py`
- [X] T004 Bilder erzeugen: `python -m tools.banner` → `docs/images/banner-en.png`, `banner-de.png`, `social-preview.png`

---

## Phase 3: User Story 1 – Banner oben in der README (P1) 🎯 MVP

**Independent Test**: Markdown-Vorschau beider README; Einbindungstest grün.

- [X] T005 [US1] Tests in `tests/test_banner.py`: erste nicht leere Zeile von `README.md` bzw. `README.de.md` ist die Bildeinbindung aus research R5
- [X] T006 [US1] `README.md` und `README.de.md` gemeinsam: Banner als erste Zeile nach research R5, Überschrift und Sprachumschaltung bleiben darunter

---

## Phase 4: User Story 2 – Vorschaubild (P2)

**Independent Test**: Datei 1280×640, < 1 MB.

- [X] T007 [US2] Tests in `tests/test_banner.py`: `social-preview.png` hat 1280×640 und ist kleiner als 1 MB

---

## Phase 5: User Story 3 – Bilder reproduzierbar und belegt (P2)

**Independent Test**: Gegenproben aus quickstart.md.

- [X] T008 [US3] Tests in `tests/test_banner.py`: alle Dateien aus `BANNERS` vorhanden, Maße wie in `BANNERS`, Alphakanal mit durchsichtiger Ecke (Meldung nennt `python -m tools.banner`); `cells` deckt „CMD PartitionScout“ ab und nennt ein fehlendes Zeichen; `main()` bricht bei nicht vorhandener Schrift mit Exit-Code 1 ab, ohne Dateien zu schreiben (monkeypatch auf Schriftname und Zielordner)
- [X] T009 [P] [US3] `README.md` und `README.de.md`: Herkunftsvermerk im Lizenzabschnitt um Banner und Vorschaubild erweitern (research R7)
- [X] T010 [P] [US3] `LICENSE` und `src/cmd_partitionscout/licenses/MIT.txt` gleich: Absatz zum App-Symbol um Banner und Vorschaubild erweitern (research R7)
- [X] T011 [P] [US3] `docs/OFFENE_PUNKTE.md`: bei „Wiedererkennung“ Banner und Vorschaubild als erledigt vermerken (Spec 037, Vorschaubild von Hand hochladen), Logo im „Über“-Fenster mit Spec 036 erledigt; offen bleiben laut FR-011

---

## Phase 6: Polish

- [X] T012 Gegenproben aus quickstart.md (Bild löschen, README-Zeile entfernen, falsche Schrift → rot bzw. Abbruch; danach zurücksetzen)
- [X] T013 `python -m tools.check` grün
- [X] T014 Sichtprüfung durch den Entwickler: erzeugte Bilder gegen den Entwurf, README-Vorschau
- [X] T015 Status in `specs/037-readme-banner/spec.md` auf „Implemented“; Commit auf `develop` nur nach Freigabe

## Dependencies & Execution Order

- T001 → T002 → T003 → T004
- US1 (T005–T006), US2 (T007), US3 (T008–T011) nach T004; T009–T011 parallel
- Polish zuletzt; Analyse-Log nicht betroffen (research R8)

## Parallel Example

```text
T009 README-Vermerk | T010 LICENSE | T011 OFFENE_PUNKTE
```

## Implementation Strategy

MVP: T001–T006 (Banner in beiden README). Danach Vorschaubild-Test und Belege; alles in einem Commit.
