"""Imported libraries and architecture of Windows files (Spec 040, research R5, FR-003).

The counterpart of tools/release/elf.py. ``pefile`` comes with PyInstaller on
Windows only, so it is imported when it is needed.
"""

from __future__ import annotations

import struct
from pathlib import Path

# Machine types of the PE header, named like notes.Target.arch.
MACHINES = {0x8664: "x64", 0xAA64: "arm64"}
PE_OFFSET = 0x3C            # where the DOS header keeps the position of the PE header


def needed(path: Path) -> list[str]:
    """Names of the imported DLLs, including those loaded on first use (delay load)."""
    import pefile

    names = ("IMAGE_DIRECTORY_ENTRY_IMPORT", "IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT")
    with pefile.PE(str(path), fast_load=True) as image:
        image.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY[name] for name in names])
        return [entry.dll.decode("ascii", "replace")
                for table in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT")
                for entry in getattr(image, table, [])]


def architecture(path: Path) -> str:
    """``x64`` or ``arm64`` from the file header; any other machine type as a hex number."""
    with path.open("rb") as file:
        dos_header = file.read(0x40)
        if len(dos_header) == 0x40 and dos_header[:2] == b"MZ":
            file.seek(struct.unpack_from("<I", dos_header, PE_OFFSET)[0])
            header = file.read(6)
            if len(header) == 6 and header[:4] == b"PE\0\0":
                machine = struct.unpack_from("<H", header, 4)[0]
                return MACHINES.get(machine, hex(machine))
    raise ValueError(f"{path.name} ist kein Windows-Programm.")
