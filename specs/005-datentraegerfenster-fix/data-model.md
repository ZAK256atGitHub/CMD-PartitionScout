# Data Model: Fenstergrößen-Fix

## Overview

Der Datenzustand der Datenträgerdarstellung bleibt unverändert. Es werden keine neuen persistenten Felder benötigt.

## Relevant Entities

### Fenstergröße

- `width`: vom Benutzer gesetzte oder initiale Fensterbreite.
- `height`: vom Benutzer gesetzte oder initiale Fensterhöhe.
- Wird durch die Datenträgerdarstellung nicht geschrieben oder angepasst.

### Darstellungsfläche

- `available_width`: von der aktuellen Zentralwidgetbreite abgeleitete Breite.
- `available_height`: von der aktuellen Zentralwidgethöhe abgeleitete Höhe.
- Wird ausschließlich gelesen und zur Begrenzung der Platzhalter verwendet.

### Platzhalterbreite

- `relative_width`: unverändert proportional zur größten Datengröße.
- `pixel_width`: begrenzte tatsächliche Darstellungsbreite.
- `pixel_width` muss immer kleiner oder gleich `available_width` sein.

## Validation Rules

- `window.width` und `window.height` dürfen beim Öffnen und Schließen nicht geändert werden.
- `placeholder.pixel_width` darf nicht größer als `available_width` sein.
- `placeholder.minimum_width` darf `available_width` nicht erzwingen.
- Mehrfaches Öffnen/Schließen darf keine kumulative Breitenänderung erzeugen.
