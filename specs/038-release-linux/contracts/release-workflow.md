# Contract: `.github/workflows/release.yml`

```yaml
name: Release

on:
  push:
    tags: ["v[0-9]+.[0-9]+.[0-9]+"]
  workflow_dispatch:
    inputs:
      tag:
        description: "Bestehender Versions-Tag, z. B. v0.1.0; leer = Probebau von master ohne Release"
        required: false
        default: ""

permissions:
  contents: read

concurrency:
  group: release-${{ inputs.tag || github.ref_name }}
  cancel-in-progress: false

jobs:
  pruefen:            # ubuntu-24.04; same steps as check.yml, plus:
                      # python -m tools.release version_pruefen <tag>  (skipped for a probe build)
  bauen:
    needs: pruefen
    strategy:
      matrix:
        include:
          - system: linux
            runs-on: ubuntu-22.04
    runs-on: ${{ matrix.runs-on }}
    # steps: checkout tag, setup-python 3.14, system libraries for Qt,
    #   python -m tools.release bauen --installieren [--probe]  -> dist/release/<AppImage>, SHA256SUMS
    #   python -m tools.release bestand_pruefen dist/pyinstaller/cmd-partitionscout
    #   start test: CMD_PS_SELBSTTEST=1 QT_QPA_PLATFORM=offscreen APPIMAGE_EXTRACT_AND_RUN=1
    #               timeout 60 dist/release/<AppImage>
    #   actions/upload-artifact: release-linux
  veroeffentlichen:
    needs: bauen
    if: github.event_name == 'push' || inputs.tag != ''   # no release for a probe build
    runs-on: ubuntu-24.04
    permissions:
      contents: write
    # steps: actions/download-artifact, python -m tools.release notizen <version> > notes.md,
    #   gh release view <tag>   -> published: done (green, unchanged); draft: gh release delete
    #   gh release create <tag> --draft --verify-tag --title <tag> --notes-file notes.md <files>
    #   gh release edit <tag> --draft=false
```

## Zusicherungen (vom Test `tests/test_release_workflow.py` geprüft)

- Auslöser nur Tags nach dem Muster aus `VERSION_TAG_PATTERN` und `workflow_dispatch` (Eingabe `tag` optional); kein `push: branches`, kein `schedule`, kein `pull_request`.
- Ohne Tag (Probebau) läuft `veroeffentlichen` nicht; das AppImage liegt nur als Artefakt des Laufs vor (Dateiname mit Version aus `pyproject.toml` und Zusatz `-probe`, damit es nicht mit einem Release verwechselt wird).
- Top-Level `permissions: contents: read`; `contents: write` nur im Job `veroeffentlichen`.
- Job `pruefen` installiert und prüft mit denselben Befehlen wie `check.yml` (Lock-Datei, `python -m tools.check`).
- Job `bauen` hat eine Matrix mit genau einem Eintrag, `runs-on: ubuntu-22.04`, Python wie `check.yml`, und ruft `tools.release bauen --installieren` (mit `--probe` nur ohne Tag), `bestand_pruefen` und den Starttest mit `CMD_PS_SELBSTTEST=1` auf. Einen eigenen pip-Schritt für die Bau-Umgebung gibt es nicht; das macht `bauen --installieren`.
- `veroeffentlichen` nutzt `gh release create` mit `--draft` und `--verify-tag`; keine Actions von Dritten (nur `actions/*`).
- Keine Secrets außer `GITHUB_TOKEN` (`GH_TOKEN: ${{ github.token }}`).

## `python -m tools.release`

| Befehl | Wirkung | Exit |
|---|---|---|
| `version_pruefen TAG` | Tag passt zu `pyproject.toml` und Muster | 0 / 1 mit Meldung |
| `bauen [--installieren] [--probe]` | Bau-Umgebung prüfen: `PySide6_Essentials`/`shiboken6` in der Version aus der Lock-Datei, kein `PySide6_Addons`, Anwendung nicht-editierbar installiert, PyInstaller aus `packaging/requirements-build.txt`. Ohne `--installieren` bricht es bei Abweichung mit Hinweis ab (lokal, damit nichts ungefragt in eine venv installiert wird); mit `--installieren` (Workflow) richtet es die Umgebung mit `pip install --no-deps` selbst ein. Dann appimagetool mit Prüfsumme, PyInstaller mit `packaging/cmd-partitionscout.spec`, AppDir, AppImage, `SHA256SUMS` in `dist/release/`. `--probe`: Dateiname mit Zusatz `-probe` | 0 / 1 |
| `bestand_pruefen ORDNER` | Abdeckung der Bestandsliste ([inventory.md](inventory.md)), Qt-Version, Qt-Anbindungen xcb und Wayland vorhanden | 0 / 1, listet unbedeckte Dateien bzw. fehlende Anbindungen |
| `notizen VERSION` | Text des Releases (deutsch und englisch) auf stdout | 0 |
| `qt_hinweise QTQUELLEN` | erzeugt `packaging/licenses/qt-third-party.txt` aus `qt_attribution.json` (nur Entwickler, nicht im Workflow) | 0 / 1 |
