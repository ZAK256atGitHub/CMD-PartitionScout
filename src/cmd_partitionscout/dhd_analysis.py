"""Search for the CMD HD signature in a DHD file.

Spec 017: The analysis log (``analysis_log.py``) describes this evaluation
step by step. Any change here must be reflected there (see CLAUDE.md).
"""

from __future__ import annotations

import mmap
from dataclasses import dataclass
from pathlib import Path


CMD_HD_SIGNATURE = bytes.fromhex("43 4D 44 20 48 44 20 20 8D 03 88 8E 02 88 EA 60")
BLOCK_SIZE = 512
CMD_HD_X_INCREMENT = 128
CONFIGURATION_BLOCK_OFFSET = 0xF0


@dataclass(frozen=True)
class CmdHdSearchResult:
    x_blocks: int | None
    candidate_lba: int | None
    signature_offset_bytes: int | None
    relative_position: float | None
    # Spec 026: further signatures behind the chosen one, ascending. HD-DOS
    # boots from the first (lowest) signature and ignores these (research R4).
    further_x_blocks: tuple[int, ...] = ()


def signature_candidates(file_size: int) -> tuple[int, ...]:
    """X values in search order (Spec 017, research R4; Spec 026, research D4).

    X runs in steps of 128 blocks while the signature at X*$200 + $5F0 still
    fits into the file. The search always covers all of them, also behind a
    hit, to find further signatures.
    """
    candidates: list[int] = []
    x_blocks = 0
    while x_blocks * BLOCK_SIZE + 0x500 + CONFIGURATION_BLOCK_OFFSET + len(CMD_HD_SIGNATURE) <= file_size:
        candidates.append(x_blocks)
        x_blocks += CMD_HD_X_INCREMENT
    return tuple(candidates)


def find_cmd_hd_signature(path: str | Path) -> CmdHdSearchResult:
    """Choose the first signature, like the boot ROM, and list all further ones."""
    file_path = Path(path)
    none = CmdHdSearchResult(None, None, None, None)

    try:
        file_size = file_path.stat().st_size
        if file_size <= 0:
            return none

        # Spec 026: every position is checked; mmap avoids a seek/read per
        # position (research D4).
        length = len(CMD_HD_SIGNATURE)
        with file_path.open("rb") as disk_file, mmap.mmap(disk_file.fileno(), 0, access=mmap.ACCESS_READ) as view:
            found = [
                x_blocks for x_blocks in signature_candidates(file_size)
                if view[(start := x_blocks * BLOCK_SIZE + 0x500 + CONFIGURATION_BLOCK_OFFSET):start + length]
                == CMD_HD_SIGNATURE
            ]
        if not found:
            return none
        x_blocks = found[0]
        signature_offset = x_blocks * BLOCK_SIZE + 0x500 + CONFIGURATION_BLOCK_OFFSET
        return CmdHdSearchResult(
            x_blocks=x_blocks,
            candidate_lba=x_blocks + 2,
            signature_offset_bytes=signature_offset,
            relative_position=signature_offset / file_size,
            further_x_blocks=tuple(found[1:]),
        )
    except (OSError, ValueError):
        return none
