"""Privacy scan over the files to be published (Spec 033, FR-007–FR-012, research R4–R6).

Every file is scanned by path and content; ``*.xz`` files additionally in
unpacked form. Text files (no NUL byte) report the line, all others the byte
offset. All findings are collected; allowed ones are counted, stale allow
entries reported.
"""

from __future__ import annotations

import lzma
import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

from tools.publish import rules
from tools.publish.settings import AllowEntry
from tools.publish.source import SourceFile


@dataclass(frozen=True, order=True)
class Line:
    number: int

    def __str__(self) -> str:
        return f":{self.number}"


@dataclass(frozen=True, order=True)
class Offset:
    position: int

    def __str__(self) -> str:
        return f" @0x{self.position:X}"


@dataclass(frozen=True, order=True)
class InPath:
    def __str__(self) -> str:
        return " (Pfad)"


Location = Line | Offset | InPath


@dataclass(frozen=True)
class Finding:
    """A place with possibly private data (data-model.md Finding)."""

    path: str
    where: Location
    kind: str
    value: str
    shown: str
    packed: bool = False

    def sort_key(self) -> tuple[str, int, int, str]:
        rank = {InPath: 0, Line: 1, Offset: 2}[type(self.where)]
        number = self.where.number if isinstance(self.where, Line) else (
            self.where.position if isinstance(self.where, Offset) else 0)
        return (self.path, int(self.packed), rank * 10**12 + number, self.kind)


@dataclass(frozen=True)
class ScanReport:
    """Result of the scan (data-model.md ScanReport)."""

    findings: tuple[Finding, ...]
    allowed: int
    stale_allow: tuple[AllowEntry, ...]
    files: int
    bytes_scanned: int
    terms_checked: bool = field(default=False)


@dataclass(frozen=True)
class _Patterns:
    home: re.Pattern[bytes] | None
    user: re.Pattern[bytes] | None
    terms: list[re.Pattern[bytes]]
    user_literals: tuple[bytes, ...]
    term_literals: list[tuple[bytes, ...]]

    @classmethod
    def build(cls, users: Sequence[str], terms: Sequence[str]) -> _Patterns:
        return cls(rules.home_pattern(users), rules.user_pattern(users), rules.term_patterns(terms),
                   tuple(user.encode("utf-8").lower() for user in users if user),
                   [tuple(v.lower() for v in rules.term_variants(term)) for term in terms])


def _contains(low: bytes, literals: Sequence[bytes]) -> bool:
    return any(literal in low for literal in literals)


def _matches(data: bytes, patterns: _Patterns) -> Iterator[tuple[int, str, str, int]]:
    """(offset, kind, value, term number) for every match in ``data``.

    The disk images are mostly $00/$FF (research R4): a regex only runs if a
    literal every match must contain occurs in the lower-cased data at all.
    """
    low = data.lower()
    home_spans: list[tuple[int, int]] = []
    has_user = _contains(low, patterns.user_literals)
    if patterns.home is not None and has_user:
        for match in patterns.home.finditer(data):
            home_spans.append(match.span())
            yield match.start(), rules.HOME_PATH, _decode(match.group()), 0
    if patterns.user is not None and has_user:
        for match in patterns.user.finditer(data):
            if not any(start <= match.start() < end for start, end in home_spans):
                yield match.start(), rules.USER_NAME, _decode(match.group()), 0
    for match in rules.EMAIL_PATTERN.finditer(data) if b"@" in data else ():
        value = _decode(match.group())
        if not rules.ALLOWED_EMAIL.match(value):
            yield match.start(), rules.EMAIL, value, 0
    for match in rules.KEY_PATTERN.finditer(data) if _contains(low, rules.KEY_LITERALS) else ():
        yield match.start(), rules.KEY, _decode(match.group()), 0
    for number, (pattern, literals) in enumerate(zip(patterns.terms, patterns.term_literals, strict=True), start=1):
        if not _contains(low, literals):
            continue
        for match in pattern.finditer(data):
            yield match.start(), rules.TERM, _decode(match.group()), number


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def _findings_in(path: str, data: bytes, patterns: _Patterns, terms: Sequence[str],
                 *, packed: bool = False, in_path: bool = False) -> Iterator[Finding]:
    text = not packed and not in_path and b"\0" not in data
    for offset, kind, value, number in _matches(data, patterns):
        where: Location
        if in_path:
            where = InPath()
        elif text:
            where = Line(data.count(b"\n", 0, offset) + 1)
        else:
            where = Offset(offset)
        # Search terms are compared with the allow list by the term itself, never shown.
        compare = terms[number - 1] if kind == rules.TERM else value
        yield Finding(path, where, kind, compare, rules.mask(kind, value, number), packed)


def scan(files: Sequence[SourceFile], users: Sequence[str], terms: Sequence[str],
         allow: Sequence[AllowEntry]) -> ScanReport:
    """Scan every file (path, content, unpacked xz content) and apply the allow list."""
    patterns = _Patterns.build(users, terms)
    raw: list[Finding] = []
    scanned = 0
    for file in files:
        raw.extend(_findings_in(file.path, file.path.encode("utf-8", "surrogateescape"), patterns, terms,
                                in_path=True))
        raw.extend(_findings_in(file.path, file.data, patterns, terms))
        scanned += len(file.data)
        if file.path.endswith(".xz"):
            try:
                unpacked = lzma.decompress(file.data)
            except (lzma.LZMAError, EOFError) as error:
                raw.append(Finding(file.path, Offset(0), rules.NOT_CHECKABLE, str(error),
                                   f"lässt sich nicht entpacken ({error})"))
                continue
            scanned += len(unpacked)
            raw.extend(_findings_in(file.path, unpacked, patterns, terms, packed=True))

    findings: list[Finding] = []
    used: set[AllowEntry] = set()
    allowed = 0
    for finding in raw:
        if finding.kind in rules.THIRD_PARTY_LICENSE_KINDS and rules.is_third_party_license_text(finding.path):
            allowed += 1
            continue
        entry = None
        if finding.kind != rules.NOT_CHECKABLE:
            entry = next((e for e in allow if e.applies_to(finding.value, finding.path)), None)
        if entry is None:
            findings.append(finding)
        else:
            used.add(entry)
            allowed += 1
    findings.sort(key=Finding.sort_key)
    return ScanReport(
        findings=tuple(findings),
        allowed=allowed,
        stale_allow=tuple(entry for entry in allow if entry not in used),
        files=len(files),
        bytes_scanned=scanned,
        terms_checked=bool(terms),
    )
