# Quickstart: Linux-Release zusätzlich als tar.gz und für arm64

## 1. Prüfungen lokal

```bash
python -m tools.check
python -m tools.publish check
```

Erwartet: alles grün, darunter `tests/test_release_workflow.py`, `tests/test_release_tool.py`, `tests/test_install_menu_entry.py`.

## 2. Lokaler Probebau (x86_64)

Wie Spec 038 quickstart.md Abschnitt 2, in einer frischen venv:

```bash
python -m tools.release bauen --installieren --probe
ls dist/release/
```

Erwartet: `CMD-PartitionScout-<Version>-probe-x86_64.AppImage` und `…-probe-x86_64.tar.gz`, **keine** `SHA256SUMS`.

```bash
d=$(mktemp -d "/tmp/cmd ps test.XXXX")           # Pfad mit Leerzeichen
tar -xzf dist/release/*.tar.gz -C "$d"
python -m tools.release bestand_pruefen "$d"/CMD-PartitionScout-*
CMD_PS_SELBSTTEST=1 QT_QPA_PLATFORM=offscreen timeout 60 "$d"/CMD-PartitionScout-*/cmd-partitionscout
```

Erwartet: Bestandsprüfung ohne Fehler, Selbsttest Exit 0.

## 3. Menüeintrag (lokal, mit eigenem Datenordner)

```bash
export XDG_DATA_HOME=$(mktemp -d)
"$d"/CMD-PartitionScout-*/install-menu-entry.sh
grep -E '^(Exec|TryExec)=' "$XDG_DATA_HOME/applications/cmd-partitionscout.desktop"
"$d"/CMD-PartitionScout-*/install-menu-entry.sh --remove
find "$XDG_DATA_HOME" -type f
```

Erwartet: `Exec="…/cmd-partitionscout"` mit dem absoluten Pfad; nach `--remove` keine Datei mehr. Einmal ohne eigenes `XDG_DATA_HOME` ausführen und im echten Startmenü „CMD PartitionScout“ mit Symbol starten, danach wieder entfernen.

## 4. Probebau auf GitHub (beide Architekturen)

Nach `an_GitHub_senden` (nur auf Wunsch des Entwicklers) den Workflow „Release“ von Hand ohne Tag starten.

Erwartet: `pruefen` grün; zwei `bauen`-Jobs (x86_64 auf ubuntu-22.04, aarch64 auf ubuntu-24.04-arm) grün, jeweils mit Bestandsprüfung des entpackten Archivs und zwei Starttests; Artefakte `release-linux-x86_64` und `release-linux-aarch64` mit je AppImage und tar.gz; `veroeffentlichen` übersprungen. Meldet `bestand_pruefen` auf arm64 fehlende Bibliotheken: Einträge mit Lizenztext ergänzen (research R8) und erneut senden.

## 5. Von Hand auf echten Systemen

- x86_64: AppImage und tar.gz aus dem Probebau auf dem Entwicklungsrechner starten, Testabbild öffnen, „Über“ → Version und Lizenzen.
- arm64: dasselbe auf einem arm64-System mit glibc ≥ 2.39 (z. B. Raspberry Pi mit Raspberry Pi OS auf Debian 13 oder eine Ubuntu-24.04-arm64-VM).

## 6. Release

Version in `pyproject.toml` erhöhen (z. B. 0.2.0), senden, `python -m tools.publish release_erstellen` (nur auf Wunsch des Entwicklers).

Erwartet: Release mit vier Paketen und `SHA256SUMS`; nach Herunterladen aller Dateien meldet `sha256sum -c SHA256SUMS` viermal „OK“.
