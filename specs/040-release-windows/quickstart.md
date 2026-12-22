# Quickstart: Windows-Release prüfen

## 1. Lokal unter Linux

```bash
.venv/bin/python -m tools.check
.venv/bin/python -m tools.publish check
```

Dazu ein lokaler Linux-Probebau nach `specs/039-release-linux-targz-arm64/quickstart.md`, Abschnitt 2. Erwartet: Dateinamen und Inhalt wie vorher (Spec FR-014).

## 2. Prüflauf unter Windows (GitHub)

Nach `an_GitHub_senden` (nur auf Wunsch des Entwicklers) den Lauf „Checks“ ansehen. Erwartet: `check` und `check_windows` grün, jeder übersprungene Test nennt einen systembedingten Grund.

## 3. Probebau

Actions → „Release“ → „Run workflow“, Feld „tag“ leer. Erwartet: vier `bauen`-Jobs grün, sechs Pakete mit `-probe` in vier Artefakten, `veroeffentlichen` übersprungen. Meldet `bestand_pruefen` Bibliotheken ohne Eintrag: ergänzen, neu senden, wiederholen.

## 4. Handtest auf Windows x64

Rechner oder VM ohne Python, ZIP aus dem Probebau über den Browser laden:

1. Prüfsumme mit `certutil -hashfile <Datei> SHA256` bilden (Vergleichswert im Probebau selbst mit `sha256sum` erzeugen).
2. Entpacken, `cmd-partitionscout.exe` doppelklicken, Warnung wie in der README bestätigen.
3. Kein Konsolenfenster; Symbol im Explorer, im Fenster und in der Taskleiste.
4. Testabbild öffnen: alle Reiter gefüllt, Analyse-Log ohne Fehler. **Wichtigster Punkt** wegen research R3.
5. Zweite Instanz starten und dasselbe Abbild öffnen: Meldung „gesperrt“.
6. Abbild in VICE anhängen und dann öffnen: Meldung notieren und mit dem README-Text vergleichen.
7. Legende und Fenster bei schmaler Breite ansehen: Unter Windows ist die Schrift breiter, die Legende darf nicht unlesbar abgeschnitten sein.
8. „Über“ → Version und „Lizenzen“ (nur Windows-Bestandteile).

ARM64 ebenso, falls ein Gerät verfügbar ist.

## 5. Release

Version erhöhen, senden, `release_erstellen` (nur auf Wunsch). Erwartet: sechs Pakete und `SHA256SUMS`; `sha256sum -c SHA256SUMS` meldet sechsmal „OK“.
