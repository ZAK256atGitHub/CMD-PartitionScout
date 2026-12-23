# Veröffentlichen

Das Projekt wurde **ohne** seine Git-Historie veröffentlicht (entschieden am 18.12.2026, siehe `docs/OFFENE_PUNKTE.md`): ein neues Repo mit genau einem Commit, der den geprüften Endstand enthält (Spec 033, Befehl `build`, erledigt am 20.12.2026).

Seit dem 21.12.2026 (Spec 034) gilt für alle späteren Stände: Gearbeitet wird in einem **Klon des öffentlichen Repos** auf dem lokalen Branch `develop`, der nie gesendet wird. Nur `master` ist öffentlich. Ein fertiger Stand kommt mit `python -m tools.publish an_GitHub_senden "Nachricht"` als genau ein Commit auf `master` und nach GitHub. Wie man einmalig in den Klon umzieht, steht unten unter „Umzug in den Klon“.

Das Werkzeug `python -m tools.publish` hat diese Befehle:

| Befehl | Zweck |
|---|---|
| `check` | prüft den Stand von `HEAD` auf private Daten, legt nichts an |
| `build ZIELORDNER` | erstes Veröffentlichen: neues Repo mit einem Commit, **pusht nie** (Spec 033) |
| `an_GitHub_senden NACHRICHT` | spätere Stände: `develop` als einen Commit auf `master`, sendet nur `master` (Spec 034) |
| `release_erstellen` | setzt den Versions-Tag auf den gesendeten `master` und sendet nur ihn; GitHub baut daraus das Release (Spec 038) |
| `schutz_einrichten` | richtet den Pre-Push-Schutz im Klon ein (Spec 034) |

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
- keine Tags (die setzt später nur `release_erstellen`, Spec 038), kein Remote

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

## Umzug in den Klon (einmalig, Spec 034)

Danach wird nur noch im Klon gearbeitet; das bisherige Repo mit der vollen Historie bleibt als Archiv liegen und wird nie gepusht. Beispielpfade: altes Repo `~/Projekte/CMD PartitionScout`, Klon `~/Projekte/CMD-PartitionScout`. Nach dem Umzug wurde das alte Repo in `~/Projekte/CMD-PartitionScout-Archiv` umbenannt, damit es sich deutlich vom Klon unterscheidet; die Befehle unten nennen noch den alten Namen.

1. **Klonen und `develop` anlegen:**

   ```bash
   cd ~/Projekte
   git clone https://github.com/ZAK256atGitHub/CMD-PartitionScout.git
   cd CMD-PartitionScout
   git switch -c develop
   ```

2. **Identität nur für diesen Klon** (die No-Reply-Adresse aus der Einstellungsdatei; ohne `--global`):

   ```bash
   git config user.name "ZAK256"
   git config user.email "<Nummer>+ZAK256atGitHub@users.noreply.github.com"
   ```

3. **Neueren Stand des alten Repos übernehmen**, ohne dessen Historie. Der veröffentlichte Ausgangsstand ist der Commit, aus dem `build` erzeugt hat (`c18a3fb`, siehe `docs/OFFENE_PUNKTE.md`):

   ```bash
   git -C "../CMD PartitionScout" diff --binary c18a3fb HEAD -- . ':!.claude/skills/projekt-sicherung' > ../umzug.patch
   git apply --index ../umzug.patch
   git commit -m "Take over the state of the old repository"
   rm ../umzug.patch
   ```

4. **`projekt-sicherung` mitnehmen, aber nie committen:** Ordner an dieselbe Stelle kopieren und lokal ausschließen (gilt nur für diesen Klon, wird nicht veröffentlicht):

   ```bash
   cp -r "../CMD PartitionScout/.claude/skills/projekt-sicherung" .claude/skills/
   mkdir -p .git/info    # fehlt in einem mit build erzeugten Repo
   echo ".claude/skills/projekt-sicherung/" >> .git/info/exclude
   git status --short    # muss leer sein
   ```

   Das Skript ermittelt den Projektordner aus seinem eigenen Pfad und funktioniert an derselben Stelle ohne Änderung. Die Ausnahmeliste des Werkzeugs bleibt als zweite Sicherung.

5. **Umgebung und Schutz:**

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -e . -c requirements-lock.txt
   .venv/bin/pip install -e ".[dev]" -c requirements-lock.txt
   .venv/bin/python -m tools.publish schutz_einrichten
   .venv/bin/python -m tools.publish check
   ```

6. **Altes Repo nur noch als Archiv:** dort nicht mehr arbeiten, nie pushen.

## Spätere Stände senden: `an_GitHub_senden` (Spec 034)

```bash
.venv/bin/python -m tools.publish an_GitHub_senden "Add the hex view" [--no-search-terms] [--yes]
```

Auf `develop` wird ganz normal mit beliebig vielen Commits gearbeitet; ihre Nachrichten und Zeiten bleiben lokal. Der Befehl prüft der Reihe nach und bricht beim ersten Problem ab, ohne etwas zu verändern:

1. `origin` zeigt auf `https://github.com/ZAK256atGitHub/CMD-PartitionScout`
2. `master` und `develop` sind vorhanden, ausgecheckt ist `develop`
3. sauberer Arbeitsbaum
4. `master` ist in `develop` enthalten (sonst erst `git merge master`)
5. Nachricht nicht leer (englisch, mehrere Zeilen erlaubt)
6. persönliche Suchbegriffe vorhanden oder `--no-search-terms`
7. gültige Identität (wie bei `build`)
8. Pre-Push-Schutz: fehlt er, wird er eingerichtet; liegt dort ein anderer Hook, bricht der Befehl ab

Dann:

- **Nichts Neues:** Hat `develop` gegenüber `master` keine Änderung, endet der Befehl ohne Commit.
- **Prüfung** wie bei `check` auf dem Stand von `develop` (ohne die Ausnahmeliste). Bei einem Fund wird nichts angelegt.
- **Ein Commit auf `master`:** Dateistand von `develop` ohne Ausnahmen, nur die übergebene Nachricht, Autor und Committer gleich der Identität, Zeit in UTC. Gebaut ohne Checkout; der Arbeitsbaum bleibt unberührt.
- **Rückfrage** „Senden? [j/N]“ mit Zusammenfassung (neue, geänderte, gelöschte Dateien). Nur `j` oder `ja` sendet; sonst wird der Commit zurückgenommen. `--yes` überspringt die Frage.
- **Senden** nur von `master`, ohne Force, ohne Tags (die setzt nur `release_erstellen`). Scheitert es (kein Netz, Anmeldung, GitHub hat einen neueren `master`), wird der Commit zurückgenommen.
- **Rück-Merge:** `master` wird in `develop` übernommen, damit der nächste Aufruf ohne Konflikt läuft.

Exit-Codes: `0` gesendet, nichts Neues oder Rückfrage verneint, `1` Funde, `2` Voraussetzung fehlt, `3` Senden gescheitert (Commit zurückgenommen), `4` gesendet, aber Rück-Merge gescheitert (`git merge master` von Hand), `130` abgebrochen.

Die Anmeldung bei GitHub fragt `git` selbst ab (Token, Passwortspeicher oder SSH); das Werkzeug speichert nichts.

### Nach dem Senden: Prüflauf auf GitHub (Spec 035)

Jeder Push auf `master` startet auf GitHub den Workflow „Checks“ (`.github/workflows/check.yml`): frische Installation mit `requirements-lock.txt` und `python -m tools.check` unter Linux mit Python 3.14, dazu nur die Tests im Job `check_windows` unter Windows (Spec 040) und im Job `check_macos` unter macOS auf Apple Silicon und Intel (Spec 042). Das Ergebnis steht auf der Seite „Actions“ des Repos; ohne Anmeldung lässt es sich auch abfragen:

```bash
curl -s "https://api.github.com/repos/ZAK256atGitHub/CMD-PartitionScout/actions/runs?branch=master&per_page=1"
```

Erwartet: `head_sha` gleich dem neuen `master`-Commit, `status` `completed`, `conclusion` `success`.

- **Rot:** Im Protokoll des Laufs den Schritt `python -m tools.check` (Zusammenfassung „Ergebnis“) bzw. die Installation ansehen, den Fehler lokal auf `develop` beheben, `tools.check` laufen lassen und neu senden. Der Lauf blockiert nichts: `master` ist dann schon gesendet.
- **Wiederholen ohne neuen Stand:** Actions → „Checks“ → „Run workflow“ → Branch `master`.
- ruff und mypy laufen nur unter Linux, die Tests unter Linux, Windows (rund 20 bis 30 Minuten) und macOS, jeweils mit Python 3.14; ältere Python-Versionen sind ein offener Punkt.

### Pre-Push-Schutz

`schutz_einrichten` (oder der erste Aufruf von `an_GitHub_senden`) legt `.git/hooks/pre-push` an. Er gilt für **jeden** Push aus dem Klon, auch für ein von Hand eingegebenes `git push`:

- durch geht nur ein Fast-Forward von `master` auf `master`, nach einer Prüfung auf private Daten des gesendeten Commits;
- durch geht außerdem ein **neuer** Versions-Tag der Form `vX.Y.Z` (Spec 038), wenn er auf einen Commit zeigt, der schon auf `master` von GitHub liegt; auch dieser Commit wird auf private Daten geprüft. Gedacht ist das für `release_erstellen`;
- abgelehnt werden andere Branches (auch `develop`), andere Tags, das Ändern oder Löschen eines vorhandenen Tags, `--all`, Löschen und Force-Push;
- kann der Schutz nicht laufen (z. B. `.venv` gelöscht), wird der Push abgelehnt;
- er verwendet das Werkzeug aus dem **Arbeitsbaum** des Klons. Ist ein Stand ohne Spec 034 ausgecheckt (z. B. `master` vor dem ersten Senden), lehnt er deshalb jeden Push ab. Gesendet wird immer von `develop` aus.

**Nie `git push --no-verify` benutzen**: Das schaltet den Schutz ab, und Git kann das nicht verhindern.

## Release erstellen: `release_erstellen` (Spec 038)

Ein Release ist ein gesendeter Stand von `master` mit einem Versions-Tag `vX.Y.Z`. Den Tag setzt **nur** dieser Befehl, und nur auf ausdrücklichen Wunsch; Tags von Hand gibt es nicht. Aus dem Tag baut der Workflow „Release“ (`.github/workflows/release.yml`) acht Pakete und legt das Release auf GitHub an: für Linux je ein AppImage und ein tar.gz für x86_64 und aarch64 (Spec 039), für Windows je ein portables ZIP für x64 und ARM64 (Spec 040, nicht signiert), für macOS je ein DMG für Intel (x64) und Apple Silicon (arm64) (Spec 042, ad hoc signiert, nicht von Apple beglaubigt).

### Ablauf

1. **Version anheben** in `pyproject.toml` (`version = "X.Y.Z"`) auf `develop`, committen.
2. **Senden** wie gewohnt mit `an_GitHub_senden` und warten, bis der Prüflauf „Checks“ grün ist.
3. **Probebau (empfohlen):** Actions → „Release“ → „Run workflow“, Feld „tag“ leer lassen. Der Lauf prüft und baut den aktuellen `master` und legt die Pakete nur als Artefakte des Laufs ab (`release-linux-x86_64`, `release-linux-aarch64`, `release-windows-x64`, `release-windows-arm64`, `release-macos-x64`, `release-macos-arm64`, Dateinamen mit `-probe`), ohne Tag und ohne Release. Er dauert rund 30 Minuten, fast nur wegen der Windows-Tests. Der Probebau ist der einzige Weg, die Pakete für aarch64, Windows und macOS vor einem Release zu prüfen. Für macOS legt er zusätzlich Bildschirmfotos ab (`screenshots-macos-x64`, `screenshots-macos-arm64`): das Hauptfenster mit verschiedenen Testabbildern, hell und dunkel, und wenn möglich ein Foto des ganzen Bildschirms. Sie ersetzen den fehlenden Handtest nicht, zeigen aber Fehler der Darstellung; ins Release kommen sie nie.
4. **Release erstellen:**

   ```bash
   .venv/bin/python -m tools.publish release_erstellen [--yes]
   ```

5. **Lauf verfolgen:** Die Ausgabe nennt die Seite „Actions“ und die künftige Adresse des Releases.

### Was der Befehl prüft und tut

Er bricht beim ersten Problem ab, ohne etwas anzulegen:

1. `origin` zeigt auf das öffentliche Repo; `master` von GitHub wird geholt (ohne Tags).
2. Der lokale `master` ist gleich dem `master` auf GitHub, also gesendet.
3. Die Version steht gültig in `pyproject.toml` **auf `master`** (nicht im Arbeitsbaum).
4. Den Tag `v<Version>` gibt es weder lokal noch auf GitHub. Ein Tag wird nie geändert; für einen neuen Stand gibt es eine neue Version.
5. Eine gültige No-Reply-Identität steht in der Einstellungsdatei (wie bei `build`). Sie wird als Urheber des Tags eingetragen, damit die Adresse aus der eigenen Git-Konfiguration nicht im öffentlichen Tag steht.

Dann zeigt er Version, Tag, Commit und Urheber und fragt „Release vX.Y.Z erstellen? [j/N]“ (`--yes` überspringt die Frage). Nur bei `j` oder `ja` legt er einen kommentierten Tag an und sendet **nur diesen Tag**; der Pre-Push-Schutz prüft ihn wie oben beschrieben. Scheitert das Senden oder wird mit Strg+C abgebrochen, entfernt er den lokalen Tag wieder.

Exit-Codes: `0` gesendet oder Rückfrage verneint, `2` Voraussetzung fehlt, `3` Senden gescheitert (lokaler Tag entfernt), `130` abgebrochen.

### Was der Workflow tut

1. **Prüfen** (Ubuntu 24.04): Tag und Version in `pyproject.toml` passen zusammen (`python -m tools.release version_pruefen`), dann `python -m tools.check` wie beim Prüflauf. Daneben laufen die Tests unter Windows und auf beiden Macs; gebaut wird erst, wenn alles grün ist.
2. **Bauen**, als Matrix auf sechs Runnern. **Linux:** x86_64 auf Ubuntu 22.04 (glibc 2.35, damit das Paket auch auf älteren Distributionen läuft), aarch64 auf `ubuntu-24.04-arm` (glibc 2.39; Qt for Python gibt es für ARM nur ab glibc 2.39). Je Runner: Python 3.14, Qt-Pakete aus `requirements-lock.txt`, PyInstaller und `appimagetool` in festen Versionen mit Prüfsummen (`python -m tools.release bauen --installieren`) erzeugen AppImage und tar.gz. Das tar.gz wird entpackt; daran laufen `bestand_pruefen` (jede mitgelieferte Bibliothek muss in `packaging/licenses/inventory.json` stehen, die Anbindungen für X11 und Wayland müssen dabei sein) und je ein Starttest des AppImage und des entpackten Programms ohne Bildschirm (`CMD_PS_SELBSTTEST=1`). **Windows** (x64 und ARM64, je auf einem Runner dieser Architektur): `bauen` erzeugt das ZIP; es wird in einen Ordner mit Leerzeichen und Umlaut entpackt, dann laufen dort `bestand_pruefen` und der Starttest. **macOS** (`macos-15-intel` und `macos-15`): `bauen` erzeugt das DMG; die App wird daraus in einen Ordner mit Leerzeichen und Umlaut kopiert, dann laufen die Prüfung der Signatur (`codesign --verify`), `bestand_pruefen`, der Starttest und die Bildschirmfotos (`python -m tools.release bildschirmfotos ORDNER`).
3. **Veröffentlichen** (nur mit Tag, nur wenn alle sechs Runner grün sind): `python3 -m tools.release pruefsummen` schreibt eine `SHA256SUMS` über alle acht Pakete; dann das Release erst als Entwurf mit allen Dateien, danach veröffentlicht. Scheitert ein Schritt vorher, auch nur auf einer Architektur, entsteht kein Release; ein schon veröffentlichtes Release wird nie überschrieben.

Wiederholen ohne neuen Tag: Actions → „Release“ → „Run workflow“ mit dem vorhandenen Tag im Feld „tag“, z. B. wenn GitHub selbst gestört war.

### Wenn der Lauf rot ist

Den Fehler auf `develop` beheben, die **PATCH-Version erhöhen** (z. B. 0.1.0 → 0.1.1), senden und `release_erstellen` erneut aufrufen. Der rote Tag bleibt stehen; er hat kein Release. Lag es nur an GitHub (z. B. kein arm64-Runner frei), reicht ein neuer Start mit dem vorhandenen Tag (siehe oben).

Meldet `bestand_pruefen` auf einer Architektur eine Bibliothek ohne Eintrag (die Fehler stehen auch als Annotation „Bestandsliste“ am Lauf), den Eintrag samt Lizenztext in `packaging/licenses/` ergänzen; den Text liefert bei Linux die Copyright-Datei des Ubuntu-Pakets dieser Version (`/usr/share/doc/<paket>/copyright`), bei Windows das Projekt, aus dem die DLL stammt (meist von Python oder Qt mitgebracht; Versionen der Python-DLLs in `PCbuild/get_externals.bat` von CPython), bei macOS ebenso (Versionen der Bibliotheken im Python von python.org in `Mac/BuildScript/build-installer.py` von CPython). Das Feld `systems` des Eintrags nennt das System.

Startet ein Job nicht, weil GitHub gerade keinen passenden Runner frei hat oder dieser ausfällt, den Lauf auf der Actions-Seite mit „Re-run failed jobs“ wiederholen; der Tag bleibt dabei unverändert.

### Lokal bauen

```bash
python -m tools.release bauen --installieren   # in einer eigenen venv, nicht in .venv
python -m tools.release bestand_pruefen dist/pyinstaller/cmd-partitionscout
```

`bauen` ohne `--installieren` prüft die Umgebung nur und nennt Abweichungen. Gebaut wird immer für die Architektur des Rechners; AppImage und tar.gz liegen danach in `dist/release/`, eine `SHA256SUMS` schreibt bei Bedarf `python -m tools.release pruefsummen dist/release`. Der Lizenztext der Qt-Drittbestandteile (`packaging/licenses/qt-third-party.txt`) wird mit `python -m tools.release qt_hinweise QTQUELLEN` aus den Qt-Quellen erzeugt, wenn sich die Qt-Version ändert.
