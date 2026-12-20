# UI Contract: Anwendungsmenü

## Window Contract

Das bestehende Hauptfenster bleibt weiterhin mit dem Titel `CMD PartitionScout`, einer Anfangsgröße von 1000 × 700 Pixeln und freier Skalierbarkeit bestehen.

Die native Menüleiste wird oberhalb des Hauptfensterinhalts angezeigt.

## Menu Contract

### Datei

Der Menüpunkt `Datei` muss als Eintrag auf der obersten Menüebene vorhanden sein.

Untereinträge in dieser Reihenfolge:

1. `Öffnen`
2. `Schließen`
3. `Beenden`

## Interaction Contract

- Das Auswählen von `Datei` öffnet das Menü und zeigt alle Untereinträge an.
- Das Auswählen von `Öffnen`, `Schließen` oder `Beenden` darf keine Anwendungsfehlermeldung erzeugen.
- Das Auswählen eines Eintrags darf keine Datei öffnen oder schließen.
- Das Auswählen eines Eintrags darf das Hauptfenster weder schließen noch ausblenden.
- Sichtbarer Fensterinhalt und Fensterzustand müssen unverändert bleiben.

## Native Appearance

Das Menü verwendet die Qt-Desktop-Widgets und folgt der Darstellung des aktiven Desktop-Betriebssystems. Eine eigene Menüzeichnung oder Gestaltung ist nicht erforderlich.

## Test Contract

Automatisierte Tests müssen prüfen:

- Eine Menüleiste ist vorhanden.
- `Datei` ist auf der Menüleiste vorhanden.
- Das Menü `Datei` enthält genau die drei geforderten sichtbaren Aktionen.
- Das Auslösen jeder Aktion erzeugt keine Ausnahme und verändert den Fensterzustand nicht.
- Bestehender Titel, Größe, Skalierung und Schließverhalten bleiben unverändert.
