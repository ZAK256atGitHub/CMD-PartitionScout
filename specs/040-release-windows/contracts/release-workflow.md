# Vertrag: Workflows und `python -m tools.release`

Grundlage: Verträge von Spec 035, 038 und 039. Auslöser, Rechte und `veroeffentlichen` bleiben unverändert.

## `check.yml`

- Job `check` unverändert (Linux, `python -m tools.check`).
- Neuer Job `check_windows`: `windows-2025`, Python 3.14 x64, `timeout-minutes: 30`, `QT_QPA_PLATFORM: offscreen`, `PYTHONIOENCODING: utf-8`; dieselbe Installation mit Lock-Datei, dann `python -m pytest -q` je Testdatei mit Zeitgrenze je Test (180 s), damit ein hängender Test die übrigen Ergebnisse nicht verdeckt. Scheitert der Schritt, erscheint das Ende des Protokolls als Anmerkung (`tools/ci_annotation.py`), die auch ohne Anmeldung lesbar ist.

## `release.yml`

| Job | Änderung |
|---|---|
| `pruefen` | unverändert |
| `pruefen_windows` | neu, Schritte wie `check_windows`, auf dem Stand des Tags |
| `bauen` | `needs: [pruefen, pruefen_windows]`; Matrix siehe unten |
| `veroeffentlichen` | unverändert |

| system | arch | runs-on | python-arch |
|---|---|---|---|
| linux | x86_64 | ubuntu-22.04 | x64 |
| linux | aarch64 | ubuntu-24.04-arm | arm64 |
| windows | x64 | windows-2025 | x64 |
| windows | arm64 | windows-11-arm | arm64 |

Schritte für Windows (`if: matrix.system == 'windows'`, `shell: bash`):

1. `python -m tools.release bauen --installieren [--probe]`
2. ZIP in einen neuen Ordner unter `$RUNNER_TEMP` entpacken, dessen Name Leerzeichen und Umlaut enthält
3. `python -m tools.release bestand_pruefen <Ordner>`
4. `CMD_PS_SELBSTTEST=1 CMD_PS_SELBSTTEST_BERICHT=<Datei> timeout 60 <Ordner>/cmd-partitionscout.exe`, danach den Bericht immer ausgeben; `QT_QPA_PLATFORM` nicht gesetzt
5. Artefakt `release-windows-<arch>`

Zusicherungen in `tests/test_release_workflow.py` und `tests/test_ci_workflow.py`: vier Matrix-Einträge gleich den Zielen in `notes.py`, beide Prüf-Jobs Bedingung für `bauen`, Bestandsprüfung und Starttest je System, nur `actions/*`, Schreibrecht nur in `veroeffentlichen`.

## `python -m tools.release`

| Befehl | Änderung |
|---|---|
| `bauen` | baut für das laufende System: Linux wie bisher, Windows das ZIP; Architektur der `.exe` ungleich Ziel: Abbruch; anderes System: Abbruch mit Meldung |
| `bestand_pruefen ORDNER` | verwendet Einträge und Plugins des laufenden Systems |
| `notizen VERSION` | nennt sechs Pakete, Windows-Start, Warnung, Prüfsumme |
| `pruefsummen` | unverändert |
