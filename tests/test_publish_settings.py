"""Settings file and Git identity of the publishing tool (Spec 033, T006)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from publish_helpers import TEST_EMAIL, TEST_NAME, TEST_TERM, write_settings
from tools.publish import settings as s
from tools.publish.errors import UsageError


def test_settings_from_dict_reads_all_sections() -> None:
    data = {
        "identity": {"name": TEST_NAME, "email": TEST_EMAIL},
        "search": {"terms": [TEST_TERM, "Musterstadt"]},
        "allow": [{"value": "Wert", "files": ["docs/a.md"], "reason": "test"},
                  {"value": "Alles", "files": ["*"], "reason": "überall"}],
    }
    result = s.settings_from_dict(data, Path("x.toml"))
    assert result.identity == s.Identity(TEST_NAME, TEST_EMAIL)
    assert result.terms == (TEST_TERM, "Musterstadt")
    assert result.allow == (
        s.AllowEntry("Wert", ("docs/a.md",), "test", personal=True),
        s.AllowEntry("Alles", ("*",), "überall", personal=True),
    )
    assert result.source == Path("x.toml")


@pytest.mark.parametrize("term", ["<Klarname>", " <Wohnort> "])
def test_placeholder_search_terms_are_rejected(term: str) -> None:
    data = {"search": {"terms": [TEST_TERM, term]}}
    with pytest.raises(UsageError, match="Suchbegriff Nr. 2 ist noch ein Platzhalter"):
        s.settings_from_dict(data, Path("x.toml"))


def test_missing_sections_give_empty_values() -> None:
    result = s.settings_from_dict({}, None)
    assert result == s.Settings(identity=None, terms=(), allow=(), source=None)


@pytest.mark.parametrize("data, key", [
    ({"unknown": 1}, "unknown"),
    ({"identity": {"name": "A", "mail": "b"}}, "mail"),
    ({"identity": {"name": 3, "email": "b"}}, "name"),
    ({"search": {"terms": "Erika"}}, "terms"),
    ({"search": {"terms": [1]}}, "terms"),
    ({"allow": [{"value": "x", "reason": "r"}]}, "files"),
    ({"allow": [{"value": "x", "files": [], "reason": "r"}]}, "files"),
    ({"allow": [{"value": "x", "files": ["a"], "reason": "r", "extra": 1}]}, "extra"),
    ({"allow": {"value": "x"}}, "allow"),
])
def test_wrong_keys_and_types_are_usage_errors(data, key) -> None:
    with pytest.raises(UsageError, match=key):
        s.settings_from_dict(data, Path("p.toml"))


def test_config_path_prefers_argument_then_environment_then_default(tmp_path) -> None:
    arg, env = tmp_path / "arg.toml", tmp_path / "env.toml"
    assert s.config_path(str(arg), {s.ENV_CONFIG: str(env)}) == (arg, True)
    assert s.config_path(None, {s.ENV_CONFIG: str(env)}) == (env, True)
    path, explicit = s.config_path(None, {})
    assert path == s.DEFAULT_CONFIG.expanduser()
    assert explicit is False
    assert path.name == "publish.toml" and path.parent.name == "cmd-partitionscout"


@pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib ab Python 3.11")
def test_load_settings_reads_toml_and_tolerates_a_missing_default(tmp_path) -> None:
    path = write_settings(tmp_path / "publish.toml")
    result = s.load_settings(path, explicit=True)
    assert result.identity == s.Identity(TEST_NAME, TEST_EMAIL)
    assert result.terms == (TEST_TERM,)
    assert s.load_settings(tmp_path / "missing.toml", explicit=False) == s.Settings()


@pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib ab Python 3.11")
def test_load_settings_rejects_a_missing_explicit_file_and_broken_toml(tmp_path) -> None:
    with pytest.raises(UsageError, match="nicht gefunden"):
        s.load_settings(tmp_path / "missing.toml", explicit=True)
    broken = tmp_path / "broken.toml"
    broken.write_text("[identity\n", encoding="utf-8")
    with pytest.raises(UsageError, match="broken.toml"):
        s.load_settings(broken, explicit=True)


def test_parse_identity() -> None:
    assert s.parse_identity(f"  {TEST_NAME} <{TEST_EMAIL}> ") == s.Identity(TEST_NAME, TEST_EMAIL)
    for text in ("ohne Adresse", "<nur@adresse>", "A <b> <c>"):
        with pytest.raises(UsageError):
            s.parse_identity(text)


@pytest.mark.parametrize("email", [
    "12345+name" + "@users.noreply.github.com",
    "name" + "@users.noreply.github.com",
    "ZAK256atGitHub" + "@users.noreply.github.com",
])
def test_noreply_identities_are_valid(email) -> None:
    s.validate_identity(s.Identity("ZAK256", email))


@pytest.mark.parametrize("name, email, reason", [
    ("Your Name", TEST_EMAIL, "Platzhalter"),
    ("ZAK256", "you" + "@example.com", "Platzhalter"),
    ("", TEST_EMAIL, "Name"),
    ("A <B>", TEST_EMAIL, "Name"),
    ("ZAK256", "jemand" + "@example.org", "No-Reply"),
    ("ZAK256", "x" + "@noreply.github.com", "No-Reply"),
    ("ZAK256", "-bad" + "@users.noreply.github.com", "No-Reply"),
])
def test_invalid_identities_are_rejected(name, email, reason) -> None:
    with pytest.raises(UsageError, match=reason):
        s.validate_identity(s.Identity(name, email))
