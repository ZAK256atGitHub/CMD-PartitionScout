![CMD PartitionScout – Bringt Licht ins Dunkel.](docs/images/banner-de.png)

# CMD PartitionScout

[English](README.md) | **Deutsch**

CMD PartitionScout ist eine Desktop-Anwendung, die zeigt, was in einem Abbild einer CMD HD steckt. Die CMD HD ist das Festplattenlaufwerk für den Commodore 64 und 128, das Creative Micro Designs (CMD) ab 1990 hergestellt hat. Die Anwendung liest den Konfigurationsblock und die Partitionstabelle des Abbilds und zeigt jede Partition in einer Tabelle und als Grafik. Ein Analyse-Log erklärt Schritt für Schritt, wie die Datei ausgewertet wurde.

![Hauptfenster mit einem Abbild aus drei Laufwerken: Partitionstabelle, Laufwerke als Grafik, Legende](docs/images/main-window.png)

## Funktionen

- **Abbilder öffnen:** CMD-HD-Abbilder (`.dhd`) samt den Dateien weiterer SCSI-Laufwerke (`.S<ID><LUN>`) im selben Ordner, so wie der Emulator VICE sie ablegt. Solange eine Datei geöffnet ist, ist sie für andere Programme gesperrt.
- **Reiter „Partitionen“:** Alle Partitionen mit Nummer, Name, Typ, Start, Größe und dem Laufwerk, auf dem sie liegen, auch Partitionen über zwei Laufwerke. Reste gelöschter Partitionen stehen darunter als „gelöscht“.
- **Grafik:** Eine Zeile je Laufwerk, Partitionen farbig nach Typ, mit Legende. Sie kennzeichnet nicht zugeordnete Bereiche, Bereiche hinter dem Ende einer Datei und Bereiche, die HD-DOS nicht erreicht. Tabelle und Grafik teilen sich eine Auswahl.
- **Reiter „DevBlock“:** Die Felder des Konfigurationsblocks der CMD HD mit Offset, Rohwert und Bedeutung, dazu die Laufwerkstabelle (SCSI-ID und LUN jedes Laufwerks, Start und Größe).
- **Reiter „Analyse“:** Ein Log aller Schritte der Auswertung: Signatur der CMD HD suchen, Konfigurationsblock und Partitionstabelle lesen, Partitionen auf die Laufwerke verteilen. Jeder Eintrag hat eine Stufe (Info, Hinweis, Fehler) und springt auf Wunsch an die Stelle, die er beschreibt. Das Log lässt sich kopieren oder als Markdown speichern.

### Grenzen

- Bisher nur lesend: kein Anlegen, Löschen oder Bearbeiten von Partitionen, keine Änderung am Abbild.
- Der Inhalt von Partitionen (Verzeichnisse, Dateien) wird noch nicht angezeigt.
- Läuft unter Linux, Windows und macOS; entwickelt unter Linux, die automatischen Tests laufen auf allen dreien. Die macOS-Pakete sind noch nicht von Hand getestet.

## Hintergrund

Die CMD HD (HD Series) hängt am seriellen Bus des C64/C128 und speichert ihre Daten auf SCSI-Laufwerken. Ihr Betriebssystem HD-DOS liegt auf der Platte selbst. Am Anfang steht ein Konfigurationsblock mit Laufwerkstabelle und Signatur, danach eine Partitionstabelle mit bis zu 254 Partitionen der Typen Native, 1541, 1571, 1581, 1581 CP/M, Druckpuffer und Foreign.

Eine DHD-Datei ist eine blockgenaue Kopie einer ganzen CMD HD. Bei mehreren SCSI-Laufwerken legt VICE jedes weitere Laufwerk als eigene Datei neben die DHD-Datei, z. B. `disk.S10` für SCSI-ID 1, LUN 0.

- [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440) (englisch)
- [VICE-Handbuch, Abschnitt 1.4 „The disk drive emulation“](https://vice-emu.sourceforge.io/vice_1.html#SEC42) (CMD HD und LUN-Dateien, englisch)
- [C64-Wiki: Disk-Image](https://www.c64-wiki.de/wiki/Disk-Image)

## Installation und Start

### Windows: ZIP

Für Windows gibt es fertige ZIP-Dateien auf der [Release-Seite](https://github.com/ZAK256atGitHub/CMD-PartitionScout/releases/latest), ab dem ersten Release nach 0.1.0. Sie bringen Python und Qt mit, ohne Installation. Welche Datei passt, zeigt „Einstellungen“ → „System“ → „Info“ → „Systemtyp“:

| Datei | Systemtyp | Voraussetzung |
|---|---|---|
| `CMD-PartitionScout-<Version>-windows-x64.zip` | x64-basierter Prozessor (die meisten PCs mit Intel oder AMD) | Windows 10 Version 1809 oder neuer, Windows 11 |
| `CMD-PartitionScout-<Version>-windows-arm64.zip` | ARM-basierter Prozessor | Windows 11 |

1. Die ZIP-Datei herunterladen und ganz entpacken (Rechtsklick → „Alle extrahieren“). Aus der ZIP-Datei heraus startet das Programm nicht.
2. Im entpackten Ordner `cmd-partitionscout.exe` starten.

**Warnung beim ersten Start:** Windows zeigt womöglich „Der Computer wurde durch Windows geschützt“. Das Programm ist nicht digital signiert, deshalb kennt Windows den Herausgeber nicht. Mit „Weitere Informationen“ → „Trotzdem ausführen“ startet es.

**Download prüfen:** Dieser Befehl zeigt im Download-Ordner die Prüfsumme der Datei. Sie muss mit der in der Datei `SHA256SUMS` auf der Release-Seite übereinstimmen:

```bat
certutil -hashfile CMD-PartitionScout-<Version>-windows-x64.zip SHA256
```

- Meldet ein Virenscanner das Programm: Unsignierte, mit Python gepackte Programme werden manchmal irrtümlich gemeldet. Die Prüfsumme vergleichen und den Schutz nicht abschalten. Der Quelltext liegt in diesem Repo, und das Programm lässt sich auch [daraus starten](#aus-dem-quelltext).
- Meldet CMD PartitionScout, dass ein Abbild bereits von einem anderen Prozess gesperrt wird, hat ein anderes Programm (z. B. VICE) es zum Schreiben geöffnet. Das Abbild dort zuerst schließen.
- Zum Entfernen den Ordner löschen.
- Die Qt-Bibliotheken liegen als einzelne DLL-Dateien in `_internal\PySide6` und lassen sich dort austauschen (LGPL).

### Linux: AppImage oder tar.gz

Für Linux gibt es fertige Pakete auf der [Release-Seite](https://github.com/ZAK256atGitHub/CMD-PartitionScout/releases/latest). Sie bringen Python und Qt mit, ohne Installation. Welche Architektur nötig ist, zeigt `uname -m`:

| Datei | Architektur | Format |
|---|---|---|
| `CMD-PartitionScout-<Version>-x86_64.AppImage` | x86_64 (PCs und Notebooks mit Intel oder AMD) | AppImage |
| `CMD-PartitionScout-<Version>-x86_64.tar.gz` | x86_64 | tar.gz |
| `CMD-PartitionScout-<Version>-aarch64.AppImage` | aarch64 (ARM mit 64 Bit, z. B. Raspberry Pi 4/5) | AppImage |
| `CMD-PartitionScout-<Version>-aarch64.tar.gz` | aarch64 | tar.gz |

Die tar.gz-Dateien und die aarch64-Pakete gibt es ab dem ersten Release nach 0.1.0; 0.1.0 enthält nur das AppImage für x86_64.

Voraussetzung, dazu eine grafische Sitzung (X11 oder Wayland):

- x86_64: glibc 2.35 oder neuer (Ubuntu 22.04, Debian 12, Fedora 36 und neuer)
- aarch64: glibc 2.39 oder neuer (Ubuntu 24.04, Debian 13 bzw. Raspberry Pi OS auf dieser Basis, Fedora 40 und neuer). Ältere ARM-Systeme wie Raspberry Pi OS „bookworm“ werden nicht unterstützt, weil Qt for Python für ARM glibc 2.39 braucht. 32-Bit-Systeme ebenfalls nicht.

Den Download mit `sha256sum -c SHA256SUMS --ignore-missing` prüfen (die Datei `SHA256SUMS` liegt ebenfalls auf der Release-Seite).

**AppImage** – eine einzige Datei:

```bash
chmod +x CMD-PartitionScout-*.AppImage
./CMD-PartitionScout-*.AppImage
```

- Ohne FUSE (Meldung „Cannot mount AppImage“) startet es mit `./CMD-PartitionScout-*.AppImage --appimage-extract-and-run`.
- Für einen Menüeintrag mit Symbol eignet sich ein Werkzeug wie [Gear Lever](https://github.com/mijorus/gearlever) oder AppImageLauncher.
- Die Qt-Bibliotheken liegen im Paket als einzelne Dateien (LGPL): `--appimage-extract` entpackt es nach `squashfs-root/`, dort lassen sie sich austauschen; `squashfs-root/AppRun` startet das Ergebnis.

**tar.gz** – ein normaler Programmordner, ohne FUSE:

```bash
tar -xzf CMD-PartitionScout-*.tar.gz
./CMD-PartitionScout-*/cmd-partitionscout
```

- `./CMD-PartitionScout-*/install-menu-entry.sh` trägt das Programm für den eigenen Benutzer ins Startmenü ein (unter `~/.local/share`, ohne Administratorrechte); `--remove` entfernt den Eintrag wieder. Nach dem Verschieben des Ordners das Skript am neuen Ort noch einmal aufrufen.
- Ist das AppImage schon über Gear Lever o. Ä. im Menü, gibt es womöglich zwei Einträge; einen davon entfernen.
- Die Qt-Bibliotheken liegen als einzelne Dateien in `_internal/` und lassen sich dort austauschen (LGPL).

### macOS: DMG

Für macOS gibt es fertige DMG-Dateien auf der [Release-Seite](https://github.com/ZAK256atGitHub/CMD-PartitionScout/releases/latest), ab dem ersten Release nach 0.2.0. Sie bringen Python und Qt mit, ohne Installation. Welche Datei passt, zeigt Apple-Menü → „Über diesen Mac“:

| Datei | Über diesen Mac | Voraussetzung |
|---|---|---|
| `CMD-PartitionScout-<Version>-macos-arm64.dmg` | „Chip“: Apple M1 oder neuer (Apple Silicon) | macOS 14.4 oder neuer |
| `CMD-PartitionScout-<Version>-macos-x64.dmg` | „Prozessor“: Intel | macOS 14.4 oder neuer |

1. Die DMG-Datei herunterladen und öffnen, dann „CMD PartitionScout“ auf „Applications“ (Ordner „Programme“) ziehen.
2. Die App dort öffnen. macOS blockiert den ersten Start, weil die App nicht von Apple beglaubigt ist. Die Meldung schließen, ohne die App in den Papierkorb zu legen.
3. „Systemeinstellungen“ → „Datenschutz & Sicherheit“ öffnen und nach unten blättern. Neben dem Hinweis auf „CMD PartitionScout“ auf „Dennoch öffnen“ klicken und bestätigen. Das ist nur einmal nötig. Der Eintrag erscheint erst nach dem ersten Startversuch und bleibt etwa eine Stunde.

**Download prüfen:** Dieser Befehl zeigt im Download-Ordner die Prüfsumme der Datei. Sie muss mit der in der Datei `SHA256SUMS` auf der Release-Seite übereinstimmen:

```bash
shasum -a 256 CMD-PartitionScout-<Version>-macos-arm64.dmg
```

Die macOS-Pakete sind automatisch geprüft, aber noch nicht von Hand auf einem Mac getestet. Rückmeldungen bitte als [Issue](https://github.com/ZAK256atGitHub/CMD-PartitionScout/issues).

- Zum Entfernen die App in den Papierkorb legen.
- Die Qt-Bibliotheken liegen als einzelne Dateien in der App unter `Contents/Frameworks/PySide6/Qt/lib` und lassen sich dort austauschen (LGPL). Den Befehl, um die App danach neu zu signieren, nennt die Datei `README.txt` im DMG.

„Hilfe“ → „Über CMD PartitionScout“ → „Lizenzen“ nennt jeden mitgelieferten Bestandteil mit seiner Lizenz. Unter macOS steht „Über CMD PartitionScout“ im Anwendungsmenü.

### Aus dem Quelltext

Auf jedem System läuft die Anwendung auch aus dem Quelltext. Sie braucht Python 3.10 oder neuer und installiert PySide6 (Qt 6).

```bash
git clone https://github.com/ZAK256atGitHub/CMD-PartitionScout.git
cd CMD-PartitionScout
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -e . -c requirements-lock.txt
cmd-partitionscout                 # oder: python -m cmd_partitionscout
```

Dann „Datei“ → „Öffnen“ wählen und eine `.dhd`-Datei aussuchen. Testabbilder zum Ausprobieren liegen mit xz gepackt unter `test_data/real/` (z. B. `xz -dk test_data/real/alle_typen.dhd.xz`).

Unter Linux in einer X11-Sitzung (etwa per Remotedesktop mit xrdp) braucht Qt einige X-Bibliotheken, die nicht immer installiert sind. Bricht der Start mit „Could not load the Qt platform plugin "xcb"“ ab, diese nachinstallieren (Debian/Ubuntu):

```bash
sudo apt install libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1
```

`QT_DEBUG_PLUGINS=1 cmd-partitionscout` zeigt, welche Bibliothek tatsächlich fehlt.

## Entwicklung

Für die Entwicklung kommen die zusätzlichen Pakete dazu:

```bash
python -m pip install -e ".[dev]" -c requirements-lock.txt
python -m tools.check              # ruff, mypy und pytest; 0 nur, wenn alle drei bestehen
```

`requirements-lock.txt` legt die genauen Versionen aller Pakete fest, `pyproject.toml` nennt nur die erlaubten Bereiche.

Nach jedem Push auf `master` führt [GitHub Actions](https://github.com/ZAK256atGitHub/CMD-PartitionScout/actions) dieselben beiden Befehle unter Linux mit Python 3.14 aus und die Tests zusätzlich unter Windows und macOS auf Apple Silicon und Intel (Workflow `.github/workflows/check.yml`).

- **Tests und Testabbilder:** [docs/TESTS.md](docs/TESTS.md) beschreibt die Testsuite und jedes Testabbild: was es enthält, was damit geprüft wird und wie es mit VICE entstanden ist.
- **Mutationstests:** `python -m tools.mutation` (rund 10 Minuten), siehe [docs/MUTATIONSTESTS.md](docs/MUTATIONSTESTS.md).
- **Testdaten-Generator:** [tools/vice_testdata/README.md](tools/vice_testdata/README.md) erzeugt die Testabbilder mit echtem HD-DOS in VICE.
- **Veröffentlichen:** `python -m tools.publish check` prüft den eingecheckten Stand auf private Daten; `build` hat daraus das öffentliche Repo mit einem einzigen Commit erzeugt; spätere Stände kommen vom lokalen Branch `develop` mit `an_GitHub_senden` auf `master`, siehe [docs/VEROEFFENTLICHEN.md](docs/VEROEFFENTLICHEN.md).
- **Spezifikationen:** Jede Funktion entstand aus einer Spezifikation unter `specs/`, erstellt mit [GitHub Spec Kit](https://github.com/github/spec-kit).

## Fehler und Wünsche melden

Fehler und Wünsche bitte als Issue melden. Pull Requests werden nicht angenommen. Wenn möglich, das gespeicherte Analyse-Log anhängen (Reiter „Analyse“ → „Speichern …“). Ganze Abbilder bitte nicht anhängen, wenn sie private Daten enthalten.

## Lizenz

MIT-Lizenz, siehe [LICENSE](LICENSE). Ausgenommen sind die Reste von HD-DOS in den Testabbildern, deren Rechte bei CMD liegen (siehe LICENSE).

Das App-Symbol (`src/cmd_partitionscout/icons/`), die Banner und das Vorschaubild (`docs/images/banner-*.png`, `docs/images/social-preview.png`) wurden mit Claude, einer KI von Anthropic, gestaltet und stehen wie das übrige Projekt unter der MIT-Lizenz.
