# Research: Prüfungen auf GitHub (CI)

## R1 Auslöser und Rechte

- **Decision**: `on: push: branches: [master]` und `workflow_dispatch`; `permissions: contents: read`; `concurrency: group: check-${{ github.ref }}`, `cancel-in-progress: true`.
- **Rationale**: FR-001, FR-006, FR-007. Nur `master` liegt auf GitHub; Pull Requests sind gesperrt (Collaborators only), ein `pull_request`-Auslöser wäre nutzlos. Minimale Rechte, weil der Lauf nichts schreibt.
- **Alternatives considered**: Zeitplan (`schedule`) – vom Entwickler abgelehnt; Auslöser auf alle Branches – unnötig.

## R2 Runner und Python

- **Decision**: `runs-on: ubuntu-24.04` (fest, nicht `ubuntu-latest`), `actions/setup-python@v7` mit `python-version: "3.14"`.
- **Rationale**: FR-002. Eine feste Ubuntu-Version verhindert, dass ein Wechsel von `ubuntu-latest` die Paketnamen in R4 unbemerkt bricht; der Wechsel wird dann bewusst gemacht. 3.14 ist die Version, mit der die Lock-Datei entstand (Kopf von `requirements-lock.txt`).
- **Alternatives considered**: `ubuntu-latest` – bequemer, aber unvorhersehbar; Matrix mit weiteren Versionen – außerhalb des Umfangs.

## R3 Installation und Prüfung

- **Decision**: Schritte `python -m pip install --upgrade pip`, `python -m pip install -e ".[dev]" -c requirements-lock.txt`, `python -m tools.check`, jeweils wörtlich wie in der README; pip-Cache von `setup-python` mit `cache: pip` und `cache-dependency-path: requirements-lock.txt`.
- **Rationale**: FR-003, FR-004. Gleiche Befehle wie lokal; `tools.check` lässt alle drei Prüfungen laufen und liefert genau dann 0, wenn alle bestehen, damit endet der Schritt richtig rot oder grün. Der Cache spart Download-Zeit, ändert aber nichts an den Versionen.
- **Alternatives considered**: ruff, mypy, pytest als getrennte Schritte – baut `tools.check` nach und läuft mit ihm auseinander.

## R4 Qt ohne Bildschirm

- **Decision**: Job-weit `env: QT_QPA_PLATFORM: offscreen`; vor der Installation `sudo apt-get update` und `sudo apt-get install -y --no-install-recommends libegl1 libgl1 libxkbcommon0 libfontconfig1 libdbus-1-3`.
- **Rationale**: FR-005. `ldd` auf das Plugin `libqoffscreen.so` von PySide6 nennt (außer Qt selbst und Basisbibliotheken) u. a. `libEGL`, `libGL`, `libxkbcommon`, `libfontconfig`, `libdbus-1`, `libglib-2.0`, `libX11`/`libxcb`. Die genannten Pakete decken die nicht immer vorhandenen ab; glib, X11 und xcb sind im Runner-Abbild enthalten. Heute setzen nur einzelne Testmodule `QT_QPA_PLATFORM` per `setdefault`; die Job-Variable gilt für alle, auch für Tests, die Qt indirekt laden.
- **Alternatives considered**: `xvfb-run` – braucht zusätzlich X-Server und xcb-Pakete, die offscreen-Variante genügt für die Tests.

## R5 Versionen der Actions

- **Decision**: Hauptversions-Tags `@v7` für `actions/checkout` und `actions/setup-python`.
- **Rationale**: Am 21.12.2026 über die GitHub-API ermittelt: neueste Releases v7.0.1 (checkout) und v7.1.0 (setup-python), Tags `v7` vorhanden. Hauptversion bekommt Fehlerbehebungen, bricht aber nicht. Beide Actions stammen von GitHub selbst.
- **Alternatives considered**: auf Commit-SHA pinnen – sicherer gegen manipulierte Tags, aber für zwei offizielle Actions ohne Secrets und mit Leserechten unverhältnismäßig viel Pflege.

## R6 Test gegen Auseinanderlaufen

- **Decision**: `tests/test_ci_workflow.py` liest `.github/workflows/check.yml` als Text (kein YAML-Paket) und prüft: (a) die beiden Befehle aus dem Codeblock „Development“/„Entwicklung“ von `README.md` und `README.de.md` stehen wörtlich als `run:`-Zeilen im Workflow; (b) `python -m tools.check` wird ohne Argumente aufgerufen; (c) die Python-Version im Workflow ist die aus dem Kopf der Lock-Datei („Created with Python 3.14“); (d) Auslöser nur `push` auf `master` und `workflow_dispatch`; (e) `permissions: contents: read`; (f) `QT_QPA_PLATFORM: offscreen`.
- **Rationale**: FR-008. Ein YAML-Parser wäre eine neue Abhängigkeit; die Datei ist klein und wird nach festem Muster (contracts/workflow.md) geschrieben, eine Prüfung auf Zeilen genügt.
- **Alternatives considered**: PyYAML als Dev-Abhängigkeit – neue Abhängigkeit und Lock-Eintrag für einen Test; kein Test – Workflow und README laufen unbemerkt auseinander.

## R7 Prüfung auf private Daten

- **Decision**: Keine Änderung an `tools/publish`; `.github/` wird wie jede andere Datei geprüft und gesendet. Nach dem Commit `python -m tools.publish check` (es prüft HEAD, nicht den Arbeitsbaum); `an_GitHub_senden` prüft ohnehin den Stand von `develop`.
- **Rationale**: FR-011. Der Workflow enthält keine Adressen außer `github.com`-Aktionsnamen und keine Schlüssel.

## R8 Dokumentation

- **Decision**: README beide Sprachen, im Abschnitt Entwicklung ein Satz nach dem Codeblock: GitHub Actions führt dieselben Befehle nach jedem Push auf `master` unter Linux mit Python 3.14 aus (Link auf die Actions-Seite). `docs/VEROEFFENTLICHEN.md`: Abschnitt „Nach dem Senden: Prüflauf auf GitHub“ (wo sehen, ohne Anmeldung per API abfragbar, bei Rot: lokal beheben und neu senden, Lauf wiederholen von Hand). `docs/OFFENE_PUNKTE.md`: CI-Punkt abhaken; neuer Punkt „CI und Tests unter Windows und macOS“ mit den bekannten Stellen (`tests/test_main_window.py` importiert `fcntl`, `tests/test_project_file.py` ruft `os.geteuid()` im Decorator); Lock-Datei-Punkt: Linux/3.14 in CI geprüft, Windows/macOS/3.10 offen. Kein Status-Badge (würde rote Läufe dauerhaft auf der Startseite zeigen und braucht beide READMEs; kann später kommen).
- **Rationale**: FR-009, FR-010, US3.

## R9 Analyse-Log

- **Decision**: nicht betroffen.
- **Rationale**: Weder Auswertung noch Anwendung ändern sich; `tests/test_analysis_log.py` und Snapshots bleiben unverändert.

## R10 Erster Lauf rot: Benutzername `runner`

- **Befund** (21.12.2026, Lauf 50845443848 zu `f56eef9`): Installation grün, `tools.check` rot. Das Protokoll ist ohne Admin-Anmeldung nicht abrufbar; lokal nachgestellt (frischer Klon, frisches venv, leeres HOME): `tests/test_publish_rules.py::test_checked_in_project_has_no_findings_without_packed_images` nimmt den angemeldeten Benutzer und den Namen des Home-Ordners als private Suchbegriffe. Auf GitHub ist das `runner`, ein gewöhnliches Wort, das im Repo vorkommt (u. a. `.specify/scripts`, Spec 031, Spec 035).
- **Decision**: Kleiner Bugfix im Test: Ist `GITHUB_ACTIONS=true` gesetzt, entfällt der Benutzername, die allgemeinen Regeln laufen weiter. Lokal bleibt der Test unverändert streng.
- **Rationale**: Genau die in der Spec erwartete versteckte Abhängigkeit von der Umgebung (Edge Case „nur lokal grün“). Der Benutzername eines CI-Runners ist nicht privat.
- **Alternatives considered**: `runner` in die Erlaubnisliste – würde auch lokal gelten und verwässert die Prüfung; Wort aus den Docs entfernen – kommt auch in Fremdcode (`.specify`) vor.

## R11 Zweiter Lauf rot: Mindestbreite hängt an der Schrift

- **Befund** (21.12.2026, Lauf 50848735329 zu `053fe4c`, Protokoll vom Entwickler kopiert): ruff und mypy grün, 1 Test rot: `tests/test_main_window.py::test_window_can_shrink_while_disk_is_open` erwartet, dass sich das Fenster auf 500 px verkleinern lässt; auf dem Runner bleibt es bei 511 px. Die Mindestbreite hängt an der Schrift: lokal Noto Sans 493 px, mit DejaVu Sans (Ersatzschrift des Runners) 511 px, lokal nachgemessen.
- **Decision**: Kleiner Bugfix im Test: kleinste Breite ist `max(500, minimumSizeHint)`; zusätzlich muss die Mindestbreite mit geöffnetem Laufwerk unter 600 px bleiben. Damit bleibt der ursprüngliche Fehler (Laufwerk blockiert das Verkleinern) abgedeckt, zusammen mit `test_disk_view_minimum_size_hint_ignores_placeholder_width`.
- **Alternatives considered**: Noto-Schrift im Workflow installieren – verdeckt die Abhängigkeit nur, und andere Systeme (Windows, macOS) haben andere Schriften.
