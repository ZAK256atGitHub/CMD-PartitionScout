"""Exclusions, patterns of the finding kinds and the generic allow list (Spec 033).

This is the only place for the exclusion list (FR-003) and the generic allow
list (FR-011, research R6). Personal search terms and personal allow entries
live in the settings file outside the repository, never here.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from tools.publish.settings import AllowEntry
from tools.publish.source import SourceFile

# --- exclusions -------------------------------------------------------------


@dataclass(frozen=True)
class Exclusion:
    """A file, or a folder ending in ``/``, that is not published (data-model.md Exclusion)."""

    path: str
    reason: str

    def matches(self, path: str) -> bool:
        return path.startswith(self.path) if self.path.endswith("/") else path == self.path


EXCLUSIONS: tuple[Exclusion, ...] = (
    Exclusion(".claude/skills/projekt-sicherung/",
              "Own backup tool; it also saves Claude conversation logs (decision of 18.12.2026)."),
)


def apply_exclusions(
    files: Sequence[SourceFile], exclusions: Iterable[Exclusion] = EXCLUSIONS,
) -> tuple[list[SourceFile], list[tuple[SourceFile, Exclusion]], list[Exclusion]]:
    """Split into kept and skipped files; entries that match nothing are stale."""
    exclusions = tuple(exclusions)
    kept: list[SourceFile] = []
    skipped: list[tuple[SourceFile, Exclusion]] = []
    used: set[Exclusion] = set()
    for file in files:
        hit = next((entry for entry in exclusions if entry.matches(file.path)), None)
        if hit is None:
            kept.append(file)
        else:
            skipped.append((file, hit))
            used.add(hit)
    return kept, skipped, [entry for entry in exclusions if entry not in used]


# --- finding kinds (research R5) --------------------------------------------

HOME_PATH = "home-pfad"
USER_NAME = "benutzername"
EMAIL = "email"
KEY = "schluessel"
TERM = "suchbegriff"
NOT_CHECKABLE = "nicht-pruefbar"
KINDS = (HOME_PATH, USER_NAME, EMAIL, KEY, TERM, NOT_CHECKABLE)

_WORD_BEFORE = rb"(?<![A-Za-z0-9_])"
_WORD_AFTER = rb"(?![A-Za-z0-9_])"

EMAIL_PATTERN = re.compile(rb"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
ALLOWED_EMAIL = re.compile(
    r"^(?:[^@]+@users\.noreply\.github\.com"          # GitHub no-reply
    r"|noreply@anthropic\.com"                          # co-author lines of commits
    r"|[^@]+@example\.(?:com|org|net))$",               # reserved for examples (RFC 2606)
    re.IGNORECASE,
)
KEY_PATTERN = re.compile(
    rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"
    rb"|\bgh[pousr]_[A-Za-z0-9]{36,}"
    rb"|\bgithub_pat_[A-Za-z0-9_]{22,}"
    rb"|\bAKIA[0-9A-Z]{16}\b"
    rb"|\bsk-ant-[A-Za-z0-9_-]{20,}"
    rb"|\bxox[abprs]-[A-Za-z0-9-]{10,}"
)


# Every key match contains one of these (lower case); without them the regex is skipped.
KEY_LITERALS = (b"private key", b"ghp_", b"gho_", b"ghu_", b"ghs_", b"ghr_", b"github_pat_", b"akia",
                b"sk-ant-", b"xoxa-", b"xoxb-", b"xoxp-", b"xoxr-", b"xoxs-")


def _alternatives(values: Iterable[bytes]) -> bytes:
    return b"|".join(re.escape(value) for value in sorted(set(values), key=len, reverse=True))


def home_pattern(users: Sequence[str]) -> re.Pattern[bytes] | None:
    """Home folders with one of the user names under Linux, macOS and Windows."""
    names = _alternatives(user.encode("utf-8") for user in users if user)
    if not names:
        return None
    return re.compile(rb"(?:/home/|/Users/|[A-Za-z]:[\\/]+Users[\\/]+)(?:" + names + rb")" + _WORD_AFTER, re.IGNORECASE)


def user_pattern(users: Sequence[str]) -> re.Pattern[bytes] | None:
    names = _alternatives(user.encode("utf-8") for user in users if user)
    if not names:
        return None
    return re.compile(_WORD_BEFORE + rb"(?:" + names + rb")" + _WORD_AFTER, re.IGNORECASE)


def term_variants(term: str) -> set[bytes]:
    """A search term as UTF-8 and Latin-1, in several cases (bytes ignore case only for ASCII)."""
    variants: set[bytes] = set()
    for text in {term, term.lower(), term.upper(), term.title()}:
        for encoding in ("utf-8", "latin-1"):
            try:
                variants.add(text.encode(encoding))
            except UnicodeEncodeError:
                continue
    return variants


def term_patterns(terms: Sequence[str]) -> list[re.Pattern[bytes]]:
    return [re.compile(_alternatives(term_variants(term)), re.IGNORECASE) for term in terms]


def mask(kind: str, value: str, term_index: int = 0) -> str:
    """Text for the output (data-model.md Finding.shown): keys and search terms are not repeated."""
    if kind == KEY:
        return value[:4] + "…"
    if kind == TERM:
        return f"Suchbegriff Nr. {term_index}"
    return value


# --- generic allow list (research R5, R6) -----------------------------------

# License texts of third-party software shipped in the release packages (Spec 038):
# the names and addresses of their authors belong to the copyright notices and are
# public. A login name can match an author's first name by chance, so e-mail and
# user-name findings are allowed there; home paths, keys and search terms are not.
THIRD_PARTY_LICENSE_TEXTS = "packaging/licenses/"


THIRD_PARTY_LICENSE_KINDS = (EMAIL, USER_NAME)


def is_third_party_license_text(path: str) -> bool:
    return path.startswith(THIRD_PARTY_LICENSE_TEXTS) and path.endswith(".txt")


# Empty since 20.12.2026: the only entry (the VICE author's address in
# docs/VICE_HAENGER_CMD_HD.md) was removed together with the address.
ALLOW: tuple[AllowEntry, ...] = ()
