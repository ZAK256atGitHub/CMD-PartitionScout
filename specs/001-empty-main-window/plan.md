# Implementation Plan: Leeres Hauptfenster

**Branch**: `master` (kein Feature-Branch erstellt) | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-empty-main-window/spec.md`

## Summary

Deliver an empty, resizable CMD PartitionScout main window with a 1000 x 700 pixel initial size and a visible title. Implement the presentation in the existing `MainWindow`; remove the welcome label and status bar, retain normal window-manager resizing, and verify that closing the last window exits the application.

## Technical Context

**Language/Version**: Python 3.10+

**Primary Dependencies**: PySide6 >= 6.8; pytest >= 8.0 for development

**Storage**: N/A; this feature has no persisted data

**Testing**: pytest with Qt's offscreen platform for automated widget checks; manual desktop smoke test

**Target Platform**: Linux, Windows, and macOS desktop environments

**Project Type**: Python desktop application

**Performance Goals**: The main window appears during normal application startup; no separate latency target is specified for this minimal UI.

**Constraints**: Initial size is 1000 x 700 pixels when available screen space permits. The window remains user-resizable and uses standard desktop close behavior.

**Scale/Scope**: One empty main window; no disk content, dialogs, persistence, or additional views

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Pre-design**: PASS. The constitution file contains template placeholders only and defines no ratified principles or constraints. No active gate can be evaluated as violated.

**Post-design**: PASS. The design reuses the existing application/window structure, introduces no dependency or persistence layer, and keeps scope to the requested single window.

## Project Structure

### Documentation (this feature)

```text
specs/001-empty-main-window/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/main-window.md
```

### Source Code (repository root)
```text
src/
└── cmd_partitionscout/
    ├── app.py
    ├── main_window.py
    └── __main__.py
tests/
└── test_main_window.py
```

**Structure Decision**: Keep the implementation in `src/cmd_partitionscout/main_window.py` and update `tests/test_main_window.py`. The application bootstrap in `src/cmd_partitionscout/app.py` already creates, shows, and runs the main window; change it only if the close/exit validation disproves Qt's default last-window behavior.

## Complexity Tracking

No constitution violations or added architectural complexity.
