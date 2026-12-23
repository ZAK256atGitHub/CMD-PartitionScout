# Data Model: macOS-Release (Spec 042)

## Target (`tools/release/notes.py`)

Zwei neue Einträge: `system = "macos"`, `arch` `x64` / `arm64`, `formats = ("DMG",)`, Mindestversion macOS 14.4 mit Prozessor (deutsch, englisch). Laufendes System: `sys.platform == "darwin"`, `platform.machine()` `x86_64` → `x64`, `arm64` → `arm64`.

## Package

| Art | Name |
|---|---|
| Release | `CMD-PartitionScout-<Version>-macos-<arch>.dmg` |
| Probebau | `CMD-PartitionScout-<Version>-probe-macos-<arch>.dmg` |

## InventoryEntry.systems

Zusätzlicher Wert `macos`. Muster gelten relativ zur App (`Contents/…`). `package_system()` und `current_system()` liefern unter macOS `macos`.

## Platform plugins

`macos`: `{"cocoa": "libqcocoa.dylib"}` in `self_test.PLATFORM_PLUGINS` und `inventory.PLATFORM_PLUGINS`.

## Screenshot

| Feld | Bedeutung |
|---|---|
| `name` | Dateiname ohne `.png`, mit laufender Nummer |
| `image` | Szenario aus `test_data/real/` oder leer |
| `view` | sichtbarer Reiter: Partitionen, Konfiguration, Analyse, „Über“ oder dessen Reiter „Lizenzen“ |
| `dark` | dunkles Farbschema |
| `without` | Endung einer LUN-Datei, die nicht entpackt wird (fehlendes Laufwerk); sonst leer |

Regeln: Namen eindeutig; jedes Szenario aus FR-013 kommt vor; mindestens zehn Fotos.
