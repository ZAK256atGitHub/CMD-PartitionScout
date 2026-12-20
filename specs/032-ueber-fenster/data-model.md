# Data Model: „Über“-Fenster

Alle Typen liegen in `src/cmd_partitionscout/about_info.py` (ohne Qt).

## LicenseNotice (unveränderlich)

| Feld | Typ | Bedeutung |
|---|---|---|
| `name` | `str` | Angezeigter Name, z. B. „Qt for Python (PySide6, Shiboken)“ |
| `version` | `str` | Version der ausgelieferten Software; „unbekannt“, wenn nicht ermittelbar |
| `license_name` | `str` | Lizenzbezeichnung, z. B. „GNU LGPL v3“ |
| `source_url` | `str` | Bezugsquelle (Web-Adresse) |
| `text_file` | `str` | Dateiname unter `licenses/`, z. B. `LGPL-3.0.txt` |

Regeln:
- Der erste Eintrag ist immer die Anwendung selbst (MIT, `MIT.txt`).
- Jede `text_file` existiert als Paketdatei; `license_text(notice)` liefert den Text (UTF-8).
- Reihenfolge: Anwendung, Qt for Python, Qt, GPL v3.
- Beim Eintrag GPL v3 ist `version` „3“, `license_name` „GNU GPL v3“, `source_url` https://www.gnu.org/licenses/gpl-3.0.html.

## SystemInfo (unveränderlich)

| Feld | Typ | Quelle |
|---|---|---|
| `application_version` | `str` | `importlib.metadata`, sonst „unbekannt“ |
| `python_version` | `str` | `platform.python_version()` |
| `qt_version` | `str` | `PySide6.QtCore.qVersion()` |
| `pyside_version` | `str` | `PySide6.__version__` |
| `operating_system` | `str` | `platform` (R4) |

`copy_text(info)` liefert die Zeilen für die Zwischenablage:

```text
CMD PartitionScout 0.1.0
Python: 3.14.4
Qt: 6.12.1
PySide6: 6.12.1
Betriebssystem: Linux 7.0.0-48-generic
```

Die Qt-Versionen werden in `about_info.py` über einen schmalen Import ermittelt, damit das Modul ohne laufende `QApplication` testbar bleibt.
