"""Print the end of a log file as GitHub annotations (Spec 040).

The logs of GitHub Actions can only be read after signing in, annotations of a
public repository by everyone. Used by .github/workflows/check.yml when the
tests fail: python -m tools.ci_annotation pytest.log
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# GitHub shows ten annotations per step and cuts a message after about 4 KB.
PART_CHARS = 3_500
MAX_PARTS = 9
PROGRESS = re.compile(r"[.sFExX]+\s+\[\s*\d+%\]")
FILE_START = re.compile(r"^(?=== tests/)", re.MULTILINE)
FAILED = "== failed ("


def failed_sections(text: str) -> str:
    """The parts of the log of failed test files; the whole log if none is marked."""
    failed = [part for part in FILE_START.split(text) if FAILED in part]
    return "".join(failed) or text


def error_commands(text: str, title: str) -> list[str]:
    """The workflow commands; line breaks and percent signs are escaped as GitHub expects."""
    lines = [line for line in failed_sections(text).splitlines() if not PROGRESS.fullmatch(line.strip())]
    message = "\n".join(lines).strip()[-PART_CHARS * MAX_PARTS:]
    parts = [message[start:start + PART_CHARS] for start in range(0, len(message), PART_CHARS)]
    return [f"::error title={title} {number}/{len(parts)}::" + part.replace("%", "%25").replace("\n", "%0A")
            for number, part in enumerate(parts, 1)]


def main(argv: list[str] | None = None) -> int:
    path = Path((sys.argv[1:] if argv is None else argv)[0])
    for line in error_commands(path.read_text(encoding="utf-8", errors="replace"), path.name):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
