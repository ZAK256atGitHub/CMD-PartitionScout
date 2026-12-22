from itertools import pairwise
from cmd_partitionscout.disk_layout import (
    calculate_marker_pixel,
    calculate_relative_width,
    calculate_pixel_width,
    format_size,
)
from cmd_partitionscout.disk_model import DiskList, VirtualDisk


def test_format_size_supports_friendly_units() -> None:
    assert format_size(512) == "512 Byte"
    assert format_size(1024) == "1 KB"
    assert format_size(1024 * 1024) == "1 MB"
    assert format_size(1024 * 1024 * 1024) == "1 GB"
    assert format_size(1024 ** 4) == "1 TB"


def test_relative_width_is_based_on_largest_disk() -> None:
    assert calculate_relative_width(1024 * 1024 * 1024, 2 * 1024 * 1024 * 1024) == 0.5
    assert calculate_relative_width(2 * 1024 * 1024 * 1024, 2 * 1024 * 1024 * 1024) == 1.0


def test_identical_sizes_receive_identical_widths() -> None:
    assert calculate_relative_width(1000, 1000) == 1.0
    assert calculate_relative_width(1000, 1000) == calculate_relative_width(1000, 1000)


def test_zero_and_very_small_sizes_do_not_break_layout() -> None:
    assert calculate_relative_width(0, 1000) == 0.0
    assert calculate_pixel_width(100, 1000, 20) >= 20


def test_marker_position_is_proportional_and_bounded() -> None:
    assert calculate_marker_pixel(0.25, 100) == 25
    assert calculate_marker_pixel(0.50, 100) == 50
    assert calculate_marker_pixel(None, 100) is None
    assert calculate_marker_pixel(2.0, 100) == 100


def test_disk_list_supports_multiple_disks_and_numbering() -> None:
    disk_list = DiskList()
    disk_list.replace_all([
        VirtualDisk(disk_number=0, path="/tmp/a.dhd", size_bytes=1000),
        VirtualDisk(disk_number=1, path="/tmp/b.dhd", size_bytes=2000),
    ])

    assert [disk.disk_number for disk in disk_list.disks] == [0, 1]
    assert disk_list.maximum_size_bytes == 2000


def test_pixel_width_never_exceeds_available_width() -> None:
    assert calculate_pixel_width(50, 100, 100, minimum_width=20) == 50
    assert calculate_pixel_width(10, 100, 100, minimum_width=20) == 10


def test_disk_list_add_appends_in_order_with_numbers() -> None:
    disk_list = DiskList()
    first = VirtualDisk(disk_number=9, path="/tmp/a.dhd", size_bytes=1000)
    second = VirtualDisk(disk_number=9, path="/tmp/b.dhd", size_bytes=2000)

    disk_list.add(first)
    disk_list.add(second)

    assert disk_list.disks == [first, second]
    assert [disk.disk_number for disk in disk_list.disks] == [0, 1]


def test_disk_list_remove_drops_exactly_one_disk_and_renumbers() -> None:
    disk_list = DiskList()
    disks = [
        VirtualDisk(disk_number=0, path="/tmp/a.dhd", size_bytes=1000),
        VirtualDisk(disk_number=1, path="/tmp/same.dhd", size_bytes=2000),
        VirtualDisk(disk_number=2, path="/tmp/same.dhd", size_bytes=2000),
    ]
    disk_list.replace_all(disks)

    disk_list.remove(disks[1])

    assert disk_list.disks == [disks[0], disks[2]]
    assert disk_list.disks[1] is disks[2]
    assert [disk.disk_number for disk in disk_list.disks] == [0, 1]
    assert disk_list.maximum_size_bytes == 2000


def test_disk_list_can_be_cleared() -> None:
    disk_list = DiskList()
    disk_list.replace_all([
        VirtualDisk(disk_number=0, path="/tmp/a.dhd", size_bytes=1000),
    ])

    disk_list.clear()

    assert disk_list.disks == []


# --- Spec 012: several disks ---------------------------------------------------

def test_shown_size_drives_the_maximum() -> None:
    disks = DiskList()
    disks.replace_all([
        VirtualDisk(disk_number=0, path="a.dhd", size_bytes=1000),
        VirtualDisk(disk_number=1, path="a.s01", size_bytes=0, missing=True, display_size_bytes=5000),
    ])
    assert disks.maximum_size_bytes == 5000


def test_rows_show_address_name_notes_and_scroll() -> None:
    from PySide6.QtWidgets import QApplication, QLabel, QScrollArea

    from cmd_partitionscout.disk_set import DiskNote
    from cmd_partitionscout.disk_view import DiskView

    app = QApplication.instance() or QApplication([])
    view = DiskView()
    view.resize(800, 300)
    note = DiskNote("not_in_map", "nicht in Laufwerkstabelle", "Ausführlicher Hinweis")
    disks = [
        VirtualDisk(disk_number=0, path="/x/d.dhd", size_bytes=1024 * 1024, file_name="d.dhd"),
    ] + [
        VirtualDisk(
            disk_number=index, path=f"/x/d.s0{index}", size_bytes=512 * 1024,
            scsi_id=0, lun=index, file_name=f"d.s0{index}", notes=(note,) if index == 7 else (),
        )
        for index in range(1, 8)
    ]
    view.set_disks(disks)
    view.show()
    app.processEvents()

    assert isinstance(view.scroll_area, QScrollArea)
    assert view.scroll_area.verticalScrollBar().maximum() > 0
    last_row = view.rows_layout.itemAt(7).widget()
    texts = [label.text() for label in last_row.findChildren(QLabel)]
    assert texts == ["Datenträger 7", "ID 0 · LUN 7", "d.s07", "512 KB", "⚠ nicht in Laufwerkstabelle"]
    information = last_row.findChildren(QLabel)[0].parentWidget()
    assert information.toolTip() == "Ausführlicher Hinweis"
    # Half the size of the largest disk gives half the bar.
    first_bar = view.rows_layout.itemAt(0).widget().placeholder.width()
    assert abs(last_row.placeholder.width() - first_bar / 2) <= 1

    # Rows keep their full height and never overlap inside the scroll area.
    rows = [view.rows_layout.itemAt(index).widget() for index in range(8)]
    for upper, lower in pairwise(rows):
        assert lower.y() >= upper.y() + upper.height()
    assert last_row.height() >= last_row.layout().sizeHint().height()

    view.scroll_area.verticalScrollBar().setValue(0)
    view.close()


def test_missing_disk_without_size_has_no_bar() -> None:
    from PySide6.QtWidgets import QApplication, QLabel

    from cmd_partitionscout.disk_view import DiskView

    app = QApplication.instance() or QApplication([])
    view = DiskView()
    view.resize(800, 400)
    view.set_disks([
        VirtualDisk(disk_number=0, path="/x/d.dhd", size_bytes=1024),
        VirtualDisk(disk_number=1, path="/x/d.s01", size_bytes=0, lun=1, file_name="d.s01",
                    missing=True, display_size_bytes=0),
    ])
    view.show()
    app.processEvents()

    row = view.rows_layout.itemAt(1).widget()
    assert [label.text() for label in row.findChildren(QLabel)] == ["Datenträger 1", "ID 0 · LUN 1", "d.s01"]
    assert not row.placeholder.isVisible()
    view.close()


def _marking_view():
    from PySide6.QtWidgets import QApplication

    from cmd_partitionscout.disk_view import DiskView

    app = QApplication.instance() or QApplication([])
    view = DiskView()
    view.resize(800, 300)
    view.set_disks([
        VirtualDisk(disk_number=index, path=f"/x/d.s0{index}", size_bytes=512 * 1024,
                    lun=index, file_name=f"d.s0{index}")
        for index in range(8)
    ])
    view.show()
    app.processEvents()
    return app, view


def _marked_rows(view) -> list[int]:
    rows = [view.rows_layout.itemAt(index).widget() for index in range(view.disk_count)]
    return [index for index, row in enumerate(rows) if row.information.marked]


def test_mark_disk_frames_one_row_and_scrolls() -> None:
    """Spec 014 FR-019: marking is independent of the partition selection."""
    app, view = _marking_view()
    view.mark_disk(7)
    app.processEvents()
    assert view.marked_disk_index == 7
    assert _marked_rows(view) == [7]
    assert view.scroll_area.verticalScrollBar().value() > 0
    assert "border" in view.rows_layout.itemAt(7).widget().information.styleSheet()

    view.select_key(None)
    assert view.marked_disk_index == 7

    view.mark_disk(2)
    assert _marked_rows(view) == [2]
    view.mark_disk(99)
    assert view.marked_disk_index is None and _marked_rows(view) == []
    view.mark_disk(3)
    view.mark_disk(None)
    assert _marked_rows(view) == []
    view.close()


def test_click_on_information_box_marks_and_emits() -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QLabel

    app, view = _marking_view()
    received = []
    view.disk_clicked.connect(received.append)
    row = view.rows_layout.itemAt(1).widget()
    QTest.mouseClick(row.information, Qt.MouseButton.LeftButton)
    # A click on a label inside the box counts as well.
    label = view.rows_layout.itemAt(0).widget().information.findChildren(QLabel)[0]
    QTest.mouseClick(label, Qt.MouseButton.LeftButton)
    QTest.mouseClick(row.information, Qt.MouseButton.RightButton)
    assert received == [1, 0]
    assert view.marked_disk_index == 0 and _marked_rows(view) == [0]
    view.close()


def test_set_disks_clears_the_marking() -> None:
    app, view = _marking_view()
    view.mark_disk(4)
    view.set_disks(view.disks)
    assert view.marked_disk_index is None and _marked_rows(view) == []
    view.clear()
    assert view.marked_disk_index is None
    view.close()


def test_neutral_notes_have_no_warning_sign_and_grey_text() -> None:
    """Spec 015 FR-004: neutral notes without "⚠", warnings unchanged."""
    from PySide6.QtWidgets import QApplication, QLabel

    from cmd_partitionscout.disk_set import SHORTENED, DiskNote
    from cmd_partitionscout.disk_view import NEUTRAL_NOTE_COLOR, WARNING_NOTE_COLOR, DiskView

    app = QApplication.instance() or QApplication([])
    view = DiskView()
    view.resize(800, 300)
    neutral = DiskNote(SHORTENED, "gekürzt eingetragen (40 Blöcke ungenutzt)", "Detail neutral", warning=False)
    warning = DiskNote("file_missing", "Datei fehlt", "Detail Warnung")
    view.set_disks([
        VirtualDisk(disk_number=0, path="/x/d.dhd", size_bytes=1024, file_name="d.dhd", notes=(neutral, warning)),
    ])
    view.show()
    app.processEvents()

    labels = view.rows_layout.itemAt(0).widget().findChildren(QLabel)
    by_text = {label.text(): label for label in labels}
    assert "gekürzt eingetragen (40 Blöcke ungenutzt)" in by_text
    assert "⚠ Datei fehlt" in by_text
    assert NEUTRAL_NOTE_COLOR in by_text["gekürzt eingetragen (40 Blöcke ungenutzt)"].styleSheet()
    assert WARNING_NOTE_COLOR in by_text["⚠ Datei fehlt"].styleSheet()
    information = labels[0].parentWidget()
    assert information.toolTip() == "Detail neutral\nDetail Warnung"
    view.close()


# --- Spec 020: rows in the style of a disk management console ------------------

def test_rows_are_white_adjacent_and_separated_by_a_line() -> None:
    from PySide6.QtGui import QColor, QPalette

    from cmd_partitionscout.disk_view import ROW_SEPARATOR_COLOR

    app, view = _marking_view()
    rows = [view.rows_layout.itemAt(index).widget() for index in range(3)]

    assert view.rows_layout.spacing() == 0
    palette = view.rows_container.palette()
    assert palette.color(QPalette.ColorRole.Window) == QColor("#ffffff")
    assert palette.color(QPalette.ColorRole.WindowText) == QColor("#000000")
    assert view.rows_container.autoFillBackground()
    for upper, lower in pairwise(rows):
        assert lower.y() == upper.y() + upper.height()

    image = rows[0].grab().toImage()
    bottom = rows[0].height() - 1
    assert image.pixelColor(rows[0].width() // 2, bottom) == QColor(ROW_SEPARATOR_COLOR)
    # Behind the bar (right of the placeholder) the row is white.
    bar_right = rows[0].graphic_area.x() + rows[0].placeholder.width() + 2
    if bar_right < rows[0].width() - 8:
        assert image.pixelColor(bar_right, rows[0].height() // 2) == QColor("#ffffff")
    view.close()


def test_rows_stay_light_with_a_dark_system_palette() -> None:
    from PySide6.QtGui import QColor, QPalette
    from PySide6.QtWidgets import QApplication, QLabel

    from cmd_partitionscout.disk_view import DiskView

    _app = QApplication.instance() or QApplication([])
    original = QApplication.palette()
    dark = QPalette(original)
    dark.setColor(QPalette.ColorRole.Window, QColor("#202020"))
    dark.setColor(QPalette.ColorRole.WindowText, QColor("#f0f0f0"))
    QApplication.setPalette(dark)
    try:
        view = DiskView()
        view.set_disks([VirtualDisk(disk_number=0, path="/x/d.dhd", size_bytes=1024)])
        palette = view.rows_container.palette()
        assert palette.color(QPalette.ColorRole.Window) == QColor("#ffffff")
        assert palette.color(QPalette.ColorRole.WindowText) == QColor("#000000")
        # Spec 040 (T033): the text of the information panel is dark as drawn,
        # not only in the palette of the container.
        view.resize(800, 200)
        view.show()
        _app.processEvents()
        information = view.rows_layout.itemAt(0).widget().information
        labels = [label for label in information.findChildren(QLabel) if label.text()]
        assert len(labels) == 4
        # Grab the panel: a grab of a label alone has the dark window behind it.
        image = information.grab().toImage()
        for label in labels:
            area = label.geometry()
            values = [image.pixelColor(x, y).lightness()
                      for x in range(area.left(), min(area.right(), image.width()))
                      for y in range(area.top(), area.bottom())]
            assert max(values) > 200 and min(values) < 80, label.text()
        view.close()
    finally:
        QApplication.setPalette(original)


def test_information_panel_is_grey_with_a_drive_icon_before_the_title() -> None:
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QLabel

    from cmd_partitionscout.disk_view import INFORMATION_BACKGROUND, DriveIconWidget

    app, view = _marking_view()
    row = view.rows_layout.itemAt(0).widget()
    information = row.information
    title = information.findChildren(QLabel)[0]

    assert title.text() == "Datenträger 0"
    assert isinstance(row.icon, DriveIconWidget)
    assert row.icon.parentWidget() is information
    assert row.icon.isVisible()
    assert row.icon.geometry().right() < title.geometry().left()
    assert abs(row.icon.geometry().center().y() - title.geometry().center().y()) <= 3
    assert INFORMATION_BACKGROUND in information.styleSheet()
    assert "border" not in information.styleSheet()
    image = information.grab().toImage()
    assert image.pixelColor(information.width() - 3, information.height() - 3) == QColor(INFORMATION_BACKGROUND)
    # The panel fills the row height on the left.
    assert information.x() == 0
    assert information.height() == row.height() - 1

    view.mark_disk(0)
    assert INFORMATION_BACKGROUND in information.styleSheet()
    assert "border: 2px solid palette(highlight)" in information.styleSheet()
    view.close()


def test_placeholder_is_white_with_blocks_and_grey_without() -> None:
    from PySide6.QtWidgets import QApplication

    from cmd_partitionscout.disk_view import (
        EMPTY_PLACEHOLDER_STYLE,
        FILLED_PLACEHOLDER_STYLE,
        DiskPlaceholderWidget,
    )
    from cmd_partitionscout.partition_layout import DiskSegment

    QApplication.instance() or QApplication([])
    empty = DiskPlaceholderWidget(None)
    filled = DiskPlaceholderWidget(None, segments=(DiskSegment("free", 0, 10),), total_blocks=10)

    assert empty.styleSheet() == EMPTY_PLACEHOLDER_STYLE
    assert filled.styleSheet() == FILLED_PLACEHOLDER_STYLE
    empty.close()
    filled.close()


# --- Spec 029: outline of a remnant --------------------------------------------

def _view_with_partitions():
    from PySide6.QtWidgets import QApplication

    from cmd_partitionscout.disk_view import DiskView
    from cmd_partitionscout.partition_layout import build_segments
    from test_partition_layout import make_partition

    app = QApplication.instance() or QApplication([])
    view = DiskView()
    view.resize(800, 300)
    disks = []
    for index in range(2):
        segments = build_segments([make_partition(index + 1, index + 1, 0, 100)], 300 * 512)
        disks.append(VirtualDisk(disk_number=index, path=f"/x/d.s0{index}", size_bytes=300 * 512,
                                 lun=index, file_name=f"d.s0{index}", segments=segments))
    view.set_disks(disks)
    view.show()
    app.processEvents()
    return app, view


def test_show_deleted_ranges_reaches_the_bars() -> None:
    """T023: ranges per disk, other bars without a range."""
    _app, view = _view_with_partitions()
    view.show_deleted_ranges({1: (50, 150)})
    assert view.deleted_ranges == {1: (50, 150)}
    assert [bar.deleted_range for bar in view.partition_bars] == [None, (50, 150)]
    view.show_deleted_ranges(None)
    assert view.deleted_ranges is None
    assert [bar.deleted_range for bar in view.partition_bars] == [None, None]


def test_selection_clearing_and_rebuild_remove_the_ranges() -> None:
    """T023: selecting a segment, clearing and rebuilding remove the outline."""
    _app, view = _view_with_partitions()
    key = view.partition_bars[0].segments[0].key

    view.show_deleted_ranges({0: (0, 10)})
    view.select_key(None)
    assert view.deleted_ranges == {0: (0, 10)}  # nothing selected → nothing to change
    view.select_key(key)
    assert view.deleted_ranges is None and view.partition_bars[0].deleted_range is None

    view.show_deleted_ranges({0: (0, 10)})
    view.clear_selection()
    assert view.deleted_ranges is None

    view.show_deleted_ranges({0: (0, 10)})
    view.set_disks(view.disks)
    assert view.deleted_ranges is None
    assert all(bar.deleted_range is None for bar in view.partition_bars)
