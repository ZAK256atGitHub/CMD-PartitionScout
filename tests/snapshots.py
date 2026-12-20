"""Compare results with checked-in snapshot files (Spec 030, research R7).

A snapshot is a JSON file under ``tests/snapshots/`` with the full, visible
result of an evaluation step, e.g. every field of the configuration block with
name, value and tooltip. One snapshot pins many texts at once, so that a
changed text shows up as a failing test and in the git diff.

If the file is missing or ``CMD_PS_UPDATE_SNAPSHOTS=1`` is set, the file is
(re)written and the test fails anyway: a human checks the new content in the
diff before it counts. Contract: data-model.md "Vergleichsdatei".
"""

from __future__ import annotations

import difflib
import json
import os
from pathlib import Path

SNAPSHOT_DIR = Path(__file__).resolve().parent / "snapshots"
UPDATE_VARIABLE = "CMD_PS_UPDATE_SNAPSHOTS"


def to_text(data: object) -> str:
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def assert_matches_snapshot(name: str, data: object, directory: Path = SNAPSHOT_DIR) -> None:
    path = directory / f"{name}.json"
    actual = to_text(data)
    if os.environ.get(UPDATE_VARIABLE) == "1" or not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(actual, encoding="utf-8", newline="\n")
        raise AssertionError(f"Vergleichsdatei {path.name} neu geschrieben, bitte im Diff prüfen und Test erneut starten")
    expected = path.read_text(encoding="utf-8")
    if actual != expected:
        diff = "".join(difflib.unified_diff(
            expected.splitlines(keepends=True), actual.splitlines(keepends=True),
            fromfile=f"{path.name} (eingecheckt)", tofile=f"{path.name} (jetzt)",
        ))
        raise AssertionError(f"Abweichung von {path.name}:\n{diff}")


def jsonable(value: object) -> object:
    """Plain JSON data of a result: dataclasses as dicts, bytes as hex, paths by name."""
    import dataclasses

    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {field.name: jsonable(getattr(value, field.name)) for field in dataclasses.fields(value)}
    if isinstance(value, bytes):
        return value.hex(" ")
    if isinstance(value, Path):
        return value.name
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    return value
