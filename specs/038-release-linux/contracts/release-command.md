# Contract: `python -m tools.publish release_erstellen`

## Aufruf

```text
python -m tools.publish release_erstellen [--yes] [--config DATEI]
```

- `--yes`: ohne Rückfrage
- `--config`: Einstellungsdatei wie bei den übrigen Befehlen (No-Reply-Identität für den Tagger)

Läuft im Klon (Branch egal; maßgeblich ist der lokale `master`).

## Ablauf und Ausgaben (deutsch)

1. Pre-Push-Schutz einrichten bzw. auffrischen (wie `an_GitHub_senden`).
2. `git fetch origin master --tags` – scheitert es: „Fehler: Stand von GitHub nicht abrufbar …“, Exit 2.
3. Prüfungen (Reihenfolge, je eigene Meldung, Exit 2, kein Tag):
   - `master` ≠ `origin/master`: „master ist nicht gesendet oder GitHub ist weiter. Erst mit an_GitHub_senden senden bzw. den Stand holen.“
   - Version ungültig: „Version „0.1“ in pyproject.toml hat nicht die Form MAJOR.MINOR.PATCH.“
   - Tag lokal oder auf GitHub vorhanden: „Tag v0.1.0 gibt es schon. Für ein neues Release die Version in pyproject.toml erhöhen und neu senden.“
   - Identität fehlt oder ist keine No-Reply-Adresse: Meldung wie bei `an_GitHub_senden`.
4. Anzeige:

   ```text
   Release erstellen für https://github.com/ZAK256atGitHub/CMD-PartitionScout:
     Version:   0.1.0
     Tag:       v0.1.0 (kommentiert)
     Commit:    1a2b3c4 Add release workflow
     Tagger:    ZAK256 <…@users.noreply.github.com>
   Release v0.1.0 erstellen? [j/N]
   ```

5. Bei Ja: Tag anlegen, nur den Tag senden. Erfolg:

   ```text
   Tag v0.1.0 gesendet. GitHub baut jetzt das Release:
     https://github.com/ZAK256atGitHub/CMD-PartitionScout/actions
   Fertig ist es unter …/releases/tag/v0.1.0
   ```

## Exit-Codes

| Code | Bedeutung |
|---|---|
| 0 | Tag gesendet, oder Rückfrage verneint (nichts geändert) |
| 2 | Vorbedingung verletzt, nichts angelegt |
| 3 | Senden gescheitert, lokaler Tag wieder entfernt |
| 130 | Strg+C; ein schon angelegter lokaler Tag wird entfernt |

## Garantien

- Sendet ausschließlich `refs/tags/v<Version>`, nie Branches, nie Force.
- Tagger-Name und -Adresse stammen aus der Einstellungsdatei, nie aus der Git-Konfiguration.
- Ändert keine Datei im Arbeitsbaum, keinen Branch.

## Pre-Push-Schutz (Änderung zu Spec 034)

Zusätzlich erlaubt: Neuanlage eines Tags `refs/tags/vX.Y.Z` → `refs/tags/vX.Y.Z`, dessen Commit in `origin/master` enthalten ist. Neue Ablehnungsmeldungen:

- „Push abgelehnt: nur Versions-Tags der Form vX.Y.Z dürfen gesendet werden (hier: refs/tags/foo).“
- „Push abgelehnt: Tag v0.1.0 gibt es auf GitHub schon; Tags werden nie geändert.“
- „Push abgelehnt: Tag v0.1.0 zeigt auf einen Commit, der nicht auf master von GitHub liegt.“

Nach bestandener Regelprüfung läuft die Prüfung auf private Daten für den Stand des Tags; Erfolgsmeldung: „Pre-Push-Schutz: Tag v0.1.0 (1a2b3c4) geprüft, 0 Funde.“
