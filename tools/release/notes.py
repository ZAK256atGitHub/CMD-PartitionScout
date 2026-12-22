"""File names and text of a GitHub release, German and English (Spec 038 R10, Spec 039 R9).

The supported architectures with their minimum systems live here, so that the
build, the release notes and the tests use the same names.
"""

from __future__ import annotations

from dataclasses import dataclass

REPOSITORY_URL = "https://github.com/ZAK256atGitHub/CMD-PartitionScout"
APP_FILE_PREFIX = "CMD-PartitionScout"


@dataclass(frozen=True)
class Architecture:
    """A Linux architecture of the release packages (data-model.md Architecture)."""

    machine: str            # as platform.machine() and in the file names
    min_system_de: str
    min_system_en: str


ARCHITECTURES: tuple[Architecture, ...] = (
    Architecture(
        "x86_64",
        "Linux x86_64 mit glibc 2.35 oder neuer (z. B. Ubuntu 22.04, Debian 12, Fedora 36 und neuer)",
        "Linux x86_64 with glibc 2.35 or newer (e.g. Ubuntu 22.04, Debian 12, Fedora 36 and later)",
    ),
    # Qt for Python's aarch64 wheels are manylinux_2_39 (Spec 039 research R1).
    Architecture(
        "aarch64",
        "Linux aarch64 (ARM, 64 Bit) mit glibc 2.39 oder neuer (z. B. Ubuntu 24.04, Debian 13, "
        "Raspberry Pi OS auf Basis von Debian 13, Fedora 40 und neuer)",
        "Linux aarch64 (ARM, 64-bit) with glibc 2.39 or newer (e.g. Ubuntu 24.04, Debian 13, "
        "Raspberry Pi OS based on Debian 13, Fedora 40 and later)",
    ),
)


def architecture(machine: str) -> Architecture:
    """The architecture for ``platform.machine()``; ValueError for any other."""
    for arch in ARCHITECTURES:
        if arch.machine == machine:
            return arch
    known = ", ".join(arch.machine for arch in ARCHITECTURES)
    raise ValueError(f"Architektur „{machine}“ wird nicht unterstützt (nur {known}).")


def _base_name(version: str, machine: str, probe: bool) -> str:
    architecture(machine)
    suffix = "-probe" if probe else ""
    return f"{APP_FILE_PREFIX}-{version}{suffix}-{machine}"


def appimage_name(version: str, machine: str, probe: bool = False) -> str:
    """File name of the AppImage; a probe build carries ``-probe`` (data-model.md Package)."""
    return _base_name(version, machine, probe) + ".AppImage"


def archive_folder_name(version: str, machine: str, probe: bool = False) -> str:
    """Name of the single top folder of the tar.gz (contracts/archive.md)."""
    return _base_name(version, machine, probe)


def archive_name(version: str, machine: str, probe: bool = False) -> str:
    """File name of the tar.gz (data-model.md Package)."""
    return archive_folder_name(version, machine, probe) + ".tar.gz"


def _table(version: str, header: tuple[str, str, str]) -> str:
    rows = [f"| {header[0]} | {header[1]} | {header[2]} |", "|---|---|---|"]
    for arch in ARCHITECTURES:
        rows.append(f"| `{appimage_name(version, arch.machine)}` | {arch.machine} | AppImage |")
        rows.append(f"| `{archive_name(version, arch.machine)}` | {arch.machine} | tar.gz |")
    return "\n".join(rows)


def release_notes(version: str) -> str:
    # Placeholder names for the instructions; the table lists the real file names.
    folder = f"{APP_FILE_PREFIX}-{version}-<arch>"
    appimage = f"{folder}.AppImage"
    archive = f"{folder}.tar.gz"
    systems_de = "\n".join(f"- {arch.min_system_de}" for arch in ARCHITECTURES)
    systems_en = "\n".join(f"- {arch.min_system_en}" for arch in ARCHITECTURES)
    return f"""## CMD PartitionScout {version}

**Deutsch** – Linux-Pakete ohne Installation von Python oder Qt. Die Architektur zeigt `uname -m`
(`x86_64` oder `aarch64`); `<arch>` unten durch sie ersetzen.

{_table(version, ("Datei", "Architektur", "Format"))}

AppImage: `chmod +x {appimage}`, dann `./{appimage}`.
Ohne FUSE startet es mit `./{appimage} --appimage-extract-and-run`.

tar.gz: `tar -xzf {archive}`, dann `./{folder}/cmd-partitionscout`.
Ins Startmenü: `./{folder}/install-menu-entry.sh` (wieder entfernen mit `--remove`).

Voraussetzung:
{systems_de}

Prüfsummen: `sha256sum -c SHA256SUMS --ignore-missing`. Mehr in der [README]({REPOSITORY_URL}/blob/master/README.de.md).

**English** – Linux packages, no Python or Qt installation needed. `uname -m` shows the architecture
(`x86_64` or `aarch64`); replace `<arch>` below with it.

{_table(version, ("File", "Architecture", "Format"))}

AppImage: `chmod +x {appimage}`, then `./{appimage}`.
Without FUSE, run `./{appimage} --appimage-extract-and-run`.

tar.gz: `tar -xzf {archive}`, then `./{folder}/cmd-partitionscout`.
Menu entry: `./{folder}/install-menu-entry.sh` (remove it with `--remove`).

Requires:
{systems_en}

Checksums: `sha256sum -c SHA256SUMS --ignore-missing`. More in the [README]({REPOSITORY_URL}#readme).
"""
