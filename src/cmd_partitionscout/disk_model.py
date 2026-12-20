from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Iterable


@dataclass
class DiskPlaceholder:
    relative_width: float = 0.0
    pixel_width: int = 0


@dataclass
class CmdHdMarker:
    """Display state of the red CMD-HD line inside the disk placeholder.

    ``relative_position`` comes from the search result and stays unchanged;
    ``pixel_x`` is recalculated from the current placeholder width.
    """

    relative_position: float | None = None
    pixel_x: int | None = None
    visible: bool = False
    color: str = "red"


@dataclass
class VirtualDisk:
    disk_number: int
    path: str
    size_bytes: int
    placeholder: DiskPlaceholder = field(default_factory=DiskPlaceholder)
    cmd_hd_result: object | None = None
    partition_table_result: object | None = None
    cmd_hd_marker: CmdHdMarker = field(default_factory=CmdHdMarker)
    # Spec 012: SCSI address, file name, missing file, length shown in the
    # bar (file plus areas that are not present), notes and ready segments.
    scsi_id: int = 0
    lun: int = 0
    file_name: str = ""
    missing: bool = False
    display_size_bytes: int | None = None
    notes: tuple = ()
    segments: tuple | None = None

    @property
    def shown_size_bytes(self) -> int:
        """Length of the bar: the file plus areas shown as not present."""
        if self.display_size_bytes is None:
            return self.size_bytes
        return self.display_size_bytes

    def __post_init__(self) -> None:
        self.cmd_hd_marker.relative_position = getattr(
            self.cmd_hd_result, "relative_position", None
        )


class DiskList:
    def __init__(self) -> None:
        self.disks: list[VirtualDisk] = []

    @property
    def maximum_size_bytes(self) -> int:
        if not self.disks:
            return 0
        return max(disk.shown_size_bytes for disk in self.disks)

    def replace_all(self, disks: Iterable[VirtualDisk]) -> None:
        self.disks = list(disks)
        self._renumber()

    def add(self, disk: VirtualDisk) -> None:
        self.disks.append(disk)
        self._renumber()

    def remove(self, disk: VirtualDisk) -> None:
        """Remove exactly this disk object (by identity) and renumber the rest."""
        for index, current in enumerate(self.disks):
            if current is disk:
                del self.disks[index]
                self._renumber()
                return
        raise ValueError("disk is not in the list")

    def _renumber(self) -> None:
        for index, disk in enumerate(self.disks):
            disk.disk_number = index

    def clear(self) -> None:
        self.disks.clear()
