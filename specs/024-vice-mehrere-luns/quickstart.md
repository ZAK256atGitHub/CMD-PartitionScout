# Quickstart: Mehrere SCSI-Laufwerke prüfen

## A. Vorversuch (FR-001, vor jeder Codeänderung)

Wegwerfskript im Scratchpad, nicht im Repo, mit den Bausteinen aus `tools/vice_testdata/` (`ViceSession`, `install_dos`, `enter_config_mode`, `create_partition`, `delete_partition`). VICE im Hintergrund mit `python3 -u`; danach nur selbst gestartete Prozesse beenden.

1. 4-MiB-DHD-Datei anlegen, HD-DOS installieren.
2. `.s10` (3 MiB) neben die DHD-Datei legen, VICE im Konfigurationsmodus, „add drive“ laden und ausführen. Bildschirmtext jedes Schritts festhalten.
3. `.s01` (2 MiB) dazulegen, wiederholen. Erwartet: „add drive“ findet nur `0 1`, die Tabelle zeigt `0 0`, `1 0`, `0 1`.
4. Anwendung bzw. `evaluate` auf den Satz: Laufwerkstabelle mit drei Laufwerken, Startblöcke 0, 8192, 14336.
5. HD-Tools: Native-Partition anlegen, die über das Ende von Laufwerk 0 reicht; danach eine erste Partition löschen.

Ergebnis als Nachtrag in research.md R1–R3 und in `docs/OFFENE_PUNKTE.md` (FR-002).

## B. Tests ohne VICE

```text
.venv/bin/python -m pytest -q -rs --durations=10
```

Erwartet: keine Skips mehr wegen `test_data/drive56/` (SC-002); die neuen Tests zu `luns_grenze`, `luns_loeschen`, `viele_luns` bestehen; Laufzeit höchstens 30 s länger als vorher und Platz für entpackte Abbilder höchstens 500 MB (`du -sh` des pytest-Basisordners, SC-006).

## C. Szenarien erzeugen

```text
python3 -u -m tools.vice_testdata build luns_grenze
python3 -u -m tools.vice_testdata build luns_loeschen
python3 -u -m tools.vice_testdata build viele_luns
```

Erwartet: `OK`, alle Dateien unter `test_data/real/`, zusammen je Szenario höchstens 2 MiB (SC-005); ein zweiter Lauf `UNVERÄNDERT` (SC-004). `viele_luns` dauert geschätzt 12–15 min und braucht ca. 1,6 GB im Arbeitsordner.

## D. Bisherige Szenarien

```text
python3 -u -m tools.vice_testdata build leer
python3 -u -m tools.vice_testdata build geloescht
```

Erwartet: `UNVERÄNDERT`, Manifesteinträge und Sollwerte byte-gleich (FR-009).
