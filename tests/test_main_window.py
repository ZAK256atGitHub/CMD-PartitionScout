import os
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QFileDialog, QLabel, QMessageBox, QWidget

from cmd_partitionscout.disk_model import VirtualDisk
from cmd_partitionscout.disk_view import DiskPlaceholderWidget
from cmd_partitionscout.main_window import MainWindow
from cmd_partitionscout.partition_layout import BLOCK_GAP
from lock_helpers import is_locked, locked_by_other, needs_unreadable_files


def test_main_window_is_empty_and_has_title_and_initial_size() -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()

    assert window.windowTitle() == "CMD PartitionScout"
    assert window.size().width() == 1000
    assert window.size().height() == 700
    assert window.disk_view.disk_count == 0

    window.close()


def test_closing_last_window_exits_application() -> None:
    script = """
from PySide6.QtCore import QTimer
from cmd_partitionscout.app import main
from cmd_partitionscout.main_window import MainWindow

original_show = MainWindow.show

def show_then_close(self):
    original_show(self)
    QTimer.singleShot(0, self.close)

MainWindow.show = show_then_close
raise SystemExit(main())
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        check=False,
        env=os.environ.copy(),
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )

    assert result.returncode == 0, result.stderr


def test_main_window_accepts_multiple_sizes() -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()

    window.resize(800, 600)
    assert window.size().width() == 800
    assert window.size().height() == 600

    window.resize(1200, 900)
    assert window.size().width() == 1200
    assert window.size().height() == 900
    assert window.windowTitle() == "CMD PartitionScout"

    window.close()


def test_application_menu_is_visible_and_has_file_entries() -> None:
    # Spec 002; since Spec 018 "Beenden" closes the window (tested below).
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()

    window.show()
    menu_bar = window.menuBar()
    file_action = menu_bar.actions()[0]
    file_menu = file_action.menu()

    assert menu_bar.isVisible()
    assert file_action.text() == "Datei"
    assert [action.text() for action in file_menu.actions() if not action.isSeparator()] == [
        "Öffnen",
        "Schließen",
        "Beenden",
    ]

    file_menu.actions()[1].trigger()

    assert window.isVisible()
    assert window.windowTitle() == "CMD PartitionScout"
    assert window.disk_view.disk_count == 0

    window.close()


def test_quit_action_is_last_file_entry_after_separator_without_shortcut() -> None:
    # Spec 018 FR-005: no shortcut yet (shortcuts come in a later feature).
    # Spec 018 FR-007: a separator directly above "Beenden".
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()

    actions = window.menuBar().actions()[0].menu().actions()

    assert [action.isSeparator() for action in actions] == [False, False, True, False]
    assert actions[3] is window.quit_action
    assert window.quit_action.text() == "Beenden"
    assert window.quit_action.shortcut().isEmpty()
    window.close()


def test_quit_without_open_file_closes_window_without_dialog(monkeypatch) -> None:
    # Spec 018 FR-001, FR-003.
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    dialogs = []
    for name in ("warning", "critical", "information", "question"):
        monkeypatch.setattr(QMessageBox, name, lambda *args, **kwargs: dialogs.append(args))

    window.show()
    window.quit_action.trigger()

    assert not window.isVisible()
    assert dialogs == []


def test_quit_application_exits_with_success() -> None:
    # Spec 018 FR-001, FR-004, SC-001: "Beenden" ends the event loop with 0.
    script = """
from PySide6.QtCore import QTimer
from cmd_partitionscout.app import main
from cmd_partitionscout.main_window import MainWindow

original_show = MainWindow.show

def show_then_quit(self):
    original_show(self)
    QTimer.singleShot(0, self.quit_action.trigger)

MainWindow.show = show_then_quit
raise SystemExit(main())
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        check=False,
        env=os.environ.copy(),
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )

    assert result.returncode == 0, result.stderr


def test_opening_free_dhd_file_updates_title(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "project.dhd"
    project_file.write_bytes(b"")
    window = MainWindow()

    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_file), "DHD-Projektdateien (*.dhd)"),
    )

    window.show()
    open_action = window.menuBar().actions()[0].menu().actions()[0]
    open_action.trigger()

    assert window.windowTitle() == f"CMD PartitionScout - {project_file.resolve()}"

    close_action = window.menuBar().actions()[0].menu().actions()[1]
    close_action.trigger()

    assert window.windowTitle() == "CMD PartitionScout"
    window.close()


def test_closing_window_releases_open_project_file(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "open-at-exit.dhd"
    project_file.write_bytes(b"1234")
    window = MainWindow()
    window.show()
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_file), "DHD-Projektdateien (*.dhd)"),
    )
    window.menuBar().actions()[0].menu().actions()[0].trigger()
    assert is_locked(project_file)

    window.close()

    assert not is_locked(project_file)
    assert window.project_file_manager.current_file is None


def test_quit_releases_open_project_file(monkeypatch, tmp_path) -> None:
    # Spec 018 FR-002, SC-002: same path as closing the window.
    _app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "open-at-quit.dhd"
    project_file.write_bytes(b"1234")
    window = MainWindow()
    window.show()
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_file), "DHD-Projektdateien (*.dhd)"),
    )
    window.menuBar().actions()[0].menu().actions()[0].trigger()
    assert is_locked(project_file)

    window.quit_action.trigger()

    assert not window.isVisible()
    assert not is_locked(project_file)
    assert window.project_file_manager.current_file is None


def test_quit_writes_no_analysis_log(monkeypatch, tmp_path) -> None:
    # Spec 018 FR-006: quitting is no step of the evaluation and logs nothing.
    import cmd_partitionscout.main_window as main_window_module
    import cmd_partitionscout.disk_set_analysis as disk_set_analysis_module

    _app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "quit-log.dhd"
    project_file.write_bytes(b"1234")
    window = MainWindow()
    window.show()
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_file), "DHD-Projektdateien (*.dhd)"),
    )
    window.menuBar().actions()[0].menu().actions()[0].trigger()
    logs = []
    monkeypatch.setattr(window.analysis_log_view, "set_log", lambda log: logs.append(log))
    monkeypatch.setattr(main_window_module, "build_failed_open_log", lambda *a, **k: pytest.fail("log built"))
    monkeypatch.setattr(disk_set_analysis_module, "build_open_log", lambda *a, **k: pytest.fail("log built"))

    window.quit_action.trigger()

    assert not window.isVisible()
    assert logs == []


def test_open_dialog_offers_only_dhd_filter(monkeypatch) -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    calls = []

    def fake_dialog(*args, **kwargs):
        calls.append((args, kwargs))
        return "", ""

    monkeypatch.setattr(QFileDialog, "getOpenFileName", fake_dialog)

    window.menuBar().actions()[0].menu().actions()[0].trigger()

    assert len(calls) == 1
    args, kwargs = calls[0]
    assert args[0] is window
    assert args[3] == "DHD-Projektdateien (*.dhd)"
    assert kwargs == {}
    window.close()


def test_close_without_open_file_shows_no_dialog_and_keeps_title(monkeypatch) -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    dialogs = []
    for name in ("warning", "critical", "information", "question"):
        monkeypatch.setattr(QMessageBox, name, lambda *args, **kwargs: dialogs.append(args))

    window.show()
    window.menuBar().actions()[0].menu().actions()[1].trigger()

    assert dialogs == []
    assert window.windowTitle() == "CMD PartitionScout"
    assert window.project_file_manager.current_file is None
    window.close()


@pytest.mark.filterwarnings("error::ResourceWarning")
@pytest.mark.filterwarnings("error::pytest.PytestUnraisableExceptionWarning")
def test_opening_second_file_replaces_first_file(monkeypatch, tmp_path) -> None:
    # The previous lock must be released explicitly, not by garbage collection
    # of an unclosed file object; ResourceWarning makes that visible.
    _app = QApplication.instance() or QApplication([])
    file_a = tmp_path / "a.dhd"
    file_b = tmp_path / "b.dhd"
    file_a.write_bytes(b"A")
    file_b.write_bytes(b"BB")
    window = MainWindow()
    selected = []
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(selected[-1]), "DHD-Projektdateien (*.dhd)"),
    )
    open_action = window.menuBar().actions()[0].menu().actions()[0]

    window.show()
    selected.append(file_a)
    open_action.trigger()
    assert window.windowTitle() == f"CMD PartitionScout - {file_a.resolve()}"
    assert is_locked(file_a)

    selected.append(file_b)
    open_action.trigger()

    assert window.windowTitle() == f"CMD PartitionScout - {file_b.resolve()}"
    assert window.project_file_manager.current_file == file_b.resolve()
    assert not is_locked(file_a)
    assert is_locked(file_b)
    assert window.disk_view.disk_count == 1
    assert window.disk_view.disks[0].size_bytes == 2

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def test_failed_replacement_keeps_first_file_open_and_locked(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    file_a = tmp_path / "a.dhd"
    file_b = tmp_path / "b.dhd"
    file_a.write_bytes(b"A")
    file_b.write_bytes(b"BB")
    window = MainWindow()
    selected = []
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(selected[-1]), "DHD-Projektdateien (*.dhd)"),
    )
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: warnings.append(args))
    open_action = window.menuBar().actions()[0].menu().actions()[0]

    window.show()
    selected.append(file_a)
    open_action.trigger()

    with locked_by_other(file_b):
        selected.append(file_b)
        open_action.trigger()

        assert len(warnings) == 1
        assert window.windowTitle() == f"CMD PartitionScout - {file_a.resolve()}"
        assert window.project_file_manager.current_file == file_a.resolve()
        assert is_locked(file_a)
        assert window.disk_view.disks[0].size_bytes == 1

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def test_cancelled_open_keeps_title_unchanged(monkeypatch) -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()

    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: ("", ""),
    )

    window.show()
    window.menuBar().actions()[0].menu().actions()[0].trigger()

    assert window.windowTitle() == "CMD PartitionScout"
    window.close()


def test_already_locked_dhd_file_shows_error_without_changing_title(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "locked.dhd"
    project_file.write_bytes(b"")
    window = MainWindow()
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_file), "DHD-Projektdateien (*.dhd)"),
    )
    warnings = []
    monkeypatch.setattr(
        QMessageBox,
        "warning",
        lambda *args, **kwargs: warnings.append(args),
    )

    window.show()
    with locked_by_other(project_file):
        window.menuBar().actions()[0].menu().actions()[0].trigger()

    assert window.windowTitle() == "CMD PartitionScout"
    assert len(warnings) == 1
    assert window.project_file_manager.current_file is None

    window.close()


def test_missing_dhd_file_shows_error_without_opening(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    missing = tmp_path / "missing.dhd"
    window = MainWindow()

    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(missing), "DHD-Projektdateien (*.dhd)"),
    )
    warnings = []
    monkeypatch.setattr(
        QMessageBox,
        "warning",
        lambda *args, **kwargs: warnings.append(args),
    )

    window.show()
    window.menuBar().actions()[0].menu().actions()[0].trigger()

    assert window.windowTitle() == "CMD PartitionScout"
    assert len(warnings) == 1
    assert window.project_file_manager.current_file is None
    window.close()


def test_disk_view_is_empty_without_open_file() -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()

    assert window.disk_view.disk_count == 0
    window.close()


def test_open_and_close_updates_disk_view(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "view.dhd"
    project_file.write_bytes(b"12345678")
    window = MainWindow()

    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_file), "DHD-Projektdateien (*.dhd)"),
    )

    window.show()
    window.menuBar().actions()[0].menu().actions()[0].trigger()

    assert window.disk_view.disk_count == 1
    assert window.disk_view.disks[0].disk_number == 0
    assert window.disk_view.disks[0].size_bytes == 8

    app.processEvents()
    row_widget = window.disk_view.rows_layout.itemAt(0).widget()
    # Spec 012 FR-013: number, SCSI address, file name, size and notes.
    assert [label.text() for label in row_widget.findChildren(QLabel)] == [
        "Datenträger 0",
        "ID 0 · LUN 0",
        "view.dhd",
        "8 Byte",
        "⚠ kein Vielfaches von 512 Byte – von VICE ignoriert",
    ]
    assert len(row_widget.findChildren(DiskPlaceholderWidget)) == 1

    row = window.disk_view.rows_layout.itemAt(0)
    assert row is not None
    row_widget = row.widget()
    assert row_widget is not None
    assert row_widget.placeholder.width() > 0
    assert row_widget.placeholder.width() <= window.disk_view.width()

    window.menuBar().actions()[0].menu().actions()[1].trigger()

    assert window.disk_view.disk_count == 0
    window.close()


def test_window_size_does_not_change_when_disk_is_opened_and_closed(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "stable.dhd"
    project_file.write_bytes(b"1234")
    window = MainWindow()

    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_file), "DHD-Projektdateien (*.dhd)"),
    )

    window.resize(1000, 700)
    window.show()
    initial_size = window.size()

    window.menuBar().actions()[0].menu().actions()[0].trigger()
    assert window.size() == initial_size

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    assert window.size() == initial_size
    window.close()


def test_ten_open_close_cycles_do_not_change_window_size(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "cycles.dhd"
    project_file.write_bytes(b"1234")
    window = MainWindow()

    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_file), "DHD-Projektdateien (*.dhd)"),
    )

    window.resize(1000, 700)
    window.show()
    initial_size = window.size()

    for _ in range(10):
        window.menuBar().actions()[0].menu().actions()[0].trigger()
        assert window.size() == initial_size
        window.menuBar().actions()[0].menu().actions()[1].trigger()
        assert window.size() == initial_size

    window.close()


def test_opening_dhd_with_cmd_hd_signature_shows_red_marker(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "marked.dhd"
    size = 0x8000
    data = bytearray(size)
    from cmd_partitionscout.dhd_analysis import CMD_HD_SIGNATURE
    offset = 0x5F0
    data[offset:offset + len(CMD_HD_SIGNATURE)] = CMD_HD_SIGNATURE
    project_file.write_bytes(data)
    window = MainWindow()

    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_file), "DHD-Projektdateien (*.dhd)"),
    )

    window.show()
    window.menuBar().actions()[0].menu().actions()[0].trigger()
    app.processEvents()

    row = window.disk_view.rows_layout.itemAt(0)
    assert row is not None
    row_widget = row.widget()
    assert row_widget is not None
    assert row_widget.placeholder.marker.isVisible()

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    app.processEvents()
    assert window.disk_view.disk_count == 0
    window.close()


def test_damaged_partition_table_keeps_marker_and_disk_row(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    from cmd_partitionscout.dhd_analysis import CMD_HD_SIGNATURE

    project_file = tmp_path / "damaged-table.dhd"
    data = bytearray(0x8000)
    data[0x5F0:0x5F0 + len(CMD_HD_SIGNATURE)] = CMD_HD_SIGNATURE
    data[0x5E6:0x5E8] = (8).to_bytes(2, "big")
    table_offset = 8 * 256
    data[table_offset + 2] = 0xFF
    data[table_offset + 5:table_offset + 21] = b"SYSTEM".ljust(16, b"\xa0")
    data[table_offset + 30:table_offset + 32] = (0x10).to_bytes(2, "big")
    data[table_offset:table_offset + 2] = bytes([2, 0])  # invalid chain link
    project_file.write_bytes(data)
    window = MainWindow()

    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_file), "DHD-Projektdateien (*.dhd)"),
    )

    window.show()
    window.menuBar().actions()[0].menu().actions()[0].trigger()
    app.processEvents()

    assert window.disk_view.disk_count == 1
    assert window.disk_view.disks[0].partition_table_result.status == "invalid_chain"
    row_widget = window.disk_view.rows_layout.itemAt(0).widget()
    assert row_widget.placeholder.marker.isVisible()
    assert window.partition_table_view.rowCount() == 0

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def _placeholder_right_edge_in_disk_view(window: MainWindow) -> int:
    placeholder = window.disk_view.rows_layout.itemAt(0).widget().placeholder
    return placeholder.mapTo(window.disk_view, QPoint(placeholder.width(), 0)).x()


def test_window_can_shrink_while_disk_is_open() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1000, 700)
    window.show()
    app.processEvents()
    empty = window.minimumSizeHint().width()
    window.disk_view.set_disks([
        VirtualDisk(disk_number=0, path="/tmp/large.dhd", size_bytes=10**12),
    ])
    app.processEvents()

    # The minimum width depends on the font: about 490 px with Noto Sans, 511 px
    # with the fallback font of the Linux runner, more on Windows (Spec 035, 040).
    # An open disk must not raise it.
    minimum = window.minimumSizeHint().width()
    assert minimum <= empty + 10
    for width in (minimum + 700, minimum + 100, minimum + 300, minimum):
        window.resize(width, 700)
        app.processEvents()

        assert window.width() == width
        assert window.disk_view.disks[0].placeholder.pixel_width > 0
        assert _placeholder_right_edge_in_disk_view(window) <= window.disk_view.width()

    window.close()


def test_disk_view_minimum_size_hint_ignores_placeholder_width() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1000, 700)
    window.show()
    window.disk_view.set_disks([
        VirtualDisk(disk_number=0, path="/tmp/large.dhd", size_bytes=10**12),
    ])
    app.processEvents()
    minimum_at_1000 = window.disk_view.minimumSizeHint().width()

    window.resize(1600, 700)
    app.processEvents()

    assert window.disk_view.minimumSizeHint().width() == minimum_at_1000
    assert minimum_at_1000 < 400
    window.close()


def test_very_large_and_very_small_disks_stay_inside_disk_view() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1000, 700)
    window.show()
    app.processEvents()
    initial_size = window.size()

    for size_bytes in (1, 10**12):
        window.disk_view.set_disks([
            VirtualDisk(disk_number=0, path="/tmp/disk.dhd", size_bytes=size_bytes),
        ])
        app.processEvents()

        assert window.size() == initial_size
        assert window.disk_view.disks[0].placeholder.pixel_width > 0
        assert _placeholder_right_edge_in_disk_view(window) <= window.disk_view.width()

    window.close()


def test_placeholder_without_partition_table_has_empty_partition_bar() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1000, 700)
    window.show()
    window.disk_view.set_disks([
        VirtualDisk(disk_number=0, path="/tmp/disk.dhd", size_bytes=1024),
    ])
    app.processEvents()

    placeholder = window.disk_view.rows_layout.itemAt(0).widget().placeholder
    partition_bar = placeholder.partition_bar

    # Spec 010 FR-009: without a partition table the grey bar stays empty.
    assert partition_bar.parent() is placeholder
    assert partition_bar.geometry() == placeholder.rect()
    assert partition_bar.findChildren(QWidget) == []
    assert partition_bar.segments == ()
    assert partition_bar.segment_geometries() == []
    window.close()


def test_disk_view_add_and_remove_single_disk_rows() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1000, 700)
    window.show()
    first = VirtualDisk(disk_number=0, path="/tmp/a.dhd", size_bytes=1024)
    second = VirtualDisk(disk_number=0, path="/tmp/b.dhd", size_bytes=2048)

    window.disk_view.add_disk(first)
    window.disk_view.add_disk(second)
    app.processEvents()

    assert window.disk_view.disks == [first, second]
    assert second.placeholder.relative_width == 1.0
    assert first.placeholder.relative_width == 0.5

    window.disk_view.remove_disk(second)
    app.processEvents()

    assert window.disk_view.disks == [first]
    assert first.placeholder.relative_width == 1.0
    rows = [
        window.disk_view.rows_layout.itemAt(index).widget()
        for index in range(window.disk_view.rows_layout.count())
        if window.disk_view.rows_layout.itemAt(index).widget() is not None
    ]
    assert len(rows) == 1
    assert [label.text() for label in rows[0].findChildren(QLabel)][0] == "Datenträger 0"
    window.close()


def test_cmd_hd_marker_follows_window_resize() -> None:
    app = QApplication.instance() or QApplication([])
    from cmd_partitionscout.dhd_analysis import CmdHdSearchResult

    window = MainWindow()
    window.resize(1000, 700)
    window.show()
    disk = VirtualDisk(
        disk_number=0,
        path="/tmp/marked.dhd",
        size_bytes=4096,
        cmd_hd_result=CmdHdSearchResult(0, 2, 1024, 0.25),
    )
    window.disk_view.set_disks([disk])
    placeholder = window.disk_view.rows_layout.itemAt(0).widget().placeholder

    for width in (1000, 700, 1300):
        window.resize(width, 700)
        app.processEvents()

        assert placeholder.marker.isVisible()
        assert abs(placeholder.marker.x() - placeholder.width() * 0.25) <= 1
        assert disk.cmd_hd_marker.visible is True
        assert disk.cmd_hd_marker.relative_position == 0.25
        assert disk.cmd_hd_marker.pixel_x == placeholder.marker.x()

    window.close()


def _open_file_via_menu(window: MainWindow, monkeypatch, project_file) -> None:
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_file), "DHD-Projektdateien (*.dhd)"),
    )
    window.menuBar().actions()[0].menu().actions()[0].trigger()


def test_file_without_signature_shows_no_marker(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "plain.dhd"
    project_file.write_bytes(bytearray(0x8000))
    window = MainWindow()
    window.show()

    _open_file_via_menu(window, monkeypatch, project_file)
    app.processEvents()

    disk = window.disk_view.disks[0]
    row_widget = window.disk_view.rows_layout.itemAt(0).widget()
    assert disk.cmd_hd_result.signature_offset_bytes is None
    assert disk.cmd_hd_marker.visible is False
    assert disk.cmd_hd_marker.pixel_x is None
    assert not row_widget.placeholder.marker.isVisible()
    assert row_widget.placeholder.isVisible()

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def test_unreadable_file_keeps_disk_row_without_marker(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    import pathlib

    import cmd_partitionscout.dhd_analysis as dhd_analysis

    project_file = tmp_path / "unreadable.dhd"
    project_file.write_bytes(bytearray(0x8000))

    class UnreadablePath(type(pathlib.Path())):
        def open(self, *args, **kwargs):
            raise OSError("simulated read error")

    monkeypatch.setattr(dhd_analysis, "Path", UnreadablePath)
    window = MainWindow()
    window.show()

    _open_file_via_menu(window, monkeypatch, project_file)
    app.processEvents()

    assert window.disk_view.disk_count == 1
    disk = window.disk_view.disks[0]
    row_widget = window.disk_view.rows_layout.itemAt(0).widget()
    assert disk.cmd_hd_result.signature_offset_bytes is None
    assert disk.cmd_hd_marker.visible is False
    assert not row_widget.placeholder.marker.isVisible()
    assert row_widget.isVisible()
    assert row_widget.placeholder.isVisible()

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def _write_dhd_with_partitions(path, names: list[str]) -> None:
    """Write a DHD image with CMD-HD signature at X=0 and one table sector.

    The first name becomes the system partition, the others native partitions.
    """
    from cmd_partitionscout.dhd_analysis import CMD_HD_SIGNATURE

    data = bytearray(0x40000)
    data[0x5F0:0x5F0 + len(CMD_HD_SIGNATURE)] = CMD_HD_SIGNATURE
    table_sector_offset = 8
    data[0x5E6:0x5E8] = table_sector_offset.to_bytes(2, "big")
    table = table_sector_offset * 256
    start = 0
    for slot, name in enumerate(names):
        entry = table + slot * 32
        size = 0x90 if slot == 0 else 0x20
        data[entry + 2] = 0xFF if slot == 0 else 0x01
        data[entry + 5:entry + 21] = name.encode("latin-1").ljust(16, b"\xa0")
        data[entry + 21:entry + 24] = start.to_bytes(3, "big")
        data[entry + 30:entry + 32] = size.to_bytes(2, "big")
        start += size
    data[table:table + 2] = b"\x00\xff"
    path.write_bytes(data)


# Spec 012 FR-023: "Volume" and "Layout" come first.
NAME_COLUMN = 3
SYSTEM_COLUMN = 7


def _partition_names(window: MainWindow) -> list[str]:
    table = window.partition_table_view
    return [table.item(row, NAME_COLUMN).text() for row in range(table.rowCount())]


def test_partition_table_follows_open_close_and_replacement(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    file_a = tmp_path / "a.dhd"
    file_b = tmp_path / "b.dhd"
    _write_dhd_with_partitions(file_a, ["SYSTEM", "GAMES", "TOOLS"])
    _write_dhd_with_partitions(file_b, ["SYSTEM", "DEMOS"])
    window = MainWindow()
    window.show()

    _open_file_via_menu(window, monkeypatch, file_a)
    assert _partition_names(window) == ["SYSTEM", "GAMES", "TOOLS"]
    assert window.partition_table_view.item(0, SYSTEM_COLUMN).text() == "Ja - System"
    assert [window.partition_table_view.item(row, SYSTEM_COLUMN).text() for row in (1, 2)] == ["Nein", "Nein"]
    assert window.partition_table_view.item(1, 0).text() == "Datenträger 0 Partition 1"
    assert window.partition_table_view.item(1, 1).text() == "Einfach"

    _open_file_via_menu(window, monkeypatch, file_b)
    assert _partition_names(window) == ["SYSTEM", "DEMOS"]

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    assert window.partition_table_view.rowCount() == 0
    assert window.partition_table_view.columnCount() == 8
    window.close()




def _partition_rows(window: MainWindow) -> list[tuple[str, str, str]]:
    table = window.partition_table_view
    return [
        tuple(table.item(row, column).text() for column in range(2, 5))
        for row in range(table.rowCount())
    ]


def _assert_reference_rows(monkeypatch, project_file, expected_rows) -> None:
    """Open a real DHD file and compare number, name and type with the reference."""
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    _open_file_via_menu(window, monkeypatch, project_file)
    app.processEvents()

    assert _partition_rows(window) == expected_rows

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def test_real_viele_luns_table_matches_c64_partition_list(monkeypatch, real_dhd_alone) -> None:
    # Spec 024: rebuild of the former drive56 set (DHD file alone); reference is the $=P list.
    from tools.vice_testdata.expected import app_type

    import real_images

    rows = sorted(real_images.expected("viele_luns")["c64"]["partitions"], key=lambda p: p["number"])
    _assert_reference_rows(monkeypatch, real_dhd_alone("viele_luns"), [
        (str(p["number"]), p["name"], app_type(p["type_text"])) for p in rows
    ])


def test_real_alle_typen_table_matches_c64_partition_list(monkeypatch, real_image) -> None:
    # Spec 021: reference is the $=P list read from the emulated C64.
    from tools.vice_testdata.expected import app_type

    image = real_image("alle_typen")
    rows = sorted(image.expected["c64"]["partitions"], key=lambda p: p["number"])
    _assert_reference_rows(monkeypatch, image.path, [
        (str(p["number"]), p["name"], app_type(p["type_text"])) for p in rows
    ])


def test_partition_table_is_display_only_apart_from_row_selection(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QAbstractItemView

    project_file = tmp_path / "display.dhd"
    _write_dhd_with_partitions(project_file, ["SYSTEM", "ZETA", "ALPHA"])
    window = MainWindow()
    window.show()
    _open_file_via_menu(window, monkeypatch, project_file)
    app.processEvents()
    table = window.partition_table_view

    assert not table.isSortingEnabled()
    # Spec 010 FR-018: rows are single-selectable, everything else stays off.
    assert table.selectionMode() == QAbstractItemView.SelectionMode.SingleSelection
    assert table.selectionBehavior() == QAbstractItemView.SelectionBehavior.SelectRows
    assert table.editTriggers() == QAbstractItemView.EditTrigger.NoEditTriggers
    assert table.contextMenuPolicy() == Qt.ContextMenuPolicy.NoContextMenu
    assert table.focusPolicy() == Qt.FocusPolicy.NoFocus

    cell_center = table.visualItemRect(table.item(1, 1)).center()
    QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, pos=cell_center)
    QTest.mouseDClick(table.viewport(), Qt.MouseButton.LeftButton, pos=cell_center)
    header_center = table.horizontalHeader().sectionViewportPosition(1) + 5
    QTest.mouseClick(
        table.horizontalHeader().viewport(),
        Qt.MouseButton.LeftButton,
        pos=QPoint(header_center, 5),
    )
    app.processEvents()

    assert {item.row() for item in table.selectedItems()} == {1}
    assert table.state() != QAbstractItemView.State.EditingState
    assert not table.hasFocus()
    assert _partition_names(window) == ["SYSTEM", "ZETA", "ALPHA"]

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def test_disk_placeholder_width_recalculates_on_resize() -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()

    window.resize(1000, 700)
    window.show()
    window.disk_view.set_disks([
        VirtualDisk(disk_number=0, path="/tmp/a.dhd", size_bytes=1024),
    ])

    first_width = window.disk_view.disks[0].placeholder.pixel_width

    window.resize(1200, 700)
    second_width = window.disk_view.disks[0].placeholder.pixel_width

    assert second_width >= first_width
    window.close()


def test_disk_view_supports_two_modelled_disks_in_vertical_order() -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()

    window.disk_view.set_disks([
        VirtualDisk(disk_number=0, path="/tmp/a.dhd", size_bytes=1024),
        VirtualDisk(disk_number=1, path="/tmp/b.dhd", size_bytes=2048),
    ])

    assert window.disk_view.disk_count == 2
    assert [disk.disk_number for disk in window.disk_view.disks] == [0, 1]
    assert window.disk_view.disks[1].placeholder.relative_width == 1.0
    assert window.disk_view.disks[0].placeholder.relative_width == 0.5

    window.close()


# --- Spec 010: partitions in the graphic disk view ---------------------------


def _partition_bar(window: MainWindow):
    return window.disk_view.partition_bars[0]


def _click_segment(bar, index: int) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=bar.segment_rect(index).center())


def _segment_index(bar, partition_number: int) -> int:
    for index, segment in enumerate(bar.segments):
        if segment.partition is not None and segment.partition.partition_number == partition_number:
            return index
    raise AssertionError(f"partition {partition_number} not drawn")


def _click_table_row(window: MainWindow, row: int) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    table = window.partition_table_view
    QTest.mouseClick(
        table.viewport(),
        Qt.MouseButton.LeftButton,
        pos=table.visualItemRect(table.item(row, 1)).center(),
    )


def _selected_rows(window: MainWindow) -> set[int]:
    return {item.row() for item in window.partition_table_view.selectedItems()}


def test_partitions_and_legend_follow_open_close_and_replacement(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    file_a = tmp_path / "a.dhd"
    file_b = tmp_path / "b.dhd"
    _write_dhd_with_partitions(file_a, ["SYSTEM", "GAMES", "TOOLS"])
    _write_dhd_with_partitions(file_b, ["SYSTEM", "DEMOS"])
    window = MainWindow()
    window.resize(1000, 700)
    window.show()
    assert window.partition_legend.isHidden()

    _open_file_via_menu(window, monkeypatch, file_a)
    app.processEvents()
    bar = _partition_bar(window)
    names = [segment.partition.partition_name for segment in bar.segments if segment.partition]
    assert names == ["SYSTEM", "GAMES", "TOOLS"]
    # The rest of the 512-block image is unallocated.
    assert bar.segments[-1].is_free
    assert sum(width for _, width in bar.segment_geometries()) == bar.width()
    assert window.partition_legend.isVisible()
    assert len(window.partition_legend.entries()) == 13

    _open_file_via_menu(window, monkeypatch, file_b)
    app.processEvents()
    bar = _partition_bar(window)
    names = [segment.partition.partition_name for segment in bar.segments if segment.partition]
    assert names == ["SYSTEM", "DEMOS"]

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    app.processEvents()
    assert window.disk_view.partition_bars == []
    assert window.partition_legend.isHidden()
    window.close()


def test_file_without_partition_table_shows_no_blocks_and_no_legend(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "plain.dhd"
    project_file.write_bytes(bytearray(0x8000))
    window = MainWindow()
    window.show()

    _open_file_via_menu(window, monkeypatch, project_file)
    app.processEvents()

    assert _partition_bar(window).segments == ()
    assert window.partition_legend.isHidden()
    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def test_graphic_and_table_selection_are_linked(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "select.dhd"
    _write_dhd_with_partitions(project_file, ["SYSTEM", "GAMES", "TOOLS"])
    window = MainWindow()
    window.resize(1000, 700)
    window.show()
    _open_file_via_menu(window, monkeypatch, project_file)
    app.processEvents()
    bar = _partition_bar(window)
    table = window.partition_table_view

    # Graphic -> table
    _click_segment(bar, _segment_index(bar, 1))
    games_id = table.item(1, 0).data(0x0100)
    assert window.disk_view.selected_key == ("partition", games_id)
    assert bar.selected_key == ("partition", games_id)
    assert _selected_rows(window) == {1}

    # Table -> graphic, replacing the previous selection
    _click_table_row(window, 0)
    system_id = table.item(0, 0).data(0x0100)
    assert _selected_rows(window) == {0}
    assert bar.selected_key == ("partition", system_id)

    # Unallocated block: selected in the graphic, no table row
    free_index = len(bar.segments) - 1
    assert bar.segments[free_index].is_free
    _click_segment(bar, free_index)
    assert bar.selected_key == bar.segments[free_index].key
    assert _selected_rows(window) == set()

    # Escape clears everything
    _click_segment(bar, _segment_index(bar, 2))
    assert _selected_rows(window) == {2}
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    QTest.keyClick(window, Qt.Key.Key_Escape)
    assert window.disk_view.selected_key is None
    assert bar.selected_key is None
    assert _selected_rows(window) == set()

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def test_closing_or_replacing_file_drops_selection(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    file_a = tmp_path / "a.dhd"
    file_b = tmp_path / "b.dhd"
    _write_dhd_with_partitions(file_a, ["SYSTEM", "GAMES"])
    _write_dhd_with_partitions(file_b, ["SYSTEM", "DEMOS"])
    window = MainWindow()
    window.show()
    _open_file_via_menu(window, monkeypatch, file_a)
    app.processEvents()

    bar = _partition_bar(window)
    _click_segment(bar, _segment_index(bar, 1))
    assert _selected_rows(window) == {1}

    _open_file_via_menu(window, monkeypatch, file_b)
    app.processEvents()
    assert window.disk_view.selected_key is None
    assert _partition_bar(window).selected_key is None
    assert _selected_rows(window) == set()

    _click_table_row(window, 1)
    assert _partition_bar(window).selected_key is not None
    window.menuBar().actions()[0].menu().actions()[1].trigger()
    assert window.disk_view.selected_key is None
    assert _selected_rows(window) == set()
    window.close()


def test_viele_luns_dhd_alone_partitions_are_drawn_at_their_position(monkeypatch, real_dhd_alone) -> None:
    # Spec 024: rebuild of the former drive56 set, DHD file without its LUN files.
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1000, 700)
    window.show()
    _open_file_via_menu(window, monkeypatch, real_dhd_alone("viele_luns"))
    app.processEvents()
    bar = _partition_bar(window)

    assert [(s.kind, s.start_blocks, s.size_blocks) for s in bar.segments] == [
        ("free", 0, 384),
        ("partition", 384, 144),
        ("partition", 528, 7664),
    ]
    x, width = bar.segment_geometries()[2]
    assert x + width == bar.width()
    # Spec 012: the drive map names 54 further disks whose files are not
    # next to the DHD file; Spec 013: the last one in ID/LUN order (6/6) gets
    # its size from the next table entry.
    disks = window.disk_view.disks
    assert len(disks) == 55
    assert sum(disk.missing for disk in disks) == 54
    assert disks[-1].shown_size_bytes == (120832 - 8192) * 512
    assert disks[-1].notes[0].short == "Datei fehlt"
    assert all(segment.is_missing for segment in disks[1].segments)
    # The CMD-HD marker lies inside the system partition block.
    marker = bar.parent().marker
    assert marker.isVisible()
    assert bar.segment_at(marker.x()).partition.partition_number == 0

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def test_real_last_partition_beyond_file_end_is_marked_as_truncated(monkeypatch, real_image) -> None:
    # Spec 021: real image written by HD-Tools, partition 2 ends behind the file.
    project_file = real_image("hinter_dateiende").path
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    _open_file_via_menu(window, monkeypatch, project_file)
    app.processEvents()
    bar = _partition_bar(window)

    # Spec 010 FR-008: the CMD-HD marker is drawn inside the system block.
    marker = bar.parent().marker
    assert marker.isVisible()
    assert bar.segment_at(marker.x()).partition.partition_number == 0

    # Spec 013: the last partition is followed by the shortened "not stored" area.
    last = [s for s in bar.segments if s.partition is not None][-1]
    assert last.partition.partition_number == 2
    assert last.truncated
    assert bar.segments[-1].is_unstored
    assert bar.segment_geometries()[-1][0] + bar.segment_geometries()[-1][1] == bar.width()

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


# --- Spec 012: CMD HD with several SCSI LUN files ------------------------------

from lun_fixtures import build_dhd, system, write_lun  # noqa: E402


def _lun_window(monkeypatch, dhd):
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1000, 700)
    window.show()
    _open_file_via_menu(window, monkeypatch, dhd)
    app.processEvents()
    return app, window


def _close(window: MainWindow) -> None:
    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def test_lun_files_appear_as_rows_in_id_lun_order(monkeypatch, tmp_path) -> None:
    dhd = build_dhd(tmp_path / "set.dhd", 200, [system()], drive_map=[(0, 0, 0), (0, 1, 200)])
    write_lun(dhd, 0, 1, 100 * 512)
    write_lun(dhd, 1, 0, 50 * 512)
    app, window = _lun_window(monkeypatch, dhd)

    disks = window.disk_view.disks
    assert [(d.disk_number, d.scsi_id, d.lun, d.file_name) for d in disks] == [
        (0, 0, 0, "set.dhd"), (1, 0, 1, "set.s01"), (2, 1, 0, "set.s10"),
    ]
    assert [note.short for note in disks[2].notes] == ["nicht in Laufwerkstabelle"]
    # Only the DHD file holds the configuration block (FR-020).
    assert disks[0].cmd_hd_marker.visible
    assert all(not d.cmd_hd_marker.visible for d in disks[1:])
    # Disks without partitions are entirely unallocated (FR-017).
    assert [s.kind for s in disks[2].segments] == ["free"]
    _close(window)


def test_spanning_partition_selects_all_parts_and_scrolls(monkeypatch, tmp_path) -> None:
    # Ten LUN files of 20 blocks; NATIVE starts on the ninth one and spans two.
    drive_map = [(0, 0, 0)] + [(0, lun, 200 + (lun - 1) * 20) for lun in range(1, 8)]
    drive_map += [(1, 0, 340), (1, 1, 360), (1, 2, 380)]
    dhd = build_dhd(tmp_path / "span.dhd", 200, [system(), (0x01, "NATIVE", 370, 20)], drive_map=drive_map)
    for scsi_id, lun, _ in drive_map[1:]:
        write_lun(dhd, scsi_id, lun, 20 * 512)
    app, window = _lun_window(monkeypatch, dhd)
    window.resize(1000, 500)
    app.processEvents()

    table = window.partition_table_view
    assert table.item(1, 0).text() == "Datenträger 9 Partition 1"
    assert table.item(1, 1).text() == "Übergreifend"
    labels = [
        segment_label
        for bar in window.disk_view.partition_bars
        for segment in bar.segments if segment.partition is not None and segment.partition.partition_number == 1
        for segment_label in [segment.part_number, segment.part_count]
    ]
    assert labels == [1, 2, 2, 2]

    scroll_bar = window.disk_view.scroll_area.verticalScrollBar()
    scroll_bar.setValue(0)
    table.selectRow(1)
    app.processEvents()
    assert scroll_bar.value() > 0
    selected = [bar for bar in window.disk_view.partition_bars if bar.selected_key is not None]
    assert len(selected) == 2

    window.clear_partition_selection()
    assert all(bar.selected_key is None for bar in window.disk_view.partition_bars)
    _close(window)


def test_locked_lun_file_is_named_and_nothing_opens(monkeypatch, tmp_path) -> None:
    dhd = build_dhd(tmp_path / "lock.dhd", 200, [system()])
    lun_file = write_lun(dhd, 0, 3, 512)
    messages = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: messages.append(args[2]))
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()

    with locked_by_other(lun_file):
        _open_file_via_menu(window, monkeypatch, dhd)

    assert messages == ["Die Datei lock.s03 wird bereits von einem anderen Prozess gesperrt."]
    assert window.disk_view.disk_count == 0
    assert window.windowTitle() == "CMD PartitionScout"
    assert not is_locked(dhd)
    window.close()


@needs_unreadable_files
def test_unreadable_lun_file_is_named_and_nothing_opens(monkeypatch, tmp_path) -> None:
    """Spec 012 FR-003: an unreadable LUN file is named and nothing stays locked."""
    dhd = build_dhd(tmp_path / "unreadable.dhd", 200, [system()])
    lun_file = write_lun(dhd, 0, 3, 512)
    messages = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: messages.append(args[2]))
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    lun_file.chmod(0o000)
    try:
        _open_file_via_menu(window, monkeypatch, dhd)
    finally:
        lun_file.chmod(0o644)

    assert messages == ["Die Datei unreadable.s03 kann nicht geöffnet werden."]
    assert window.disk_view.disk_count == 0
    assert window.windowTitle() == "CMD PartitionScout"
    assert not is_locked(dhd)
    window.close()


def test_real_image_shows_a_shortened_not_stored_area(monkeypatch, real_image) -> None:
    """Spec 013 SC-003, at the real image of Spec 021."""
    project_file = real_image("hinter_dateiende").path
    app, window = _lun_window(monkeypatch, project_file)
    disks = window.disk_view.disks
    bar = _partition_bar(window)

    assert len(disks) == 1
    unstored = bar.segments[-1]
    assert unstored.is_unstored and unstored.compressed
    # The table area ends at the end marker HD-DOS wrote for the 8 MiB disk.
    assert unstored.start_blocks + unstored.size_blocks == 16384
    x, width = bar.segment_geometries()[-1]
    # Spec 020: the slot minimum includes the block gap, which takes up to
    # one gap width from the larger blocks.
    assert width <= bar.width() / 4
    assert abs(width - bar.width() / 4) <= 2 + BLOCK_GAP
    last = [s for s in bar.segments if s.partition is not None][-1]
    assert last.partition.partition_number == 2 and last.truncated
    assert last.unstored_from_blocks == disks[0].size_bytes // 512
    assert last.missing_from_blocks is None
    # The row length follows the shortened area, not the 8 MiB table area.
    assert disks[0].shown_size_bytes < 16384 * 512
    assert ("Nicht gespeichert", "#d9d9d9") in window.partition_legend.entries()
    _close(window)


def test_row_widths_follow_the_shortened_length(monkeypatch, tmp_path) -> None:
    dhd = build_dhd(
        tmp_path / "set.dhd", 200, [system()],
        drive_map=[(0, 0, 0), (0, 1, 10_000)], table_end=10_400,
    )
    write_lun(dhd, 0, 1, 400 * 512)
    app, window = _lun_window(monkeypatch, dhd)
    disks = window.disk_view.disks

    # Disk 0: 200 blocks file + 9800 not stored -> 200 + 66.67 shortened.
    assert disks[0].shown_size_bytes == 267 * 512
    assert disks[1].shown_size_bytes == 400 * 512
    widths = [disk.placeholder.pixel_width for disk in disks]
    assert widths[0] < widths[1]
    _close(window)


def test_viele_luns_dhd_alone_sizes_its_missing_last_row(monkeypatch, real_dhd_alone) -> None:
    """Spec 013 SC-001, with the rebuild of the former drive56 (Spec 024)."""
    app, window = _lun_window(monkeypatch, real_dhd_alone("viele_luns"))
    disks = window.disk_view.disks

    assert len(disks) == 55
    last = disks[-1]
    assert (last.scsi_id, last.lun, last.missing) == (6, 6, True)
    assert last.shown_size_bytes == 112640 * 512
    assert [note.short for note in last.notes] == ["Datei fehlt"]
    assert last.placeholder.pixel_width > 0
    _close(window)


def test_real_viele_luns_set_shows_56_rows(monkeypatch, real_image) -> None:
    """Spec 024 (replaces the skip for test_data/drive56/); the set is session-wide and is closed again."""
    import time

    project_file = real_image("viele_luns").path
    started = time.perf_counter()
    app, window = _lun_window(monkeypatch, project_file)
    elapsed = time.perf_counter() - started

    disks = window.disk_view.disks
    assert len(disks) == 56
    assert disks[55].file_name == "viele_luns.s67"
    assert [note.short for note in disks[55].notes] == ["nicht in Laufwerkstabelle"]
    assert all(not disk.missing for disk in disks)
    assert window.partition_table_view.item(1, 0).text() == "Datenträger 0 Partition 1"
    assert elapsed < 2.0  # SC-006
    _close(window)


def test_table_and_legend_stay_visible_while_the_disks_scroll(monkeypatch, real_image) -> None:
    """Spec 012 FR-014: only the disk rows scroll; table and legend stay in place."""
    app, window = _lun_window(monkeypatch, real_image("viele_luns").path)
    scroll_bar = window.disk_view.scroll_area.verticalScrollBar()
    assert scroll_bar.maximum() > 0
    table_pos = window.partition_table_view.mapTo(window, QPoint(0, 0))
    legend_pos = window.partition_legend.mapTo(window, QPoint(0, 0))

    for value in (scroll_bar.maximum() // 2, scroll_bar.maximum()):
        scroll_bar.setValue(value)
        app.processEvents()
        assert window.partition_table_view.isVisible()
        assert window.partition_legend.isVisible()
        assert window.partition_table_view.mapTo(window, QPoint(0, 0)) == table_pos
        assert window.partition_legend.mapTo(window, QPoint(0, 0)) == legend_pos
        assert window.partition_legend.geometry().bottom() < window.bottom_area.height()
    _close(window)


# --- Spec 014: DevBlock tab --------------------------------------------------

def test_upper_area_has_partition_and_devblock_tabs() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    tabs = window.top_tabs
    # Spec 017 adds "Analyse" as third tab.
    assert [tabs.tabText(index) for index in range(tabs.count())] == ["Partitionen", "DevBlock", "Analyse"]
    assert tabs.widget(0) is window.partition_table_view
    assert tabs.widget(1) is window.dev_block_view
    assert tabs.widget(2) is window.analysis_log_view
    assert tabs.currentIndex() == 0
    # Spec 019: 320 px is the start height, no longer a fixed limit.
    window.resize(1000, 700)
    window.show()
    app.processEvents()
    assert tabs.height() == 320
    assert window.dev_block_view.stack.currentIndex() == 0
    window.close()


def test_devblock_follows_open_and_close(monkeypatch, tmp_path) -> None:
    dhd = build_dhd(
        tmp_path / "set.dhd", 200, [system()],
        drive_map=[(0, 0, 0), (0, 1, 200), (2, 0, 300)], table_end=400,
        config={0x5E1: b"\x0a"},
    )
    write_lun(dhd, 0, 1, 100 * 512)
    write_lun(dhd, 3, 4, 50 * 512)
    app, window = _lun_window(monkeypatch, dhd)

    view = window.dev_block_view
    assert view.stack.currentIndex() == 2
    table = view.drive_table
    assert table.rowCount() == 57
    assert [table.item(row, 11).text() for row in range(4)] == ["ok", "ok", "Datei fehlt", "Endmarke"]
    assert table.item(56, 9).text() == "set.s34"
    assert table.item(56, 11).text() == "nicht in Laufwerkstabelle"
    tree = view.field_tree
    parameters = next(
        tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
        if tree.topLevelItem(i).text(0) == "Geräteparameter"
    )
    assert parameters.child(1).text(3) == "10"
    assert window.top_tabs.currentIndex() == 0

    window.menuBar().actions()[0].menu().actions()[1].trigger()
    assert view.stack.currentIndex() == 0
    assert table.rowCount() == 0
    window.close()


def test_devblock_shows_hint_without_signature(monkeypatch, tmp_path) -> None:
    dhd = build_dhd(tmp_path / "plain.dhd", 8, signature=False)
    app, window = _lun_window(monkeypatch, dhd)
    assert window.dev_block_view.stack.currentIndex() == 1
    assert window.dev_block_view.message_label.text() == "Kein CMD-HD-Konfigurationsblock gefunden"
    _close(window)


def test_devblock_and_disk_rows_mark_each_other(monkeypatch, tmp_path) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    dhd = build_dhd(
        tmp_path / "set.dhd", 200, [system()],
        drive_map=[(0, 0, 0), (0, 1, 200), (0, 2, 300)], table_end=400,
    )
    write_lun(dhd, 0, 1, 100 * 512)
    write_lun(dhd, 0, 2, 100 * 512)
    app, window = _lun_window(monkeypatch, dhd)
    view = window.dev_block_view

    # List -> graphic
    window.top_tabs.setCurrentIndex(1)
    view.drive_table.selectRow(2)
    assert window.disk_view.marked_disk_index == 2
    view.drive_table.selectRow(3)   # end marker
    assert window.disk_view.marked_disk_index is None

    # Graphic -> list, the tab stays
    window.top_tabs.setCurrentIndex(0)
    row = window.disk_view.rows_layout.itemAt(1).widget()
    QTest.mouseClick(row.information, Qt.MouseButton.LeftButton)
    assert window.disk_view.marked_disk_index == 1
    assert view.selected_row().disk_index == 1
    assert window.top_tabs.currentIndex() == 0

    # Partition selection and Escape leave the marking alone
    bar = window.disk_view.partition_bars[0]
    key = next(key for key in bar.segment_keys() if key[0] == "partition")
    window.disk_view.select_key(key)
    assert window.disk_view.marked_disk_index == 1
    window.clear_partition_selection()
    assert window.disk_view.selected_key is None
    assert window.disk_view.marked_disk_index == 1

    # Reopening drops the marking and the list selection
    _open_file_via_menu(window, monkeypatch, dhd)
    app.processEvents()
    assert window.disk_view.marked_disk_index is None
    assert view.selected_row() is None
    _close(window)


# --- Spec 017: tab "Analyse" ------------------------------------------------

from cmd_partitionscout.analysis_log import LogTarget  # noqa: E402
from cmd_partitionscout.file_lock import LockResult  # noqa: E402
from cmd_partitionscout.project_file import ProjectFileManager  # noqa: E402


class _AnalysisLock:
    def release(self) -> None:
        pass


class _AnalysisBackend:
    def __init__(self, locked: set[str] = frozenset()) -> None:
        self.locked = locked

    def acquire(self, path):
        if path.name in self.locked:
            return LockResult.ALREADY_LOCKED, None
        return LockResult.SUCCESS, _AnalysisLock()


def _analysis_set(tmp_path):
    dhd = build_dhd(
        tmp_path / "set.dhd", 64,
        partitions=[system(16), (0x01, "GAMES", 16, 40)],
        drive_map=[(0, 0, 0), (0, 1, 64), (0, 2, 72)], table_end=80,
    )
    write_lun(dhd, 0, 1, 8 * 512)
    write_lun(dhd, 0, 2, 8 * 512)
    return dhd


def _step_titles(window):
    return [step.title for step in window.analysis_log_view.log().steps]


def test_analysis_log_follows_open_reopen_and_close(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.project_file_manager = ProjectFileManager(_AnalysisBackend())
    dhd = _analysis_set(tmp_path)
    window.top_tabs.setCurrentIndex(1)

    _open_file_via_menu(window, monkeypatch, dhd)
    log = window.analysis_log_view.log()
    assert log is not None and log.success and log.file_name == "set.dhd"
    assert len(log.steps) == 10 and _step_titles(window)[-1] == "Ergebnis"
    assert window.top_tabs.currentIndex() == 1

    _open_file_via_menu(window, monkeypatch, dhd)
    second = window.analysis_log_view.log()
    assert second is not log
    assert "bereits geöffnet" in second.steps[1].result

    window.close_project_file()
    assert window.analysis_log_view.log() is None
    window.close()


def test_failed_open_replaces_log_and_keeps_open_file(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: warnings.append(args))
    first = _analysis_set(tmp_path)
    other_dir = tmp_path / "other"
    other_dir.mkdir()
    second = build_dhd(other_dir / "b.dhd", 8)
    write_lun(second, 0, 1, 512)
    window.project_file_manager = ProjectFileManager(_AnalysisBackend({"b.s01"}))

    _open_file_via_menu(window, monkeypatch, second)
    log = window.analysis_log_view.log()
    assert not log.success
    assert log.steps[-1].title == "Öffnen abgebrochen"
    assert log.steps[-1].result == warnings[-1][2]
    assert "b.s01" in log.steps[2].result
    assert log.steps[-1].entries[0].text == "Es ist keine Datei geöffnet."

    _open_file_via_menu(window, monkeypatch, first)
    disks_before = window.disk_view.disk_count
    _open_file_via_menu(window, monkeypatch, second)
    log = window.analysis_log_view.log()
    assert not log.success
    assert log.steps[-1].entries[0].text == "Weiterhin wird set.dhd angezeigt."
    assert window.disk_view.disk_count == disks_before
    assert window.partition_table_view.rowCount() == 2

    previous = window.analysis_log_view.log()
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args, **kwargs: ("", ""))
    window.open_project_file()
    assert window.analysis_log_view.log() is previous
    window.close()


def test_log_targets_switch_tab_and_select(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.project_file_manager = ProjectFileManager(_AnalysisBackend())
    _open_file_via_menu(window, monkeypatch, _analysis_set(tmp_path))
    view = window.analysis_log_view
    window.top_tabs.setCurrentWidget(view)

    view.target_activated.emit(LogTarget("slot", 1))
    assert window.top_tabs.currentWidget() is window.dev_block_view
    assert window.dev_block_view.selected_row().slot.slot == 1
    assert window.disk_view.marked_disk_index == 1

    window.top_tabs.setCurrentWidget(view)
    view.target_activated.emit(LogTarget("field", 0x5E1))
    assert window.top_tabs.currentWidget() is window.dev_block_view
    assert window.dev_block_view.field_tree.selectedItems()[0].text(0) == "Geräteadresse"

    partition_id = window.partition_table_view.item(1, 0).data(256)
    window.top_tabs.setCurrentWidget(view)
    view.target_activated.emit(LogTarget("partition", partition_id))
    assert window.top_tabs.currentWidget() is window.partition_table_view
    assert window.partition_table_view.selected_partition_id() == partition_id
    assert window.disk_view.selected_key == ("partition", partition_id)

    window.top_tabs.setCurrentWidget(view)
    view.target_activated.emit(LogTarget("disk", 2))
    assert window.top_tabs.currentWidget() is view
    assert window.disk_view.marked_disk_index == 2
    assert window.dev_block_view.selected_row().disk_index == 2

    view.target_activated.emit(LogTarget("partition", 9999))
    view.target_activated.emit(LogTarget("disk", 99))
    assert window.top_tabs.currentWidget() is view
    window.close()


def test_partition_target_without_valid_table_does_nothing(monkeypatch, tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.project_file_manager = ProjectFileManager(_AnalysisBackend())
    dhd = build_dhd(tmp_path / "plain.dhd", 64, signature=False)
    _open_file_via_menu(window, monkeypatch, dhd)
    view = window.analysis_log_view
    window.top_tabs.setCurrentWidget(view)

    view.target_activated.emit(LogTarget("partition", 1))
    view.target_activated.emit(LogTarget("slot", 0))
    assert window.top_tabs.currentWidget() is view
    window.close()


def test_upper_area_grows_while_analysis_is_active(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.project_file_manager = ProjectFileManager(_AnalysisBackend())
    window.show()
    _open_file_via_menu(window, monkeypatch, _analysis_set(tmp_path))
    app.processEvents()
    assert window.top_tabs.height() <= 320

    window.top_tabs.setCurrentWidget(window.analysis_log_view)
    app.processEvents()
    # Spec 019: the start split of "Analyse" is still 3 : 2.
    top, bottom = window.area_splitter.sizes()
    assert window.top_tabs.height() > 320
    assert window.top_tabs.height() > window.disk_view.height()
    assert abs(top * 2 - bottom * 3) <= 5

    window.top_tabs.setCurrentWidget(window.dev_block_view)
    app.processEvents()
    assert window.top_tabs.height() == 320
    window.close()


# --- Spec 019: draggable splitter between upper and lower area -------------

from cmd_partitionscout.main_window import DISK_VIEW_MIN_HEIGHT, QWIDGETSIZE_MAX  # noqa: E402


def _shown_window(app, width: int = 1000, height: int = 700) -> MainWindow:
    window = MainWindow()
    window.resize(width, height)
    window.show()
    app.processEvents()
    return window


def _area_heights(window: MainWindow) -> tuple[int, int]:
    return tuple(window.area_splitter.sizes())


def test_splitter_keeps_both_areas_and_has_no_upper_limit() -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    assert window.area_splitter.childrenCollapsible() is False
    assert window.top_tabs.maximumHeight() == QWIDGETSIZE_MAX
    assert window.disk_view.minimumHeight() == DISK_VIEW_MIN_HEIGHT
    window.close()


def test_dragging_splitter_grows_upper_area_beyond_320() -> None:
    app = QApplication.instance() or QApplication([])
    window = _shown_window(app)
    top_before, bottom_before = _area_heights(window)
    disk_before = window.disk_view.height()
    assert top_before == 320

    window.area_splitter.moveSplitter(500, 1)
    app.processEvents()
    top, bottom = _area_heights(window)
    assert window.top_tabs.height() > 320
    assert window.disk_view.height() < disk_before
    assert top + bottom == top_before + bottom_before
    window.close()


def test_dragging_splitter_keeps_minimum_heights() -> None:
    app = QApplication.instance() or QApplication([])
    window = _shown_window(app)

    window.area_splitter.moveSplitter(0, 1)
    app.processEvents()
    assert window.top_tabs.height() >= window.top_tabs.minimumSizeHint().height()
    assert window.top_tabs.height() > 0

    window.area_splitter.moveSplitter(10000, 1)
    app.processEvents()
    assert window.disk_view.height() >= DISK_VIEW_MIN_HEIGHT
    assert window.bottom_area.height() > 0
    window.close()


def test_dragging_splitter_with_and_without_open_file(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    window = _shown_window(app)
    window.project_file_manager = ProjectFileManager(_AnalysisBackend())

    window.area_splitter.moveSplitter(400, 1)
    app.processEvents()
    assert _area_heights(window)[0] == 400

    _open_file_via_menu(window, monkeypatch, _analysis_set(tmp_path))
    app.processEvents()
    window.area_splitter.moveSplitter(450, 1)
    app.processEvents()
    assert _area_heights(window)[0] == 450
    # The legend stays in the lower area, below the disk view.
    assert window.partition_legend.isVisible()
    assert window.partition_legend.parent() is window.bottom_area
    assert window.partition_legend.y() > window.disk_view.y()
    window.close()


def _ratio(window: MainWindow) -> float:
    top, bottom = window.area_splitter.sizes()
    return top / (top + bottom)


def test_split_is_remembered_per_tab_group() -> None:
    app = QApplication.instance() or QApplication([])
    window = _shown_window(app)
    tabs = window.top_tabs

    window.area_splitter.moveSplitter(450, 1)
    app.processEvents()
    assert _area_heights(window)[0] == 450

    tabs.setCurrentWidget(window.dev_block_view)
    app.processEvents()
    assert _area_heights(window)[0] == 450

    tabs.setCurrentWidget(window.analysis_log_view)
    app.processEvents()
    assert abs(_ratio(window) - 0.6) < 0.01

    window.area_splitter.moveSplitter(250, 1)
    app.processEvents()
    analysis_ratio = _ratio(window)
    assert _area_heights(window)[0] == 250

    tabs.setCurrentWidget(window.partition_table_view)
    app.processEvents()
    assert _area_heights(window)[0] == 450

    tabs.setCurrentWidget(window.analysis_log_view)
    app.processEvents()
    assert abs(_ratio(window) - analysis_ratio) < 0.01
    assert _area_heights(window)[0] == 250
    window.close()


def test_split_survives_reopening_but_not_a_new_window(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    window = _shown_window(app)
    window.project_file_manager = ProjectFileManager(_AnalysisBackend())
    dhd = _analysis_set(tmp_path)

    window.area_splitter.moveSplitter(430, 1)
    window.top_tabs.setCurrentWidget(window.analysis_log_view)
    app.processEvents()
    window.area_splitter.moveSplitter(220, 1)
    window.top_tabs.setCurrentWidget(window.partition_table_view)
    app.processEvents()

    _open_file_via_menu(window, monkeypatch, dhd)
    app.processEvents()
    window.close_project_file()
    _open_file_via_menu(window, monkeypatch, dhd)
    app.processEvents()
    window.top_tabs.setCurrentWidget(window.partition_table_view)
    app.processEvents()
    assert abs(_area_heights(window)[0] - 430) <= 1
    window.top_tabs.setCurrentWidget(window.analysis_log_view)
    app.processEvents()
    assert abs(_area_heights(window)[0] - 220) <= 1   # rounded from the ratio (macOS: 221)
    window.close()

    fresh = _shown_window(app)
    assert _area_heights(fresh)[0] == 320
    fresh.top_tabs.setCurrentWidget(fresh.analysis_log_view)
    app.processEvents()
    assert abs(_ratio(fresh) - 0.6) < 0.01
    fresh.close()


def test_programmatic_resizes_are_not_remembered() -> None:
    app = QApplication.instance() or QApplication([])
    window = _shown_window(app)
    window.area_splitter.setSizes([400, 278])
    window.resize(1000, 900)
    app.processEvents()
    assert window._stored_split == {"tables": None, "analysis": None}

    # A taller window grows the lower area; the dragged table height stays.
    window.resize(1000, 700)
    app.processEvents()
    window.area_splitter.moveSplitter(350, 1)
    app.processEvents()
    window.resize(1000, 900)
    app.processEvents()
    assert _area_heights(window)[0] == 350
    window.close()


def test_jump_from_analysis_log_uses_split_of_target_tab(monkeypatch, tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    window = _shown_window(app)
    window.project_file_manager = ProjectFileManager(_AnalysisBackend())
    _open_file_via_menu(window, monkeypatch, _analysis_set(tmp_path))
    app.processEvents()
    window.area_splitter.moveSplitter(380, 1)
    window.top_tabs.setCurrentWidget(window.analysis_log_view)
    app.processEvents()

    window.analysis_log_view.target_activated.emit(LogTarget("partition", 1))
    app.processEvents()
    assert window.top_tabs.currentWidget() is window.partition_table_view
    assert _area_heights(window)[0] == 380
    window.close()


def test_real_luns_entfernt_frames_unreachable_parts_with_the_log_sentence(monkeypatch, real_image) -> None:
    # Spec 028 US3: .s10 is not in the drive map; ZWEITE and D41 are framed there,
    # and the tooltip shows the same sentence as the analysis log.
    from cmd_partitionscout.partition_layout import segment_tooltip

    app, window = _lun_window(monkeypatch, real_image("luns_entfernt").path)
    disks = window.disk_view.disks
    assert disks[2].file_name == "luns_entfernt.s10"
    on_s10 = {s.partition.partition_name: s for s in disks[2].segments if s.partition is not None}
    assert set(on_s10) == {"ZWEITE", "D41"}
    assert all(segment.truncated for segment in on_s10.values())
    expected = ("⚠ Sie liegt ab Block 14416 auf luns_entfernt.s10, der nicht in der Laufwerkstabelle steht; "
                "HD-DOS erreicht diesen Teil nicht.")
    assert segment_tooltip(on_s10["D41"]).endswith(expected)
    on_s01 = [s for s in disks[1].segments if s.partition is not None and s.partition.partition_name == "D81"]
    assert on_s01 and not on_s01[0].truncated
    log_texts = [e.text for item in window.analysis_log_view.log().steps for e in item.entries]
    assert any(expected[2:] in text for text in log_texts)
    _close(window)


# --- Spec 029: remnants of deleted partitions ----------------------------------

from cmd_partitionscout.dhd_analysis import find_cmd_hd_signature  # noqa: E402
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from cmd_partitionscout.partition_table import read_partition_table  # noqa: E402


def _open_window(monkeypatch, project_file):
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    _open_file_via_menu(window, monkeypatch, project_file)
    app.processEvents()
    return app, window


def _close_window(window: MainWindow) -> None:
    window.menuBar().actions()[0].menu().actions()[1].trigger()
    window.close()


def test_geloescht_shows_remnant_rows_behind_the_partitions(monkeypatch, real_image) -> None:
    """T010, US1 scenario 1/4: 5 partitions, behind them remnants 3 and 5."""
    _app, window = _open_window(monkeypatch, real_image("geloescht").path)
    rows = _partition_rows(window)
    assert [row[0] for row in rows] == ["0", "1", "2", "4", "6", "3", "5"]
    assert rows[5] == ("3", "DRITTE", "gelöscht")
    assert rows[6] == ("5", "LETZTE", "gelöscht")
    _close_window(window)
    assert window.partition_table_view.rowCount() == 0


def test_invalid_table_shows_no_remnant_rows(monkeypatch, real_image, tmp_path) -> None:
    """T010, spec edge case: faulty table → neither partitions nor remnants."""
    source = real_image("geloescht").path
    broken = tmp_path / "geloescht_kaputt.dhd"
    data = bytearray(source.read_bytes())
    x_blocks = find_cmd_hd_signature(source).x_blocks
    location = read_partition_table(source, x_blocks * 512).location
    data[location.table_byte_offset:location.table_byte_offset + 2] = b"\x01\x00"  # sector 0 → sector 0
    broken.write_bytes(bytes(data))

    _app, window = _open_window(monkeypatch, broken)
    assert window.partition_table_view.rowCount() == 0
    _close_window(window)


def test_log_target_selects_a_remnant_row(monkeypatch, real_image) -> None:
    """T016: jump from the log to a remnant; an unknown number changes nothing."""
    _app, window = _open_window(monkeypatch, real_image("geloescht").path)
    view = window.analysis_log_view
    window.top_tabs.setCurrentWidget(view)

    view.target_activated.emit(LogTarget("deleted", 5))
    assert window.top_tabs.currentWidget() is window.partition_table_view
    assert window.partition_table_view.selected_deleted_number() == 5
    assert window.partition_table_view.selected_partition_id() is None

    window.top_tabs.setCurrentWidget(view)
    view.target_activated.emit(LogTarget("deleted", 4))
    assert window.top_tabs.currentWidget() is view
    assert window.partition_table_view.selected_deleted_number() == 5
    _close_window(window)


def _outlined_bars(window: MainWindow) -> list[int]:
    return [index for index, bar in enumerate(window.disk_view.partition_bars) if bar.deleted_outline_rect() is not None]


def test_selecting_a_remnant_outlines_its_former_area(monkeypatch, real_image) -> None:
    """T024, US3: outline on selection, gone on a click into the graphic, table selection or Esc."""
    app, window = _open_window(monkeypatch, real_image("geloescht").path)
    table = window.partition_table_view
    assert _outlined_bars(window) == []

    table.selectRow(table.row_for_deleted_number(3))
    app.processEvents()
    assert window.disk_view.deleted_ranges == {0: (870, 2470)}
    assert _outlined_bars(window) == [0]
    assert window.disk_view.selected_key is None

    bar = window.disk_view.partition_bars[0]
    index = next(i for i, s in enumerate(bar.segments) if s.partition is not None and s.partition.partition_number == 1)
    x, width = bar.block_geometries()[index]
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(x + width // 2, bar.height() // 2))
    assert window.disk_view.deleted_ranges is None
    assert table.selected_deleted_number() is None
    assert table.selected_partition_id() == bar.segments[index].partition.partition_id

    table.selectRow(table.row_for_deleted_number(5))
    assert _outlined_bars(window) == [0]
    table.selectRow(0)
    assert window.disk_view.deleted_ranges is None

    table.selectRow(table.row_for_deleted_number(5))
    window.clear_partition_selection()
    assert window.disk_view.deleted_ranges is None
    assert table.selected_deleted_number() is None

    window.top_tabs.setCurrentWidget(window.analysis_log_view)
    window.analysis_log_view.target_activated.emit(LogTarget("deleted", 3))
    assert window.disk_view.deleted_ranges == {0: (870, 2470)}
    _close_window(window)
    assert window.disk_view.deleted_ranges is None


def test_remnant_across_a_drive_boundary_outlines_two_rows(monkeypatch, real_image) -> None:
    """T024, quickstart scenario 5: luns_loeschen remnant 1 GRENZE."""
    app, window = _open_window(monkeypatch, real_image("luns_loeschen").path)
    table = window.partition_table_view
    table.selectRow(table.row_for_deleted_number(1))
    app.processEvents()
    assert len(window.disk_view.deleted_ranges) == 2
    assert len(_outlined_bars(window)) == 2
    _close_window(window)


def test_remnant_of_size_zero_draws_no_outline(monkeypatch, real_image, tmp_path) -> None:
    """T024, spec edge case: remnant with size 0 covers no block → no outline."""
    source = real_image("geloescht").path
    data = bytearray(source.read_bytes())
    offset = read_partition_table(source, find_cmd_hd_signature(source).x_blocks * 512).deleted[0].byte_offset
    data[offset + 30:offset + 32] = b"\x00\x00"
    dhd = tmp_path / "rest_null.dhd"
    dhd.write_bytes(bytes(data))

    app, window = _open_window(monkeypatch, dhd)
    table = window.partition_table_view
    table.selectRow(table.row_for_deleted_number(3))
    app.processEvents()
    assert not window.disk_view.deleted_ranges
    assert _outlined_bars(window) == []
    _close_window(window)


def test_info_field_shows_the_file_size_also_when_the_area_differs(monkeypatch, real_image, real_set_copy) -> None:
    """Spec 004 FR-006, SC-003 (with Spec 013 and 015): the info field always names the size of the file.

    Checked on a file behind its area (``hinter_dateiende``: „Nicht
    gespeichert“) and on a LUN file that is 40 blocks longer than its area
    („Nicht genutzt“).
    """
    from cmd_partitionscout.disk_view import format_size

    source = real_set_copy("luns_grenze")
    longer = source.with_name("luns_grenze.s01")
    with longer.open("r+b") as handle:
        handle.truncate(longer.stat().st_size + 40 * 512)
    differing = []
    for project_file in (source, real_image("hinter_dateiende").path):
        _app, window = _open_window(monkeypatch, project_file)
        view = window.disk_view
        for index, disk in enumerate(view.disks):
            labels = [label.text() for label in view.rows_layout.itemAt(index).widget().findChildren(QLabel)]
            assert labels[3] == format_size(Path(disk.path).stat().st_size), labels
            if disk.shown_size_bytes != disk.size_bytes or any("gekürzt eingetragen" in t for t in labels):
                differing.append(Path(disk.path).name)
        _close_window(window)
    assert {"luns_grenze.s01", "hinter_dateiende.dhd"} <= set(differing)


# --- Spec 032: menu "Hilfe" ---------------------------------------------------


def test_help_menu_follows_file_menu_with_about_entries_without_shortcuts() -> None:
    # Spec 032 FR-001, FR-010, contracts/about-dialog.md.
    from PySide6.QtGui import QAction

    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    menus = window.menuBar().actions()

    assert [action.text() for action in menus] == ["Datei", "Hilfe"]
    help_actions = menus[1].menu().actions()
    assert help_actions == [window.about_action, window.about_qt_action]
    assert window.about_action.text() == "Über CMD PartitionScout"
    assert window.about_qt_action.text() == "Über Qt"
    assert window.about_action.menuRole() == QAction.MenuRole.AboutRole
    assert window.about_qt_action.menuRole() == QAction.MenuRole.AboutQtRole
    assert window.about_action.shortcut().isEmpty()
    assert window.about_qt_action.shortcut().isEmpty()
    # On macOS all three move into the application menu, "Beenden" once (Spec 042 FR-009).
    assert window.quit_action.menuRole() == QAction.MenuRole.QuitRole
    assert window.quit_action.shortcut().isEmpty()
    # The file menu stays as it was (Spec 018).
    assert [a.text() for a in menus[0].menu().actions() if not a.isSeparator()] == [
        "Öffnen",
        "Schließen",
        "Beenden",
    ]
    window.close()


def test_about_action_opens_a_new_about_dialog_each_time(monkeypatch) -> None:
    # Spec 032 FR-002, FR-006 and edge case "opened several times".
    from cmd_partitionscout.about_dialog import AboutDialog

    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    opened: list[AboutDialog] = []

    def fake_exec(self: AboutDialog) -> int:
        opened.append(self)
        return 0

    monkeypatch.setattr(AboutDialog, "exec", fake_exec)
    window.about_action.trigger()
    window.about_action.trigger()

    assert len(opened) == 2
    assert opened[0] is not opened[1]
    assert all(dialog.parent() is window for dialog in opened)
    assert window.isEnabled()
    window.close()


def test_about_qt_action_shows_the_qt_dialog(monkeypatch) -> None:
    # Spec 032 FR-001a.
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    calls: list[tuple] = []
    monkeypatch.setattr(QMessageBox, "aboutQt", lambda *args: calls.append(args))

    window.about_qt_action.trigger()

    assert calls == [(window, "Über Qt")]
    window.close()


def test_about_dialogs_leave_the_open_file_and_views_unchanged(monkeypatch, real_image) -> None:
    # Spec 032 FR-007, FR-008, SC-004.
    from cmd_partitionscout.about_dialog import AboutDialog

    app = QApplication.instance() or QApplication([])
    image = real_image("luns_grenze")
    window = MainWindow()
    window.show()
    _open_file_via_menu(window, monkeypatch, image.path)
    app.processEvents()
    window.partition_table_view.select_partition_id(2)
    window.top_tabs.setCurrentIndex(1)
    app.processEvents()

    def state() -> tuple:
        manager = window.project_file_manager
        return (
            manager.current_file,
            tuple(manager.current_files),
            window.partition_table_view.selected_partition_id(),
            window.disk_view.selected_key,
            window.top_tabs.currentIndex(),
            window.analysis_log_view.log(),
            window.windowTitle(),
        )

    before = state()
    assert before[2] == 2

    monkeypatch.setattr(AboutDialog, "exec", lambda self: self.done(0) or 0)
    monkeypatch.setattr(QMessageBox, "aboutQt", lambda *args: None)
    window.about_action.trigger()
    window.about_qt_action.trigger()
    app.processEvents()

    assert state() == before
    _close_window(window)


# --- Spec 041: change of the system theme ----------------------------------------

def test_theme_change_keeps_the_open_file_and_reaches_all_views(monkeypatch, tmp_path) -> None:
    from PySide6.QtGui import QColor

    from cmd_partitionscout import main_window
    from cmd_partitionscout.graphic_colors import DARK, LIGHT
    from cmd_partitionscout.item_delegate import is_dark
    from theme_helpers import dark_theme

    app = QApplication.instance() or QApplication([])
    project_file = tmp_path / "a.dhd"
    _write_dhd_with_partitions(project_file, ["SYSTEM", "GAMES"])
    window = MainWindow()
    window.show()
    _open_file_via_menu(window, monkeypatch, project_file)
    app.processEvents()
    log = window.analysis_log_view.log()
    sizes = window.area_splitter.sizes()
    window.disk_view.select_key(window.disk_view.partition_bars[0].segment_keys()[1])
    selected = window.disk_view.selected_key
    analyses = []
    monkeypatch.setattr(main_window, "analyse_disk_set", lambda *args: analyses.append(args))

    def strip_of_free_area() -> QColor:
        legend = window.partition_legend
        rect = dict(legend.entry_rects())["Nicht zugeordnet"]
        return legend.grab().toImage().pixelColor(
            rect.left() + 5, rect.center().y() - legend.SWATCH_SIZE // 2 + 2)

    def assert_theme(colors, dark: bool) -> None:
        app.processEvents()
        view = window.disk_view
        assert is_dark(window.partition_table_view.palette()) == dark
        assert view.grab().toImage().pixelColor(view.width() - 2, view.height() - 2) == QColor(colors.row_background)
        assert strip_of_free_area() == QColor(colors.free_strip)

    assert_theme(LIGHT, False)
    with dark_theme():
        assert_theme(DARK, True)
        assert window.area_splitter.sizes() == sizes
    assert_theme(LIGHT, False)
    assert log is not None and window.analysis_log_view.log() is log
    assert window.disk_view.selected_key == selected is not None
    assert window.area_splitter.sizes() == sizes
    assert analyses == []
    window.close()
