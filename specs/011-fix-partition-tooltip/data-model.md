# Data Model: Lesbare Tooltips der Partitionsblöcke

Keine neuen oder geänderten Datenstrukturen. Der Tooltip-Inhalt kommt unverändert aus `segment_tooltip(DiskSegment)` (Spec 010).

Geändert wird nur eine Widget-Eigenschaft:

| Widget | Eigenschaft | Vorher | Nachher |
|--------|-------------|--------|---------|
| `DiskPlaceholderWidget` | `objectName` | leer | `diskPlaceholder` |
| `DiskPlaceholderWidget` | `styleSheet` | `background-color: #d8d8d8; border: 1px solid #888888;` | `#diskPlaceholder { background-color: #d8d8d8; border: 1px solid #888888; }` |
| `PartitionBarWidget` | `styleSheet` | `background: transparent; border: none;` | leer |
