# Implementation Plan: README-Banner und Vorschaubild

**Branch**: `nicht erstellt` (Arbeit auf `develop`) | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/037-readme-banner/spec.md`

## Summary

Ein neuer Entwicklerbefehl `python -m tools.banner` zeichnet mit Qt (`QPainter`, `QSvgRenderer`) drei Bilder nach dem gewählten Entwurf: `docs/images/banner-en.png` und `banner-de.png` (1280×320) sowie `docs/images/social-preview.png` (1280×640). Die Wortmarke kommt aus einer eigenen Pixelschrift (`tools/banner_font.py`), der Slogan aus Noto Sans, der Partitionsbalken aus den Farben der App (`PARTITION_TYPE_COLORS`), das Symbol aus `app-icon.svg` (R1–R4). Beide README binden ihr Banner als erste Zeile ein (R5). Ein Test prüft Vorhandensein, Maße, Dateigröße, Einbindung und die Abbrüche bei fehlender Schrift oder fehlendem Zeichen (R6). README, LICENSE und OFFENE_PUNKTE bekommen Vermerk bzw. Stand (R7).

## Technical Context

**Language/Version**: Python ≥ 3.10, mypy für 3.10.

**Primary Dependencies**: PySide6 (vorhanden): `QtGui` (`QPainter`, `QImage`, Verläufe, `QFontDatabase`), `QtSvg` (`QSvgRenderer`, in `PySide6-Essentials`). Keine neue Abhängigkeit.

**Storage**: Bilder als eingecheckte PNG unter `docs/images/` (neben `main-window.png`); keine Paketdaten, die App ändert sich nicht.

**Testing**: pytest mit `QT_QPA_PLATFORM=offscreen`; neues `tests/test_banner.py`. Kein Pixelvergleich (Schriftglättung je Rechner, Spec-Annahme).

**Target Platform**: Entwicklerrechner (Linux); die Bilder selbst sind plattformunabhängig. Der CI-Lauf rendert keine Bilder.

**Project Type**: Entwicklerwerkzeug und Dokumentation einer bestehenden Desktop-Anwendung.

**Performance Goals**: alle drei Bilder ≤ 10 s (SC-002, erwartet < 1 s).

**Constraints**: Wortmarke nur aus der eigenen Pixelschrift (FR-002); Slogan-Schrift muss installiert sein, sonst Abbruch (FR-009); Vorschaubild < 1 MB (FR-005); README gemeinsam ändern.

**Scale/Scope**: 3 PNG (~0,5 MB zusammen), Werkzeug ~150 Zeilen, Schrift ~40 Zeilen, ~10 Tests.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist nicht ausgefüllt; maßgeblich sind die Regeln aus `CLAUDE.md`:

| Regel (CLAUDE.md) | Status |
|---|---|
| Neues Feature mit komplettem Spec-Kit-Durchlauf | ✅ Entwürfe mit Klärung per Dialog, Specify, Plan, danach Tasks/Implement |
| Kommentare/Namen englisch, Ausgaben deutsch | ✅ Werkzeug-Ausgaben und Fehlermeldungen deutsch wie `tools.app_icon` |
| README.md/README.de.md gemeinsam | ✅ Banner und Herkunftsvermerk in beiden |
| Analyse-Log mitziehen | ✅ nicht betroffen (R8) |
| Offene Punkte pflegen | ✅ „Wiedererkennung“ fortschreiben |
| Git: Commit nur auf Wunsch, Senden nur über `an_GitHub_senden` | ✅ |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/037-readme-banner/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── banner.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
tools/banner_font.py          # new: own 5x7 pixel font, glyphs(text), text_width(text)
tools/banner.py               # new: python -m tools.banner (draw banners and social preview)
tests/test_banner.py          # new: files, sizes, file size, README embedding, font checks
docs/images/banner-en.png     # new, generated
docs/images/banner-de.png     # new, generated
docs/images/social-preview.png  # new, generated
README.md / README.de.md      # banner as first line; origin note extended
LICENSE, src/cmd_partitionscout/licenses/MIT.txt  # origin note extended (copy stays equal)
pyproject.toml                # mypy files + tools/banner.py, tools/banner_font.py
docs/OFFENE_PUNKTE.md         # "Wiedererkennung": banner and preview done
```

**Structure Decision**: Wie `tools/app_icon.py` ein eigenständiges Entwicklerwerkzeug; die Pixelschrift als eigenes kleines Modul, damit Glyphen und Abbruch bei fehlendem Zeichen ohne Rendern testbar sind.

## Complexity Tracking

Keine Verstöße, nichts zu begründen.
