# Quickstart: Prüfungen auf GitHub (CI) prüfen

## Lokal (vor dem Senden)

```bash
python -m tools.check                    # grün, inkl. tests/test_ci_workflow.py
python -m pytest -q tests/test_ci_workflow.py
python -m tools.publish check    # 0 Funde; prüft HEAD, also erst nach dem Commit aussagekräftig
```

Gegenprobe für den Test: in einer Kopie der Workflow-Datei `-c requirements-lock.txt` entfernen oder `python-version` auf `"3.13"` setzen → `tests/test_ci_workflow.py` schlägt fehl (danach zurücksetzen).

## Auf GitHub (nach dem Senden durch den Entwickler)

1. Senden: `python -m tools.publish an_GitHub_senden "Add CI workflow for the checks" --no-search-terms` (im eigenen Terminal, Anmeldung mit Token).
2. Lauf abfragen, ohne Anmeldung:

   ```bash
   curl -s "https://api.github.com/repos/ZAK256atGitHub/CMD-PartitionScout/actions/runs?branch=master&per_page=1"
   ```

   Erwartet: `head_sha` = neuer `master`-Commit, `event: push`, `status: completed`, `conclusion: success` (SC-001); Dauer `updated_at − run_started_at` ≤ 10 min (SC-002).
3. Im Protokoll (Actions-Seite → Lauf → Schritt „python -m tools.check“): Zusammenfassung „Ergebnis“ mit ruff, mypy, pytest OK; Testzahl wie lokal bis auf umgebungsabhängig übersprungene Tests (SC-003).
4. Start von Hand: Actions → „Checks“ → „Run workflow“ → Branch `master` → „Run workflow“ (SC-004); neuer Lauf mit `event: workflow_dispatch`, grün.

Bei Rot: Protokoll lesen, lokal auf `develop` beheben, `tools.check`, neu senden.
