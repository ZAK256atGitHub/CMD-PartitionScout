# Research: Release für Linux

## R1 Packwerkzeug

- **Decision**: PyInstaller im Modus „onedir“ (ein Ordner mit Startprogramm und einzelnen Bibliotheken), daraus ein AppImage mit `appimagetool` (R5). Version fest in einer eigenen Bau-Vorgabe `packaging/requirements-build.txt` (`pyinstaller==6.21.0` samt `pyinstaller-hooks-contrib`, genaue Version beim Umsetzen mit `pip index versions` ermitteln und eintragen).
- **Rationale**: FR-006, FR-016. PyInstaller kann Windows, macOS und Linux, bringt Hooks für PySide6 mit und kann Python 3.14 seit 6.15 (Changelog „Add Python 3.14 support“, 6.21.0 vom 13.06.2026 nennt 3.14 und 3.15). Im Modus „onedir“ liegen die Qt-Bibliotheken als eigene `.so`-Dateien vor, die man nach `--appimage-extract` austauschen kann (Bedingung der LGPL v3). Qt for Python dokumentiert PyInstaller als Weg zur Verteilung.
- **Alternatives considered**: Nuitka – übersetzt nach C, längere Bauzeit und ein C-Compiler im Workflow, Gewinn für eine kleine GUI-Anwendung gering; Briefcase – eigenes Projektformat, die Briefcase-Dokumentation rät von AppImage ab und empfiehlt Flatpak oder System-Pakete (beim Umsetzen nicht weiter verfolgt); `pyside6-deploy` (Nuitka-basiert) – gleiche Nachteile wie Nuitka; PyInstaller „onefile“ – entpackt bei jedem Start in ein Temp-Verzeichnis, doppelt verpackt im AppImage, Qt-Bibliotheken nicht austauschbar.

## R2 Bau-System und Python-Version

- **Decision**: Bau auf `ubuntu-22.04` mit `actions/setup-python@v7`, `python-version: "3.14"` (die Version der Lock-Datei). Als erste Aufgabe der Umsetzung prüft ein Probelauf (Workflow von Hand starten, nur Bau ohne Release), dass 3.14 dort installierbar ist. Fällt das aus, weicht der Bau auf 3.13 aus und die Lock-Datei wird für 3.13 geprüft (eigener Vermerk in OFFENE_PUNKTE).
- **Rationale**: FR-007. Das AppImage läuft nur auf Systemen, deren C-Bibliothek (glibc) mindestens so neu ist wie die des Bau-Systems; 22.04 hat glibc 2.35, damit laufen Ubuntu 22.04+, Debian 12+, Fedora ab 36 und aktuelle Rolling-Distributionen. Die PySide6-Wheels (manylinux_2_28) laufen dort. `actions/python-versions` baut Python für jede unterstützte Ubuntu-Version, also auch 22.04.
- **Risiko**: GitHub stellt ältere Runner nach einigen Jahren ein (20.04 im April 2025). Wird 22.04 abgekündigt, muss der Bau auf ein Container-Abbild mit älterer glibc wechseln; Eintrag in OFFENE_PUNKTE.
- **Alternatives considered**: `ubuntu-24.04` – glibc 2.39 schließt 22.04 und Debian 12 aus; Bau in einem manylinux-Container – ältere glibc, aber Python und Qt-Systembibliotheken müssten selbst eingerichtet werden, mehr Aufwand als nötig.

## R3 Installation im Bau (nur, was die Anwendung braucht)

- **Decision**: Im Bau-Job wird nicht das Metapaket `PySide6` installiert, sondern nur `PySide6_Essentials` und `shiboken6`, beide mit `--no-deps` in genau der Version aus `requirements-lock.txt` (das Bau-Werkzeug liest sie aus der Lock-Datei, R6). Dazu die Anwendung selbst nicht-editierbar mit `pip install --no-deps .` und die Bau-Vorgabe aus R1.
- **Rationale**: FR-007, SC-006. Die Anwendung nutzt nur `QtCore`, `QtGui` und `QtWidgets` (geprüft mit grep über `src/`), dazu das SVG-Bildformat-Plugin für das Symbol; alles in `PySide6_Essentials`. Das Metapaket zieht `PySide6_Addons`, `PySide6_WebEngine` und `PySide6_Pdf` nach (mehrere hundert MB), die PyInstaller zwar meist nicht einsammelt, die aber Bauzeit kosten und Fehlerquellen sind. Nicht-editierbar, damit die Paket-Metadaten (Version) für PyInstaller greifbar sind (R7).
- **Alternatives considered**: `pip install . -c requirements-lock.txt` – installiert das Metapaket samt Addons; eigene Lock-Datei nur für den Bau – zweite Quelle für die Qt-Version, läuft auseinander.

## R4 Prüfen vor dem Bau

- **Decision**: Eigener Job `pruefen` auf `ubuntu-24.04` mit genau den Schritten der CI (Spec 035: Systembibliotheken, `pip install -e ".[dev]" -c requirements-lock.txt`, `python -m tools.check`) und zusätzlich `python -m tools.release version_pruefen <Tag>`. Der Bau-Job hängt davon ab (`needs`).
- **Rationale**: FR-008. Getrennt vom Bau, weil die Prüfung die volle Entwicklungsumgebung braucht (R3 installiert bewusst weniger) und weil später Windows/macOS-Bauten dieselbe Prüfung nur einmal brauchen. Gleiche Befehle wie in `check.yml`, damit ein Test (FR-018) beide gemeinsam prüfen kann.
- **Alternatives considered**: auf eine grüne CI auf der Projektseite warten – braucht API-Abfragen und Zeitabhängigkeit; Prüfung im Bau-Job – vermischt die beiden Umgebungen.

## R5 AppImage erzeugen

- **Decision**: `appimagetool` aus `AppImage/appimagetool` (bettet die statisch gelinkte Laufzeit aus `AppImage/type2-runtime` ein, daher braucht das Zielsystem kein `libfuse2`). Download einer festen Release-Datei mit Prüfung der SHA-256-Summe, beides als Konstanten im Bau-Werkzeug. Gibt es dort nur den beweglichen Stand „continuous“, wird stattdessen die Laufzeit aus einem festen Release von `type2-runtime` geladen (ebenfalls mit Prüfsumme) und das AppImage mit `mksquashfs` und Voranstellen der Laufzeit selbst zusammengesetzt (genau das macht `appimagetool`). Im Workflow und beim Starttest wird `--appimage-extract-and-run` bzw. `APPIMAGE_EXTRACT_AND_RUN=1` genutzt, weil auf dem Runner FUSE nicht sicher verfügbar ist.
- **AppDir**: `AppRun` (Verweis auf das PyInstaller-Startprogramm `usr/bin/cmd-partitionscout/cmd-partitionscout`), `cmd-partitionscout.desktop`, `cmd-partitionscout.png` (256 px aus Spec 036) und `usr/share/icons/hicolor/<Größe>/apps/cmd-partitionscout.png` für alle Größen, dazu `scalable/apps/cmd-partitionscout.svg`.
- **Rationale**: FR-009. Desktop-Name `cmd-partitionscout` passt zu `QGuiApplication.setDesktopFileName` (Spec 036), damit Wayland das Symbol zuordnet. Eine feste Version mit Prüfsumme macht den Bau wiederholbar und schützt vor ausgetauschten Downloads.
- **Alternatives considered**: `linuxdeploy` mit Qt-Plugin – sammelt Qt selbst ein, kollidiert mit dem, was PyInstaller schon einsammelt; `python-appimage` – liefert nur Python, nicht die Anwendung.

## R6 Bau-Werkzeug `tools.release`

- **Decision**: Neues Paket `tools/release/` mit `python -m tools.release` und den Befehlen `version_pruefen TAG`, `bauen` (PyInstaller, AppDir, AppImage, Prüfsummen in `dist/release/`), `bestand_pruefen ORDNER` (R9) und `notizen VERSION` (Text des Releases, R10). Der Workflow ruft nur diese Befehle auf; ausgeben und melden auf Deutsch, Code und Kommentare englisch.
- **Rationale**: Die Logik liegt testbar in Python statt in YAML; der Entwickler kann denselben Bau lokal ausführen (auf seinem neueren System ist das Ergebnis nur dort lauffähig, für den Test genügt das). Muster wie `tools.check` und `tools.publish`.
- **Alternatives considered**: Shell-Schritte im Workflow – nicht testbar, später für Windows doppelt.

## R7 Version im Paket

- **Decision**: PyInstaller-Spec-Datei `packaging/cmd-partitionscout.spec` sammelt die Metadaten der Anwendung mit `copy_metadata("cmd-partitionscout")` ein; `application_version()` funktioniert damit im Paket unverändert über `importlib.metadata`. `version_pruefen` vergleicht Tag (`v` + Version) mit `[project] version` in `pyproject.toml` und mit dem Muster `^\d+\.\d+\.\d+$`.
- **Rationale**: FR-008, FR-013. `pyproject.toml` bleibt die einzige Quelle der Version. Ohne eingesammelte Metadaten zeigt das „Über“-Fenster „unbekannt“; der Selbsttest (R8) fängt das ab.
- **Alternatives considered**: Version zusätzlich als Konstante im Code – zweite Quelle; `setuptools-scm` aus dem Tag – Tag entsteht erst nach dem Senden, der Stand auf `master` hätte keine eindeutige Version.

## R8 Starttest des Pakets

- **Decision**: Umgebungsvariable `CMD_PS_SELBSTTEST=1`: `app.main()` baut das Hauptfenster wie gewohnt auf und beendet sich nach dem ersten Durchlauf der Ereignisschleife. Vorher prüft es, dass die Version nicht „unbekannt“ ist, jeder Lizenzhinweis seinen Text liefert und das Symbol nicht leer ist; es gibt eine Zeile „Selbsttest bestanden: CMD PartitionScout 0.1.0, N Lizenzhinweise“ bzw. die Gründe des Scheiterns aus, Exit-Code 0 bzw. 1. Der Workflow startet das fertige AppImage mit `QT_QPA_PLATFORM=offscreen` und `APPIMAGE_EXTRACT_AND_RUN=1`, mit einer Zeitgrenze von 60 s.
- **Rationale**: FR-010, FR-013, FR-014. Prüft das echte Paket (nicht den Quelltext): fehlende Plugins, Bibliotheken, Metadaten oder Lizenztexte fallen auf, bevor ein Release entsteht. Eine Umgebungsvariable statt einer Kommandozeilen-Option, weil die Anwendung bisher keine Optionen hat (Qt bekommt `sys.argv`) und Anwender sie nicht sehen sollen; das Muster `CMD_PS_…` gibt es schon.
- **Alternatives considered**: AppImage mit `timeout` starten und „läuft noch“ als Erfolg werten – prüft weder Version noch Lizenzen und meldet einen hängenden Start als Erfolg.

## R9 Bestandsliste und Lizenzhinweise

- **Decision**: `packaging/licenses/inventory.json` (Format in [contracts/inventory.md](contracts/inventory.md)) mit je Bestandteil Name, Version (fest oder Platzhalter `{python}`/`{qt}`), Lizenzname, Bezugsquelle, Datei des Lizenztexts und Dateimustern der mitgelieferten Dateien; die Texte liegen daneben. Die Spec-Datei legt Liste und Texte im Paket unter `cmd_partitionscout/bundle_licenses/` ab. `about_info.license_notices()` hängt die Einträge an, **nur** wenn `sys.frozen` gesetzt ist und die Liste im Paket liegt; aus dem Quelltext bleibt die Liste wie heute (US3 Szenario 2). `bestand_pruefen` geht alle Dateien des PyInstaller-Ordners durch (`.so*`, ausführbare Dateien) und meldet jede, die kein Muster trifft; Dateien der Anwendung und der bisherigen Einträge (Qt, PySide6) sind über Muster abgedeckt.
- **Erwartete Bestandteile** (vollständig ermittelt beim ersten Bau mit `bestand_pruefen`): Python (PSF-Lizenz) samt der von Python gebündelten Bibliotheken (OpenSSL, libffi, zlib, bzip2, xz/liblzma, expat, mpdecimal, SQLite – je nach Python-Bau auch als Teil des Python-Lizenztexts), Drittbestandteile von Qt (fest in Qt eingebaut: z. B. zlib, libpng, libjpeg, FreeType, HarfBuzz, PCRE2, md4c, Double-conversion; mitgeliefert: ICU), von PyInstaller eingesammelte Systembibliotheken aus Ubuntu 22.04 (z. B. libxcb-*, libxkbcommon, libfontconfig, libdbus, libglib), der Startprogramm-Teil von PyInstaller (GPL v2 mit Ausnahme für den Bootloader) und die AppImage-Laufzeit (MIT, enthält squashfuse/libfuse-Teile mit eigenen Lizenzen).
- **Qt-Drittbestandteile**: ein Eintrag „Drittbestandteile von Qt“ mit einem zusammengefassten Text `qt-third-party.txt`, erzeugt einmal je Qt-Version aus den `qt_attribution.json` der Qt-Quellen der mitgelieferten Module (`qtbase`, `qtsvg`, `qtwayland`) mit einem Entwickler-Skript (`python -m tools.release qt_hinweise QTQUELLEN`) und eingecheckt. Die Liste vermerkt die Qt-Version, für die der Text erzeugt wurde; `bestand_pruefen` endet rot, wenn das Paket eine andere Qt-Version enthält.
- **Rationale**: FR-014, FR-015, SC-004. Eine maschinenlesbare Liste ist zugleich Quelle der Anzeige und der Prüfung; damit kann ein neuer Bau keinen Bestandteil ohne Hinweis mitbringen. Nur im Paket, weil nur dann diese Bestandteile von uns verteilt werden.
- **Alternatives considered**: von Hand gepflegte Liste ohne Prüfung – veraltet unbemerkt beim nächsten Update; alle Systembibliotheken vom Bündeln ausschließen – das AppImage liefe dann nur, wo sie installiert sind, widerspricht US2.

## R10 Release anlegen

- **Decision**: Job `veroeffentlichen` (hängt vom Bau ab, einziger Job mit `permissions: contents: write`), lädt die Bau-Ergebnisse (Artefakte des Workflows) und nutzt die auf dem Runner vorhandene `gh`-CLI mit `GITHUB_TOKEN`: Gibt es zum Tag ein veröffentlichtes Release, endet der Job grün ohne Änderung. Gibt es einen Entwurf (von einem abgebrochenen Lauf), wird er gelöscht. Dann `gh release create v<Version> --draft --verify-tag --title v<Version> --notes-file …` mit AppImage und `SHA256SUMS`, danach `gh release edit --draft=false`.
- **Rationale**: FR-011, FR-012, Edge Cases. Erst als Entwurf mit allen Dateien, dann veröffentlichen: so ist ein Release nie halb sichtbar. `--verify-tag` verhindert, dass `gh` einen fehlenden Tag selbst anlegt. Keine Action von Dritten.
- **Text**: kurz, deutsch und englisch, erzeugt von `tools.release notizen`: Version, Download, Start in drei Schritten, Hinweis auf FUSE, Mindestanforderung, Link zur README.
- **Alternatives considered**: `softprops/action-gh-release` – Action von Dritten mit Schreibrechten; Release direkt veröffentlichen und Dateien nachladen – kurzzeitig unvollständig sichtbar.

## R11 Auslöser des Workflows

- **Decision**: `on: push: tags: ["v[0-9]+.[0-9]+.[0-9]+"]` und `workflow_dispatch` mit Eingabe `tag` (optional). Mit Tag wird dieser ausgecheckt und wie beim Push verfahren; ohne Tag ist es ein **Probebau** von `master`: `version_pruefen` und der Job `veroeffentlichen` entfallen, das AppImage (Name mit Zusatz `-probe`) liegt nur als Artefakt des Laufs vor. So lässt sich der Bau auf GitHub (Python 3.14 auf 22.04, R2) vor dem ersten Tag prüfen, ohne ein Release oder einen Tag zu erzeugen. `concurrency: group: release-<tag>`, ohne Abbrechen laufender Läufe.
- **Rationale**: FR-005. Das Muster der Tags entspricht dem Pre-Push-Schutz (R13). Kein Push auf Branches, kein Zeitplan. Ein laufender Release-Lauf wird nicht abgebrochen, ein zweiter für denselben Tag wartet und erkennt dann das fertige Release (R10).
- **Alternatives considered**: Auslösen über `release: published` – das Release müsste schon vorher existieren.

## R12 Release-Befehl `release_erstellen`

- **Decision**: Neuer Befehl `python -m tools.publish release_erstellen [--yes] [--config DATEI]`. Ablauf: (1) `git fetch origin master --tags`; (2) lokaler `master` gleich `origin/master`, sonst Abbruch; (3) Version mit `git show master:pyproject.toml` und `tomllib`, Muster `MAJOR.MINOR.PATCH`; (4) Tag `v<Version>` weder lokal (`git rev-parse`) noch auf GitHub (`git ls-remote --tags origin`); (5) Anzeige von Version, Commit und Commit-Nachricht, Rückfrage „Release v0.1.0 erstellen? [j/N]“ (außer `--yes`); (6) `git tag -a v<Version> -m "CMD PartitionScout <Version>" master` mit `GIT_COMMITTER_NAME`/`GIT_COMMITTER_EMAIL` aus der No-Reply-Identität der Einstellungsdatei (wie `an_GitHub_senden`, sonst landet die private Adresse aus der Git-Konfiguration als „Tagger“ im öffentlichen Tag); (7) `git push origin refs/tags/v<V>:refs/tags/v<V>` ohne Force, ohne `--follow-tags`; scheitert es, `git tag -d` und Exit 3; (8) Hinweis auf die Actions-Seite. Exit-Codes wie die übrigen Befehle (0, 2 Vorbedingungen, 3 Senden gescheitert, 130).
- **Rationale**: FR-001, FR-002, Edge Cases. Der Abgleich mit GitHub direkt vor dem Tag stellt sicher, dass der getaggte Commit öffentlich und geprüft ist. Kommentierter Tag mit Tagger und Datum, damit auf GitHub sichtbar ist, wann und von wem.
- **Alternatives considered**: leichter Tag – kein Tagger/Datum; Tag auf `develop` – nie öffentlich.

## R13 Pre-Push-Schutz für Tags

- **Decision**: `guard.check_updates` erlaubt zusätzlich ein Update, wenn `local_ref == remote_ref`, beide `refs/tags/v<MAJOR>.<MINOR>.<PATCH>` (Muster als Konstante, gemeinsam mit `release_erstellen` und dem Test des Workflows), `remote_sha` null (Neuanlage) und der Commit hinter dem Tag (`git rev-parse <sha>^{commit}`) ein Vorfahr von oder gleich `refs/remotes/origin/master` ist. Abgelehnt mit eigener Meldung: anderer Tag-Name, bestehender Tag (Ändern), Löschen, Commit nicht auf `master` von GitHub. Die Prüfung auf private Daten in `run_pre_push` läuft auch für den getaggten Stand (Meldung nennt den Tag statt „master“); sie ist billig und schadet nicht. Der Marker des Hooks bleibt gleich, weil sich nur der Python-Teil ändert.
- **Rationale**: FR-003, FR-004, SC-005. `origin/master` ist nach dem `fetch` in R12 aktuell; wer von Hand pusht, ohne zu holen, bekommt im Zweifel eine Ablehnung statt eines falschen Durchlasses. `an_GitHub_senden` bleibt bei `--no-follow-tags` (FR-004).
- **Alternatives considered**: Abfrage von GitHub im Hook – Hook liefe übers Netz; jeden Tag erlauben – öffnet beliebige Namen und Commits.

## R14 Tests

- **Decision**: `tests/test_publish_release.py` (Release-Befehl mit Bare-Repo wie `publish_helpers.py`: Erfolg, Abbrüche aus R12, Zurücknehmen bei gescheitertem Push, Tagger ist die No-Reply-Identität); `tests/test_publish_guard.py` erweitert (Tag-Regeln aus R13, mit echtem `git push` gegen den eingerichteten Hook); `tests/test_release_workflow.py` (Textprüfung des Workflows: Auslöser, Rechte je Job, `ubuntu-22.04` im Bau, Lock-Datei, `tools.check`, gleiche Schritte wie `check.yml`, Tag-Muster wie im Schutz); `tests/test_release_tool.py` (`version_pruefen`, `notizen`, `bestand_pruefen` mit erfundenem Dateibaum, Lesen der Qt-Version aus der Lock-Datei); `tests/test_release_inventory.py` (Liste gültig, alle Textdateien vorhanden, keine doppelten Namen); `tests/test_about_info.py` erweitert (mit `sys.frozen` und Liste: zusätzliche Einträge, Platzhalter ersetzt; ohne: unverändert); `tests/test_selbsttest.py` (Selbsttest aus dem Quelltext mit offscreen: Erfolg; mit erzwungener Version „unbekannt“: Exit 1). Der Bau selbst (PyInstaller, AppImage) läuft nicht in `tools.check`, sondern nur im Workflow und lokal von Hand (quickstart.md).
- **Rationale**: FR-017, FR-018. Ohne Netz und ohne PyInstaller in den normalen Tests; die echten Bauten prüft der Workflow mit dem Starttest.

## R15 Analyse-Log, Dokumentation, offene Punkte

- **Decision**: Analyse-Log nicht betroffen (die Auswertung und `analyse_disk_set` ändern sich nicht; Version und Lizenzen im „Über“-Fenster gehören nicht zum Log). README (beide gemeinsam): Abschnitt „Installation“ beginnt mit dem AppImage (Link auf `/releases/latest`, `chmod +x`, Start, Mindestanforderung glibc 2.35 / Ubuntu 22.04, ohne FUSE `--appimage-extract-and-run`), danach wie bisher aus dem Quelltext. `docs/VEROEFFENTLICHEN.md`: Abschnitt „Release“ (Version erhöhen, senden, `release_erstellen`, Lauf ansehen, roter Lauf → Fehler beheben, neue PATCH-Version), Befehlstabelle ergänzt, Aussagen „ohne Tags“ angepasst. CLAUDE.md: „Tags nur mit `python -m tools.publish release_erstellen` und nur auf ausdrücklichen Wunsch des Entwicklers; keine Tags von Hand“. `docs/OFFENE_PUNKTE.md`: Release-Punkt Linux erledigt, Windows/macOS offen; Lock-Datei-Punkt: Release-Bau mit 3.14 auf 22.04; neuer Punkt „Ablösung von ubuntu-22.04“ (R2).
- **Rationale**: FR-019, CLAUDE.md-Regeln (README gemeinsam, offene Punkte pflegen, Analyse-Log prüfen).

## Nachtrag 22.12.2026 (T002): ermittelte Versionen

- PyInstaller 6.22.3 und `pyinstaller-hooks-contrib` 2026.11 (`pip index versions`), fest in `packaging/requirements-build.txt`.
- Python 3.14.11 gibt es im Manifest von `actions/python-versions` für Linux x64 auf 22.04, 24.04 und 26.04; der Bau auf `ubuntu-22.04` mit 3.14 ist damit möglich (R2, kein Ausweichen auf 3.13 nötig).
- `appimagetool` hat feste Releases: 1.9.1 vom 18.11.2025, `appimagetool-x86_64.AppImage`, SHA-256 `ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0`. Es lädt die Laufzeit aber beim Bauen selbst aus dem beweglichen Stand „continuous“ von `type2-runtime`; deshalb wird die Laufzeit zusätzlich fest geladen und mit `--runtime-file` übergeben: `type2-runtime` Release 20251108, `runtime-x86_64`, SHA-256 `2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d` (Prüfsummen aus dem Feld `digest` der GitHub-API).
- Actions: `actions/upload-artifact@v7` (v7.0.2), `actions/download-artifact@v8` (v8.0.2); `actions/checkout@v7` und `actions/setup-python@v7` wie in `check.yml`.

## Nachtrag 22.12.2026 (T023, T032): lokaler Probebau

- Erster Bau ohne Auswahl: 56 MiB, PyInstaller sammelte über das Plattformthema `libqgtk3.so` und die Plugins eglfs, vnc, linuxfb, minimal und vkkhrdisplay GTK 3, Cairo, Pango, ATK, Kerberos, systemd und weitere ein (über 120 Bibliotheken).
- Entscheidung: Die Spec-Datei behält nur die Qt-Plugins, die die Anwendung braucht (Plattformen xcb, wayland, offscreen; xcb-GL-Integration, Wayland-Plugins, Bildformate, Symbol-Engines, Eingabekontexte, Plattformthema xdgdesktopportal) und dünnt die Bibliotheken danach mit den direkten Abhängigkeiten (`DT_NEEDED`, eigener ELF-Leser `tools/release/elf.py`) aus. `get_imports` von PyInstaller liefert dagegen alle Abhängigkeiten wie `ldd`, auch die nicht mitgelieferter Bibliotheken.
- Nie mitgeliefert, sondern vom System genommen: `libstdc++`, `libgcc_s` (eine ältere mitgelieferte C++-Laufzeit stört Grafiktreiber neuerer Systeme), `libdbus-1` (zöge unter 22.04 systemd, libgcrypt, lz4 und libcap nach), `libfontconfig` und `libfreetype` (müssen zur Schriftkonfiguration des Systems passen). Alle fünf sind auf jedem Linux-Desktop vorhanden.
- Ergebnis: AppImage 43 MiB, 98 Dateien im PyInstaller-Ordner, 20 Einträge in der Bestandsliste, Selbsttest besteht offscreen und unter X11; Qt-Bibliotheken liegen nach `--appimage-extract` einzeln vor und der Start über `AppRun` funktioniert (FR-016). Bau lokal rund 15 s.
- Wayland konnte in der Arbeitsumgebung nicht geprüft werden (nur X11, `DISPLAY=:10.0`); das Plugin `libqwayland.so` ist im Paket und wird von Qt gefunden. Prüfung von Hand in einer Wayland-Sitzung bleibt offen (quickstart.md 5).
- Lizenztexte: Copyright-Dateien der Ubuntu-Pakete (`/usr/share/doc/<paket>/copyright`, aus einer neueren Ubuntu-Version; die Lizenzen sind dieselben), ergänzt um referenzierte Volltexte (Apache 2.0 für OpenSSL, LGPL 2.1 für GLib und libfuse); ICU-Lizenz aus `icu4c/LICENSE` (release-73-2); Python aus `LICENSE.txt` der Python-Installation; PyInstaller aus `COPYING.txt`; AppImage-Laufzeit aus der `LICENSE` von type2-runtime samt Liste der statisch gelinkten Teile (libfuse 3.15.0, squashfuse 0.5.2, zstd, zlib, musl, mimalloc).
- Die Copyright-Dateien enthalten öffentliche Adressen und Namen der Upstream-Autoren; einige Vornamen gleichen zufällig dem lokalen Benutzernamen. Die Prüfung auf private Daten erlaubt deshalb in `packaging/licenses/*.txt` die Fundarten E-Mail und Benutzername (`rules.THIRD_PARTY_LICENSE_KINDS`, `rules.is_third_party_license_text`); Home-Pfade, Schlüssel und Suchbegriffe bleiben Funde.
- Der Bau auf ubuntu-22.04 im Workflow kann andere Bibliotheken einsammeln als der lokale Bau; `bestand_pruefen` meldet dann die fehlenden Einträge (erster Probebau auf GitHub, T040).

## Nachtrag 22.12.2026 (T039): Abweichungen vom Plan

- **Neue Dateien, im Plan nicht einzeln genannt:** `tools/release/elf.py` (Liste `DT_NEEDED`, Ausdünnen der Bibliotheken), `tools/release/notes.py` (Dateiname des AppImage, Text des Releases), `tools/release/qt_notices.py` (Lizenzhinweise aus `qt_attribution.json`), `tools/release/inventory.py` (Bestandsliste und Prüfung), `packaging/launcher.py` (Einstieg für PyInstaller), `src/cmd_partitionscout/self_test.py` (Selbsttest), `packaging/requirements-build.txt` (feste Versionen von PyInstaller und Hooks).
- **Ausdünnen und `NEVER_SHIPPED`** in `packaging/cmd-partitionscout.spec`: siehe Nachtrag T023/T032; nicht im Plan vorgesehen, aber nötig für Größe und Lizenzumfang.
- **Regel für Lizenztexte** in `tools/publish/rules.py` und `scan.py` (E-Mail und Benutzername in `packaging/licenses/*.txt`): nicht im Plan, ergab sich aus den Copyright-Dateien.
- **Bau-Umgebung:** `bauen` prüft nur und bricht bei Abweichungen ab; `--installieren` richtet sie ein (Befund U1 der Analyse). quickstart.md Abschnitt 2 entsprechend angepasst.
- **Dokumentation:** Der Ablauf eines Release steht in `docs/VEROEFFENTLICHEN.md` (Abschnitt „Release erstellen“); CLAUDE.md erlaubt Tags nur über `release_erstellen`.
- **Mutationstests (T038):** `tools/publish/` gehört nicht zum Mutationsumfang (nur `partition_table`, `disk_set`, `dev_block`); kein Lauf nötig.

## Nachtrag 22.12.2026 (T040): erster Probebau auf GitHub

- Lauf 51018395836 (`workflow_dispatch` ohne Tag, `master` c5868da): `pruefen` grün; `bauen` baute das AppImage (56 MiB, Python 3.14.11 aus `setup-python` auf Ubuntu 22.04.5), scheiterte dann an `bestand_pruefen`: `_internal/libpcre.so.3` ohne Eintrag. GLib 2.72 aus Ubuntu 22.04 hängt noch an PCRE 8.39 (libpcre3), der lokale Bau auf neuerem System an PCRE2. Hinweise ohne Fehler: `libexpat`, `libpcre2-*`, `libatomic` kamen unter 22.04 nicht ins Paket (die Einträge bleiben für lokale Bauten).
- Behoben: Eintrag „PCRE“ mit `pcre.txt` (Copyright-Datei von libpcre3 2:8.39-13ubuntu0.22.04.1, BSD-3-Clause).
- Das Protokoll eines Jobs gibt GitHub nur angemeldet heraus. `bestand_pruefen` schreibt seine Fehler im Workflow deshalb zusätzlich als Annotation (`::error title=Bestandsliste::…`), die sich über die öffentliche API lesen lässt.
- appimagetool warnte, dass `Categories=Utility;System;` zwei Hauptkategorien enthält (Eintrag erscheint womöglich doppelt im Menü); jetzt `Categories=Utility;`.
- Zweiter Probebau, Lauf 51021767175 (`master` 3a4eb5f): alle Schritte grün, auch `bestand_pruefen` und der Starttest des AppImage auf Ubuntu 22.04; `veroeffentlichen` übersprungen, kein Tag, kein Release. Artefakt `release-linux` 55 MiB, Lauf insgesamt rund 4 Minuten (SC-001: ≤ 30 min).

## Nachtrag 22.12.2026 (T041): Release v0.1.0

- Der Entwickler hat das AppImage des zweiten Probebaus auf dem eigenen System gestartet: läuft.
- `python -m tools.publish release_erstellen --yes`: Tag `v0.1.0` (kommentiert, No-Reply-Identität) auf `master` 3a4eb5f; der Pre-Push-Schutz prüfte den Tag mit 0 Funden.
- Der Workflow veröffentlichte das Release rund 6 Minuten nach dem Tag mit `CMD-PartitionScout-0.1.0-x86_64.AppImage` (56 MiB) und `SHA256SUMS`. Nachgeprüft ohne Anmeldung: `sha256sum -c` OK, Selbsttest des heruntergeladenen AppImage bestanden (Version 0.1.0, 23 Lizenzhinweise).
