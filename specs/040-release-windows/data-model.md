# Data Model: Windows-Release

Keine neuen Daten der Anwendung; die Begriffe betreffen Bau, Release und Sperre.

## Target (`tools/release/notes.py`, ersetzt `Architecture`)

| Feld | Inhalt |
|---|---|
| `system` | `linux` oder `windows` |
| `arch` | Linux `x86_64`, `aarch64`; Windows `x64`, `arm64` (wie im Dateinamen und in der Matrix) |
| `formats` | Linux AppImage und tar.gz; Windows ZIP |
| `min_system_de` / `min_system_en` | Mindestanforderung (research R2) |

Regel: genau vier Ziele; ein anderes ist beim Bau ein Fehler.

## Package

| Ziel | Name |
|---|---|
| Linux | unverändert (Spec 039) |
| Windows | `CMD-PartitionScout-<Version>[-probe]-windows-<arch>.zip` |

Sechs Pakete je Release und eine `SHA256SUMS`.

## InventoryEntry (`packaging/licenses/inventory.json`)

Zusätzliches Pflichtfeld `systems`: nicht leere Liste aus `linux`, `windows`. `name` ist je System eindeutig. Übrige Regeln wie Spec 038.

## WindowsFileLock (`file_lock.py`)

| Zustand | Bedeutung |
|---|---|
| nicht gesperrt | kein Handle |
| gesperrt | offenes Handle mit `FILE_SHARE_READ` und exklusiver Sperre eines Bytes bei Offset 2^62 |
| freigegeben | Sperre gelöst, Handle geschlossen; erneutes `release()` tut nichts |

Scheitert die Sperre nach dem Öffnen, wird das Handle sofort geschlossen. Ergebnisse sind die vorhandenen `LockResult`-Werte.

## SelfTestReport

Textdatei (UTF-8) am Pfad aus `CMD_PS_SELBSTTEST_BERICHT`, gleicher Inhalt wie die Ausgabe des Selbsttests.
