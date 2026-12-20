# Contract: Kommandozeile `python -m tools.vice_testdata`

Aufruf aus dem Wurzelordner des Repos. Alle Meldungen sind auf Deutsch. Normale Ausgaben gehen auf stdout, Fehler und Warnungen auf stderr.

## `build <szenario>` / `build --all`

```text
python -m tools.vice_testdata build leer
python -m tools.vice_testdata build --all
python -m tools.vice_testdata build leer hinter_dateiende
```

- Ein oder mehrere Szenarionamen oder `--all`, aber nicht beides.
- **Ablauf je Szenario**: Voraussetzungen und Szenario prüfen → installieren → anlegen → auslesen → scrubben → vergleichen → ablegen.
- **Ausgabe je Szenario**: eine Zeile je Schritt mit Dauer. Am Ende `OK leer: leer.dhd.xz (23 KB), leer.expected.json` bzw. `UNVERÄNDERT leer` (FR-025a) oder `FEHLER leer: <Grund>; Diagnose: <ordner>`.
- **Warnungen**: VICE-Version ≠ 3.9, Abweichung zur Vorfassung (mit Byte-Bereichen) und Abweichung zwischen Szenario und Sollwerten.
- **Rohabbild**: Es bleibt immer in `<workdir>/raw/<szenario>.dhd`, nie unter `test_data/` (FR-024).
- **Option** `--diag <ordner>`: Diagnoseordner. Vorgabe `<workdir>/diag/<zeitstempel>-<szenario>/`.

| Exit-Code | Bedeutung |
|---|---|
| 0 | alle angeforderten Szenarien erfolgreich |
| 1 | mindestens ein Szenario fehlgeschlagen (die übrigen laufen weiter) |
| 2 | Aufruffehler oder fehlende Voraussetzung bzw. ungültige Szenariodatei (dann startet kein VICE) |
| 130 | Abbruch mit Strg+C (Prozesse aufgeräumt, keine Dateien in `test_data/real/` geändert) |

## `scrub <quelle.dhd> <zielordner>`

```text
python -m tools.vice_testdata scrub ~/Downloads/forum.dhd ~/scrubbed/
python -m tools.vice_testdata scrub ~/Downloads/forum.dhd ~/scrubbed/ --xz
```

- **Ziel**: Das Werkzeug liest die Quelle und alle zugehörigen LUN-Dateien (gleiche Namensregel wie die Anwendung) und schreibt gleichnamige, gleich große Kopien in den Zielordner. Den Zielordner legt es bei Bedarf an.
- **Bericht** auf stdout: je Datei die erhaltenen Bereiche mit Bezeichnung, die genullten Bereiche sowie SHA-256 vorher und nachher. Am Ende steht „Auswertung vorher = nachher: ja“.
- `--xz`: legt zusätzlich `<name>.xz` je Datei an.

| Exit-Code | Bedeutung |
|---|---|
| 0 | erfolgreich |
| 2 | keine CMD-HD-Signatur, Zielordner = Quellordner, Zieldatei existiert bereits (ohne `--force`), oder Auswertung vorher ≠ nachher (dann bleibt nichts im Ziel) |

`--force` erlaubt, vorhandene Dateien im Zielordner zu überschreiben. Die Quelle überschreibt es nie.

## Hilfe

`python -m tools.vice_testdata` ohne Argumente oder mit `--help` zeigt die Befehle. `build --list` listet die vorhandenen Szenarien mit Beschreibung.
