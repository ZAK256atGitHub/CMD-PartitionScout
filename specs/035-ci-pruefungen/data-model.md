# Data Model: Prüfungen auf GitHub (CI)

Das Feature führt keine Datenstrukturen im Code ein. Beteiligt sind:

- **Workflow** (`.github/workflows/check.yml`): Auslöser, Rechte, ein Job mit festen Schritten; Aufbau in [contracts/workflow.md](contracts/workflow.md).
- **Prüflauf**: von GitHub erzeugt, je Commit von `master` oder je Start von Hand. Zustände: wartend → laufend → erfolgreich | gescheitert | abgebrochen (abgebrochen, wenn ein neuerer Push für denselben Branch kommt, FR-007).
- **Bestehend, unverändert**: `requirements-lock.txt` (Kopfzeile „Created with Python 3.14“ ist die Quelle der Python-Version), `tools/check.py` (Exit-Code 0 nur bei drei bestandenen Prüfungen), Codeblöcke „Development“/„Entwicklung“ in `README.md`/`README.de.md` (Quelle der Befehle).
