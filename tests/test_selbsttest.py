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


def start(env_value: str | None, **variables: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", **variables}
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
    assert self_test.missing_platform_plugins(plugin_dir, "linux") == ["wayland"]
    reasons = self_test.problems(frozen=True, plugin_dir=plugin_dir, system="linux")
    assert reasons == ["Qt-Anbindung fehlt im Paket: wayland (libqwayland*.so)."]


def test_package_with_both_plugins_passes(tmp_path) -> None:
    plugin_dir = _plugins(tmp_path, "libqxcb.so", "libqwayland.so")
    assert self_test.problems(frozen=True, plugin_dir=plugin_dir, system="linux") == []


@pytest.mark.parametrize("names", [(), ("libqwayland-egl.so",)])
def test_missing_xcb_is_reported(tmp_path, names) -> None:
    assert "xcb" in self_test.missing_platform_plugins(_plugins(tmp_path, *names), "linux")


# --- Windows (Spec 040 T016, data-model.md SelfTestReport) ---------------------------

def test_windows_package_needs_the_windows_plugin(tmp_path) -> None:
    plugin_dir = _plugins(tmp_path, "qoffscreen.dll")
    assert self_test.problems(frozen=True, plugin_dir=plugin_dir, system="windows") == [
        "Qt-Anbindung fehlt im Paket: windows (qwindows.dll)."]
    (plugin_dir / "platforms" / "qwindows.dll").write_bytes(b"")
    assert self_test.problems(frozen=True, plugin_dir=plugin_dir, system="windows") == []


def test_macos_package_needs_the_cocoa_plugin(tmp_path) -> None:
    plugin_dir = _plugins(tmp_path, "libqoffscreen.dylib")
    assert self_test.problems(frozen=True, plugin_dir=plugin_dir, system="macos") == [
        "Qt-Anbindung fehlt im Paket: cocoa (libqcocoa.dylib)."]
    (plugin_dir / "platforms" / "libqcocoa.dylib").write_bytes(b"")
    assert self_test.problems(frozen=True, plugin_dir=plugin_dir, system="macos") == []


def test_plugin_folder_per_system() -> None:
    assert self_test.qt_plugin_dir("linux").parts[-3:] == ("PySide6", "Qt", "plugins")
    assert self_test.qt_plugin_dir("macos") == self_test.qt_plugin_dir("linux")
    assert self_test.qt_plugin_dir("windows").parts[-2:] == ("PySide6", "plugins")
    # The folder of the running system exists, so the paths fit the real wheel.
    assert self_test.missing_platform_plugins(self_test.qt_plugin_dir()) == []


def test_report_file_has_the_same_text_as_the_output(tmp_path) -> None:
    target = tmp_path / "Bericht.txt"
    result = start("1", CMD_PS_SELBSTTEST_BERICHT=str(target))
    assert result.returncode == 0, result.stdout + result.stderr
    text = target.read_text(encoding="utf-8")
    assert text.startswith("Selbsttest bestanden:") and text in result.stdout


class _LoopApp:
    def quit(self) -> None:
        pass

    def exec(self) -> int:
        return 0


@pytest.mark.parametrize(("reasons", "code", "first"), [
    ([], 0, "Selbsttest bestanden:"), (["App-Symbol fehlt."], 1, "Selbsttest fehlgeschlagen:\n  App-Symbol fehlt.")])
def test_without_a_console_the_report_is_written(tmp_path, monkeypatch, reasons, code, first) -> None:
    target = tmp_path / "Bericht.txt"
    monkeypatch.setenv(self_test.REPORT_VARIABLE, str(target))
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(self_test, "problems", lambda: reasons)
    monkeypatch.setattr(self_test.QTimer, "singleShot", lambda delay, function: None)
    assert self_test.run(_LoopApp()) == code
    assert target.read_text(encoding="utf-8").startswith(first)


def test_a_report_that_cannot_be_written_fails(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv(self_test.REPORT_VARIABLE, str(tmp_path / "missing" / "Bericht.txt"))
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(self_test, "problems", lambda: [])
    monkeypatch.setattr(self_test.QTimer, "singleShot", lambda delay, function: None)
    assert self_test.run(_LoopApp()) == 1
