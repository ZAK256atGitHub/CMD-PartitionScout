# Quickstart: Leeres Hauptfenster

## Prerequisites

- Python 3.10 or newer
- The project development dependencies installed
- A desktop session for the manual launch check

## Setup

From the repository root:

```bash
python3 -m pip install -e ".[dev]"
```

## Automated Validation

Run the widget tests with Qt's offscreen platform:

```bash
QT_QPA_PLATFORM=offscreen pytest
```

Expected results:

- The main window title is `CMD PartitionScout`.
- Its initial size is 1000 x 700 pixels where the test environment reports that size.
- The client area contains no welcome widget or status message.
- The window accepts changes to both width and height.
- Closing the last window causes the application event loop to exit.

## Manual Desktop Smoke Test

Start the application:

```bash
python -m cmd_partitionscout
```

Confirm that the empty main window appears with the title `CMD PartitionScout` and an initial size of 1000 x 700 pixels when the desktop has enough space. Resize it in both dimensions, confirm it remains usable, then close it and confirm the application exits.