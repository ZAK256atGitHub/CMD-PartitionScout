# Implementation Plan: Prüfungen auf GitHub (CI)

**Branch**: `nicht erstellt` (Arbeit auf `develop` im Klon) | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/035-ci-pruefungen/spec.md`

## Summary

Eine Workflow-Datei `.github/workflows/check.yml` lässt GitHub Actions nach jedem Push auf `master` und auf Knopfdruck `python -m tools.check` ausführen: ein Job auf `ubuntu-24.04` mit Python 3.14, Installation genau mit den Befehlen der README (Lock-Datei als Vorgabe), Qt im Modus `offscreen` (R1–R5). Ein neuer Test `tests/test_ci_workflow.py` sichert, dass Workflow, README (beide Sprachen) und Lock-Datei zusammenpassen (R6). README, `docs/VEROEFFENTLICHEN.md` und `docs/OFFENE_PUNKTE.md` werden fortgeschrieben (R8). `tools/check.py` und die Lock-Datei bleiben unverändert.

## Technical Context

**Language/Version**: GitHub-Actions-Workflow (YAML); Test in Python, läuft mit dem Projekt ab 3.11 (`tomllib` ist nicht nötig, reine Textprüfung).

**Primary Dependencies**: `actions/checkout@v7`, `actions/setup-python@v7` (aktuelle Hauptversionen, abgefragt am 21.12.2026: v7.0.1 bzw. v7.1.0); Systempakete für Qt offscreen per `apt-get` (R4).

**Storage**: keine; pip-Cache von `setup-python`, Schlüssel `requirements-lock.txt`.

**Testing**: pytest, neue Datei `tests/test_ci_workflow.py` (Textprüfung der Workflow-Datei gegen README und Lock-Datei); der Workflow selbst wird durch den ersten echten Lauf auf GitHub geprüft (quickstart.md).

**Target Platform**: GitHub-gehosteter Runner `ubuntu-24.04`, Python 3.14.

**Project Type**: Projekt-Infrastruktur; die Anwendung ändert sich nicht.

**Performance Goals**: Lauf ≤ 10 min (SC-002); erwartet: Installation ~1 min (mit Cache weniger), Prüfungen ~1–2 min.

**Constraints**: nur Leserechte, keine Secrets (FR-006); keine Auslöser außer Push auf `master` und Start von Hand (FR-001); Befehle wie in der README (FR-003/FR-004).

**Scale/Scope**: eine Workflow-Datei (~40 Zeilen), ein Testmodul (~6 Tests), Docs-Änderungen in 5 Dateien.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist nur die Vorlage; Prüfsteine sind die Regeln aus CLAUDE.md:

| Regel | Status |
|---|---|
| Neues Feature (Entwicklerwerkzeug/Infrastruktur) mit komplettem Spec-Kit-Durchlauf | ✅ Specify, Plan; danach Tasks und Implement (Clarify nicht nötig, keine offenen Fragen) |
| `develop` nie pushen, nach GitHub nur mit `an_GitHub_senden` auf ausdrücklichen Wunsch | ✅ Workflow reagiert nur auf `master`; Senden macht der Entwickler |
| Kommentare englisch, Docs deutsch, README.md/README.de.md gemeinsam | ✅ Kommentare in YAML und Test englisch; Meldungen der Asserts deutsch wie in den übrigen Tests |
| Analyse-Log mitziehen | ✅ nicht betroffen (R9) |
| Offene Punkte pflegen | ✅ CI-Punkt abhaken, Windows/macOS neu, Lock-Datei-Punkt fortschreiben (R8) |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/035-ci-pruefungen/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── workflow.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
.github/workflows/check.yml   # new: CI workflow (contracts/workflow.md)
tests/test_ci_workflow.py     # new: workflow matches README, lock file and the contract (R6)
README.md / README.de.md      # Development: one sentence on the CI run (together)
docs/VEROEFFENTLICHEN.md      # after sending: look at the run, what to do if it is red
docs/OFFENE_PUNKTE.md         # tick CI point, new point Windows/macOS, update lock-file point
```

**Structure Decision**: Nur die eine Workflow-Datei, keine Hilfsskripte: Der Workflow ruft dieselben Befehle wie ein Entwickler nach README auf (`tools.check` bündelt die Prüfungen schon). Der Test liegt bei den übrigen Tests, damit er mit `tools.check` (auch in CI) läuft.

## Complexity Tracking

Keine Verstöße.
