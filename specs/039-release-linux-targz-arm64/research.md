# Research: Linux-Release zusätzlich als tar.gz und für arm64

Grundlage ist der Stand von Spec 038 (`specs/038-release-linux/research.md`, Release `v0.1.0`). Hier steht nur, was neu ist oder sich ändert.

## R1 Bau-System für arm64

- **Decision**: arm64 wird auf dem GitHub-Runner `ubuntu-24.04-arm` gebaut, x86_64 bleibt auf `ubuntu-22.04`. Mindestanforderung arm64: glibc 2.39; x86_64 unverändert glibc 2.35.
- **Rationale**: Qt for Python 6.12.1 (Lock-Datei) gibt es auf PyPI für Linux aarch64 nur als `manylinux_2_39_aarch64` (`PySide6_Essentials` und `shiboken6`; geprüft am 22.12.2026 über die JSON-API von PyPI). Die Wheels für x86_64 sind `manylinux_2_34`, deshalb geht dort Ubuntu 22.04 (glibc 2.35). Seit 6.8 sind alle aarch64-Wheels `manylinux_2_39`, nur 6.7.3 war `manylinux_2_31`. GitHub stellt arm64-Runner für öffentliche Repos kostenlos bereit. Entscheidung des Entwicklers vom 22.12.2026 (spec.md, Clarifications).
- **Alternatives considered**: PySide6 6.7.3 nur für arm64 (zwei Qt-Versionen, zweite Lock-Datei, zweiter Satz Qt-Lizenzhinweise, veraltetes Qt); Qt for Python aus dem Quelltext bauen (Stunden je Lauf, eigener Wartungsaufwand); `ubuntu-22.04-arm` (pip findet keine passende Qt-Version); Cross-Bau mit QEMU auf x86_64 (langsam, PyInstaller braucht die Zielarchitektur).

## R2 Python 3.14 für arm64

- **Decision**: `actions/setup-python@v7` mit `python-version: "3.14"` wie bisher, auch auf `ubuntu-24.04-arm`.
- **Rationale**: Das Manifest von `actions/python-versions` enthält 3.14.11 für `24.04-arm64` (und `22.04-arm64`), geprüft am 22.12.2026.
- **Alternatives considered**: Python aus Ubuntu 24.04 (3.12): andere Version als bei x86_64 und in der CI.

## R3 AppImage-Werkzeuge für aarch64

- **Decision**: Downloads je Architektur in `tools/release/build.py`, ausgewählt nach `platform.machine()`:
  - x86_64: unverändert (`appimagetool-x86_64.AppImage` 1.9.1, `runtime-x86_64` 20251108).
  - aarch64: `appimagetool-aarch64.AppImage` aus Release 1.9.1 (14 678 536 Bytes, SHA-256 `f0837e7448a0c1e4e650a93bb3e85802546e60654ef287576f46c71c126a9158`) und `runtime-aarch64` aus `type2-runtime` 20251108 (936 456 Bytes, SHA-256 `00cbdfcf917cc6c0ff6d3347d59e0ca1f7f45a6df1a428a0d6d8a78664d87444`). Beim Umsetzen mit dem Feld `digest` der GitHub-API gegenprüfen.
  - `ARCH` für appimagetool ist die Architektur aus `platform.machine()` (`x86_64` bzw. `aarch64`).
  - Eine andere Architektur bricht mit deutscher Meldung ab. Kein Cross-Bau, keine Option `--arch`: PyInstaller sammelt die Bibliotheken des laufenden Systems.
- **Rationale**: Dieselben Versionen wie bei x86_64, feste Prüfsummen wie in Spec 038 R5.
- **Alternatives considered**: Option `--arch`: nutzlos ohne Cross-Bau und eine Fehlerquelle.

## R4 Aufbau des tar.gz

- **Decision**: `bauen` erzeugt nach dem AppImage `CMD-PartitionScout-<Version>[-probe]-<Arch>.tar.gz` mit genau einem obersten Ordner gleichen Namens (ohne `.tar.gz`), Aufbau in [contracts/archive.md](contracts/archive.md): PyInstaller-Ordner (Startprogramm `cmd-partitionscout` und `_internal/`) oben, dazu `share/applications/cmd-partitionscout.desktop`, `share/icons/hicolor/<Größe>/apps/…`, Skript `install-menu-entry.sh` und `README.txt` (deutsch und englisch). Geschrieben mit `tarfile` aus der Standardbibliothek: Rechte aus dem Bau übernommen (Startprogramm und Skript 0755), Symlinks bleiben Symlinks, Eigentümer `0/0` ohne Namen, Zeitstempel aus dem Bau, gzip.
- **Rationale**: Ein oberster Ordner ist üblich und verhindert Dateisalat beim Entpacken. Gleiche Anwendung wie im AppImage, weil beide aus demselben PyInstaller-Ordner entstehen. Die Ordner unter `share/` sind genauso aufgebaut wie im AppDir, das Skript kopiert sie nur. `tarfile` braucht kein externes `tar` und lässt sich ohne Netz testen.
- **Alternatives considered**: Unterordner `lib/` für das Programm mit Startskript oben (dann zwei Startwege, und das Startprogramm von PyInstaller findet `_internal/` ohnehin relativ zu sich selbst); `.tar.xz` (kleiner, aber vom Entwickler ist tar.gz gewünscht); externes `tar --owner=0` (nicht in jeder Umgebung gleich).

## R5 Skript zum Einbinden ins Menü

- **Decision**: `packaging/linux/install-menu-entry.sh`, POSIX-`sh`, ohne Abhängigkeiten außer Coreutils und `sed`. Ablauf (Vertrag in [contracts/archive.md](contracts/archive.md)):
  - Ordner des Programms = Ordner des Skripts (`cd "$(dirname "$0")" && pwd -P`).
  - Ziel `${XDG_DATA_HOME:-$HOME/.local/share}`: `applications/cmd-partitionscout.desktop` aus der Vorlage im Archiv, `Exec=` und `TryExec=` mit dem absoluten Pfad, in doppelten Anführungszeichen und nach der Desktop-Entry-Spezifikation maskiert (`\`, `"`, `` ` ``, `$`); Symbole nach `icons/hicolor/<Größe>/apps/cmd-partitionscout.{png,svg}`.
  - Wiederholung überschreibt dieselben Dateien (kein zweiter Eintrag, FR-006); `--remove` löscht genau diese Dateien und sonst nichts, auch nicht leere Ordner.
  - Danach, falls vorhanden, `update-desktop-database` bzw. `gtk-update-icon-cache` für die Benutzerordner; ihr Fehlen ist kein Fehler.
  - Meldungen deutsch, wenn `LC_ALL`, sonst `LC_MESSAGES`, sonst `LANG` mit `de` beginnt, sonst englisch (FR-007). Exit 0 bei Erfolg, 1 bei Fehler, 2 bei falscher Option; `--help`.
- **Rationale**: Auf jedem Linux vorhanden, keine Administratorrechte, nach XDG-Standard. Der Desktop-Name `cmd-partitionscout` passt zum Desktop-Namen, den die Anwendung setzt (Spec 036), damit Fenster und Menüeintrag zusammengehören.
- **Alternatives considered**: Python-Skript (das Paket enthält zwar Python, aber kein freistehendes `python3` für Skripte); `xdg-desktop-menu`/`xdg-icon-resource` (Paket `xdg-utils` nicht überall installiert); Symbolpfad absolut in `Icon=` (bricht, wenn der Ordner verschoben wird, und wird nicht in allen Größen genutzt).

## R6 Prüfsummen über beide Architekturen

- **Decision**: `bauen` schreibt keine `SHA256SUMS` mehr. Neuer Befehl `python -m tools.release pruefsummen ORDNER` (nutzt das bestehende `write_checksums`); der Job `veroeffentlichen` ruft ihn nach dem Zusammenführen der Artefakte auf. Probebauten haben keine Prüfsummendatei (Artefakte je Architektur, nichts veröffentlicht).
- **Rationale**: Heute schreibt jeder Bau eine eigene `SHA256SUMS`; mit zwei Matrix-Einträgen würden sie beim Herunterladen mit `merge-multiple` kollidieren, und keine deckte alle Pakete ab (FR-010).
- **Alternatives considered**: `SHA256SUMS-<Arch>` je Bau (zwei Dateien, `sha256sum -c` meldet fehlende Dateien der anderen Architektur nicht, widerspricht FR-010); eigener Job nur für Prüfsummen (mehr Aufwand, gleiche Wirkung).

## R7 Workflow-Matrix und Prüfungen je Paket

- **Decision**: Matrix-Einträge `{system: linux, arch: x86_64, runs-on: ubuntu-22.04}` und `{system: linux, arch: aarch64, runs-on: ubuntu-24.04-arm}`, `fail-fast: false` bleibt (der andere Bau läuft zu Ende, damit ein Probebau beide Befunde zeigt); `veroeffentlichen` braucht `needs: bauen` und läuft damit nur, wenn alle Einträge grün sind (FR-010). Je Eintrag:
  1. `bauen --installieren [--probe]` → AppImage und tar.gz in `dist/release/`
  2. tar.gz in einen leeren Ordner unter `$RUNNER_TEMP` entpacken
  3. `bestand_pruefen` auf den entpackten Archiv-Ordner (gleiche Bibliotheken wie im PyInstaller-Ordner, prüft zusätzlich, dass das Archiv vollständig ist)
  4. Starttest des AppImage (wie bisher) und Starttest des Startprogramms im entpackten Ordner, beide mit `CMD_PS_SELBSTTEST=1`, `QT_QPA_PLATFORM=offscreen`, `timeout 60`
  5. Artefakt `release-${{ matrix.system }}-${{ matrix.arch }}`
- `bestand_pruefen` zählt auch ausführbare Dateien; das Skript `install-menu-entry.sh` ist eine eigene Datei des Projekts und bekommt in der Bestandsliste einen nicht angezeigten Eintrag (`shown: false`, Lizenz des Projekts), sonst meldet die Prüfung es als unbedeckt.
- Die Liste der Systembibliotheken für Qt (apt) ist auf 22.04 und 24.04 gleich benannt und bleibt ein Schritt.
- **Rationale**: Prüft genau die Dateien, die veröffentlicht werden. Die Artefakt-Namen bleiben vom Muster `release-*` erfasst.
- **Alternatives considered**: `bestand_pruefen` weiter auf `dist/pyinstaller/…` (prüft das Archiv nicht); arm64-Starttest auf x86_64 mit QEMU (unnötig, der Runner ist arm64).

## R8 Bestandsliste für zwei Architekturen

- **Decision**: Eine einzige `packaging/licenses/inventory.json` für beide Architekturen. Muster, die nur auf einer Architektur oder einer Ubuntu-Version treffen, bleiben drin; `bestand_pruefen` meldet unbenutzte Muster wie bisher nur als Hinweis. Versionsangaben „aus Ubuntu 22.04“ werden zu „aus Ubuntu 22.04 (x86_64) bzw. 24.04 (aarch64)“. Einträge, die der erste arm64-Probebau als fehlend meldet (zu erwarten z. B. andere Bibliotheken von GLib 2.80 unter 24.04), kommen mit Lizenztext aus den Copyright-Dateien der Ubuntu-24.04-Pakete dazu (Vorgehen wie Spec 038, Nachtrag T040). Der Reiter „Lizenzen“ zeigt wie bisher alle Einträge mit `shown: true`, also in beiden Paketen dieselbe Obermenge.
- **Rationale**: Eine Liste, ein Satz Texte, ein Code-Pfad in `about_info`; zusätzliche Hinweise zu nicht mitgelieferten Bibliotheken schaden nicht, fehlende wären ein Lizenzverstoß.
- **Alternatives considered**: Liste je Architektur (doppelte Pflege, `about_info` müsste die Architektur kennen); Feld `arch` je Eintrag (mehr Komplexität ohne Nutzen für Anwender).

## R9 Release-Text und Dateinamen

- **Decision**: `tools/release/notes.py` bekommt die Architekturen als Daten (`ARCHITECTURES = ("x86_64", "aarch64")` mit Mindestanforderung je Architektur, deutsch und englisch), `appimage_name(version, arch, probe)` und `archive_name(version, arch, probe)`; `release_notes(version)` listet eine kleine Tabelle „Datei – Architektur – Format“, Start des AppImage (wie bisher), Start des tar.gz (`tar -xzf …`, `./cmd-partitionscout`, `./install-menu-entry.sh`), `uname -m` zum Herausfinden der Architektur und `sha256sum -c SHA256SUMS`.
- **Rationale**: Eine Stelle für Namen und Anforderungen; Workflow, Bau und Text können nicht auseinanderlaufen.

## R10 ELF-Leser auf arm64

- **Decision**: `tools/release/elf.py` bleibt; nur der Docstring wird angepasst (64-Bit little endian gilt für x86_64 und aarch64).
- **Rationale**: Das Format von `DT_NEEDED` ist architekturunabhängig; aarch64-Linux ist 64-Bit little endian.

## R11 Tests

- **Decision**:
  - `tests/test_release_workflow.py`: zwei Matrix-Einträge mit `runs-on` und `arch`; Artefaktname mit `matrix.arch`; Starttest für AppImage und entpacktes Archiv; `bestand_pruefen` auf den entpackten Ordner; `pruefsummen` im Job `veroeffentlichen` vor `gh release create`; `bauen` ohne Prüfsummen.
  - `tests/test_release_tool.py`: Dateinamen je Architektur und Probe; Auswahl der Downloads nach Architektur, Abbruch bei unbekannter; `make_archive` mit einem kleinen Ordner (oberster Ordner, Inhalt, Rechte 0755, Symlinks, Eigentümer 0); Release-Text nennt alle vier Dateien; `pruefsummen`.
  - Neu `tests/test_install_menu_entry.py`: Skript mit `sh` in einem Test-Ordner (`XDG_DATA_HOME` und `HOME` auf `tmp_path`, `PATH` ohne `update-desktop-database`): Anlegen, `Exec` mit Leerzeichen und Sonderzeichen korrekt maskiert, Wiederholen ohne Doppel, Verschieben, `--remove` löscht genau die angelegten Dateien, Sprache nach `LANG`, Exit-Codes. Läuft nur unter Linux (`pytest.mark.skipif` sonst, wegen späterer CI auf anderen Systemen).
- **Rationale**: Alles ohne Netz und ohne PyInstaller in `tools.check`; Bau und Starttests prüft der Workflow (Probebau).

## R12 Analyse-Log, Dokumentation, offene Punkte

- **Decision**: Analyse-Log nicht betroffen (Auswertung, `analyse_disk_set`, Snapshots unverändert). README (beide Sprachen): Abschnitt Linux mit Wahl der Architektur (`uname -m`), Tabelle der vier Dateien, AppImage wie bisher, tar.gz entpacken/starten/einbinden/entfernen, Mindestanforderung je Architektur, Hinweis auf doppelte Menüeinträge mit Gear Lever. `docs/VEROEFFENTLICHEN.md`: ein Lauf baut vier Pakete auf zwei Runnern; bei rotem Lauf einer Architektur kein Release, Lauf für denselben Tag neu starten oder neue Version. `docs/OFFENE_PUNKTE.md`: erledigter Punkt für Spec 039; Spec 038 bleibt unverändert.

## Nachträge

### Nachtrag 22.12.2026 (T001): Prüfsummen und Runner

- Feld `digest` der GitHub-API bestätigt die Prüfsummen aus R3: `appimagetool-aarch64.AppImage` (Release 1.9.1) `sha256:f0837e74…a9158`, `runtime-aarch64` (`type2-runtime` 20251108) `sha256:00cbdfcf…7444`; die x86_64-Dateien unverändert wie in Spec 038.
- `ubuntu-24.04-arm` steht in der README von `actions/runner-images` als Arm64-Image (daneben `ubuntu-22.04-arm` und `ubuntu-26.04-arm`).

### Nachtrag 22.12.2026 (T022, T023): Prüfungen und lokaler Probebau

- `python -m tools.check`: ruff, mypy und pytest grün (1659 Tests vor dem letzten Nachtrag, darunter 16 neue für das Skript). Snapshots des Analyse-Logs unverändert. `python -m tools.publish check` liest nur Commits (HEAD); die 24 geänderten und neuen Dateien des Arbeitsbaums wurden deshalb direkt mit `scan.scan` und den Regeln des Werkzeugs geprüft: 0 Funde.
- Lokaler Probebau auf x86_64 (Ubuntu 26.04, frische venv mit Python 3.14.4, `bauen --installieren --probe`): `CMD-PartitionScout-0.1.0-probe-x86_64.AppImage` 43 MiB und `…-probe-x86_64.tar.gz` 46 MiB (SC-006: ≤ 200 MB), keine `SHA256SUMS` in `dist/release/`.
- Archiv in einem Pfad mit Leerzeichen entpackt: `bestand_pruefen` 99 Bibliotheken, alle abgedeckt (Hinweis: Muster `libpcre.so*` ohne Treffer, gilt nur für Ubuntu 22.04); Selbsttest des Programms aus dem Archiv bestanden (Version 0.1.0, 23 Lizenzhinweise).
- Befund: Ordner im Archiv hatten Modus 0775 (umask des Bau-Rechners). `make_archive` nimmt jetzt Gruppe und anderen das Schreibrecht (`mode & ~0o022`), Test ergänzt.
- `install-menu-entry.sh` mit eigenem `XDG_DATA_HOME`: Eintrag mit maskiertem `Exec` (Pfad mit Leerzeichen), `desktop-file-validate` ohne Meldung, `--remove` entfernt Eintrag und Symbole. Zurück bleiben nur die Cache-Dateien, die `update-desktop-database` bzw. `gtk-update-icon-cache` selbst anlegen (`mimeinfo.cache`, `icon-theme.cache`); sie gehören zum System, nicht zum Skript (SC-007).
- Offen für den Entwickler (quickstart.md 3 und 5): einmal ohne eigenes `XDG_DATA_HOME` im echten Startmenü anlegen, starten und entfernen.

### Nachtrag 22.12.2026: Abweichungen vom Plan

- `notes.archive_folder_name` (Name des obersten Ordners) und `build.write_share` (Desktop-Eintrag und Symbole, gemeinsam für AppDir und Archiv) sind neue Hilfsfunktionen, im Plan nicht einzeln genannt.
- Release-Text, README und `README.txt` nennen `sha256sum -c SHA256SUMS --ignore-missing`: Anwender laden meist nur ein Paket herunter, ohne die Option meldet `sha256sum` die drei anderen als fehlend.
- README (beide Sprachen) weist darauf hin, dass tar.gz und aarch64 erst mit dem ersten Release nach 0.1.0 erscheinen; die Seite „latest“ zeigt bis dahin nur das x86_64-AppImage.
- Eintrag des Skripts in der Bestandsliste mit der Version „wie die Anwendung“ (die Liste erlaubt nur die Platzhalter `{python}` und `{qt}`).

### Nachtrag 22.12.2026 (T024): erster Probebau auf GitHub

- Lauf 51057329681 (`workflow_dispatch` ohne Tag, `master` ba0fdb1): `pruefen` grün; `bauen (linux, x86_64, ubuntu-22.04)` grün (Bau, Bestandsprüfung am entpackten Archiv, beide Starttests), rund 1,5 Minuten; `bauen (linux, aarch64, ubuntu-24.04-arm)` baute AppImage und tar.gz und scheiterte dann wie erwartet an `bestand_pruefen`: `libICE.so.6`, `libSM.so.6`, `libbsd.so.0`, `libmd.so.0` und `libuuid.so.1` ohne Eintrag (Annotation „Bestandsliste“). Qt for Python für aarch64 bindet für X11 die Sitzungsverwaltung (libSM/libICE, dazu libuuid) ein; libbsd und libmd hängen unter 24.04 an den X11-Hilfsbibliotheken.
- Behoben: Einträge „libICE und libSM“ (`ice-sm.txt`), „libbsd“, „libmd“ und „libuuid (util-linux)“ mit den Copyright-Dateien genau der Paketversionen aus Ubuntu 24.04 (Launchpad: libice 2:1.0.10-1build3, libsm 2:1.2.3-1build3, libbsd 0.12.1-1build1.1, libmd 1.1.0-2build1.1, util-linux 2.39.3-9ubuntu6.7; Texte von changelogs.ubuntu.com).
- Zweiter Probebau, Lauf 51061695978 (`master` 3fc726d): alle Schritte grün, auf beiden Architekturen Bau, `bestand_pruefen` am entpackten Archiv und die Starttests von AppImage und Archiv-Programm; `veroeffentlichen` übersprungen, kein Tag, kein Release. Artefakte `release-linux-x86_64` 115 MiB und `release-linux-aarch64` 113 MiB (je AppImage und tar.gz, jedes Paket deutlich unter 200 MB, SC-006). Lauf insgesamt 4,5 Minuten (SC-005: ≤ 45 min), die beiden Bauten parallel je rund 1,5 Minuten. Keine Annotationen.

### Nachtrag 22.12.2026 (T025): Prüfung von Hand

- x86_64: Der Entwickler hat das tar.gz aus dem zweiten Probebau (Artefakt `release-linux-x86_64`) auf dem eigenen System entpackt und gestartet; das Programm läuft, `install-menu-entry.sh` legt den Eintrag im echten Startmenü an, `--remove` entfernt ihn wieder (SC-002, SC-007).
- arm64: kein ARM-System mit glibc ≥ 2.39 zur Hand; die Prüfung von Hand steht als offener Punkt in `docs/OFFENE_PUNKTE.md` („arm64-Pakete von Hand prüfen“). Im Workflow bestehen beide aarch64-Pakete den Selbsttest.
