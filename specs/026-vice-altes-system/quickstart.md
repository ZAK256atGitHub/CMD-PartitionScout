# Quickstart: Altes System unter neuem System prüfen

Der Vorversuch ist erledigt (research.md R1–R4). Seine Abbilder liegen nur im Scratchpad und werden nicht eingecheckt.

## A. Anwendung ohne VICE

```text
.venv/bin/python -m pytest -q tests/test_dhd_analysis.py tests/test_disk_set.py tests/test_analysis_log.py
```

Erwartet: Ein synthetisches Abbild mit Signaturen bei 384 und 4096 liefert X = 384, `further_x_blocks == (4096,)`, einen `DiskNote` „weitere Signatur“ und den Hinweis im Log. Abbilder mit einer Signatur haben keinen neuen Hinweis. Der Abdeckungstest besteht.

## B. Szenarien erzeugen

```text
python3 -u -m tools.vice_testdata build start_max
python3 -u -m tools.vice_testdata build altes_system
python3 -u -m tools.vice_testdata build neuinstallation_abgebrochen
```

Erwartet:

- Alle drei melden `OK`, und ein zweiter Lauf meldet `UNVERÄNDERT` (SC-003).
- Jede eingecheckte `.dhd.xz` ist höchstens 1 MiB groß (SC-004).
- In `altes_system.expected.json` listet `c64.partitions` SYSTEM und ALT.
- Bei `neuinstallation_abgebrochen` meldet der Bau den erwarteten `WRITE ERROR 4`.

Scheitert der Klick auf den Installationsmodus, die Bildschirmfotos `install-*.png` im Diagnoseordner und den Klickpunkt `[click] install_item` prüfen.

## C. Bisherige Szenarien

```text
python3 -u -m tools.vice_testdata build leer
python3 -u -m tools.vice_testdata build geloescht
```

Erwartet: `UNVERÄNDERT`, also Manifesteinträge und Sollwerte byte-gleich (FR-004).

## D. Ganze Testsuite und GUI

```text
.venv/bin/python -m pytest -q --durations=10
.venv/bin/python -m cmd_partitionscout
```

Erwartet:

- Alle Tests sind grün, und die Laufzeit ist höchstens 10 s länger (SC-005).
- In der GUI das entpackte `altes_system.dhd` öffnen: Die Grafik zeigt am Datenträger 0 „⚠ weitere Signatur“, die Partitionen sind SYSTEM und ALT, und der Reiter „Analyse“ nennt im Schritt „CMD-HD-Signatur suchen“ die Stelle X = 4096.
