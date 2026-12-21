---

description: "Task list for Spec 035: Prüfungen auf GitHub (CI)"
---

# Tasks: Prüfungen auf GitHub (CI)

**Input**: Design documents from `/specs/035-ci-pruefungen/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/workflow.md, quickstart.md

**Tests**: Verlangt von FR-008 (Test, dass Workflow, README und Lock-Datei zusammenpassen). Der Workflow selbst wird durch den ersten Lauf auf GitHub geprüft (quickstart.md).

**Organization**: Nach User Stories; US2 ist ein Teil der Workflow-Datei aus US1 und hat deshalb nur eine Aufgabe.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallel möglich (andere Datei, keine offene Abhängigkeit)
- **[Story]**: US1, US2, US3 aus spec.md

## Phase 1: Setup

- [X] T001 Ordner `.github/workflows/` anlegen (Plan, Project Structure)

## Phase 2: Foundational

Keine; die Lock-Datei und `tools/check.py` bleiben unverändert (plan.md Summary).

---

## Phase 3: User Story 1 – Jeder gesendete Stand wird auf GitHub geprüft (Priority: P1) 🎯 MVP

**Goal**: Push auf `master` startet einen Lauf, der mit den README-Befehlen installiert und `python -m tools.check` unter Linux/Python 3.14 mit Qt offscreen ausführt.

**Independent Test**: `python -m pytest -q tests/test_ci_workflow.py` grün; nach dem Senden ein grüner Lauf zum neuen `master`-Commit (quickstart.md „Auf GitHub“ 1–3).

### Tests for User Story 1

- [X] T002 [US1] Test schreiben in `tests/test_ci_workflow.py` nach research R6 und contracts/workflow.md (alle ✓-Punkte außer Auslöser `workflow_dispatch`, der kommt in T005): Befehle aus dem `bash`-Codeblock unter „## Development“ in `README.md` und unter „## Entwicklung“ in `README.de.md` (Kommentar nach `#` abgeschnitten) stehen wörtlich als `run:`-Zeile im Workflow; `python -m tools.check` ohne Argumente; `python-version: "3.14"` gleich der Version im Kopf von `requirements-lock.txt` („Created with Python X.Y“); Push-Auslöser nur `master`; `permissions:` mit `contents: read`; `QT_QPA_PLATFORM: offscreen`; kein `secrets.`. Kommentare englisch, Assert-Meldungen deutsch. Test muss zunächst fehlschlagen (Datei fehlt)

### Implementation for User Story 1

- [X] T003 [US1] Workflow `.github/workflows/check.yml` nach contracts/workflow.md schreiben (Name `Checks`, Push auf `master`, `permissions: contents: read`, `concurrency` je Ref mit `cancel-in-progress: true`, Job `check` auf `ubuntu-24.04` mit `timeout-minutes: 15`, Job-`env` `QT_QPA_PLATFORM: offscreen`, Schritte 1–6 aus dem Vertrag; research R1–R5); englische Kommentare
- [X] T004 [US1] `python -m pytest -q tests/test_ci_workflow.py` grün; Gegenprobe aus quickstart.md (`-c requirements-lock.txt` bzw. Python-Version in einer Kopie ändern → Test rot)

**Checkpoint**: US1 lokal fertig; der echte Lauf folgt nach dem Senden (Phase 6).

---

## Phase 4: User Story 2 – Prüflauf von Hand starten (Priority: P2)

**Goal**: Der Workflow lässt sich auf der Projektseite starten.

**Independent Test**: Test aus T002 um `workflow_dispatch` erweitert grün; nach dem Senden manueller Lauf grün (quickstart.md „Auf GitHub“ 4).

- [X] T005 [US2] `workflow_dispatch:` als zweiten Auslöser in `.github/workflows/check.yml` ergänzen und in `tests/test_ci_workflow.py` prüfen, dass genau die Auslöser `push` und `workflow_dispatch` vorhanden sind (kein `pull_request`, `schedule`, `tags`)

---

## Phase 5: User Story 3 – Dokumentation und offene Punkte (Priority: P3)

**Goal**: README, Anleitung und offene Punkte nennen den Prüflauf übereinstimmend (research R8).

**Independent Test**: Die drei Akzeptanzszenarien aus spec.md US3 beim Lesen erfüllt.

- [X] T006 [P] [US3] `README.md` und `README.de.md` gemeinsam: im Abschnitt Development/Entwicklung nach dem Satz zur Lock-Datei ein Satz, dass GitHub Actions dieselben Befehle nach jedem Push auf `master` unter Linux mit Python 3.14 ausführt, mit Link auf `https://github.com/ZAK256atGitHub/CMD-PartitionScout/actions`; kein Badge
- [X] T007 [P] [US3] `docs/VEROEFFENTLICHEN.md`: Abschnitt „Nach dem Senden: Prüflauf auf GitHub“ (Actions-Seite, Abfrage ohne Anmeldung per API wie in quickstart.md, bei Rot lokal auf `develop` beheben und neu senden, Lauf von Hand wiederholen)
- [X] T008 [P] [US3] `docs/OFFENE_PUNKTE.md`: CI-Punkt abhaken (Linux, Python 3.14, Spec 035); neuer Punkt „CI und Tests unter Windows und macOS“ mit den Hindernissen `tests/test_main_window.py` (`import fcntl` oben) und `tests/test_project_file.py` (`os.geteuid()` im Decorator); Punkt „Lock-Datei für die Release-Builds prüfen“: Linux/3.14 in CI geprüft, Windows, macOS und 3.10 offen

---

## Phase 6: Polish & Cross-Cutting

- [X] T009 `python -m tools.check` grün (ruff, mypy, pytest)
- [ ] T010 `python -m tools.publish check` ohne Funde nach dem Commit (prüft HEAD, nicht den Arbeitsbaum; FR-011, research R7)
- [ ] T011 Status in `specs/035-ci-pruefungen/spec.md` auf „Implemented“ setzen, sobald der erste Lauf auf GitHub grün ist; bis dahin „Draft“ belassen
- [ ] T012 Nach Freigabe: Commit auf `develop`; Senden macht der Entwickler (`an_GitHub_senden`); danach Lauf per API prüfen (quickstart.md „Auf GitHub“ 2–4) und bei Rot nachbessern

---

## Dependencies & Execution Order

- T001 → T002 → T003 → T004 → T005 (gleiche Dateien, nacheinander)
- T006, T007, T008 unabhängig voneinander und von US1/US2 (andere Dateien) [P]
- T009, T010 nach allen Änderungen; T011, T012 zuletzt
- Analyse-Log: nicht betroffen (research R9), keine Aufgabe

## Parallel Example

```text
Nach T005 gleichzeitig: T006 (README beide Sprachen), T007 (VEROEFFENTLICHEN.md), T008 (OFFENE_PUNKTE.md)
```

## Implementation Strategy

MVP ist US1 (T001–T004): danach würde jeder gesendete Stand geprüft. US2 ist eine Zeile, US3 reine Dokumentation; alles kommt in einem Commit und wird zusammen gesendet.
