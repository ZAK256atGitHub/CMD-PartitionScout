# Data Model: Projektdatei öffnen und schließen

## Overview

Das Feature verwendet ausschließlich einen transienten Laufzeitzustand. Es werden keine Projektdateiinhalte oder Pfade persistent gespeichert.

## Entities

### Projektdatei

- `path`: Vollständiger absoluter Pfad einschließlich Dateiname.
- `extension`: Muss für ausgewählte Dateien `.dhd` sein.
- `is_open`: Gibt an, ob die Datei vom Projektzustand als geöffnet gilt.
- `lock`: Referenz auf die aktuell erworbene Betriebssystem-Sperre.

### Offener Projektzustand

- `current_file`: höchstens eine `Projektdatei` oder `None`.
- `current_lock`: höchstens eine aktive Sperre oder `None`.

## State Transitions

- `None` -> `Projektdatei`: Auswahl erfolgreich, Dateisystemzugriff möglich und Sperre erworben.
- `Projektdatei A` -> `Projektdatei B`: Sperre A freigeben, Sperre B erwerben, Pfad aktualisieren.
- `Projektdatei` -> `None`: Sperre freigeben, Titelleiste zurücksetzen.
- Fehlerzustand -> unverändert: vorhandener Projektzustand und vorhandene Sperre bleiben erhalten.

## Validation Rules

- `Projektdatei.path` muss einen vollständigen Pfad enthalten.
- `Projektdatei.extension` muss exakt `.dhd` sein.
- `Offener Projektzustand.current_file` darf höchstens einen Eintrag enthalten.
- Eine zweite erfolgreiche Auswahl ersetzt nur nach erfolgreichem Erwerb der neuen Sperre den vorherigen Zustand.
- Beim Abbruch der Dateiauswahl darf kein Feld geändert werden.
