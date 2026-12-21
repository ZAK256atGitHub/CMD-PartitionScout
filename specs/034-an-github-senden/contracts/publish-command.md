# Contract: neue Befehle von `python -m tools.publish`

Ergänzt den Contract aus Spec 033 (`check`, `build` unverändert). Aufruf aus dem Klon. Ausgaben deutsch, Fehler und Funde auf stderr.

## `an_GitHub_senden` (FR-001 bis FR-010)

```text
python -m tools.publish an_GitHub_senden NACHRICHT [--author "Name <E-Mail>"] [--config DATEI]
                                                    [--no-search-terms] [--yes]
```

| Argument | Vorgabe | Bedeutung |
|---|---|---|
| `NACHRICHT` | – (Pflicht) | Commit-Nachricht, englisch, nicht leer; mehrere Zeilen erlaubt |
| `--author` | `[identity]` der Einstellungsdatei | wie `build` |
| `--config` | wie `check` | Einstellungsdatei |
| `--no-search-terms` | aus | wie `build` (Spec 033 FR-016a) |
| `--yes` | aus | ohne Rückfrage senden (FR-006) |

Vorbedingungen in dieser Reihenfolge, jeweils Exit 2 ohne Änderung:

1. Git-Repo, `git` aufrufbar
2. `origin` zeigt auf `https://github.com/ZAK256atGitHub/CMD-PartitionScout` (mit oder ohne `.git`)
3. Branches `master` und `develop` vorhanden; ausgecheckt ist `develop`
4. Arbeitsbaum sauber
5. `master` ist in `develop` enthalten (sonst Hinweis: `git merge master`)
6. Nachricht nicht leer
7. Suchbegriffe vorhanden oder `--no-search-terms`
8. Identität vorhanden und gültig
9. Pre-Push-Schutz: fehlt → einrichten und melden; fremder Hook → Abbruch

Danach: „nichts Neues“ (Exit 0) · Prüfung (Funde → Exit 1) · Commit · Rückfrage · Senden · Rück-Merge.

### Ausgabe (Beispiel)

```text
Pre-Push-Schutz eingerichtet: .git/hooks/pre-push
Prüfung auf private Daten: 0 Funde in 676 Dateien (0 freigegeben, 2220,4 MiB durchsucht).
Zu senden nach https://github.com/ZAK256atGitHub/CMD-PartitionScout (master):
  Nachricht:      Add the hex view
  Identität:      ZAK256 <…@users.noreply.github.com>
  Änderungen:     3 neu, 12 geändert, 1 gelöscht
  Ausgelassen:    .claude/skills/projekt-sicherung/SKILL.md – Own backup tool; …
Senden? [j/N] j
Gesendet: master 5b24376 → 8f3c0a1 „Add the hex view“ (Zeit 2026-12-21 10:00:00 +0000)
master in develop übernommen; ausgecheckt: develop.
```

### Exit-Codes

| Code | Bedeutung |
|---|---|
| 0 | gesendet und zurückgemergt, „nichts Neues“ oder Rückfrage verneint |
| 1 | Funde, nichts angelegt |
| 2 | Fehlbedienung, nichts verändert |
| 3 | Senden gescheitert, `master` zurückgenommen |
| 4 | gesendet, Rück-Merge gescheitert (Hinweis `git merge master`) |
| 130 | Strg+C |

## `schutz_einrichten` (research R9)

```text
python -m tools.publish schutz_einrichten
```

Richtet den Pre-Push-Schutz ein (wie Schritt 9 oben). Exit 0 eingerichtet oder schon aktuell, 2 fremder Hook vorhanden.

## `pre_push_pruefen` (intern, vom Hook aufgerufen)

```text
python -m tools.publish pre_push_pruefen REMOTE URL   < Zeilen von Git
```

Nicht für den Aufruf von Hand gedacht, erscheint nicht in der Befehlsübersicht. Exit 0 lässt den Push zu, sonst lehnt Git ihn ab. Regeln: research R5. Meldungen, z. B.:

```text
Push abgelehnt: nach GitHub darf nur master gesendet werden (hier: refs/heads/develop).
Push abgelehnt: master auf GitHub ist nicht im lokalen master enthalten (kein Force-Push).
Push abgelehnt: 1 Fund bei der Prüfung auf private Daten.
```
