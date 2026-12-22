"""Notices of Qt's third-party components: ``python -m tools.release qt_hinweise`` (Spec 038, research R9).

Qt keeps one ``qt_attribution.json`` per third-party component in its sources.
The developer unpacks the sources of the shipped modules (REQUIRED_MODULES)
of the Qt version in requirements-lock.txt and runs this command
once per Qt version; it writes packaging/licenses/qt-third-party.txt. The
license texts come from the SPDX files in the ``LICENSES`` folders of the
sources. The first line names the Qt version; ``bestand_pruefen`` compares it.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

from tools.release.cli import ReleaseError

OUTPUT = Path("packaging") / "licenses" / "qt-third-party.txt"
HEADER_PREFIX = "Drittbestandteile von Qt "
# qtimageformats: the plugins for TIFF and WebP bring libtiff and libwebp along (Spec 040 T023).
REQUIRED_MODULES = ("qtbase", "qtimageformats", "qtsvg", "qtwayland")
SOURCE_DIR = re.compile(r"^(qt[a-z0-9]+)-everywhere-src-(\d+\.\d+\.\d+)$")
# Only parts that end up in the libraries; tools, examples and tests are not shipped.
SHIPPED_PARTS = {"libs"}
SPDX_TOKEN = re.compile(r"[A-Za-z0-9.+-]+(?:-[A-Za-z0-9.+-]+)*")
SPDX_OPERATORS = {"AND", "OR", "WITH"}


@dataclass(frozen=True)
class Attribution:
    """One third-party component of Qt (fields of qt_attribution.json)."""

    name: str
    version: str
    license_name: str
    license_id: str
    homepage: str
    copyright: tuple[str, ...]
    module: str

    def sort_key(self) -> tuple[str, str]:
        return self.name.casefold(), self.version


def _entries(data: Any) -> Iterator[dict[str, Any]]:
    if isinstance(data, list):
        for item in data:
            yield from _entries(item)
    elif isinstance(data, dict):
        yield data


def _is_shipped(entry: dict[str, Any]) -> bool:
    parts = entry.get("QtParts")
    return parts is None or bool(SHIPPED_PARTS & set(parts))


def _text(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return tuple(line.strip() for line in value.splitlines() if line.strip())
    return tuple(line for item in value for line in _text(item))


def parse(data: Any, module: str) -> list[Attribution]:
    """Shipped components of one qt_attribution.json (a single object or a list)."""
    found = []
    for entry in _entries(data):
        if not _is_shipped(entry):
            continue
        found.append(Attribution(
            name=str(entry.get("Name") or entry.get("Id") or "?"),
            version=str(entry.get("Version", "")),
            license_name=str(entry.get("License", "")),
            license_id=str(entry.get("LicenseId", "")),
            homepage=str(entry.get("Homepage", "")),
            copyright=_text(entry.get("Copyright")),
            module=module,
        ))
    return found


def license_ids(expression: str) -> list[str]:
    """SPDX ids of a license expression such as ``MIT AND (BSD-3-Clause OR GPL-2.0-only)``."""
    ids = []
    for token in SPDX_TOKEN.findall(expression):
        if token not in SPDX_OPERATORS and token not in ids:
            ids.append(token)
    return ids


def source_modules(sources: Path) -> dict[str, tuple[Path, str]]:
    """``module → (folder, Qt version)`` for every ``qt…-everywhere-src-X.Y.Z`` folder in ``sources``."""
    modules = {}
    for folder in sorted(sources.iterdir()):
        match = SOURCE_DIR.match(folder.name)
        if folder.is_dir() and match:
            modules[match.group(1)] = (folder, match.group(2))
    if not modules:
        raise ReleaseError(f"In {sources} liegt kein entpackter Qt-Quellordner (qt…-everywhere-src-X.Y.Z).")
    versions = {version for _, version in modules.values()}
    if len(versions) != 1:
        raise ReleaseError(f"Die Qt-Quellen haben verschiedene Versionen: {', '.join(sorted(versions))}.")
    return modules


def collect(sources: Path) -> tuple[str, list[Attribution], dict[str, str]]:
    """Qt version, sorted components without duplicates and the license texts by SPDX id."""
    modules = source_modules(sources)
    version = next(iter(modules.values()))[1]
    attributions: dict[tuple[str, str, str], Attribution] = {}
    texts: dict[str, str] = {}
    for module, (folder, _) in modules.items():
        for path in sorted(folder.rglob("qt_attribution.json")):
            for item in parse(json.loads(path.read_text(encoding="utf-8"), strict=False), module):
                attributions.setdefault((item.name, item.version, item.license_id), item)
        for path in sorted((folder / "LICENSES").glob("*.txt")):
            texts.setdefault(path.stem, path.read_text(encoding="utf-8", errors="replace"))
    return version, sorted(attributions.values(), key=Attribution.sort_key), texts


def render(version: str, attributions: list[Attribution], texts: dict[str, str], modules: list[str]) -> str:
    """The whole file; raises if a license text is missing."""
    used: list[str] = []
    lines = [
        f"{HEADER_PREFIX}{version}",
        "",
        "Erzeugt mit python -m tools.release qt_hinweise aus den qt_attribution.json der Qt-Quellen "
        f"({', '.join(modules)}). Aufgeführt sind die Bestandteile, die in die Qt-Bibliotheken eingehen; "
        "nicht jeder davon ist in jedem Paket enthalten (z. B. nur für Windows, Linux oder macOS bestimmte). "
        "Die Lizenztexte stehen am Ende, jeder einmal.",
        "",
    ]
    for item in attributions:
        ids = license_ids(item.license_id)
        used.extend(i for i in ids if i not in used)
        title = f"{item.name} {item.version}".strip()
        lines += [f"== {title}", f"Lizenz: {item.license_name} ({item.license_id})"]
        if item.homepage:
            lines.append(f"Quelle: {item.homepage}")
        lines += [*item.copyright, ""]
    missing = [i for i in used if i not in texts]
    if missing:
        raise ReleaseError(f"Lizenztext fehlt in den LICENSES-Ordnern: {', '.join(missing)}")
    lines += ["", "======== Lizenztexte ========", ""]
    for license_id in sorted(used, key=str.casefold):
        lines += [f"--- {license_id} ---", texts[license_id].rstrip(), ""]
    return "\n".join(lines) + "\n"


def header_version(text: str) -> str | None:
    """Qt version from the first line of qt-third-party.txt."""
    first = text.split("\n", 1)[0]
    return first.removeprefix(HEADER_PREFIX) if first.startswith(HEADER_PREFIX) else None


def write_notices(sources: Path, project: Path, out: TextIO) -> Path:
    modules = source_modules(sources)
    missing = [module for module in REQUIRED_MODULES if module not in modules]
    if missing:
        raise ReleaseError(f"Qt-Quellen fehlen in {sources}: {', '.join(missing)}")
    version, attributions, texts = collect(sources)
    target = project / OUTPUT
    target.write_text(render(version, attributions, texts, sorted(modules)), encoding="utf-8")
    print(f"{target.relative_to(project)} geschrieben: Qt {version}, {len(attributions)} Bestandteile.", file=out)
    return target
