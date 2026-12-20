"""Scrubbing of DHD images (Spec 021: FR-022, FR-023, FR-026, FR-027, FR-027a)."""

from __future__ import annotations

from pathlib import Path

import pytest

from lun_fixtures import build_dhd, system, write_lun
from tools.vice_testdata.evaluate import evaluate
from tools.vice_testdata.scrub import (
    KeptRange,
    ScrubError,
    ZeroRange,
    keep_list,
    scrub_community,
    scrub_generated,
    zero_except,
)

SYSTEM_BLOCKS = 144
USER_START = SYSTEM_BLOCKS
USER_BLOCKS = 64


def _generated_image(path: Path) -> Path:
    """Synthetic image like a VICE build: filled system area, one user partition."""
    build_dhd(
        path,
        blocks=SYSTEM_BLOCKS + USER_BLOCKS,
        partitions=[system(SYSTEM_BLOCKS), (0x01, "WORK", USER_START, USER_BLOCKS)],
        drive_map=[(0, 0, 0)],
        table_end=SYSTEM_BLOCKS + USER_BLOCKS,
    )
    data = bytearray(path.read_bytes())
    data[0:0x400] = b"\xaa" * 0x400                      # "Boot-Bereich"
    data[0x600:0x800] = b"\xab" * 0x200                  # before the partition table
    data[0x900:SYSTEM_BLOCKS * 512] = b"\xac" * (SYSTEM_BLOCKS * 512 - 0x900)  # "HD-DOS"
    data[USER_START * 512:] = b"\x55" * (USER_BLOCKS * 512)
    path.write_bytes(data)
    return path


# --- allow list (T006) -------------------------------------------------------

def test_keep_list_of_synthetic_image_at_x0(tmp_path: Path) -> None:
    image = _generated_image(tmp_path / "gen.dhd")
    kept = keep_list(evaluate(image), "gen.dhd")
    assert kept == (
        KeptRange("gen.dhd", 0x400, 0x600, "Konfigurationsblock"),
        KeptRange("gen.dhd", 0x800, 0x900, "Partitionstabelle Sektor 8"),
    )


def test_keep_list_of_real_image_at_x384(real_image) -> None:
    kept = keep_list(evaluate(real_image("viele_luns").path), "viele_luns.dhd")
    base = 384 * 512
    assert kept[0] == KeptRange("viele_luns.dhd", base + 0x400, base + 0x600, "Konfigurationsblock")
    # 32 chained table sectors are merged into one range.
    assert len(kept) == 2
    assert kept[1].end - kept[1].start == 32 * 256
    assert kept[1].what.startswith("Partitionstabelle Sektoren ")


def test_keep_list_without_signature_fails(tmp_path: Path) -> None:
    image = build_dhd(tmp_path / "plain.dhd", blocks=16, signature=False)
    with pytest.raises(ScrubError):
        keep_list(evaluate(image))


def test_zero_except_returns_exclusive_ranges() -> None:
    data = bytearray(b"\xff" * 32)
    keep = [KeptRange("f", 4, 8, "a"), KeptRange("f", 8, 10, "b"), KeptRange("f", 20, 24, "c")]
    zeros = zero_except(data, 0, 28, keep, "f")
    assert zeros == (ZeroRange("f", 0, 4), ZeroRange("f", 10, 20), ZeroRange("f", 24, 28))
    assert data == bytearray(4) + b"\xff" * 6 + bytearray(10) + b"\xff" * 4 + bytearray(4) + b"\xff" * 4


# --- generated images (T010) ------------------------------------------------

def test_scrub_generated_zeros_system_area_except_structures(tmp_path: Path) -> None:
    (tmp_path / "raw").mkdir()
    raw = _generated_image(tmp_path / "raw" / "gen.dhd")
    dest = tmp_path / "out" / "gen.dhd"
    result = scrub_generated(raw, dest)

    data = dest.read_bytes()
    original = raw.read_bytes()
    system_end = SYSTEM_BLOCKS * 512
    for zero in result.zero_ranges:
        assert not data[zero.start:zero.end].strip(b"\0")
    assert [(z.start, z.end) for z in result.zero_ranges] == [(0, 0x400), (0x600, 0x800), (0x900, system_end)]
    assert data[0x400:0x600] == original[0x400:0x600]
    assert data[0x800:0x900] == original[0x800:0x900]
    assert data[system_end:] == original[system_end:]  # user partition untouched
    assert evaluate(raw) == evaluate(dest)
    assert result.sha256_before["gen.dhd"] != result.sha256_after["gen.dhd"]


def test_scrub_generated_twice_is_identical(tmp_path: Path) -> None:
    (tmp_path / "raw").mkdir()
    raw = _generated_image(tmp_path / "raw" / "gen.dhd")
    first = tmp_path / "a" / "gen.dhd"
    second = tmp_path / "b" / "gen.dhd"
    scrub_generated(raw, first)
    scrub_generated(first, second)
    assert first.read_bytes() == second.read_bytes()


def test_scrub_generated_aborts_when_evaluation_changes(tmp_path: Path) -> None:
    (tmp_path / "raw").mkdir()
    raw = _generated_image(tmp_path / "raw" / "gen.dhd")
    dest = tmp_path / "out" / "gen.dhd"
    only_config = (KeptRange("gen.dhd", 0x400, 0x600, "Konfigurationsblock"),)
    with pytest.raises(ScrubError):
        scrub_generated(raw, dest, keep=only_config)
    assert not dest.exists()


# --- community images (T042, FR-027a) ---------------------------------------

def _nonzero_outside(data: bytes, kept_ranges) -> bool:
    data = bytearray(data)
    for kept in kept_ranges:
        data[kept.start:kept.end] = bytes(kept.end - kept.start)
    return bool(bytes(data).strip(b"\0"))


def test_scrub_community_on_copy_of_real_set(tmp_path: Path, real_set_copy) -> None:
    # Spec 024: luns_grenze is a DHD file with two LUN files; the DHD file still holds
    # partition data outside the keep list. LUN files with data: see the next test.
    source = real_set_copy("luns_grenze")
    before = {path.name: path.read_bytes() for path in source.parent.iterdir()}
    keep = keep_list(evaluate(source), source.name)
    assert _nonzero_outside(before[source.name], keep)  # otherwise the test proves nothing

    result = scrub_community(source, tmp_path / "out")

    assert {path.name: path.read_bytes() for path in source.parent.iterdir()} == before
    target = tmp_path / "out" / source.name
    assert target.stat().st_size == source.stat().st_size
    assert evaluate(source) == evaluate(target)
    assert not _nonzero_outside(target.read_bytes(), result.kept_ranges)
    for name in ("luns_grenze.s01", "luns_grenze.s10"):
        copy = (tmp_path / "out" / name).read_bytes()
        assert len(copy) == len(before[name]) and not copy.strip(b"\0")


def test_scrub_community_zeros_lun_files_completely(tmp_path: Path) -> None:
    source_dir = tmp_path / "src"
    source_dir.mkdir()
    dhd = build_dhd(
        source_dir / "set.dhd", blocks=64, partitions=[system(32)],
        drive_map=[(0, 0, 0), (0, 1, 64), (0, 2, 128)], table_end=192,
    )
    for lun in (1, 2):
        path = write_lun(dhd, 0, lun, 64 * 512)
        path.write_bytes(b"\x77" * (64 * 512))

    scrub_community(dhd, tmp_path / "out")

    for name in ("set.s01", "set.s02"):
        copy = (tmp_path / "out" / name).read_bytes()
        assert len(copy) == 64 * 512 and not copy.strip(b"\0")
        assert (source_dir / name).read_bytes() == b"\x77" * (64 * 512)


def test_scrub_community_twice_is_identical(tmp_path: Path, real_set_copy) -> None:
    source = real_set_copy("luns_grenze")
    scrub_community(source, tmp_path / "a")
    scrub_community(tmp_path / "a" / source.name, tmp_path / "b")
    for name in ("luns_grenze.dhd", "luns_grenze.s01", "luns_grenze.s10"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_scrub_community_refusals_write_nothing(tmp_path: Path, real_set_copy) -> None:
    source_dir = tmp_path / "src"
    source_dir.mkdir()
    plain = build_dhd(source_dir / "plain.dhd", blocks=16, signature=False)
    with pytest.raises(ScrubError):
        scrub_community(plain, tmp_path / "out1")
    assert not (tmp_path / "out1").exists()

    source = real_set_copy("luns_grenze")
    original = source.read_bytes()
    with pytest.raises(ScrubError):
        scrub_community(source, source.parent)
    assert source.read_bytes() == original

    out = tmp_path / "out2"
    out.mkdir()
    (out / source.name).write_bytes(b"old")
    with pytest.raises(ScrubError):
        scrub_community(source, out)
    assert (out / source.name).read_bytes() == b"old"
    scrub_community(source, out, force=True)
    assert (out / source.name).stat().st_size == source.stat().st_size
