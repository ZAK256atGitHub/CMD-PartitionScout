# Quickstart: Release für Linux prüfen

## 1. Lokal, ohne Netz (bei jeder Änderung)

```bash
python -m tools.check
```

Deckt ab: Release-Befehl und Pre-Push-Schutz mit Bare-Repo, Textprüfung von `release.yml`, `tools.release` (ohne PyInstaller), Bestandsliste, Lizenzhinweise mit und ohne `sys.frozen`, Selbsttest aus dem Quelltext.

Selbsttest von Hand:

```bash
CMD_PS_SELBSTTEST=1 QT_QPA_PLATFORM=offscreen cmd-partitionscout
# Selbsttest bestanden: CMD PartitionScout 0.1.0, 4 Lizenzhinweise
```

## 2. Lokaler Probebau (vor dem ersten Release)

In einer frischen venv (nicht der Entwicklungs-venv, damit das Metapaket PySide6 nicht stört):

```bash
python -m venv /tmp/bau && . /tmp/bau/bin/activate
python -m tools.release bauen --installieren
python -m tools.release bestand_pruefen dist/pyinstaller/cmd-partitionscout
CMD_PS_SELBSTTEST=1 dist/release/CMD-PartitionScout-0.1.0-x86_64.AppImage
dist/release/CMD-PartitionScout-0.1.0-x86_64.AppImage     # Fenster, Testabbild öffnen, „Über“ → Lizenzen
```

Erwartet: Selbsttest bestanden; im „Über“-Fenster Version 0.1.0 und zusätzlich Python und die Drittbestandteile; Größe ≤ 200 MB (SC-006). Der lokale Bau läuft nur auf Systemen mit mindestens der glibc des eigenen Systems.

## 3. Probelauf auf GitHub ohne Release

Nach dem Senden, vor dem ersten Tag (R2: Python 3.14 auf ubuntu-22.04): Workflow „Release“ unter Actions → „Run workflow“ **ohne** Tag starten.

Erwartet: `pruefen` und `bauen (linux)` grün, `veroeffentlichen` übersprungen, kein Release und kein Tag; unter „Artifacts“ des Laufs liegt `release-linux` mit `CMD-PartitionScout-0.1.0-probe-x86_64.AppImage`. Herunterladen und wie in Abschnitt 5 prüfen, insbesondere in Ubuntu 22.04.

## 4. Erstes Release

```bash
python -m tools.publish an_GitHub_senden "Add Linux release workflow"
python -m tools.publish release_erstellen
```

Erwartet:

- Tag `v0.1.0` auf GitHub (Tagger: No-Reply-Identität).
- Lauf „Release“ unter Actions: `pruefen` → `bauen (linux)` → `veroeffentlichen`, alle grün, insgesamt ≤ 30 min (SC-001).
- Release „v0.1.0“ mit `CMD-PartitionScout-0.1.0-x86_64.AppImage` und `SHA256SUMS`.

## 5. Abnahme des AppImage (US2, SC-002, SC-003)

```bash
sha256sum -c SHA256SUMS
chmod +x CMD-PartitionScout-0.1.0-x86_64.AppImage
./CMD-PartitionScout-0.1.0-x86_64.AppImage
```

Auf dem System des Entwicklers und in einer Ubuntu-22.04-Umgebung (z. B. VM oder `distrobox create -i ubuntu:22.04`): Hauptfenster mit Symbol, Testabbild öffnen, Ansichten und Analyse-Log wie gewohnt, „Über“ zeigt 0.1.0 und alle Lizenzhinweise. Ohne FUSE: `./… --appimage-extract-and-run`.

## 6. Ablehnungen (SC-005)

Im Klon mit eingerichtetem Schutz:

```bash
git tag test-tag && git push origin test-tag            # abgelehnt: kein Versions-Tag
git tag v9.9.9 develop && git push origin v9.9.9        # abgelehnt: Commit nicht auf master
git push origin :refs/tags/v0.1.0                       # abgelehnt: Löschen
python -m tools.publish release_erstellen               # nach v0.1.0 ohne neue Version: abgelehnt, Tag gibt es schon
git tag -d test-tag v9.9.9
```
