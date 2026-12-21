# Contract: `.github/workflows/check.yml`

Was die Workflow-Datei festlegt; `tests/test_ci_workflow.py` prüft die mit ✓ markierten Punkte (research R6).

| Punkt | Festlegung | Test |
|---|---|---|
| Name | `name: Checks` | |
| Auslöser | nur `push` mit `branches: [master]` und `workflow_dispatch` (ohne Eingaben) | ✓ |
| Rechte | `permissions: contents: read` auf oberster Ebene | ✓ |
| Gleichzeitige Läufe | `concurrency` je Ref, `cancel-in-progress: true` | |
| Job | genau einer, `check`, `runs-on: ubuntu-24.04`, `timeout-minutes: 15` | |
| Umgebung | `QT_QPA_PLATFORM: offscreen` für den Job | ✓ |
| Schritt 1 | `actions/checkout@v7` | |
| Schritt 2 | `actions/setup-python@v7`, `python-version: "3.14"`, `cache: pip`, `cache-dependency-path: requirements-lock.txt` | ✓ (Version = Kopf der Lock-Datei) |
| Schritt 3 | Systempakete für Qt: `sudo apt-get update` und `sudo apt-get install -y --no-install-recommends libegl1 libgl1 libxkbcommon0 libfontconfig1 libdbus-1-3` | |
| Schritt 4 | `run: python -m pip install --upgrade pip` | |
| Schritt 5 | `run: python -m pip install -e ".[dev]" -c requirements-lock.txt` | ✓ (wörtlich wie README.md und README.de.md) |
| Schritt 6 | `run: python -m tools.check` ohne Argumente | ✓ (wörtlich wie README, ohne Argumente) |
| Secrets | keine (`secrets.` kommt nicht vor) | ✓ |

Ergebnis des Laufs: grün genau dann, wenn alle Schritte mit 0 enden; `tools.check` liefert 0 nur, wenn ruff, mypy und pytest bestehen.
