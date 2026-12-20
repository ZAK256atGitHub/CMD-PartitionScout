"""Sample of damaged images in the main window (Spec 025 FR-009a, research R7).

It is only checked that partition table, DevBlock view, graphic and the
„Analyse“ tab are built without an exception and the file can be closed
again. Whether they are drawn correctly is not checked by these tests.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import mutations  # noqa: E402
from mutations import prepare  # noqa: E402
from test_main_window import _close, _lun_window  # noqa: E402

SAMPLES = [m for m in mutations.CATALOG if m.gui_sample]


@pytest.mark.parametrize("mutation", SAMPLES, ids=lambda m: m.name)
def test_gui_sample(pristine_image, tmp_path: Path, monkeypatch, mutation) -> None:
    path = prepare(mutation, pristine_image(mutation.scenario), tmp_path / "mutated")

    # Otherwise exceptions in Qt slots only end up on stderr, and the test would stay green.
    raised: list[BaseException] = []
    monkeypatch.setattr(sys, "excepthook", lambda kind, value, trace: raised.append(value))

    app, window = _lun_window(monkeypatch, path)
    try:
        assert window.partition_table_view.rowCount() >= 0
        assert window.disk_view.disks
        for index in range(window.top_tabs.count()):
            window.top_tabs.setCurrentIndex(index)
            app.processEvents()
        window.resize(700, 500)
        app.processEvents()
    finally:
        _close(window)
        app.processEvents()
    assert not raised, f"{mutation.name}: {raised!r}"
