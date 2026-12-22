# Data Model: App-Symbol

Keine Datenstrukturen der Auswertung. Beteiligt:

- **Vektordateien** `app-icon.svg` (ab 32 px) und `app-icon-16.svg`, `app-icon-22.svg`, `app-icon-24.svg` (Pixel-Fassungen, R8): einzige Quellen; Farben nach FR-001.
- **Rastergröße** `app-icon-<n>.png`: n aus `ICON_SIZES`; abgeleitet aus `source_svg(n)`, eingecheckt; gilt als aktuell, wenn sie dem Neurastern entspricht (große SVG innerhalb der Toleranz aus research R2, Pixel-Fassungen exakt).
- **Desktop-Name** `cmd-partitionscout`: gleich dem Programmnamen in `pyproject.toml` (`[project.scripts]`).

Aufbau und Schnittstellen: [contracts/app-icon.md](contracts/app-icon.md).
