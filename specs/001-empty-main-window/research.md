# Research: Leeres Hauptfenster

## Decisions

### Reuse the existing PySide6 window

- **Decision**: Keep the change in the existing `MainWindow` and its test; retain the current `QApplication` startup path.
- **Rationale**: `src/cmd_partitionscout/app.py` already constructs and shows `MainWindow` and enters `app.exec()`. `src/cmd_partitionscout/main_window.py` owns the title and initial size. No new application layer is needed.
- **Alternatives considered**: Create a separate window class or restructure startup. Rejected because the existing ownership boundary directly controls the requested behavior.

### Start with an empty client area at the requested size

- **Decision**: Set the initial size to 1000 x 700 pixels and show no application-provided central content or status bar.
- **Rationale**: The current window is 960 x 640 and contains a welcome label and a “Bereit” status-bar message. Removing both makes “empty main window” observable and unambiguous.
- **Alternatives considered**: Keep a welcome label or status bar. Rejected because both add visible content not requested for this initial window.

### Preserve standard resizability and verify close-to-exit behavior

- **Decision**: Do not add fixed-size constraints or a custom close handler. Verify resizing and application exit through focused tests.
- **Rationale**: The current window has no fixed-size constraints. Qt documents that `QApplication` exits when its last top-level window closes by default, while the app already runs the Qt event loop. A focused test should guard this behavior in the supported runtime.
- **Alternatives considered**: Set an explicit fixed/minimum size or always add an explicit quit call. Fixed sizing conflicts with the feature; custom shutdown logic is unnecessary unless the close test demonstrates a failure.

## Findings and Verification Limits

- Project metadata sets Python 3.10+ and PySide6 6.8+; pytest 8+ is the development test dependency.
- The existing widget test sets `QT_QPA_PLATFORM=offscreen`, asserts the current welcome label, and closes the window. It must be updated for the empty client area and requested size.
- An offscreen widget test can verify title, initial dimensions, absence of the central widget, and programmatic resizing. A controlled event-loop test should verify that closing the last visible window returns from `app.exec()`; isolate it if shared `QApplication` state makes the pytest process unreliable.
- The official Qt for Python reference endpoints were unavailable to the research environment (HTTP 403). The default quit behavior is documented Qt behavior but should be confirmed by the close/exit test against the project's installed PySide6 version.
- Actual drag-resizing is managed by the desktop window manager and is best covered by a manual smoke test on supported platforms; a widget-level test only proves that no application constraint prevents resizing.