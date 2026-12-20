# Data Model: Leeres Hauptfenster

This feature introduces no persistent or business-domain data entities.

## Main Window Lifecycle

| State | Description | Allowed transition |
|---|---|---|
| Created | The main window exists with the title “CMD PartitionScout” and an initial size of 1000 x 700 pixels when screen space permits. | Visible |
| Visible | The empty main window is displayed and may be resized by the user. | Visible at another size; Closed |
| Closed | The user closed the main window; the application exits when this was its last open window. | None |

Window dimensions are transient presentation state. This feature does not require saving or restoring them between launches.