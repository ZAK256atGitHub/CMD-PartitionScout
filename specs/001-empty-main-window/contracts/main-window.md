# UI Contract: Main Window

## Launch

- Starting CMD PartitionScout displays one main window.
- The visible window title is `CMD PartitionScout`.
- The initial client-window size is 1000 x 700 pixels when the available desktop space permits.
- The application displays no welcome text, status message, disk list, or partition content in this feature.

## Interaction

- The user can change both window width and height using normal desktop window controls; the application does not impose a fixed size.
- The window remains visible and usable after a size change.
- Closing the main window exits the application when it is the last open window.

## Out of Scope

- Disk or partition operations, menus, dialogs, window-state persistence, and behavior for additional windows.