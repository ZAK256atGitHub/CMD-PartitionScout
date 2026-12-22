"""Self test of the packaged application (Spec 038, T016; research R8)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from cmd_partitionscout import about_info, self_test

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def qapp():
    """problems() builds a QIcon, which needs a QApplication in this process."""
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def start(env_value: str | None) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
    env.pop(self_test.ENV_VARIABLE, None)
    if env_value is not None:
        env[self_test.ENV_VARIABLE] = env_value
    code = "from cmd_partitionscout.app import main; raise SystemExit(main())"
    return subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, encoding="utf-8",
                          errors="replace", timeout=60, check=False)


def test_self_test_from_the_sources_passes() -> None:
    result = start("1")
    assert result.returncode == 0, result.stdout + result.stderr
    count = len(about_info.license_notices())
    assert f"Selbsttest bestanden: CMD PartitionScout {about_info.application_version()}, {count} Lizenzhinweise" \
        in result.stdout


def test_requested_only_with_the_value_one() -> None:
    assert self_test.requested({"CMD_PS_SELBSTTEST": "1"})
    assert not self_test.requested({})
    assert not self_test.requested({"CMD_PS_SELBSTTEST": "0"})


def test_without_the_variable_the_self_test_does_not_run(monkeypatch) -> None:
    import cmd_partitionscout.app as app_module

    calls = []
    monkeypatch.delenv(self_test.ENV_VARIABLE, raising=False)
    monkeypatch.setattr(app_module.self_test, "run", lambda app: calls.append(app) or 0)
    monkeypatch.setattr(app_module, "QApplication", _FakeApp)
    monkeypatch.setattr(app_module, "MainWindow", _FakeWindow)
    monkeypatch.setattr(app_module, "configure_application", lambda app: None)
    assert app_module.main() == 42
    assert calls == []


class _FakeApp:
    def __init__(self, argv: list[str]) -> None:
        pass

    def exec(self) -> int:
        return 42


class _FakeWindow:
    def show(self) -> None:
        pass


def test_unknown_version_fails(monkeypatch) -> None:
    monkeypatch.setattr(about_info, "application_version", lambda: about_info.UNKNOWN)
    assert any("Version" in reason for reason in self_test.problems(frozen=False))


def test_missing_license_text_fails(monkeypatch) -> None:
    notices = about_info.license_notices()
    broken = about_info.LicenseNotice("Fehlt", "1", "X", "https://example.org", "fehlt.txt")
    monkeypatch.setattr(about_info, "license_notices", lambda: [*notices, broken])
    reasons = self_test.problems(frozen=False)
    assert reasons == ["Lizenztext fehlt: Fehlt (fehlt.txt)"]


def _plugins(tmp_path: Path, *names: str) -> Path:
    platforms = tmp_path / "plugins" / "platforms"
    platforms.mkdir(parents=True)
    for name in names:
        (platforms / name).write_bytes(b"")
    return tmp_path / "plugins"


def test_package_without_wayland_plugin_fails(tmp_path) -> None:
    plugin_dir = _plugins(tmp_path, "libqxcb.so", "libqoffscreen.so")
    assert self_test.missing_platform_plugins(plugin_dir) == ["wayland"]
    reasons = self_test.problems(frozen=True, plugin_dir=plugin_dir)
    assert reasons == ["Qt-Anbindung fehlt im Paket: wayland (libqwayland*.so)."]


def test_package_with_both_plugins_passes(tmp_path) -> None:
    plugin_dir = _plugins(tmp_path, "libqxcb.so", "libqwayland.so")
    assert self_test.problems(frozen=True, plugin_dir=plugin_dir) == []


@pytest.mark.parametrize("names", [(), ("libqwayland-egl.so",)])
def test_missing_xcb_is_reported(tmp_path, names) -> None:
    assert "xcb" in self_test.missing_platform_plugins(_plugins(tmp_path, *names))
