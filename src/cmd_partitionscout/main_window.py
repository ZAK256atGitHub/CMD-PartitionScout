from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

QWIDGETSIZE_MAX = (1 << 24) - 1
# Spec 019: the lower area always shows at least one disk row
# (row height 110 px plus 2 x 12 px margin of the disk view).
DISK_VIEW_MIN_HEIGHT = 134

from cmd_partitionscout.analysis_log import (
    TARGET_DELETED,
    TARGET_DISK,
    TARGET_FIELD,
    TARGET_PARTITION,
    TARGET_SLOT,
    LogTarget,
    build_failed_open_log,
)
from cmd_partitionscout.about_dialog import AboutDialog
from cmd_partitionscout.analysis_log_view import AnalysisLogView
from cmd_partitionscout.area_split import GROUP_ANALYSIS, GROUP_STRETCH, GROUP_TABLES, group_for, split_sizes
from cmd_partitionscout.dev_block_view import DevBlockView
from cmd_partitionscout.disk_set import (
    BLOCK_SIZE,
    DiskLayout,
    build_disk_segments,
    deleted_ranges,
    disk_display_blocks,
    volume_info,
)
from cmd_partitionscout.disk_set_analysis import analyse_disk_set
from cmd_partitionscout.partition_model import DeletedEntry
from cmd_partitionscout.partition_table_view import PartitionTableView
from cmd_partitionscout.disk_model import VirtualDisk
from cmd_partitionscout.disk_view import DiskView
from cmd_partitionscout.file_lock import LockResult
from cmd_partitionscout.partition_bar import PartitionLegendWidget
from cmd_partitionscout.partition_layout import PARTITION_KIND
from cmd_partitionscout.project_file import ProjectFileManager


class MainWindow(QMainWindow):
    APPLICATION_TITLE = "CMD PartitionScout"
    SPLITTER_HANDLE_WIDTH = 6

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(self.APPLICATION_TITLE)
        self.resize(1000, 700)
        self.project_file_manager = ProjectFileManager()
        self.partition_table_view = PartitionTableView()
        self.dev_block_view = DevBlockView()
        self.analysis_log_view = AnalysisLogView()
        # Spec 014: partition table and DevBlock share the upper area as tabs.
        self.top_tabs = QTabWidget()
        self.top_tabs.addTab(self.partition_table_view, "Partitionen")
        self.top_tabs.addTab(self.dev_block_view, "DevBlock")
        # Spec 017: the log of the last opening attempt.
        self.top_tabs.addTab(self.analysis_log_view, "Analyse")
        self.disk_view = DiskView()
        self.disk_view.setMinimumHeight(DISK_VIEW_MIN_HEIGHT)
        self.partition_legend = PartitionLegendWidget()
        self.partition_legend.setVisible(False)
        self._syncing_selection = False
        # Spec 029: layouts and remnants of the open set.
        self._layouts: tuple[DiskLayout, ...] = ()
        self._deleted: tuple[DeletedEntry, ...] = ()

        # Spec 019: a draggable splitter between the tabs and the disks; the
        # legend belongs to the lower area. Neither area can be collapsed.
        self.bottom_area = QWidget()
        bottom_layout = QVBoxLayout(self.bottom_area)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.setSpacing(0)
        bottom_layout.addWidget(self.disk_view)
        bottom_layout.addWidget(self.partition_legend)
        self.area_splitter = QSplitter(Qt.Orientation.Vertical)
        self.area_splitter.addWidget(self.top_tabs)
        self.area_splitter.addWidget(self.bottom_area)
        self.area_splitter.setChildrenCollapsible(False)
        self.area_splitter.setOpaqueResize(True)
        self.area_splitter.setHandleWidth(self.SPLITTER_HANDLE_WIDTH)
        self.setCentralWidget(self.area_splitter)
        # Each tab group keeps the split the user dragged, for this session
        # only; None means the start value (see area_split).
        # Analysis group: share of the upper area; table group: its height in pixels.
        self._stored_split: dict[str, float | None] = {GROUP_TABLES: None, GROUP_ANALYSIS: None}
        self._current_group = GROUP_TABLES
        self._split_initialized = False
        self._apply_stretch(GROUP_TABLES)

        # Graphic blocks and table rows share one single selection (Spec 010).
        self.disk_view.selection_changed.connect(self._on_graphic_selection_changed)
        self.partition_table_view.partition_selected.connect(self._on_table_partition_selected)
        self.partition_table_view.deleted_entry_selected.connect(self._on_table_deleted_selected)
        # A drive of the DevBlock list and a disk row mark each other (Spec 014).
        self.dev_block_view.disk_selected.connect(self._on_dev_block_disk_selected)
        self.disk_view.disk_clicked.connect(self._on_disk_clicked)
        self.analysis_log_view.target_activated.connect(self._on_log_target)
        self.top_tabs.currentChanged.connect(self._on_top_tab_changed)
        self.area_splitter.splitterMoved.connect(self._on_splitter_moved)
        self.escape_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self.escape_shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
        self.escape_shortcut.activated.connect(self.clear_partition_selection)

        file_menu = self.menuBar().addMenu("Datei")
        open_action = file_menu.addAction("Öffnen")
        close_action = file_menu.addAction("Schließen")
        # Spec 018: a separator sets "Beenden" apart from the file entries;
        # no shortcut yet, shortcuts follow in their own feature.
        file_menu.addSeparator()
        self.quit_action = file_menu.addAction("Beenden")
        # On macOS the entry moves into the application menu; without the role Qt
        # would add a second one there, because it only knows "Quit" (Spec 042).
        self.quit_action.setMenuRole(QAction.MenuRole.QuitRole)

        open_action.triggered.connect(self.open_project_file)
        close_action.triggered.connect(self.close_project_file)
        # Same path as the title bar: closeEvent releases the project file,
        # and closing the last window ends the application (Spec 018).
        self.quit_action.triggered.connect(self.close)

        # Spec 032: help menu with the about dialog and Qt's own about box.
        # The menu roles move both entries into the application menu on macOS.
        help_menu = self.menuBar().addMenu("Hilfe")
        self.about_action = help_menu.addAction("Über CMD PartitionScout")
        self.about_action.setMenuRole(QAction.MenuRole.AboutRole)
        self.about_qt_action = help_menu.addAction("Über Qt")
        self.about_qt_action.setMenuRole(QAction.MenuRole.AboutQtRole)
        self.about_action.triggered.connect(self.show_about_dialog)
        self.about_qt_action.triggered.connect(self.show_about_qt)

    def show_about_dialog(self) -> None:
        """Opens a new modal about dialog; it changes nothing in the window (FR-007)."""
        AboutDialog(self).exec()

    def show_about_qt(self) -> None:
        QMessageBox.aboutQt(self, "Über Qt")

    def open_project_file(self) -> None:
        selected_path, _ = QFileDialog.getOpenFileName(
            self,
            "Projektdatei öffnen",
            "",
            "DHD-Projektdateien (*.dhd)",
        )
        if not selected_path:
            return

        result = self.project_file_manager.open(selected_path)
        if result == LockResult.SUCCESS:
            current_file = self.project_file_manager.current_file
            if current_file is not None:
                self.setWindowTitle(f"{self.APPLICATION_TITLE} - {current_file}")
                self._show_disk_set(current_file)
            return

        message = self._open_error_message(result, selected_path)
        attempt = self.project_file_manager.last_attempt
        if attempt is not None:
            # Spec 017: the log shows the failed attempt; the open file stays.
            self.analysis_log_view.set_log(build_failed_open_log(
                attempt, message, self.project_file_manager.current_file, datetime.now()
            ))
        QMessageBox.warning(self, "Projektdatei öffnen", message)

    def _open_error_message(self, result: LockResult, selected_path: str) -> str:
        failed_path = self.project_file_manager.failed_path
        selected = Path(selected_path).expanduser().resolve(strict=False)
        if failed_path is not None and failed_path != selected:
            # A LUN file of the selected DHD file (Spec 012 FR-003).
            if result == LockResult.ALREADY_LOCKED:
                return f"Die Datei {failed_path.name} wird bereits von einem anderen Prozess gesperrt."
            return f"Die Datei {failed_path.name} kann nicht geöffnet werden."
        if result == LockResult.ALREADY_LOCKED:
            return "Die ausgewählte DHD-Datei wird bereits von einem anderen Prozess gesperrt."
        if result == LockResult.NOT_FOUND:
            return "Die ausgewählte DHD-Datei existiert nicht mehr."
        if result == LockResult.INVALID_EXTENSION:
            return "Nur Dateien mit der Endung .dhd können geöffnet werden."
        return "Die ausgewählte DHD-Datei kann nicht geöffnet werden."

    def _show_disk_set(self, current_file: Path) -> None:
        """Analyse the DHD file and show it with all its LUN files (Spec 012).

        The evaluation itself lives in ``analyse_disk_set`` (without Qt);
        this method only hands its results to the views and the analysis log.
        """
        analysis = analyse_disk_set(current_file, self.project_file_manager.current_files)
        has_partition_table = analysis.has_partition_table
        parts_by_disk = analysis.parts_by_disk
        # Spec 029: kept for the outline of a selected remnant (research R5).
        self._layouts = analysis.layouts
        self._deleted = analysis.deleted

        if has_partition_table:
            # Spec 029: remnants of deleted partitions follow as their own rows.
            self.partition_table_view.set_partitions(
                analysis.partitions, volume_info(parts_by_disk), analysis.deleted
            )
        else:
            self.partition_table_view.clear()
        self.partition_legend.setVisible(has_partition_table)

        if analysis.dev_block is not None:
            self.dev_block_view.set_dev_block(analysis.dev_block, analysis.layouts)
        else:
            self.dev_block_view.show_missing()

        disks = []
        for index, layout in enumerate(analysis.layouts):
            # Segments are always built for the (shortened) row length, but
            # only drawn with a valid partition table (Spec 013, research R7).
            # Spec 028: same placement reasons as in the analysis log, shown in the tooltips.
            all_segments = build_disk_segments(
                layout, index, parts_by_disk.get(index, ()), analysis.placements
            )
            segments = all_segments if has_partition_table else None
            disks.append(VirtualDisk(
                disk_number=index,
                path=str(layout.path) if layout.path is not None else str(current_file.with_name(layout.file_name)),
                size_bytes=layout.file_size_bytes,
                # The configuration block only exists in the DHD file (FR-020).
                cmd_hd_result=analysis.cmd_hd_result if index == 0 else None,
                partition_table_result=analysis.partition_table_result if index == 0 else None,
                scsi_id=layout.scsi_id,
                lun=layout.lun,
                file_name=layout.file_name,
                missing=layout.missing,
                display_size_bytes=disk_display_blocks(layout, all_segments) * BLOCK_SIZE,
                notes=layout.notes,
                segments=segments,
            ))
        self.disk_view.set_disks(disks)

        attempt = self.project_file_manager.last_attempt
        if attempt is not None:
            # Spec 017: built from the same objects as the views (research R1).
            self.analysis_log_view.set_log(analysis.open_log(attempt, datetime.now()))

    def closeEvent(self, event) -> None:
        # Release the project file lock explicitly instead of relying on
        # process exit or garbage collection.
        self.project_file_manager.close()
        super().closeEvent(event)

    def close_project_file(self) -> None:
        self.project_file_manager.close()
        self._layouts = ()
        self._deleted = ()
        self.partition_table_view.clear()
        self.dev_block_view.clear()
        self.analysis_log_view.clear()
        self.disk_view.clear()
        self.partition_legend.setVisible(False)
        self.setWindowTitle(self.APPLICATION_TITLE)

    def clear_partition_selection(self) -> None:
        self.disk_view.clear_selection()
        self.partition_table_view.select_partition_id(None)

    def _on_graphic_selection_changed(self, key) -> None:
        if self._syncing_selection:
            return
        self._syncing_selection = True
        try:
            partition_id = key[1] if key is not None and key[0] == PARTITION_KIND else None
            self.partition_table_view.select_partition_id(partition_id)
        finally:
            self._syncing_selection = False

    def _on_table_partition_selected(self, partition_id) -> None:
        if self._syncing_selection:
            return
        self._syncing_selection = True
        try:
            key = None if partition_id is None else (PARTITION_KIND, partition_id)
            self.disk_view.select_key(key)
            self.disk_view.ensure_key_visible(key)
        finally:
            self._syncing_selection = False

    def _on_table_deleted_selected(self, number) -> None:
        """Spec 029: a remnant row was selected (``None``: left again).

        The graphic outlines its former area; no block is selected (research R5).
        """
        entry = next((item for item in self._deleted if item.partition_number == number), None)
        if entry is None:
            self.disk_view.show_deleted_ranges(None)
            return
        self._syncing_selection = True
        try:
            self.disk_view.clear_selection()
            self.disk_view.show_deleted_ranges(deleted_ranges(self._layouts, entry))
        finally:
            self._syncing_selection = False

    def _on_dev_block_disk_selected(self, disk_index) -> None:
        if self._syncing_selection:
            return
        self._syncing_selection = True
        try:
            self.disk_view.mark_disk(disk_index)
        finally:
            self._syncing_selection = False

    def _on_disk_clicked(self, disk_index: int) -> None:
        if self._syncing_selection:
            return
        self._syncing_selection = True
        try:
            self.dev_block_view.select_disk_index(disk_index)
        finally:
            self._syncing_selection = False

    def _on_log_target(self, target: LogTarget) -> None:
        """Show the place an analysis log entry refers to (Spec 017 FR-021-FR-023)."""
        if target.kind in (TARGET_SLOT, TARGET_FIELD):
            if self.dev_block_view.stack.currentIndex() != 2:
                return
            self.top_tabs.setCurrentWidget(self.dev_block_view)
            if target.kind == TARGET_SLOT:
                self.dev_block_view.select_slot(target.value)
            else:
                self.dev_block_view.select_field(target.value)
        elif target.kind == TARGET_PARTITION:
            if self.partition_table_view.row_for_partition_id(target.value) is None:
                return
            self.top_tabs.setCurrentWidget(self.partition_table_view)
            self.partition_table_view.select_partition_id(target.value)
            self._on_table_partition_selected(target.value)
        elif target.kind == TARGET_DELETED:
            # Spec 029: remnant of a deleted partition in the partition table.
            if self.partition_table_view.row_for_deleted_number(target.value) is None:
                return
            self.top_tabs.setCurrentWidget(self.partition_table_view)
            self.partition_table_view.select_deleted_number(target.value)
            self._on_table_deleted_selected(target.value)
        elif target.kind == TARGET_DISK:
            if not 0 <= target.value < self.disk_view.disk_count:
                return
            self._syncing_selection = True
            try:
                self.disk_view.mark_disk(target.value)
                self.dev_block_view.select_disk_index(target.value)
            finally:
                self._syncing_selection = False

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # The start split needs the real height of the splitter (Spec 019).
        if not self._split_initialized:
            self._split_initialized = True
            self._apply_split()

    def _on_top_tab_changed(self, _index: int = 0) -> None:
        """Switch to the split of the new tab group (Spec 019)."""
        group = group_for(self.top_tabs.currentWidget() is self.analysis_log_view)
        if group == self._current_group:
            return
        self._current_group = group
        self._apply_split()

    def _on_splitter_moved(self, _position: int, _index: int) -> None:
        """Remember the split the user dragged for the active group (Spec 019)."""
        top, bottom = self.area_splitter.sizes()
        if self._current_group == GROUP_ANALYSIS:
            total = top + bottom
            self._stored_split[GROUP_ANALYSIS] = top / total if total else None
        else:
            self._stored_split[GROUP_TABLES] = top

    def _apply_split(self) -> None:
        group = self._current_group
        self._apply_stretch(group)
        total = sum(self.area_splitter.sizes())
        if total <= 0:
            return
        top, bottom = split_sizes(
            group,
            total,
            self._stored_split[group],
            self.top_tabs.minimumSizeHint().height(),
            self.bottom_area.minimumSizeHint().height(),
        )
        self.area_splitter.setSizes([top, bottom])

    def _apply_stretch(self, group: str) -> None:
        top, bottom = GROUP_STRETCH[group]
        self.area_splitter.setStretchFactor(0, top)
        self.area_splitter.setStretchFactor(1, bottom)
