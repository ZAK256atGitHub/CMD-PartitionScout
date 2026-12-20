# Veröffentlichen mit frischer Historie

Das Projekt wird **ohne** seine Git-Historie veröffentlicht (entschieden am 18.12.2026, siehe `docs/OFFENE_PUNKTE.md`). Veröffentlicht wird ein neues Repo mit genau einem Commit, der den geprüften Endstand enthält. Lokal wird weiter mit der vollen Historie gearbeitet.

Das Werkzeug `python -m tools.publish` (Spec 033, `specs/033-veroeffentlichen-frische-historie/`) erledigt das. Es **pusht nie** und trägt kein Remote ein. Den Push macht man selbst.

Voraussetzungen sind Python 3.11 oder neuer (wegen `tomllib`) und `git` im Suchpfad. Weitere Pakete braucht das Werkzeug nicht.

## Einstellungsdatei

Sie liegt unter `~/.config/cmd-partitionscout/publish.toml`, **außerhalb** des Repos, und wird nie veröffentlicht. Eine andere Datei gibt man mit `--config DATEI` oder der Umgebungsvariable `CMD_PS_PUBLISH_CONFIG` an.

```toml
[identity]
name = "ZAK256"
email = "<Nummer>+ZAK256atGitHub@users.noreply.github.com"   # aus den E-Mail-Einstellungen von GitHub

[search]
terms = ["<Klarname>", "<Wohnort>", "<Straße>"]   # persönliche Suchbegriffe

# [[allow]]                    # persönliche Freigaben, nur falls nötig
# value = "<Wert>"
# files = ["docs/…"]           # oder ["*"] für überall
# reason = "<Begründung>"
```

- **Identität:** Erlaubt ist nur eine No-Reply-Adresse von GitHub. Der Platzhalter „Your Name <you@example.com>“ wird abgelehnt. Die Git-Konfiguration verwendet das Werkzeug bewusst nicht. `--author "Name <E-Mail>"` geht vor `[identity]`.
- **Suchbegriffe:** Klarname, Wohnort, Anschrift und Ähnliches. Platzhalter in spitzen Klammern wie `"<Klarname>"` lehnt das Werkzeug ab. **Keine E-Mail-Adressen**: Die allgemeine E-Mail-Prüfung meldet ohnehin jede Adresse, die nicht erlaubt ist. Ohne Suchbegriffe erzeugt `build` kein Repo, außer man gibt ausdrücklich `--no-search-terms` an; die Zusammenfassung vermerkt das. `check` läuft auch ohne Suchbegriffe und weist darauf hin.
- Findet die Prüfung einen Suchbegriff, nennt sie nur „Suchbegriff Nr. n“ mit der Stelle, nie den Begriff selbst.

## Prüfen: `check`

```bash
python -m tools.publish check
```

Geprüft werden die Dateien von `HEAD` (nicht der Arbeitsbaum), jeweils Pfad und Inhalt. Mit xz gepackte Testabbilder werden zusätzlich entpackt durchsucht. Gesucht wird nach:

| Fundart | Was |
|---|---|
| `home-pfad` | `/home/<Benutzer>`, `/Users/<Benutzer>`, `C:\Users\<Benutzer>`; den Benutzernamen ermittelt das Werkzeug selbst |
| `benutzername` | der lokale Benutzername als ganzes Wort |
| `email` | jede E-Mail-Adresse außer GitHub-No-Reply, `noreply@anthropic.com` und `example.com/.org/.net` |
| `schluessel` | private Schlüssel und gängige Tokens (GitHub, AWS, Anthropic, Slack); angezeigt werden nur die ersten 4 Zeichen |
| `suchbegriff` | die persönlichen Suchbegriffe aus der Einstellungsdatei |
| `nicht-pruefbar` | ein xz-Abbild lässt sich nicht entpacken; lässt sich nicht freigeben |

Die allgemeine Erlaubnisliste steht in `tools/publish/rules.py` (`ALLOW`). Jeder Eintrag gilt nur in den genannten Dateien. Heute ist sie leer. Einträge, die nichts mehr freigeben, meldet das Werkzeug als Hinweis.

Laufzeit am 20.12.2026: rund 15 s für 652 Dateien bzw. 2,2 GiB entpackt.

## Erzeugen: `build`

```bash
python -m tools.publish build ../CMD-PartitionScout-public
```

Vorher prüft das Werkzeug der Reihe nach und bricht beim ersten Problem ab, ohne etwas anzulegen:

1. Branch `master`
2. sauberer Arbeitsbaum
3. persönliche Suchbegriffe vorhanden
4. gültige Identität
5. Zielordner außerhalb des Projekts, nicht vorhanden oder leer
6. kein Submodul

Danach folgt die Prüfung wie bei `check`. Bei einem Fund entsteht kein Repo.

Das neue Repo enthält:

- einen Commit ohne Vorgänger auf `master`, Nachricht „Initial public release“ (änderbar mit `--message`)
- alle eingecheckten Dateien außer der Ausnahmeliste in `tools/publish/rules.py` (`EXCLUSIONS`, heute nur `.claude/skills/projekt-sicherung/`)
- Autor und Committer gleich der Identität, Zeit in **UTC** (`+0000`), damit die Zeitzone nichts über den Wohnort verrät
- keine Tags, kein Remote

Nach dem Commit vergleicht das Werkzeug Pfade, Modi und Blob-Hashes mit dem Ausgangscommit. Gleiche Hashes heißen byte-gleiche Dateien. Bei einem Fehler oder Strg+C räumt es den Zielordner wieder weg.

Exit-Codes: `0` Erfolg, `1` Funde, `2` Voraussetzung fehlt oder Bedienfehler, `130` abgebrochen.

## Schritte von Hand bis zum Push

1. Auf GitHub ein **leeres** Repo `ZAK256atGitHub/CMD-PartitionScout` anlegen, ohne README, Lizenz oder `.gitignore`.
2. Einstellungen nach `docs/OFFENE_PUNKTE.md`: Pull Requests „Collaborators only“, Issues eingeschaltet lassen.
3. Im erzeugten Repo, wie es die Zusammenfassung von `build` ausgibt:

   ```bash
   cd ../CMD-PartitionScout-public
   git log --format='%an <%ae> %ad'   # Identität und +0000 prüfen
   git remote add origin https://github.com/ZAK256atGitHub/CMD-PartitionScout.git
   git push -u origin master
   ```

Spätere Stände kann das Werkzeug noch nicht veröffentlichen. Dafür gibt es einen eigenen offenen Punkt.
