# Research: Menüeintrag „Beenden“ beendet die Anwendung

## R1 – Womit „Beenden“ verbunden wird

- **Decision**: `quit_action.triggered.connect(self.close)`.
- **Rationale**: `close()` löst `closeEvent` aus, das die Projektdatei freigibt (Spec 003). Weil das Hauptfenster das letzte Fenster ist und `quitOnLastWindowClosed` gesetzt bleibt, endet `app.exec()` regulär mit 0. So nehmen „Beenden“ und das Schließen-Symbol der Titelleiste genau denselben Weg (FR-002).
- **Alternatives considered**: `QApplication.quit()` bzw. `QCoreApplication.quit()` beendet die Ereignisschleife, ohne dass `closeEvent` sicher durchlaufen wird; die Datei würde nur über das Prozessende freigegeben (verworfen). Eine eigene Methode `quit_application()` brächte keinen zusätzlichen Nutzen.

## R2 – Tastenkürzel und Menürolle

- **Decision**: Kein `setShortcut`, kein `QKeySequence.Quit`; `QAction.MenuRole` bleibt auf dem Standardwert.
- **Rationale**: Tastenkürzel kommen in einem eigenen späteren Feature, das die je Zielsystem unterschiedlichen Kürzel berücksichtigt (Clarifications). Unter macOS ordnet Qt einen Eintrag „Beenden“ über die Standardrolle gegebenenfalls ins Anwendungsmenü ein; das wird in jenem Feature mitbetrachtet.

## R3 – Tests

- **Decision**: (a) Im selben Prozess: Projektdatei öffnen, „Beenden“ auslösen, prüfen, dass das Fenster nicht mehr sichtbar, die Datei nicht mehr gesperrt und `current_file` `None` ist. (b) Im Unterprozess wie `test_closing_last_window_exits_application`: `main()` starten, nach dem Anzeigen „Beenden“ per `QTimer.singleShot` auslösen, Exit-Code 0 und Laufzeit unter dem Timeout prüfen. Der Spec-002-Test `test_application_menu_is_visible_and_actions_are_inactive` löst „Beenden“ nicht mehr aus und prüft nur noch Öffnen/Schließen ohne Datei.
- **Rationale**: (a) deckt FR-002, (b) FR-001/FR-004 und SC-001 ab; ein `QApplication.exec()` im Testprozess selbst würde die übrigen Tests beeinflussen.
