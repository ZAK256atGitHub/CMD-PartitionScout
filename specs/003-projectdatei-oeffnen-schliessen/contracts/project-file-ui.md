# UI Contract: Projektdatei öffnen und schließen

## Menu Contract

### Datei > Öffnen

- Öffnet eine native Dateiauswahl.
- Verwendet den Filter `DHD-Projektdateien (*.dhd)`.
- Andere Dateiendungen dürfen nicht angeboten oder ausgewählt werden.
- Bei Abbruch bleibt der aktuelle Projektzustand unverändert.

### Datei > Schließen

- Schließt die aktuelle Projektdatei.
- Löst keine Fehlermeldung aus, wenn keine Datei geöffnet ist.
- Entfernt die Sperre und setzt die Titelleiste zurück.

## Title Contract

- Ohne geöffnete Datei: `CMD PartitionScout`
- Mit geöffneter Datei: `CMD PartitionScout - /vollständiger/pfad/datei.dhd`
- Bei Schließen oder Fehler: bestehender Titel wird nur bei erfolgreicher Zustandsänderung verändert.

## Interaction Contract

- Öffnen ersetzt eine bereits geöffnete Datei erst nach erfolgreicher Sperre der neuen Datei.
- Schließen behält das Hauptfenster offen und entfernt nur den Projektzustand.
- Kein Dialog, keine Meldung und kein Platzhaltertext wird durch das Öffnen oder Schließen ergänzt.
- Dateiinhalt wird nicht angezeigt oder verarbeitet.

## Error Contract

- Abbruch: keine Änderung und keine Fehlermeldung.
- Bereits gesperrt durch anderen Prozess: verständliche native Fehlermeldung; keine Änderung von Zustand oder Titelleiste.
- Datei existiert nicht mehr: verständliche native Fehlermeldung; keine Änderung von Zustand oder Titelleiste.
- Datei kann nicht geöffnet werden: verständliche native Fehlermeldung; keine Änderung von Zustand oder Titelleiste.
