# Research: Spätere Stände an GitHub senden

Prototyp am 21.12.2026 mit git 2.53.0 in einem Wegwerf-Repo (Bare-Repo als „GitHub“, eigene Git-Konfiguration): R1, R3, R4 und R7 wie beschrieben nachgestellt.

## R1 – Squash-Commit ohne Checkout und ohne Konflikte

- **Decision**: Der Commit entsteht aus dem Baum von `develop`, ohne `master` auszuchecken:
  1. `git merge-base --is-ancestor master develop` muss gelten (FR-002). Weil nach jedem Senden `master` zurück in `develop` gemergt wird, ist das der Normalfall.
  2. Baum bauen mit einem temporären Index (`GIT_INDEX_FILE` in einer Temp-Datei): `read-tree develop`, Ausnahmen mit `update-index --force-remove` entfernen, `write-tree`.
  3. Unterscheidet sich der Baum nicht vom Baum von `master` → „nichts Neues“ (FR-003).
  4. `commit-tree <baum> -p master -m <nachricht>` mit `GIT_AUTHOR_*`/`GIT_COMMITTER_*` aus der No-Reply-Identität und Datum `…+0000` (FR-005).
  5. `update-ref refs/heads/master <neu> <alt>`: setzt `master` nur, wenn er noch auf `<alt>` steht.
- **Rationale**: Kein `git merge --squash`, also keine von Git vorgeschlagene Nachricht und keine Konflikte: Der neue Stand ist per Definition der von `develop`. Arbeitsbaum, echter Index und ausgecheckter Branch bleiben unberührt; Zurücknehmen ist ein einziges `update-ref refs/heads/master <alt> <neu>`.
- **Alternatives considered**: `git checkout master && git merge --squash develop && git commit` – verändert Arbeitsbaum zweimal, braucht Konfliktbehandlung und Nachrichtenfilter. Kein Squash, sondern `fast-import` wie in Spec 033 – unnötig, weil die Objekte schon im Repo liegen.

## R2 – Prüfung auf dem zu sendenden Stand

- **Decision**: `source.read_source(repo, rev)` bekommt einen Parameter `rev` (Vorgabe `"HEAD"`, `check`/`build` unverändert). `an_GitHub_senden` liest `develop`, wendet `rules.apply_exclusions` an und ruft `scan.scan` wie `check`. Die Prüfung läuft **vor** dem Anlegen des Commits; bei Funden wird also gar nichts angelegt (FR-004).
- **Rationale**: Der geprüfte Dateistand ist genau der Baum aus R1 (gleiche Ausnahmeliste); ein Commit, der gleich wieder zurückgenommen werden müsste, entsteht gar nicht erst.

## R3 – Senden

- **Decision**: `git push origin refs/heads/master:refs/heads/master` – ohne `--force`, ohne `--tags`, ohne `--no-verify`. stdin, stdout und stderr werden **nicht** umgeleitet, damit Git nach Zugangsdaten fragen kann und der Entwickler die Meldungen von Git sieht. Exit-Code ≠ 0 → Zurücknehmen nach R1 Schritt 5, Exit 3 („Senden gescheitert“).
- **Remote-Prüfung**: `git config --get remote.origin.url` muss `REPOSITORY_URL` sein, mit oder ohne `.git` (FR-002). Bewusst nicht `git remote get-url`: das liefert schon die per `insteadOf` umgeschriebene Adresse.
- **Rationale**: GitHub lehnt einen Nicht-Fast-Forward ohne Force ab; damit ist der Edge Case „GitHub hat einen neueren `master`“ ohne Netzabfrage vorab abgedeckt.

## R4 – Rück-Merge

- **Decision**: Nach erfolgreichem Senden auf `develop` (ausgecheckt) `git merge --no-edit --no-ff master`. Konfliktfrei, weil `master` jetzt denselben Baum wie `develop` hat (bis auf die Ausnahmen, die auf `develop` unverändert bleiben). Der Merge-Commit bleibt lokal; Identität ist die lokale des Klons.
- **Rationale**: Danach gilt wieder `master ⊂ develop` (R1 Schritt 1), der nächste Aufruf hat keine Handarbeit (SC-005). Scheitert der Merge doch: Push bleibt gültig, Meldung nennt `git merge master` (Exit 4).
- **Alternatives considered**: `develop` auf `master` zurücksetzen – würde die lokale Historie auf `develop` wegwerfen.

## R5 – Pre-Push-Schutz

- **Decision**: Datei an `git rev-parse --git-path hooks/pre-push` (beachtet `core.hooksPath`). Inhalt: ein kurzes `sh`-Skript mit Kennzeile `# cmd-partitionscout publish guard v1`, das `exec "<python>" -m tools.publish pre_push_pruefen "$@"` ausführt; `<python>` ist `sys.executable` beim Einrichten (unter Windows mit `/`). Git für Windows führt Hooks mit seiner `sh` aus; ausführbar machen mit `chmod` (unter Windows ohne Wirkung, nicht nötig).
- **Interner Befehl `pre_push_pruefen`** (nicht in der Hilfe-Übersicht): liest von stdin die Zeilen `<lokale ref> <lokaler sha> <entfernte ref> <entfernter sha>` und lehnt ab (Exit 1, deutsche Meldung), wenn
  - die entfernte Ref nicht `refs/heads/master` oder die lokale Ref nicht `refs/heads/master` ist (andere Branches, Tags, `--all`),
  - der lokale sha nur aus Nullen besteht (Löschen),
  - der entfernte sha nicht aus Nullen besteht und kein Vorfahr des lokalen ist (`merge-base --is-ancestor`; unbekannter sha → kein Fast-Forward → ablehnen),
  - die Prüfung auf private Daten für den lokalen sha Funde hat.
- **Einrichten (FR-012)**: Datei fehlt → schreiben und melden. Datei hat die Kennzeile → auf den aktuellen Inhalt bringen (eigener Hook, z. B. anderer Python-Pfad). Andere Datei → Abbruch, nichts überschreiben.
- **Ohne Suchbegriffe**: Der Hook prüft mit dem, was eingetragen ist, und gibt wie `check` einen Hinweis; kein Abbruch (`--no-search-terms` gibt es im Hook nicht).
- **Sicheres Scheitern**: Der Hook läuft mit dem Klon als aktuellem Ordner (Git setzt ihn auf die oberste Ebene des Arbeitsbaums), `-m tools.publish` findet das Paket dort. Fehlt Python oder das Paket, endet `exec` mit einem Exit-Code ≠ 0, und Git lehnt den Push ab. In Tests ohne `tools/` im Test-Klon wird `PYTHONPATH` auf den Projektordner gesetzt, und jede Ablehnung wird an ihrer deutschen Meldung erkannt, nicht nur am Exit-Code.
- **Nachtrag aus der Umsetzung**: `python -m tools.publish` im Hook findet das Paket im aktuellen Ordner vor `PYTHONPATH` (`sys.path[0]`). Der Hook nutzt also immer das Werkzeug aus dem Arbeitsbaum des Klons. Fehlt dort `pre_push_pruefen` (älterer Stand ausgecheckt), scheitert der Hook und der Push wird abgelehnt. Der Laufzeittest mit echtem Repo-Inhalt legt deshalb die aktuelle Fassung von `tools/publish/` in den Test-Klon.
- **Rationale**: Der Hook prüft beim Senden per Befehl ein zweites Mal (rund 15 s); bewusst ohne Umgehung, damit es keinen Schalter gibt, der die Prüfung abschaltet. `--no-verify` lässt sich nicht verhindern (Edge Case, Anleitung).
- **Alternatives considered**: Hook in Python direkt (Shebang) – unter Windows nicht zuverlässig. `core.hooksPath` auf einen Ordner im Repo – würde mit veröffentlicht und für alle Klone gelten.

## R6 – Rückfrage

- **Decision**: Zusammenfassung auf stdout, dann `input("Senden? [j/N] ")`. Nur `j`/`ja` (ohne Groß-/Kleinschreibung, Leerzeichen ignoriert) sendet; `EOFError` (kein Terminal) zählt als Nein. `--yes` überspringt die Frage. Die Frage kommt **nach** Prüfung und Anlegen des Commits, aber **vor** dem Senden; bei Nein wird der Commit nach R1 Schritt 5 zurückgenommen (Exit 0, „nicht gesendet“).

## R7 – Tests ohne Netz

- **Decision**: Test-Klon mit `origin` = echte `REPOSITORY_URL` und in der Test-Git-Konfiguration `url.<bare>.insteadOf = <REPOSITORY_URL>.git` (und ohne `.git`). So greift die Remote-Prüfung aus R3 mit der echten Adresse, gesendet wird aber ins Bare-Repo in `tmp_path`. Rückfrage über `monkeypatch` von `input`. Der Hook wird mit dem Python der Tests eingerichtet und echt von Git aufgerufen.

## R8 – Ausgaben und Exit-Codes

- **Decision**: wie Spec 033 (0 ok, 1 Funde, 2 Fehlbedienung, 130 Strg+C), dazu 3 = Senden gescheitert (Commit zurückgenommen), 4 = gesendet, aber Rück-Merge gescheitert. Strg+C vor dem Senden → Zurücknehmen, 130. Strg+C während `git push` → Git entscheidet; die Meldung nennt den Stand (`master` lokal, `git ls-remote origin master` zum Nachsehen).

## R9 – Umzug als Anleitung (FR-015)

- **Decision**: Neuer Abschnitt in `docs/VEROEFFENTLICHEN.md`:
  1. `git clone https://github.com/ZAK256atGitHub/CMD-PartitionScout.git` in einen neuen Ordner; `git switch -c develop`.
  2. Lokale Identität im Klon: `git config user.name ZAK256`, `git config user.email <No-Reply-Adresse>`.
  3. Neueren Stand des alten Repos übernehmen: im alten Repo `git diff --binary <Ausgangsstand> HEAD -- . ':!.claude/skills/projekt-sicherung'` (Ausgangsstand steht in `docs/OFFENE_PUNKTE.md`, heute `c18a3fb`), im Klon `git apply --index`, dann committen.
  4. `projekt-sicherung` in den Klon an dieselbe Stelle kopieren und in `.git/info/exclude` eintragen: ungetrackt, nie committet, nie gesendet; die Ausnahmeliste bleibt als zweite Sicherung.
  5. `.venv` neu anlegen; Pre-Push-Schutz einrichten lassen (erster Aufruf von `an_GitHub_senden` oder `python -m tools.publish schutz_einrichten`).
  6. Das alte Repo bleibt als Archiv liegen; dort wird nicht mehr gearbeitet.
- **Rationale**: `sicherung.py` ermittelt den Projektordner aus seinem eigenen Pfad (`parents[4]`); an derselben Stelle, aber ungetrackt, funktioniert es ohne Änderung. Das erfüllt FR-015 („nicht im Repo“) ohne Umbau des Werkzeugs.
- **Neuer Befehl `schutz_einrichten`**: richtet nur den Pre-Push-Schutz ein (gleiche Funktion wie in FR-012), damit er schon vor dem ersten Senden steht.

## R10 – CLAUDE.md

- **Decision**: Abschnitt „Git“ neu: Gearbeitet wird im Klon auf `develop`; `develop` wird nie gepusht; nach GitHub gelangt ein Stand nur mit `python -m tools.publish an_GitHub_senden` auf ausdrücklichen Wunsch des Entwicklers; nie `--no-verify`, nie Force-Push; Commits nur auf Wunsch. Hinweis, dass das alte Repo Archiv ist.

## R11 – Analyse-Log

- Nicht betroffen: keine Änderung unter `src/`.
