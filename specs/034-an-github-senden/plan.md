# Implementation Plan: Spätere Stände an GitHub senden

**Branch**: `nicht erstellt` (Arbeit auf `master` im bisherigen Repo) | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/034-an-github-senden/spec.md`

## Summary

Das Werkzeug `python -m tools.publish` aus Spec 033 bekommt den Befehl `an_GitHub_senden NACHRICHT`. Er legt den Stand von `develop` als genau einen Commit auf `master` und sendet nur `master` nach GitHub.

- **Squash ohne Checkout**: Der Baum von `develop` (ohne Ausnahmeliste) wird über einen temporären Index gebaut, der Commit entsteht mit `commit-tree` (No-Reply-Identität, UTC) und wird mit `update-ref alt→neu` auf `master` gesetzt. Keine von Git vorgeschlagene Nachricht, keine Konflikte, Zurücknehmen in einem Schritt (research R1).
- **Prüfung vorher** auf dem Stand von `develop`, mit der Prüfung aus Spec 033 (R2). Dann Rückfrage, Push ohne Force (R3), Rück-Merge `master` → `develop` (R4).
- **Pre-Push-Schutz**: ein Hook, der nur geprüfte Fast-Forwards von `master` durchlässt; `an_GitHub_senden` und `schutz_einrichten` richten ihn ein (R5).
- **Umzug** in den Klon als Anleitung in `docs/VEROEFFENTLICHEN.md`; `projekt-sicherung` bleibt ungetrackt an seinem Ort (R9). `CLAUDE.md` bekommt die neue Git-Regel (R10).

## Technical Context

**Language/Version**: Python ≥ 3.11 wie Spec 033 (`tomllib`), mypy für 3.10.

**Primary Dependencies**: Standardbibliothek und `git` (gemessen 2.53.0; nötig: `commit-tree`, `update-ref` mit altem Wert, `merge-base --is-ancestor`, `rev-parse --git-path`, Pre-Push-Hook mit stdin-Zeilen).

**Storage**: Git-Objekte und Refs im Klon, Hook-Datei unter `.git/hooks/`, temporäre Index-Datei im Temp-Ordner.

**Testing**: pytest mit Test-Klon und Bare-Repo in `tmp_path`, `insteadOf` auf die echte Repo-Adresse (R7). Neue Datei `tests/test_publish_send.py`, Hilfen in `tests/publish_helpers.py`.

**Target Platform**: Linux (gemessen); Windows und macOS laut FR-017 (Hook über `sh` von Git, Python-Pfad mit `/`).

**Project Type**: Entwicklerwerkzeug (CLI) im bestehenden Projekt; die Anwendung ändert sich nicht.

**Performance Goals**: ≤ 2 min ohne Netzlaufzeit (SC-001): zwei Prüfungen à ~15 s (Befehl und Hook), Rest im Sekundenbereich.

**Constraints**: Nie `develop` senden, nie Force, keine Tags (FR-007, FR-011); Git-Einstellungen außerhalb des Klons unverändert (FR-013); Kommentare englisch, Ausgaben deutsch.

**Scale/Scope**: geschätzt 300 Zeilen Werkzeug (neues Modul `send.py`, `guard.py`), 35 bis 50 Tests.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist nur die Vorlage; Prüfsteine sind die Regeln aus CLAUDE.md:

| Regel | Status |
|---|---|
| Neues Entwicklerwerkzeug mit komplettem Spec-Kit-Durchlauf | ✅ Specify, Clarify, Plan; danach Tasks und Implement |
| Niemals pushen, Commits nur auf Wunsch | ⚠️ Das Feature **ist** ein Push-Befehl. Gerechtfertigt durch die Entscheidung vom 21.12.2026; die Regel wird mit dem Feature geändert (FR-016, R10). Bis zum Umzug gilt sie im alten Repo weiter: Implementierung und Tests senden nur in Bare-Repos in `tmp_path`, nie nach GitHub |
| Kommentare englisch, Ausgaben und Docs deutsch | ✅ Befehlsnamen deutsch auf Wunsch des Entwicklers, Argumente englisch |
| Analyse-Log mitziehen | ✅ nicht betroffen (R11) |
| Offene Punkte pflegen | ✅ „Spätere Stände veröffentlichen“ und „`master`/`developer` aufteilen“ fortschreiben bzw. abhaken |

Nach Phase 1 erneut geprüft: einzig der gerechtfertigte Punkt zur Push-Regel (siehe Complexity Tracking).

## Project Structure

### Documentation (this feature)

```text
specs/034-an-github-senden/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── publish-command.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
tools/publish/
├── cli.py              # + an_GitHub_senden, schutz_einrichten, pre_push_pruefen (hidden); exit codes 3, 4
├── source.py           # read_source(repo, rev="HEAD"); + helpers: rev_parse, is_ancestor, remote_url
├── send.py             # new: SendPlan (temp index, diff), commit_squash, rollback, push, merge_back (R1–R4)
└── guard.py            # new: hook path/content/install (R5), check of pre-push lines (PushUpdate)
tests/
├── publish_helpers.py  # + clone with bare origin and insteadOf (R7)
├── test_publish_send.py    # new: US1, US3, edge cases
├── test_publish_guard.py   # new: US2 (hook installed and invoked by real git push)
└── test_publish_cli.py     # extended: end-to-end runs of an_GitHub_senden (US1–US3)
docs/VEROEFFENTLICHEN.md   # + Abschnitte „Umzug in den Klon“ und „Spätere Stände senden“
docs/OFFENE_PUNKTE.md      # Punkte fortschreiben
CLAUDE.md                  # Abschnitt Git neu (R10)
README.md / README.de.md   # Abschnitt Entwicklung: ein Satz zu an_GitHub_senden (gemeinsam)
```

**Structure Decision**: Zwei neue Module im bestehenden Paket, damit `cli.py` dünn bleibt und Hook-Logik getrennt testbar ist. Wiederverwendet ohne Änderung: `rules.apply_exclusions`, `scan.scan`, `settings.load_settings/validate_identity/parse_identity`, `cli.local_users`, `cli.REPOSITORY_URL`; `cli.check_preconditions` bleibt für `build`, die neuen Vorbedingungen stehen in `send.py`.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Werkzeug pusht entgegen der bisherigen Regel „niemals pushen“ | Entscheidung vom 21.12.2026: nur `master` öffentlich, über einen geprüften Befehl | Push von Hand ohne Werkzeug: genau die Fallen (Nachricht mit allen Zwischen-Commits, Identität, Zeitzone, vergessener Rück-Merge, versehentlicher Push von `develop`), die das Feature abfangen soll |
