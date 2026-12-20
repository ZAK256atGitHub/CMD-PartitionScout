from pathlib import Path

from cmd_partitionscout.dhd_analysis import CMD_HD_SIGNATURE, find_cmd_hd_signature


def create_file_with_signature(tmp_path: Path, x_blocks: int) -> Path:
    file_path = tmp_path / f"cmd-hd-{x_blocks}.dhd"
    candidate_offset = x_blocks * 512 + 0x500 + 0xF0
    size = max(candidate_offset + len(CMD_HD_SIGNATURE) + 512, 128 * 512 * 3)
    data = bytearray(size)
    data[candidate_offset:candidate_offset + len(CMD_HD_SIGNATURE)] = CMD_HD_SIGNATURE
    file_path.write_bytes(data)
    return file_path


def test_signature_at_first_rom_candidate(tmp_path: Path) -> None:
    file_path = create_file_with_signature(tmp_path, 0)

    result = find_cmd_hd_signature(file_path)

    assert result.signature_offset_bytes == 0x5F0
    assert result.relative_position == 0x5F0 / file_path.stat().st_size


def test_signature_after_multiple_128_block_steps(tmp_path: Path) -> None:
    file_path = create_file_with_signature(tmp_path, 256)

    result = find_cmd_hd_signature(file_path)

    expected_offset = 256 * 512 + 0x500 + 0xF0
    assert result.signature_offset_bytes == expected_offset


def test_no_signature_returns_no_match(tmp_path: Path) -> None:
    file_path = tmp_path / "no-signature.dhd"
    file_path.write_bytes(bytearray(128 * 512 * 3))

    result = find_cmd_hd_signature(file_path)

    assert result.signature_offset_bytes is None
    assert result.relative_position is None


def test_partial_signature_at_end_is_not_a_match(tmp_path: Path) -> None:
    file_path = tmp_path / "partial.dhd"
    data = bytearray(0x600)
    data[-8:] = CMD_HD_SIGNATURE[:8]
    file_path.write_bytes(data)

    result = find_cmd_hd_signature(file_path)

    assert result.signature_offset_bytes is None


def test_too_small_file_returns_no_match(tmp_path: Path) -> None:
    file_path = tmp_path / "small.dhd"
    file_path.write_bytes(b"1234")

    result = find_cmd_hd_signature(file_path)

    assert result.signature_offset_bytes is None


# --- Spec 017: signature_candidates ----------------------------------------

from cmd_partitionscout.dhd_analysis import signature_candidates


def test_signature_candidates_cover_every_fitting_position() -> None:
    """Spec 026 (research D4): the search always runs to the end of the file."""
    size = 128 * 512 * 2 + 0x600
    assert signature_candidates(size) == (0, 128, 256)
    assert signature_candidates(128 * 512 * 2 + 0x5FF) == (0, 128)
    assert signature_candidates(0) == ()


# --- Spec 026: further signatures --------------------------------------------

def write_signatures(path: Path, size: int, *x_values: int) -> Path:
    data = bytearray(size)
    for x_blocks in x_values:
        offset = x_blocks * 512 + 0x5F0
        data[offset:offset + len(CMD_HD_SIGNATURE)] = CMD_HD_SIGNATURE
    path.write_bytes(data)
    return path


def test_first_signature_is_chosen_and_further_ones_are_listed(tmp_path: Path) -> None:
    path = write_signatures(tmp_path / "zwei.dhd", 8192 * 512, 384, 4096, 8064)

    result = find_cmd_hd_signature(path)

    assert result.x_blocks == 384
    assert result.signature_offset_bytes == 384 * 512 + 0x5F0
    assert result.further_x_blocks == (4096, 8064)


def test_single_signature_has_no_further_ones(tmp_path: Path) -> None:
    path = write_signatures(tmp_path / "eins.dhd", 8192 * 512, 384)

    assert find_cmd_hd_signature(path).further_x_blocks == ()


def test_signature_at_the_last_position_is_found(tmp_path: Path) -> None:
    size = 8192 * 512
    last = signature_candidates(size)[-1]
    path = write_signatures(tmp_path / "ende.dhd", size, 0, last)

    assert find_cmd_hd_signature(path).further_x_blocks == (last,)


def test_no_signature_or_missing_file_has_no_further_ones(tmp_path: Path) -> None:
    empty = write_signatures(tmp_path / "leer.dhd", 1024 * 512)

    assert find_cmd_hd_signature(empty).further_x_blocks == ()
    assert find_cmd_hd_signature(tmp_path / "fehlt.dhd").further_x_blocks == ()
