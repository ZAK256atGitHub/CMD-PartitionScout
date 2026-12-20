# Contract: Kommandozeile (Erweiterung von Spec 021)

Aufrufe, Optionen und Exit-Codes bleiben wie in `specs/021-vice-testdaten-generator/contracts/cli.md`. Es ändern sich nur die Fortschrittszeilen von `build`.

## Fortschritt je Schritt (FR-005)

Statt „n Partitionen angelegt“ meldet `build` die Schritte:

```text
  geloescht: HD-DOS installiert (12.3 s)
    Partition 1 'ERSTE' (1541) angelegt [1/10] (2.9 s; lesen 0.8, eingeben 0.6, schreiben 1.5)
    …
    Partition 2 'MITTE' gelöscht [6/10] (3.4 s; lesen 0.8, auswählen 0.3, löschen 2.3)
    …
  geloescht: 10 Schritte ausgeführt (41.0 s)
```

- Bei Szenarien mit `[[partition]]` bleibt die Zusammenfassung „n Partitionen angelegt“, weil dort nur angelegt wird.
- Nach einem Hänger erscheint wie bisher `HD-Tools hängt seit … (Partition n); VICE wird neu gestartet (k/5)`. Danach geht es mit demselben Schritt weiter.
- Fehler beim Löschen, z. B. „HD-Tools zeigt … statt Nummer 2, Name 'MITTE'; nichts gelöscht“, führen zu `FEHLER <szenario>: …; Diagnose: <ordner>` mit `fehler.txt` (Bildschirmtext) und `fehler.png`, Exit-Code 1.

## Ungültige Szenariodatei

Beispiel:

```text
geloescht.toml: step[6].number: Partition 2 ist zu diesem Zeitpunkt nicht belegt
```

Exit-Code 2, kein VICE gestartet (FR-003).
