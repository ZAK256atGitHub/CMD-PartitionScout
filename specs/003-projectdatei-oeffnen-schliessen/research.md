# Research: Projektdatei öffnen und schließen

**Feature**: Projektdatei öffnen und schließen

**Date**: 2026-12-09

## Decision 1: Linux-Sperre über `flock` auf einem gehaltenen Dateideskriptor

**Decision**: Unter Linux (und künftig macOS) wird die Projektdatei schreibgeschützt (`rb`) geöffnet und mit `fcntl.flock(fd, LOCK_EX | LOCK_NB)` exklusiv für die ganze Datei gesperrt. Der Dateideskriptor bleibt geöffnet, solange die Projektdatei geöffnet ist. Diese Entscheidung ersetzt die ursprünglich geplante POSIX-Record-Sperre (Convergence T034).

**Rationale**: Der Dateideskriptor bleibt während der geöffneten Projektphase aktiv; das explizite Freigeben und Schließen des Deskriptors gibt die Sperre deterministisch frei. Eine `flock`-Sperre gehört genau diesem geöffneten Deskriptor. Die Anwendung öffnet die DHD-Datei für die CMD-HD-Suche (`dhd_analysis.py`) und die Partitionstabelle (`partition_table.py`) zusätzlich zum Lesen und schließt diese Handles wieder; das lässt die `flock`-Sperre unberührt. Die Sperre ist wie jede Sperre unter Linux und macOS beratend (advisory): Sie wirkt gegenüber Prozessen, die selbst eine Sperre anfordern.

**Alternatives considered**:

- POSIX-Record-Locking (`fcntl`/`lockf`): verworfen. Die Sperre gehört dem ganzen Prozess und wird aufgehoben, sobald der Prozess irgendeinen Deskriptor derselben Datei schließt, also bereits nach der CMD-HD- oder Partitionsanalyse. Eine exklusive Record-Sperre verlangt außerdem eine zum Schreiben geöffnete Datei; die Projektdatei wird nur lesend geöffnet.
- Nur `open(..., exclusive)`: verworfen, da es keine bestehende Sperrsitzung anderer Prozesse konsistent repräsentiert.
- Separater Sperrmarker neben der Datei: verworfen, da Marker nicht durch Betriebssystemzugriffe geschützt werden und verwaiste Dateien riskieren.

**Plattformhinweis**: Windows hat weder `flock` noch POSIX-Record-Sperren und verwendet das eigene Backend `WindowsFileLockBackend` (`msvcrt.locking`, siehe Decision 2). Diese Sperre ist verbindlich (mandatory) und gilt je Handle: Auch eigene zweite Lese-Handles der Anwendung können den gesperrten Bytebereich nicht lesen. Heute ist nur Byte 0 gesperrt und die Analyse liest ab `0x5F0`; das Windows-Backend ist mit einem Test auf Windows zu prüfen, bevor die Anwendung dort ausgeliefert wird.

## Decision 2: Windows als späterer Backend-Adapter

**Decision**: Das Lock-Backend wird hinter einer abstrakten Schnittstelle geplant. Die Windows-Implementierung soll native Windows-Dateizugriffssperren verwenden.

**Rationale**: Die bestehende Anwendung läuft aktuell auf Linux, benötigt aber eine saubere Migration für Windows ohne Änderungen an UI oder Dateiverwaltung.

**Alternatives considered**:

- Sofortige plattformübergreifende Drittanbieterbibliothek: verworfen, da keine zusätzliche Abhängigkeit für die aktuelle Linux-Anforderung nötig ist.

## Decision 3: Native Qt-Dateiauswahl

**Decision**: Die Dateiauswahl verwendet die native Qt-Dateiauswahl mit einem Filter für `DHD-Projektdateien (*.dhd)`.

**Rationale**: Das ist konsistent mit den Qt-Desktop-Richtlinien und verhindert in der UI die Auswahl anderer Dateiendungen.

**Alternatives considered**:

- Benutzerdefinierte Dateiübersicht: verworfen, da sie außerhalb des Features liegt und nicht nativ wäre.

## Decision 4: Verständliche Fehlerbehandlung

**Decision**: Abbruch bleibt ohne Meldung. Bei bereits gesperrter, fehlender oder nicht öffnbarer Datei wird eine native Fehlermeldung angezeigt. Platzhalterdialoge werden nicht verwendet.

**Rationale**: Sperrkonflikte müssen für den Benutzer verständlich sein; der bestehende Projektzustand und die Titelleiste bleiben dabei unverändert.

**Alternatives considered**:

- Keine Meldung bei Sperrkonflikten: verworfen, da der Benutzer andernfalls keinen Grund für den fehlgeschlagenen Öffnungsvorgang erhält.

## Decision 5: Keine Inhaltsoperation

**Decision**: Beim Öffnen wird die Datei ausschließlich zum Sperren geöffnet. Es erfolgt kein Lesen, Dekodieren oder Validieren.

**Rationale**: Die Spezifikation trennt Projektdateisperre vollständig vom späteren Laden von Daten.

**Alternatives considered**:

- Dateiinhalt laden: ausgeschlossen.

## Decision 6: Sperre beim Schließen des Hauptfensters freigeben

**Decision**: Wird das Hauptfenster geschlossen, während eine Projektdatei geöffnet ist, gibt `MainWindow.closeEvent` die Sperre über `ProjectFileManager.close()` ausdrücklich frei, bevor die Anwendung endet.

**Rationale**: Ohne diesen Schritt hält erst das Betriebssystem beim Prozessende oder die Garbage Collection die Sperre auf. Das ausdrückliche Freigeben macht das Verhalten deterministisch, passt zum idempotenten `release()` des Sperrvertrags und hält die strenge Testkonfiguration (`error::ResourceWarning`) ohne Ausnahmen grün. Es entsteht keine Wiederherstellungslogik beim Beenden (siehe Edge Case der Spezifikation).

**Alternatives considered**:

- Freigabe dem Prozessende überlassen: verworfen, da die Freigabe dann vom Zeitpunkt des Prozessendes und der Garbage Collection abhängt.
