# Research: Anwendungsmenü

**Feature**: Anwendungsmenü

**Date**: 2026-12-09

## Decision 1: Menü-Erstellung in MainWindow

**Decision**: Die Menüleiste wird direkt beim Aufbau von `MainWindow` über die native Qt-Menüleiste erstellt.

**Rationale**: `MainWindow` ist die bestehende Eigentümerklasse des Hauptfensters und besitzt bereits die Verantwortung für seine Fensterkonfiguration. Damit bleibt die Änderung lokal und benötigt keine neue Architekturkomponente.

**Alternatives considered**:

- Separate Menüklasse: verworfen, da für vier sichtbare Texte und keinen Zustand überdimensioniert.
- Menü in der QApplication: verworfen, da die Spezifikation eine Menüleiste im individuellen Hauptfenster verlangt.

## Decision 2: Keine Signal-Verbindungen

**Decision**: Die Einträge `Öffnen`, `Schließen` und `Beenden` erhalten zunächst keine Funktionen oder Signal-Verbindungen.

**Rationale**: Die Spezifikation verlangt ausdrücklich, dass Anklicken keine Aktion ausführt und keine Fehlermeldung erzeugt.

**Alternatives considered**:

- Platzhalter-Slots mit Meldungen: verworfen, da sie sichtbares Verhalten außerhalb der Spezifikation einführen würden.
- Direktes Qt-Schließen oder Beenden: verworfen, da es der geforderten inaktiven Phase widerspricht.

## Decision 3: Qt-native Widgetstruktur

**Decision**: `QMenuBar`, `QMenu` und `QAction` bilden die UI-Struktur.

**Rationale**: Die Qt-Klassen verwenden die nativen Desktop-Richtlinien und unterstützen Tests über den Objektbaum und Aktionstext.

**Alternatives considered**:

- Eigene Zeichnung oder HTML-Menü: verworfen, da es die native Desktop-Darstellung und Standardbedienung nicht sicherstellt.

## Decision 4: Automatisierte Offscreen-Tests

**Decision**: Menüstruktur und Aktionen werden in der bestehenden pytest-Testdatei mit dem offscreen Qt-Backend geprüft.

**Rationale**: Das Projekt verwendet bereits offscreen Qt für reproduzierbare Window-Tests. Die neuen UI-Prüfungen können denselben Weg nutzen.
