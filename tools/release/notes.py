"""Text of a GitHub release, German and English (Spec 038, research R10)."""

from __future__ import annotations

REPOSITORY_URL = "https://github.com/ZAK256atGitHub/CMD-PartitionScout"
APP_FILE_PREFIX = "CMD-PartitionScout"
ARCHITECTURE = "x86_64"
MIN_SYSTEM_DE = "Linux x86_64 mit glibc 2.35 oder neuer (z. B. Ubuntu 22.04, Debian 12, Fedora 36 und neuer)"
MIN_SYSTEM_EN = "Linux x86_64 with glibc 2.35 or newer (e.g. Ubuntu 22.04, Debian 12, Fedora 36 and later)"


def appimage_name(version: str, probe: bool = False) -> str:
    """File name of the AppImage (FR-009); a probe build carries ``-probe``."""
    suffix = "-probe" if probe else ""
    return f"{APP_FILE_PREFIX}-{version}{suffix}-{ARCHITECTURE}.AppImage"


def release_notes(version: str) -> str:
    name = appimage_name(version)
    return f"""## CMD PartitionScout {version}

**Deutsch** – Linux-Paket als AppImage, ohne Installation von Python oder Qt:

1. `{name}` herunterladen
2. ausführbar machen: `chmod +x {name}`
3. starten: `./{name}`

Voraussetzung: {MIN_SYSTEM_DE}. Ohne FUSE startet es mit `./{name} --appimage-extract-and-run`.
Prüfsumme: `sha256sum -c SHA256SUMS`. Mehr in der [README]({REPOSITORY_URL}/blob/master/README.de.md).

**English** – Linux package as an AppImage, no Python or Qt installation needed:

1. download `{name}`
2. make it executable: `chmod +x {name}`
3. run it: `./{name}`

Requires {MIN_SYSTEM_EN}. Without FUSE, run `./{name} --appimage-extract-and-run`.
Checksum: `sha256sum -c SHA256SUMS`. More in the [README]({REPOSITORY_URL}#readme).
"""
