# Quickstart: Anwendungsmenü

## Voraussetzungen

Aus dem Projektstamm:

```bash
source .venv/bin/activate
```

## Automatische Prüfung

```bash
QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py
```

## Erwartete Ergebnisse

- Die bestehenden Hauptfensterprüfungen sind erfolgreich.
- Die Menüleiste ist vorhanden.
- Das Menü `Datei` enthält `Öffnen`, `Schließen` und `Beenden`.
- Das Triggern der Einträge erzeugt keinen Fehler und verändert das Hauptfenster nicht.

## Manuelle Desktop-Prüfung

Die Anwendung mit VS-Code oder dem Projektmodul starten:

```bash
python -m cmd_partitionscout
```

Prüfen:

1. Das Hauptfenster startet mit sichtbarer Menüleiste.
2. `Datei` ist sichtbar und auswählbar.
3. Die Einträge `Öffnen`, `Schließen` und `Beenden` werden angezeigt.
4. Jeder Eintrag kann angeklickt werden.
5. Nach jedem Klick bleiben Fenster und Inhalt unverändert.
6. Titel, Größe, freie Skalierung und normales Schließen des Fensters funktionieren weiterhin.
