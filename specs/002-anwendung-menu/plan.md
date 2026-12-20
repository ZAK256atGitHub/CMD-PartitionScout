# Implementation Plan: Anwendungsmenü

**Branch**: `002-anwendung-menu` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/002-anwendung-menu/spec.md`

## Summary

Ergänzen Sie `MainWindow` um eine native Qt-Menüleiste mit dem Menüpunkt `Datei` und den Einträgen `Öffnen`, `Schließen` und `Beenden`. Die Einträge werden sichtbar angelegt, erhalten aber bewusst keine Signal-Verbindungen oder Geschäftslogik. Bestehende Fenstergröße, Titel, Skalierbarkeit und Schließverhalten bleiben unverändert.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6

**Storage**: Nicht erforderlich; das Menü besitzt keinen persistenten Zustand

**Testing**: pytest mit der Qt-offscreen-Plattform

**Target Platform**: Desktop-Betriebssysteme mit Qt-Unterstützung

**Project Type**: Desktop-Anwendung

**Performance Goals**: Keine messbare Verzögerung jenseits der normalen Qt-Menüanzeige

**Constraints**: Keine Datei-, Fensterabschluss- oder sonstige Aktion darf beim Anklicken ausgeführt werden

**Scale/Scope**: Eine bestehende `QMainWindow`-Klasse und die vorhandene Hauptfenster-Testdatei

## Constitution Check

Die Projektverfassung enthält ausschließlich unausgefüllte Platzhalter und legt keine verbindlichen Architektur- oder Qualitätsregeln fest.

**Vor dem Entwurf:** PASS

- Kleinster sinnvoller UI-Umfang
- Keine neue Abhängigkeit
- Bestehende Funktionalität bleibt Grundlage
- Automatisierte Prüfung des sichtbaren Zustands

**Nach dem Entwurf:** PASS

- Datenmodell entfällt
- UI-Vertrag wird separat dokumentiert
- Keine Konfiguration oder Persistenz erforderlich
- Bestehende Tests werden um Menüprüfungen ergänzt

## Project Structure

### Documentation (this feature)

```text
specs/002-anwendung-menu/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── application-menu.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── app.py
├── main_window.py
└── __main__.py

tests/
└── test_main_window.py
```

**Structure Decision**: Die Änderung bleibt als Erweiterung der vorhandenen `MainWindow`-Klasse innerhalb der bestehenden Single-Project-Struktur. Es wird kein separates Menümodell, kein Service und keine neue Abhängigkeit benötigt.

## Implementation Approach

1. Im Konstruktor von `MainWindow` die Qt-Menüleiste initialisieren.
2. Einen Top-Level-Eintrag `Datei` über die native Qt-Menü-API hinzufügen.
3. Unter `Datei` die Einträge `Öffnen`, `Schließen` und `Beenden` hinzufügen.
4. Keine Signal-Verbindungen einrichten, damit die Einträge ohne Seiteneffekte anklickbar bleiben.
5. Bestehende Fensterkonfiguration unverändert beibehalten.

## Test Strategy

- Einen Starttest für sichtbare Menüleiste und Menüpunkt ergänzen.
- Einen Test für die Existenz aller drei Aktionen im `Datei`-Menü ergänzen.
- Einen Klicktest für jeden Eintrag ergänzen und dabei Fensterzustand sowie Fensteranzahl unverändert prüfen.
- Die bestehenden Tests für Titel, Anfangsgröße, Skalierung und Schließen unverändert erneut ausführen.
- Die Anwendung zusätzlich manuell in der nativen Desktop-Oberfläche starten und die native Darstellung prüfen.

## Complexity Tracking

Keine Verfassungsverletzungen. Die Implementierung ist auf eine UI-Erweiterung in `MainWindow` und Ergänzungen in der bestehenden Testdatei beschränkt.
