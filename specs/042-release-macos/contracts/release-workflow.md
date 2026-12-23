# Vertrag: Workflows und `python -m tools.release`

Grundlage: Verträge von Spec 035, 038, 039 und 040. Auslöser, Rechte, Linux- und Windows-Schritte und `veroeffentlichen` bleiben unverändert.

## `check.yml`

Neuer Job `check_macos`, Matrix `arch`/`runs-on`: `arm64`/`macos-15`, `x64`/`macos-15-intel`; `fail-fast: false`, sonst Schritte wie `check_windows`.

## `release.yml`

| Job | Änderung |
|---|---|
| `pruefen_macos` | neu, wie `check_macos`, auf dem Stand des Tags |
| `bauen` | `needs: [pruefen, pruefen_windows, pruefen_macos]`; zwei Einträge `macos` |

Schritte für macOS (`if: matrix.system == 'macos'`):

1. `python -m tools.release bauen --installieren [--probe]`
2. DMG einhängen, App in einen Ordner mit Leerzeichen und Umlaut kopieren, DMG aushängen
3. `codesign --verify --deep --strict`
4. `python -m tools.release bestand_pruefen <App>`
5. Selbsttest mit `CMD_PS_SELBSTTEST=1`, `QT_QPA_PLATFORM` nicht gesetzt, Zeitgrenze am Schritt
6. `python -m tools.release bildschirmfotos build/screenshots`; scheitert er, ist der Lauf rot
7. Foto des gestarteten Programms mit `screencapture` (`continue-on-error: true`)
8. Artefakt `screenshots-macos-<arch>`, auch wenn ein Schritt davor scheitert; Artefakt `release-macos-<arch>`

## `python -m tools.release`

| Befehl | Änderung |
|---|---|
| `bauen` | unter macOS das DMG |
| `bestand_pruefen ORDNER` | unter macOS den Pfad der `.app` |
| `bildschirmfotos ORDNER` | neu: Fotos aller Szenarien, Ausgabe der Dateinamen; Exit-Code 1, wenn ein Abbild nicht aufgeht |
| `notizen VERSION` | nennt acht Pakete |
