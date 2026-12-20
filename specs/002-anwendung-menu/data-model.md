# Data Model: Anwendungsmenü

## Overview

Für die Menüleiste ist kein persistentes Datenmodell erforderlich. Die Menüstruktur besteht ausschließlich aus transienten Qt-UI-Objekten, die beim Konstruktor von `MainWindow` erzeugt werden.

## Entities

### Menüeintrag

- **Name**: Der sichtbare deutsche Text des Eintrags
- **Besitz**: Gehört zum Menü `Datei`
- **Wert**: `Öffnen`, `Schließen` oder `Beenden`
- **Verhalten**: Keine Aktion

### Menüpunkt Datei

- **Name**: `Datei`
- **Besitz**: Gehört zur Menüleiste des Hauptfensters
- **Untereinträge**: `Öffnen`, `Schließen`, `Beenden`

## State

Es werden keine Zustände oder Datenänderungen gespeichert. Die Qt-Objekte existieren nur während der Lebensdauer des Fensters.

## Validation Rules

- `Datei` muss genau einmal auf der Menüleiste vorhanden sein.
- Jeder Untereintrag muss sichtbar und im Objektbaum auswählbar sein.
- Kein Untereintrag darf eine Dateioperation oder Fensteraktion auslösen.
