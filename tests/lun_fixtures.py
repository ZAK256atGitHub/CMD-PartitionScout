"""Small synthetic CMD HD images with LUN files (Spec 012).

The CMD HD starts at X = 0: configuration block at $400, drive map at $500,
signature at $5F0 and a one-sector partition table at CMD sector 8 ($800).
"""

from __future__ import annotations

from pathlib import Path
from collections.abc import Sequence

CMD_HD_SIGNATURE = bytes.fromhex("43 4D 44 20 48 44 20 20 8D 03 88 8E 02 88 EA 60")
TABLE_SECTOR = 8
BLOCK = 512


def partition_entry(partition_type: int, name: str, start: int, size: int) -> bytes:
    raw = bytearray(32)
    raw[2] = partition_type
    name_bytes = bytearray(name.encode("latin-1")[:16])
    name_bytes.extend(b"\xa0" * (16 - len(name_bytes)))
    raw[5:21] = name_bytes
    raw[21:24] = start.to_bytes(3, "big")
    raw[30:32] = size.to_bytes(2, "big")
    return bytes(raw)


def build_dhd(
    path: Path,
    blocks: int,
    partitions: Sequence[tuple[int, str, int, int]] = (),
    drive_map: Sequence[tuple[int, int, int]] | None = None,
    signature: bool = True,
    table_end: int = 0,
    end_marker: bool = True,
    config: dict[int, bytes] | None = None,
    raw_slots: Sequence[tuple[int, int]] | None = None,
) -> Path:
    """Write a DHD image; ``partitions`` are (type, name, start, size) in
    slot order starting with the system partition, ``drive_map`` holds
    (ID, LUN, start block) entries, ``None`` leaves every slot empty.

    Spec 013: the ``$FF`` slot behind the entries carries ``table_end`` as
    its start; ``end_marker=False`` fills slots 0-55 with invalid IDs
    ($70, ID 7) instead of ``$FF``.

    Spec 024: unused slots hold $FF in all four bytes, like HD-DOS.

    Spec 014: ``raw_slots`` writes (raw byte, start) into slots 0..n-1
    without an automatic end marker (other slots stay $70) and replaces
    ``drive_map``/``end_marker``; ``config`` overwrites bytes at offsets
    $400-$5FF after everything else."""
    data = bytearray(blocks * BLOCK)
    if signature:
        data[0x5F0:0x600] = CMD_HD_SIGNATURE
        data[0x5E6:0x5E8] = TABLE_SECTOR.to_bytes(2, "big")
        table = bytearray(256)
        table[0], table[1] = 0x00, 0xFF
        for slot, entry in enumerate(partitions[:8]):
            raw = bytearray(partition_entry(*entry))
            if slot == 0:
                raw[0:2] = table[0:2]
            table[slot * 32:slot * 32 + 32] = raw
        data[TABLE_SECTOR * 256:TABLE_SECTOR * 256 + 256] = table
        # Unused slots: ID/LUN and start block $FF, as HD-DOS writes them (Spec 024, compared with luns_grenze)
        data[0x500:0x5E0] = b"\xff" * 0xE0
        if not end_marker:
            data[0x500:0x538] = b"\x70" * 0x38
        if raw_slots is not None:
            data[0x500:0x538] = b"\x70" * 0x38
            for slot, (value, start) in enumerate(raw_slots):
                _write_slot(data, slot, value, start)
        else:
            entries = list(drive_map or ())
            for slot, (scsi_id, lun, start) in enumerate(entries):
                _write_slot(data, slot, (scsi_id << 4) | lun, start)
            if end_marker and len(entries) < 0x38:
                _write_slot(data, len(entries), 0xFF, table_end)
    for offset, value in (config or {}).items():
        data[offset:offset + len(value)] = value
    path.write_bytes(data)
    return path


def _write_slot(data: bytearray, slot: int, value: int, start: int) -> None:
    data[0x500 + slot] = value
    data[0x538 + slot] = (start >> 16) & 0xFF
    data[0x570 + slot] = (start >> 8) & 0xFF
    data[0x5A8 + slot] = start & 0xFF


def write_lun(dhd: Path, scsi_id: int, lun: int, size_bytes: int, letter: str = "s") -> Path:
    path = dhd.with_name(f"{dhd.stem}.{letter}{scsi_id}{lun}")
    path.write_bytes(bytes(size_bytes))
    return path


def system(blocks: int = 144) -> tuple[int, str, int, int]:
    return (0xFF, "SYSTEM", 0, blocks)
