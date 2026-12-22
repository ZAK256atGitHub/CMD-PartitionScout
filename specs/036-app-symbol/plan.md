# Implementation Plan: App-Symbol

**Branch**: `nicht erstellt` (Arbeit auf `develop` im Klon) | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/036-app-symbol/spec.md`

## Summary

Das Symbol (Entwurf E2) kommt als `src/cmd_partitionscout/icons/app-icon.svg` ins Paket, dazu die Pixel-Fassungen `app-icon-16.svg`, `app-icon-22.svg`, `app-icon-24.svg` (R8) und neun PNGs `app-icon-<n>.png`, erzeugt mit dem neuen Entwicklerbefehl `python -m tools.app_icon` aus der jeweils passenden SVG (Rastern mit `QSvgRenderer`, R1). Ein neues Modul `app_icon.py` lädt die PNGs als `QIcon` (leeres Icon, wenn Dateien fehlen, R3); `app.py` setzt es als Symbol der Anwendung und meldet den Desktop-Namen `cmd-partitionscout` (R4). Der Reiter „Über“ zeigt das Symbol in 64 px links neben dem Namen (R5). Ein Test vergleicht die eingecheckten PNGs mit dem Neurastern, tolerant bei der großen SVG, exakt bei den Pixel-Fassungen (R2, R8). README, LICENSE und OFFENE_PUNKTE bekommen den Herkunftsvermerk bzw. den Stand (R6).

## Technical Context

**Language/Version**: Python ≥ 3.10 (App), mypy für 3.10.

**Primary Dependencies**: PySide6 (vorhanden): `QtSvg` (`QSvgRenderer`, liegt in `PySide6-Essentials`) nur im Entwicklerbefehl und im Test; zur Laufzeit nur `QtGui.QIcon`/`QPixmap` mit PNG, kein SVG-Plugin nötig.

**Storage**: Paketdaten `cmd_partitionscout/icons/*.svg|*.png`, Zugriff über `importlib.resources` wie bei den Lizenztexten (`about_info.license_text`).

**Testing**: pytest mit `QT_QPA_PLATFORM=offscreen`; neues `tests/test_app_icon.py`, Ergänzung in `tests/test_about_dialog.py`.

**Target Platform**: Linux (X11/Wayland) geprüft; Windows/macOS setzen das Fenstersymbol über denselben Weg.

**Project Type**: Desktop-Anwendung (bestehend).

**Performance Goals**: Erzeugen aller Größen ≤ 10 s (SC-002, erwartet < 1 s); Start der App nicht spürbar langsamer (9 kleine PNGs).

**Constraints**: nur die Colodore-Farben aus FR-001 in den SVGs; Kopiertext des „Über“-Fensters unverändert (FR-006, SC-005); keine neue Abhängigkeit.

**Scale/Scope**: 1 SVG, 9 PNGs (~40 KB), Modul ~40 Zeilen, Werkzeug ~60 Zeilen, ~10 Tests.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Regel (CLAUDE.md) | Status |
|---|---|
| Neues Feature mit komplettem Spec-Kit-Durchlauf | ✅ Specify (mit Klärung per Dialog), Plan, danach Tasks/Implement |
| Kommentare/Namen englisch, Oberfläche deutsch | ✅ keine neuen sichtbaren Texte außer dem Symbol; Werkzeug-Ausgaben deutsch wie `tools.check` |
| README.md/README.de.md gemeinsam | ✅ Herkunftsvermerk in beiden |
| Analyse-Log mitziehen | ✅ nicht betroffen (R7) |
| Offene Punkte pflegen | ✅ „Wiedererkennung“ fortschreiben |
| Git: Commit nur auf Wunsch, Senden nur über `an_GitHub_senden` | ✅ |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/036-app-symbol/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── app-icon.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── icons/
│   ├── app-icon.svg          # new: motif E2, source for 32-512 px
│   ├── app-icon-<n>.svg      # new: pixel versions, n = 16 22 24 (R8)
│   └── app-icon-<n>.png      # new: n = 16 22 24 32 48 64 128 256 512, generated
├── app_icon.py               # new: ICON_SIZES, DESKTOP_FILE_NAME, app_icon(), configure_application()
├── app.py                    # calls configure_application(app)
└── about_dialog.py           # icon_label left of name_label
tools/app_icon.py             # new: python -m tools.app_icon (render PNGs from the matching SVG)
tests/test_app_icon.py        # new: files, sizes, colors, up to date, QIcon, fallback, desktop name
tests/test_about_dialog.py    # + icon in the "Über" tab, copy text unchanged
pyproject.toml                # package-data icons/*.svg, icons/*.png; mypy files + tools/app_icon.py
README.md / README.de.md      # origin note
LICENSE                       # paragraph on the app icon
docs/OFFENE_PUNKTE.md         # "Wiedererkennung": app icon done
```

**Structure Decision**: Eigenes kleines Modul `app_icon.py`, damit `app.py` dünn bleibt und Laden/Fallback ohne `exec()` testbar ist. Rastern liegt im Entwicklerwerkzeug (`tools/`), nicht in der App, weil zur Laufzeit nur PNGs gebraucht werden.

## Complexity Tracking

Keine Verstöße.
