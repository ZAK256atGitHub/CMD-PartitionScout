"""Settings file and Git identity of the publishing tool (Spec 033, research R7, R8).

The settings file lies outside the repository and is never published. It holds
the identity for the commit, personal search terms (real name, address – never
e-mail addresses) and personal allow entries. ``settings_from_dict`` needs no
``tomllib``; only ``load_settings`` does (Python 3.11 or later).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from tools.publish.errors import UsageError

DEFAULT_CONFIG = Path("~/.config/cmd-partitionscout/publish.toml")
ENV_CONFIG = "CMD_PS_PUBLISH_CONFIG"
EVERYWHERE = "*"

# GitHub no-reply address, with or without the account number (research R8).
NOREPLY = re.compile(r"^(?:\d+\+)?[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?@users\.noreply\.github\.com$")
PLACEHOLDER_NAME = "Your Name"
PLACEHOLDER_EMAIL = "you" + "@example.com"
_IDENTITY = re.compile(r"^\s*([^<>]+?)\s*<([^<>]+)>\s*$")


@dataclass(frozen=True)
class Identity:
    """Author and committer of the one commit (data-model.md Identity)."""

    name: str
    email: str

    def __str__(self) -> str:
        return f"{self.name} <{self.email}>"


@dataclass(frozen=True)
class AllowEntry:
    """A value that may be published in the listed files (data-model.md AllowEntry)."""

    value: str
    files: tuple[str, ...]
    reason: str
    personal: bool = False

    def applies_to(self, value: str, path: str) -> bool:
        return value.casefold() == self.value.casefold() and (self.files == (EVERYWHERE,) or path in self.files)


@dataclass(frozen=True)
class Settings:
    """Content of the settings file (data-model.md Settings)."""

    identity: Identity | None = None
    terms: tuple[str, ...] = ()
    allow: tuple[AllowEntry, ...] = ()
    source: Path | None = None


def parse_identity(text: str) -> Identity:
    """``"Name <E-Mail>"`` → Identity."""
    match = _IDENTITY.match(text)
    if not match:
        raise UsageError(f"Identität „{text}“ hat nicht die Form „Name <E-Mail>“.")
    return Identity(match.group(1), match.group(2).strip())


def validate_identity(identity: Identity) -> None:
    """Reject placeholders and anything but a GitHub no-reply address (FR-016)."""
    if identity.name == PLACEHOLDER_NAME or identity.email.casefold() == PLACEHOLDER_EMAIL:
        raise UsageError(f"Die Identität „{identity}“ ist der Platzhalter von Git; bitte eine echte angeben.")
    if not identity.name.strip() or any(ch in identity.name for ch in "<>\n"):
        raise UsageError("Der Name der Identität ist leer oder enthält <, > oder einen Zeilenumbruch.")
    if not NOREPLY.match(identity.email):
        raise UsageError(f"„{identity.email}“ ist keine No-Reply-Adresse von GitHub "
                         "(<Nummer>+<Benutzername>@users.noreply.github.com). Andere Adressen würden "
                         "öffentlich, und GitHub lehnt den Push ab.")


def _check_keys(table: Mapping[str, object], allowed: set[str], where: str) -> None:
    for key in table:
        if key not in allowed:
            raise UsageError(f"{where}: unbekannter Schlüssel „{key}“.")


def _string(value: object, key: str, where: str) -> str:
    if not isinstance(value, str):
        raise UsageError(f"{where}: „{key}“ muss ein Text sein.")
    return value


def _strings(value: object, key: str, where: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise UsageError(f"{where}: „{key}“ muss eine Liste von Texten sein.")
    return tuple(value)


def _table(value: object, key: str, where: str) -> Mapping[str, object]:
    if not isinstance(value, dict):
        raise UsageError(f"{where}: „{key}“ muss eine Tabelle sein.")
    return value


def settings_from_dict(data: Mapping[str, object], source: Path | None) -> Settings:
    """Build the settings from the parsed TOML content; wrong keys or types are usage errors."""
    where = str(source or "Einstellungen")
    _check_keys(data, {"identity", "search", "allow"}, where)
    identity = None
    if "identity" in data:
        table = _table(data["identity"], "identity", where)
        _check_keys(table, {"name", "email"}, f"{where} [identity]")
        identity = Identity(_string(table.get("name"), "name", where), _string(table.get("email"), "email", where))
    terms: tuple[str, ...] = ()
    if "search" in data:
        table = _table(data["search"], "search", where)
        _check_keys(table, {"terms"}, f"{where} [search]")
        terms = tuple(term for term in _strings(table.get("terms", []), "terms", where) if term.strip())
        for number, term in enumerate(terms, start=1):
            if term.strip().startswith("<") and term.strip().endswith(">"):
                # A placeholder copied from the sample must not count as a real search term.
                raise UsageError(f"{where} [search]: Suchbegriff Nr. {number} ist noch ein Platzhalter in "
                                 "spitzen Klammern; bitte durch den echten Begriff ersetzen.")
    allow: list[AllowEntry] = []
    if "allow" in data:
        entries = data["allow"]
        if not isinstance(entries, list):
            raise UsageError(f"{where}: „allow“ muss eine Liste von Tabellen ([[allow]]) sein.")
        for entry in entries:
            table = _table(entry, "allow", where)
            _check_keys(table, {"value", "files", "reason"}, f"{where} [[allow]]")
            files = _strings(table.get("files"), "files", where)
            if not files:
                raise UsageError(f"{where} [[allow]]: „files“ darf nicht leer sein (für überall: [\"*\"]).")
            allow.append(AllowEntry(_string(table.get("value"), "value", where), files,
                                    _string(table.get("reason", ""), "reason", where), personal=True))
    return Settings(identity, terms, tuple(allow), source)


def config_path(argument: str | None, environ: Mapping[str, str]) -> tuple[Path, bool]:
    """Settings file and whether it was named explicitly (argument before environment before default)."""
    if argument:
        return Path(argument).expanduser(), True
    if environ.get(ENV_CONFIG):
        return Path(environ[ENV_CONFIG]).expanduser(), True
    return DEFAULT_CONFIG.expanduser(), False


def load_settings(path: Path, explicit: bool) -> Settings:
    """Read the settings file; a missing default file gives empty settings."""
    if not path.is_file():
        if explicit:
            raise UsageError(f"Einstellungsdatei nicht gefunden: {path}")
        return Settings()
    try:
        import tomllib
    except ImportError as error:  # Python 3.10
        raise UsageError("Zum Lesen der Einstellungsdatei braucht das Werkzeug Python 3.11 oder neuer.") from error
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except tomllib.TOMLDecodeError as error:
        raise UsageError(f"{path} ist kein gültiges TOML: {error}") from error
    return settings_from_dict(data, path)
