"""Integration tests for the application entry point in src/main.py."""

from __future__ import annotations

import sys

import pytest

import src.main as app_main
from src.services import EuclidDAG


def test_app_main_entry_point(monkeypatch: pytest.MonkeyPatch) -> None:
    created: dict[str, object] = {}

    class DummyApp:
        def __init__(self, argv: list[str]) -> None:
            created["argv"] = argv

        def exec(self) -> int:
            return 0

    class DummyWindow:
        def __init__(self, dag: EuclidDAG) -> None:
            created["dag"] = dag

        def show(self) -> None:
            created["shown"] = True

    monkeypatch.setattr(app_main, "QApplication", DummyApp)
    monkeypatch.setattr(app_main, "EuclidMainWindow", DummyWindow)

    rc_default = app_main.main()
    assert rc_default == 0
    assert created["argv"] == sys.argv
    assert isinstance(created["dag"], EuclidDAG)
    assert created["shown"] is True

    rc_custom = app_main.main(["prog"])
    assert rc_custom == 0
    assert created["argv"] == ["prog"]

def test_app_main_script_execution(monkeypatch: pytest.MonkeyPatch) -> None:
    import runpy

    created: dict[str, object] = {}

    class DummyApp:
        def __init__(self, argv: list[str]) -> None:
            created["argv"] = argv

        def exec(self) -> int:
            return 0

    class DummyWindow:
        def __init__(self, dag: EuclidDAG) -> None:
            created["dag"] = dag

        def show(self) -> None:
            created["shown"] = True

    monkeypatch.setattr("PySide6.QtWidgets.QApplication", DummyApp)
    monkeypatch.setattr("src.gui.EuclidMainWindow", DummyWindow)

    with pytest.raises(SystemExit) as exc_info:
        runpy.run_path(str(app_main.__file__), run_name="__main__")

    assert exc_info.value.code == 0
    assert created["shown"] is True