# Quickstart: Spätere Stände an GitHub senden

Prüfschritte nach der Umsetzung. Befehle und Ausgaben: [contracts/publish-command.md](contracts/publish-command.md).

## 1. Automatische Tests

```bash
.venv/bin/python -m pytest -q tests/test_publish_*.py
.venv/bin/python -m tools.check
```

Erwartet: alles grün. Die Tests senden in ein Bare-Repo in `tmp_path` (research R7), kein Netz.

## 2. Probelauf in einem Wegwerf-Ordner (ohne GitHub)

1. Bare-Repo anlegen und den echten Klon-Ablauf nachstellen: `git clone` des Bare-Repos, `origin` auf die Repo-Adresse setzen, `url.<bare>.insteadOf` in einer eigenen Git-Konfiguration (`GIT_CONFIG_GLOBAL`).
2. `develop` anlegen, zwei Commits, `an_GitHub_senden "Test"` → Rückfrage mit `n` beantworten: Exit 0, `master` unverändert.
3. Noch einmal mit `j`: genau ein neuer Commit im Bare-Repo, Zeit `+0000`, `develop` dort nicht vorhanden.
4. `git push origin develop` von Hand: abgelehnt mit deutscher Meldung (US2 Szenario 2).

## 3. Umzug (einmalig, echt)

Nach der Anleitung in `docs/VEROEFFENTLICHEN.md` (research R9). Danach im Klon:

- `git branch` zeigt `develop` (ausgecheckt) und `master`.
- `git config user.email` zeigt die No-Reply-Adresse.
- `git status` ist sauber, `projekt-sicherung` liegt da, ist aber ungetrackt und nicht als neu gemeldet.
- `python -m tools.publish check` meldet 0 Funde.

## 4. Erstes echtes Senden

`python -m tools.publish an_GitHub_senden "Add the publishing command for later releases" --no-search-terms`, Zusammenfassung lesen, mit `j` bestätigen. Danach auf GitHub: ein zweiter Commit auf `master`, kein Branch `develop`.
