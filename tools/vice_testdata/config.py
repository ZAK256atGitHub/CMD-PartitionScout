"""Settings and check of the prerequisites (Spec 021, research R12).

The settings file lies outside the repo
(``~/.config/cmd-partitionscout/vice_testdata.toml``). Environment variables
``CMDPS_VICE_<SECTION>_<KEY>`` take precedence; ``CMDPS_VICE_TESTDATA_CONFIG``
names the file itself. ``settings_from_dict`` needs no ``tomllib``.
"""

from __future__ import annotations

import ctypes.util
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from collections.abc import Mapping

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = Path("~/.config/cmd-partitionscout/vice_testdata.toml")
CONFIG_ENV = "CMDPS_VICE_TESTDATA_CONFIG"
ENV_PREFIX = "CMDPS_VICE_"
SCREEN_WIDTH, SCREEN_HEIGHT = 1024, 768
EXPECTED_VICE_VERSION = "3.9"

ROM_FILES = (
    "C64/kernal-901227-03.bin",
    "C64/basic-901226-01.bin",
    "C64/chargen-901225-01.bin",
    "DRIVES/bootromCMDHD-v2-80.bin",
)
DRIVE_ROMS = {1541: "DRIVES/dos1541ii-251968-03.bin", 1581: "DRIVES/dos1581-318045-02.bin"}

# (section, key) -> default
DEFAULTS: dict[tuple[str, str], Any] = {
    ("vice", "x64sc"): "x64sc",
    ("vice", "user_rom_dir"): "~/.local/share/vice",
    ("hd_system", "system_disk"): None,
    ("hd_system", "system_disk_drive_type"): 1541,
    ("paths", "workdir"): "~/.local/share/cmd-partitionscout/vice_testdata",
    ("paths", "xvfb"): "Xvfb",
    # Measured with the fixed window geometry from session.WINDOW (800×700 at 0,0)
    ("click", "drive_led"): (327, 643),
    ("click", "config_item"): (185, 535),
    # Spec 026: „Reset drive #8 to Installation Mode“, an entry below config_item (research R1)
    ("click", "install_item"): (185, 562),
}


class SettingsError(Exception):
    pass


@dataclass(frozen=True)
class Problem:
    what: str
    path: Path | None
    hint: str

    def __str__(self) -> str:
        where = f" ({self.path})" if self.path is not None else ""
        return f"{self.what} fehlt{where}. {self.hint}"


@dataclass(frozen=True)
class Settings:
    x64sc: Path
    vice_version_expected: str
    user_rom_dir: Path
    system_disk: Path | None
    system_disk_drive_type: int
    xvfb: Path
    workdir: Path
    click_drive_led: tuple[int, int]
    click_config_item: tuple[int, int]
    repo_root: Path
    config_file: Path | None = None
    click_install_item: tuple[int, int] = (185, 562)

    @property
    def raw_dir(self) -> Path:
        return self.workdir / "raw"

    @property
    def diag_dir(self) -> Path:
        return self.workdir / "diag"

    @property
    def vice_config_dir(self) -> Path:
        return self.workdir / "vice-config"

    @property
    def tmp_dir(self) -> Path:
        return self.workdir / "tmp"

    @property
    def luns_dir(self) -> Path:
        """Side folder for LUN files that are only added before their pass (Spec 024)."""
        return self.workdir / "luns"

    @property
    def real_dir(self) -> Path:
        return self.repo_root / "test_data" / "real"

    def make_dirs(self) -> None:
        for path in (self.raw_dir, self.diag_dir, self.vice_config_dir, self.tmp_dir):
            path.mkdir(parents=True, exist_ok=True)


def _env_name(section: str, key: str) -> str:
    return f"{ENV_PREFIX}{section}_{key}".upper()


def _value(data: Mapping[str, Any], env: Mapping[str, str], section: str, key: str) -> Any:
    name = _env_name(section, key)
    if name in env:
        return env[name]
    section_data = data.get(section, {})
    if isinstance(section_data, Mapping) and key in section_data:
        return section_data[key]
    return DEFAULTS[(section, key)]


def _point(value: Any, section: str, key: str) -> tuple[int, int]:
    if isinstance(value, str):
        value = [part.strip() for part in value.split(",")]
    try:
        x, y = (int(part) for part in value)
    except (TypeError, ValueError):
        raise SettingsError(f"[{section}] {key}: zwei Zahlen erwartet, z. B. [327, 643]") from None
    if not (0 <= x < SCREEN_WIDTH and 0 <= y < SCREEN_HEIGHT):
        raise SettingsError(f"[{section}] {key}: ({x}, {y}) liegt außerhalb von {SCREEN_WIDTH}×{SCREEN_HEIGHT}")
    return x, y


def _program(value: str) -> Path:
    path = Path(value).expanduser()
    if path.parent == Path("."):
        found = shutil.which(value)
        if found:
            return Path(found)
    return path


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def settings_from_dict(
    data: Mapping[str, Any],
    env: Mapping[str, str] | None = None,
    repo_root: Path = REPO_ROOT,
    config_file: Path | None = None,
) -> Settings:
    """Build the settings from the content of the TOML file (without ``tomllib``)."""
    env = os.environ if env is None else env
    get = lambda section, key: _value(data, env, section, key)  # noqa: E731

    system_disk = get("hd_system", "system_disk")
    try:
        drive_type = int(get("hd_system", "system_disk_drive_type"))
    except (TypeError, ValueError):
        raise SettingsError("[hd_system] system_disk_drive_type: Zahl erwartet (1541 oder 1581)") from None
    if drive_type not in DRIVE_ROMS:
        raise SettingsError(f"[hd_system] system_disk_drive_type: {drive_type} ist nicht erlaubt (1541 oder 1581)")
    workdir = Path(str(get("paths", "workdir"))).expanduser()
    if _inside(workdir, repo_root):
        raise SettingsError(f"[paths] workdir liegt im Repo ({workdir}); Rohabbilder dürfen nicht ins Repo")

    return Settings(
        x64sc=_program(str(get("vice", "x64sc"))),
        vice_version_expected=EXPECTED_VICE_VERSION,
        user_rom_dir=Path(str(get("vice", "user_rom_dir"))).expanduser(),
        system_disk=Path(str(system_disk)).expanduser() if system_disk else None,
        system_disk_drive_type=drive_type,
        xvfb=_program(str(get("paths", "xvfb"))),
        workdir=workdir,
        click_drive_led=_point(get("click", "drive_led"), "click", "drive_led"),
        click_config_item=_point(get("click", "config_item"), "click", "config_item"),
        repo_root=repo_root,
        click_install_item=_point(get("click", "install_item"), "click", "install_item"),
        config_file=config_file,
    )


def config_path(env: Mapping[str, str] | None = None) -> Path:
    env = os.environ if env is None else env
    return Path(env.get(CONFIG_ENV, str(DEFAULT_CONFIG))).expanduser()


def load_settings(path: Path | None = None, env: Mapping[str, str] | None = None) -> Settings:
    """Read the settings file (needs ``tomllib``, Python ≥ 3.11)."""
    import tomllib

    env = os.environ if env is None else env
    path = config_path(env) if path is None else Path(path)
    data: dict[str, Any] = {}
    if path.exists():
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    return settings_from_dict(data, env, config_file=path)


def _library(name: str) -> bool:
    return ctypes.util.find_library(name) is not None


def check_prerequisites(settings: Settings, library_check=_library) -> list[Problem]:
    """All missing prerequisites, one by one (FR-005)."""
    config_hint = f"Pfad in {settings.config_file or DEFAULT_CONFIG} eintragen"
    problems: list[Problem] = []
    if not (settings.x64sc.is_file() and os.access(settings.x64sc, os.X_OK)):
        problems.append(Problem("VICE (x64sc)", settings.x64sc, f"VICE 3.9 installieren oder [vice] x64sc: {config_hint}"))
    if not (settings.xvfb.is_file() and os.access(settings.xvfb, os.X_OK)):
        problems.append(Problem("Xvfb", settings.xvfb, "Paket xvfb installieren oder [paths] xvfb eintragen"))
    for rom in ROM_FILES + (DRIVE_ROMS[settings.system_disk_drive_type],):
        path = settings.user_rom_dir / rom
        if not path.is_file():
            problems.append(Problem(f"ROM {rom}", path, f"ROM-Datei dort ablegen oder [vice] user_rom_dir: {config_hint}"))
    if settings.system_disk is None:
        problems.append(Problem("HD-System-Disk", None, f"[hd_system] system_disk: {config_hint}"))
    elif not settings.system_disk.is_file():
        problems.append(Problem("HD-System-Disk", settings.system_disk, f"[hd_system] system_disk: {config_hint}"))
    for library in ("X11", "Xtst"):
        if not library_check(library):
            problems.append(Problem(f"Bibliothek lib{library}", None, f"Paket für lib{library} installieren"))
    return problems
