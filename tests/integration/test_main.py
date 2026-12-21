"""Integration tests for the application entry point in src/main.py."""

from __future__ import annotations

import runpy
import sys
import types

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

    fake_qt = types.SimpleNamespace(QApplication=DummyApp)
    fake_gui = types.SimpleNamespace(EuclidMainWindow=DummyWindow)
    monkeypatch.setitem(sys.modules, "PySide6.QtWidgets", fake_qt)
    monkeypatch.setitem(sys.modules, "src.gui", fake_gui)
    monkeypatch.delitem(sys.modules, "src.main", raising=False)

    with pytest.raises(SystemExit) as exc_info:
        runpy.run_module("src.main", run_name="__main__")

    assert exc_info.value.code == 0
    assert created["shown"] is True