# Data Model: Linux-Release zusätzlich als tar.gz und für arm64

Keine neuen Daten der Anwendung; die Begriffe betreffen Bau und Release.

## Architecture (`tools/release/notes.py`)

| Feld | Inhalt |
|---|---|
| `machine` | Name wie `platform.machine()` und im Dateinamen: `x86_64`, `aarch64` |
| `min_system_de` / `min_system_en` | Mindestanforderung für README und Release-Text, z. B. „Linux aarch64 mit glibc 2.39 oder neuer (z. B. Ubuntu 24.04, Debian 13, Fedora 40 und neuer)“ |

Regel: nur diese zwei; eine andere Architektur ist beim Bau ein Fehler.

## BuildTools (`tools/release/build.py`)

Je Architektur ein Paar `Download` (Name, URL, SHA-256): appimagetool 1.9.1 und `type2-runtime` 20251108 (research R3). Auswahl über `machine`.

## Package (Datei des Releases)

| Format | Name |
|---|---|
| AppImage | `CMD-PartitionScout-<Version>[-probe]-<machine>.AppImage` |
| tar.gz | `CMD-PartitionScout-<Version>[-probe]-<machine>.tar.gz` |

Vier Pakete je Release (2 Formate × 2 Architekturen), beide Formate einer Architektur aus demselben PyInstaller-Ordner.

## ArchiveFolder

Oberster Ordner des tar.gz, Aufbau in [contracts/archive.md](contracts/archive.md).

## MenuEntry (vom Skript angelegt)

Dateien unter `D=${XDG_DATA_HOME:-$HOME/.local/share}`: `applications/cmd-partitionscout.desktop`, `icons/hicolor/<N>x<N>/apps/cmd-partitionscout.png` je Größe, `icons/hicolor/scalable/apps/cmd-partitionscout.svg`.

Zustände: nicht vorhanden → angelegt (Skript) → ersetzt (Skript erneut, auch aus anderem Ordner) → entfernt (`--remove`).

## Checksums

`SHA256SUMS` je Release, geschrieben im Job `veroeffentlichen` über alle vier Pakete (research R6).

## Inventory

Wie Spec 038; eine Liste für beide Architekturen, neuer Eintrag für `install-menu-entry.sh` (`shown: false`), Versionsangaben der Systembibliotheken nennen beide Ubuntu-Versionen (research R8).
