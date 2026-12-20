# Research: Veröffentlichen mit frischer Historie

Messungen am 20.12.2026 auf dem Entwicklungsrechner (Hyper-V-Gast, Ubuntu 26.04.1, Python 3.14, git 2.53.0) am Stand `9878e4f` plus den Änderungen vom selben Tag.

## R1 Wie entsteht der eine Commit?

- **Decision**: Das Werkzeug liest die Dateiliste mit Modus und Blob-Hash aus dem Ausgangscommit (`git ls-tree -r -z --full-tree HEAD`) und die Inhalte mit einem einzigen `git cat-file --batch`. Im neuen Repo schreibt es den Commit mit einem einzigen `git fast-import`: ein Commit ohne Vorgänger auf `refs/heads/master`, Autor und Committer ausdrücklich angegeben, Dateien mit ihrem Modus (`100644`, `100755`, `120000`) und Inhalt. Danach setzt es `HEAD` auf `refs/heads/master` und füllt den Arbeitsbaum mit `git checkout` bzw. `git reset --hard`.
- **Rationale**:
  - Durchsucht wird genau das, was später committet wird: die Bytes aus der Objektdatenbank, nicht der Arbeitsbaum (FR-002, FR-007).
  - Modi und Symlinks kommen unabhängig vom Dateisystem in den Commit, auch unter Windows ohne Symlink-Rechte.
  - Git hasht Inhalte. Stimmen Pfad, Modus und Blob-Hash im neuen Commit mit dem Ausgangscommit überein, ist jede Datei nachweislich byte-gleich (SC-002). Das Werkzeug vergleicht beides nach dem Commit selbst.
  - `fast-import` führt keine Hooks aus und braucht weder `user.name` noch eine bestimmte Version von `git init` (kein `--initial-branch`, das erst ab git 2.28 geht).
- **Alternatives considered**:
  - `git archive HEAD | tar`: Das beachtet `export-ignore`-Attribute, also eine zweite, versteckte Ausnahmeliste. Symlinks unter Windows sind ein Problem. Die Modi gingen über das Dateisystem und wären nicht direkt zu prüfen.
  - Dateien kopieren, dann `git add` und `git commit`: Das hängt von `core.autocrlf`, globalen Ignore-Regeln und Hooks des Benutzers ab.
  - `git clone` mit anschließendem `--orphan`: Dabei lägen alle alten Objekte im neuen Repo, bis zu einem `gc`. Eine Gefahr bei jedem späteren Push von Hand.

Ausgangslage im Repo: 647 Dateien mit `100644`, 7 mit `100755`, keine Symlinks, keine Submodule (`160000`). Taucht ein Submodul auf, bricht das Werkzeug mit Bedienfehler ab, weil der Inhalt nicht im Commit läge.

## R2 Umgebung beim Aufruf von git

- **Decision**: Im Projekt laufen nur lesende Befehle: `rev-parse`, `symbolic-ref`, `ls-tree`, `cat-file`. `status` läuft mit `git --no-optional-locks status --porcelain=v1 -z --untracked-files=normal`, damit git nicht einmal den Stat-Cache im Index auffrischt (FR-005). Das neue Repo entsteht mit `git init --template=`, also ohne Vorlagen und Hooks aus der Konfiguration des Benutzers. Lokal im neuen Repo setzt das Werkzeug `user.name`, `user.email` (FR-015) und `core.autocrlf=false`, damit der Arbeitsbaum genau den Commit zeigt.
- **Rationale**: Das Projekt bleibt unberührt (SC-005), und das neue Repo hängt nicht von der Konfiguration des Benutzers ab.
- **Alternatives considered**: `GIT_CONFIG_GLOBAL=/dev/null` für alle Aufrufe. Unter Windows ist das schwerer zu fassen und nicht nötig, weil `fast-import` alle Angaben ausdrücklich bekommt.

## R3 Zeitstempel und Zeitzone des Commits

- **Decision**: Autor- und Commit-Datum sind die aktuelle Zeit **in UTC (`+0000`)**.
- **Rationale**: Die lokale Zeitzone (heute `+0100`) verrät die ungefähre Lage des Entwicklers. Das passt nicht zur pseudonymen Veröffentlichung (Spec US2). Die Zeit selbst ist unkritisch und ohnehin beim Push sichtbar.
- **Alternatives considered**: Datum des Ausgangscommits übernehmen. Das gibt Auskunft über den nicht veröffentlichten Stand (FR-006) und trägt dessen Zeitzone.

## R4 Prüfung auf private Daten: Umfang und Laufzeit

- **Decision**: Die Prüfung läuft über alle zu veröffentlichenden Blobs. `*.xz` wird mit `lzma` im Speicher entpackt und zusätzlich entpackt durchsucht. Gesucht wird mit regulären Ausdrücken auf Bytes. Textdateien (kein NUL-Byte, kein `.xz`) melden die Zeilennummer, alle anderen den Byte-Offset. Auch der Pfad jeder Datei wird geprüft (FR-007).
- **Messung**: alle 654 Dateien gelesen, die 81 xz-Dateien entpackt, 2,2 GiB mit sechs Mustern durchsucht in **26,6 s**. Das liegt deutlich unter SC-001 (2 min). Größter Posten sind die entpackten Abbilder (je bis 256 MiB, meist `$00`/`$FF`).
- **Nachtrag (Umsetzung, 20.12.2026)**: Mit allen fünf Mustern (E-Mail, Schlüssel, Home-Pfad, Benutzername, Suchbegriffe) dauerte die Prüfung zunächst 82–109 s, nahe an SC-001. Abhilfe: Ein Muster läuft nur, wenn ein Text, den jeder Treffer enthalten muss, in den kleingeschriebenen Daten vorkommt (`@`, Benutzername, `KEY_LITERALS`, Varianten der Suchbegriffe). Danach **15,7 s** für 652 Dateien bzw. 2,17 GiB (Test mit `CMD_PS_SLOW=1`), `check` am echten Projekt 14 s.
- **Alternatives considered**: Läufe aus `$00`/`$FF` vorher überspringen. Das machte die Offsets komplizierter; die Vorprüfung auf feste Texte reicht.

## R5 Fundarten und Muster

| Fundart | Muster (vereinfacht) | Wert in der Ausgabe |
|---|---|---|
| `home-pfad` | `/home/<u>`, `/Users/<u>`, `<Laufwerk>:\Users\<u>`, `<Laufwerk>:/Users/<u>`, jeweils ohne Unterscheidung von Groß- und Kleinschreibung, `<u>` als ganzes Wort | voll |
| `benutzername` | `<u>` als ganzes Wort, ohne Unterscheidung von Groß- und Kleinschreibung | voll |
| `email` | übliche Form `<lokal>@<domain>.<tld>`, ausgenommen `*@users.noreply.github.com`, `noreply@anthropic.com`, `*@example.com/.org/.net` | voll |
| `schluessel` | `-----BEGIN … PRIVATE KEY-----`, `ghp_`/`gho_`/`ghu_`/`ghs_`/`ghr_` + 36 Zeichen, `github_pat_…`, `AKIA` + 16, `sk-ant-…`, `xox[abprs]-…` | erste 4 Zeichen + „…“ |
| `suchbegriff` | Begriffe aus der Einstellungsdatei, ohne Unterscheidung von Groß- und Kleinschreibung, als UTF-8 und als Latin-1 | „Suchbegriff Nr. n“ |
| `nicht-pruefbar` | xz lässt sich nicht entpacken | Fehlermeldung von `lzma` |

- `<u>` ist der lokale Benutzername (`getpass.getuser()`, dazu `Path.home().name`, falls abweichend). Treffer am echten Repo heute: nur in `.claude/skills/projekt-sicherung/` (ausgenommen). Die `/home`-Stellen in `docs/VICE_HAENGER_CMD_HD.md` und den Tasks von Spec 021/022 sind allgemeine Suchbefehle ohne Benutzernamen und keine Funde.
- Eine Fundart für die E-Mail aus der Git-Konfiguration gibt es nicht mehr (Klärung vom 20.12.2026): Das Werkzeug liest keine E-Mail-Adresse aus der Git-Konfiguration. Private E-Mail-Adressen werden auch nicht als Suchbegriffe eingetragen, nirgends (Klärung vom 20.12.2026). Jede nicht erlaubte Adresse im Repo, also auch eine private, meldet die Fundart `email`.
- Stand heute ist die einzige E-Mail, die gemeldet würde, die Adresse des VICE-Autors in `docs/VICE_HAENGER_CMD_HD.md`. Sie kommt als Eintrag in die allgemeine Erlaubnisliste, beschränkt auf diese Datei (Spec SC-004, Entscheidung beim ersten Lauf, siehe Quickstart). Nachtrag 20.12.2026: Die Adresse wurde aus der Doku entfernt, `ALLOW` ist leer.

## R6 Erlaubnisliste

- **Decision**: Ein Eintrag hat Wert, Dateien und Begründung (Klärung 2). Der Wert wird ohne Unterscheidung von Groß- und Kleinschreibung mit dem gefundenen Text verglichen. `files = ["*"]` bedeutet „überall“. Allgemeine Einträge stehen in `tools/publish/rules.py`, persönliche in der Einstellungsdatei. Ein Eintrag, der in einem Lauf nichts freigibt, erscheint als Hinweis „veraltet“ (FR-011).
- **Rationale**: Ein freigegebener Wert fällt an einer neuen Stelle wieder auf. Ganze Muster (z. B. Domains) bleiben im Code, wo sie begründet sind.

## R7 Einstellungsdatei

- **Decision**: TOML unter `~/.config/cmd-partitionscout/publish.toml` (auf allen Systemen gleich, wie `vice_testdata.toml`). Andere Datei per `--config` oder Umgebungsvariable `CMD_PS_PUBLISH_CONFIG`. Gelesen mit `tomllib` (Python ≥ 3.11, wie der Testdaten-Generator). Unter Python 3.10 nennt das Werkzeug den Grund und bricht mit Bedienfehler ab. Die Umwandlung aus dem eingelesenen Dictionary ist getrennt und ohne `tomllib` testbar.
- **Rationale**: Gleiches Muster wie `tools/vice_testdata/config.py`. Die Datei liegt außerhalb des Repos (Spec, Key Entities).
- **Alternatives considered**: JSON, das schon unter 3.10 lesbar wäre. Für Listen von Begriffen mit Kommentaren ist es unhandlich. Das Werkzeug läuft ohnehin nur auf dem Entwicklungsrechner.

## R8 Identität

- **Decision**: `--author "Name <E-Mail>"` geht vor `[identity]` in der Einstellungsdatei. Gültig ist eine E-Mail nach dem Muster `^(\d+\+)?[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?@users\.noreply\.github\.com$`. Abgelehnt werden ein leerer Name, „Your Name“ und `you@example.com` (FR-016).

## R9 Exit-Codes

- **Decision**: `0` für Erfolg oder Prüfung ohne Fund, `1` für Funde der Prüfung, `2` für Voraussetzungen, Bedienfehler und Fehler von git. Das passt zu `argparse`, das bei falschen Argumenten ebenfalls `2` liefert. Strg+C gibt `130` zurück, nachdem das Werkzeug aufgeräumt hat.

## R10 Aufräumen

- **Decision**: Alles, was scheitern kann, ohne dass etwas angelegt wird, kommt vor dem Anlegen des Zielordners: Voraussetzungen, Lesen der Blobs, Prüfung. Danach läuft der Bau in `try`/`except BaseException`: Bei einem Fehler oder Strg+C entfernt das Werkzeug einen selbst angelegten Zielordner bzw. leert einen vorher leeren (FR-018). Unter Windows sind Objektdateien schreibgeschützt. `shutil.rmtree` bekommt dafür einen Handler, der das Schreibrecht setzt und es erneut versucht.

## R11 Tests

- **Decision**: Die Tests bauen kleine Git-Repos in `tmp_path` mit eigener `GIT_CONFIG_GLOBAL`-Datei und `GIT_CONFIG_NOSYSTEM=1`, damit die Konfiguration des Entwicklers keine Rolle spielt. Dazu kommt eine Test-Einstellungsdatei (SC-006). Benutzername und Home-Verzeichnis werden als Parameter übergeben, nicht aus der Umgebung gelesen. Ein Test prüft den echten Projektstand (`HEAD`) mit den allgemeinen Regeln und dem tatsächlichen Benutzernamen, aber nur die Dateien ohne `.xz`, weil das Entpacken aller Abbilder 27 s kostet. Die volle Prüfung samt Abbildern steht im Quickstart (SC-004). Die xz-Prüfung decken eigene kleine Abbilder in den Tests ab.
- **Rationale**: Die Testsuite (heute 63 s) soll nicht um eine halbe Minute langsamer werden.

## R12 Analyse-Log

- Nicht betroffen (FR-022). Das Werkzeug liegt unter `tools/publish/`, importiert nichts aus `src/cmd_partitionscout/` und ändert keine Auswertung.
