# UI Contract: Datei > Beenden

Ersetzt für den Eintrag `Beenden` die Regeln aus Spec 002 (`contracts/application-menu.md`), nach denen Menüeinträge das Hauptfenster weder schließen noch ausblenden dürfen. Für `Öffnen` und `Schließen` gelten weiterhin die Verträge aus Spec 003.

## Menu Contract

- Menü `Datei`, Einträge unverändert in dieser Reihenfolge: `Öffnen`, `Schließen`, Trennlinie, `Beenden`.
- `Beenden` hat kein Tastenkürzel.
- `MainWindow.quit_action` ist die Aktion `Beenden`.

## Interaction Contract

- Auslösen von `Beenden` schließt das Hauptfenster auf demselben Weg wie das Schließen-Symbol der Titelleiste.
- Eine geöffnete Projektdatei (samt LUN-Dateien) wird dabei freigegeben; danach ist `project_file_manager.current_file` `None`.
- Es erscheint kein Dialog, keine Rückfrage und keine Meldung.
- Die Anwendung endet regulär; `main()` liefert 0.
- Das Analyse-Log erhält keinen Eintrag.

## Test Contract

- Aktionen des Menüs `Datei`: `[Öffnen, Schließen, Trenner, Beenden]`; `actions()[3] is quit_action`.
- `quit_action.text() == "Beenden"`, `quit_action.shortcut().isEmpty()`.
- Nach `quit_action.trigger()` mit geöffneter Datei: Fenster nicht sichtbar, Datei nicht gesperrt.
- Unterprozess: `main()` mit ausgelöstem `Beenden` endet mit Exit-Code 0 innerhalb des Timeouts.
