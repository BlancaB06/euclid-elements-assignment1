"""Headless integration tests for ProofCanvas and EuclidMainWindow."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QPaintEvent
from PySide6.QtWidgets import QApplication, QTreeWidgetItem

from src.geometry_framework import Circle2D, Line2D, Point2D
from src.gui import EuclidMainWindow, ProofCanvas
from src.services import AnimationFrame, EuclidDAG, ProofStep, StepKind, build_euclid_catalog


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _first_child_item(window: EuclidMainWindow) -> QTreeWidgetItem:
    tree = window._catalog_tree
    for i in range(tree.topLevelItemCount()):
        root_item = tree.topLevelItem(i)
        if root_item is not None and root_item.childCount() > 0:
            child = root_item.child(0)
            if child is not None:
                return child
    raise AssertionError("Expected at least one child item in the catalog dependency tree.")


def _tick_window(window: EuclidMainWindow) -> None:
    for attr in ("_on_tick", "_on_timer_tick", "_advance_animation", "_on_timeout"):
        handler = getattr(window, attr, None)
        if callable(handler):
            handler()
            return
    window._timer.timeout.emit()


def test_proof_canvas_renders_entities_and_empty_state(qapp: QApplication) -> None:
    canvas = ProofCanvas()
    canvas.resize(640, 420)

    canvas.paintEvent(QPaintEvent(QRect(0, 0, 640, 420)))

    completed = ProofStep(
        step_id="S0",
        title="Base",
        justification="Given",
        kind=StepKind.GIVEN,
        entities=(Point2D(0.0, 0.0, ""), Line2D(Point2D(0.0, 0.0), Point2D(2.0, 0.0))),
    )
    active = ProofStep(
        step_id="S1",
        title="Circle",
        justification="Postulate 3",
        kind=StepKind.CIRCLE,
        entities=(Point2D(1.0, 1.0, "P"), Circle2D(Point2D(0.0, 0.0, "A"), 2.0)),
    )
    frame = AnimationFrame(
        prop_id="I.1",
        step_index=1,
        total_steps=2,
        progress=0.5,
        step=active,
        completed_steps=(completed,),
    )

    canvas.set_frame(frame)
    canvas.paintEvent(QPaintEvent(QRect(0, 0, 640, 420)))
    assert canvas._frame == frame
    qapp.processEvents()


def test_main_window_selection_playback_scrub_and_reset(qapp: QApplication) -> None:
    dag = build_euclid_catalog()
    expected_total = len(dag.all_nodes())
    window = EuclidMainWindow(dag)
    window.show()
    qapp.processEvents()

    assert window._catalog_tree.topLevelItemCount() >= 1
    assert str(expected_total) in window._master_sub_footer.text()
    animator = window._animator
    assert animator is not None

    # Play -> Pause -> Play
    window._toggle_playback()
    assert window._playing is True
    assert window._play_btn.text() == "Pause"

    window._toggle_playback()
    assert window._playing is False
    assert window._play_btn.text() == "Play"

    window._toggle_playback()
    _tick_window(window)
    assert animator.progress > 0.0

    # Scrub through start, middle, and end
    window._on_scrub(0)
    assert animator.step_index == 0
    window._on_scrub(500)
    assert animator.step_index >= 0
    window._on_scrub(1000)
    assert animator.step_index == len(animator.node.steps) - 1
    assert animator.progress == 1.0

    # Tick at end stops playback
    window._playing = True
    window._timer.start()
    _tick_window(window)
    assert window._playing is False
    assert window._play_btn.text() == "Play"

    # Reset playback
    window._reset_playback()
    assert animator.step_index == 0
    assert animator.progress == 0.0

    # Switch to a child proposition in the dependency tree
    child_item = _first_child_item(window)
    window._catalog_tree.setCurrentItem(child_item)
    qapp.processEvents()
    selected_animator = window._animator
    assert selected_animator is not None
    assert selected_animator.node.prop_id == str(child_item.data(0, Qt.ItemDataRole.UserRole))

    # Guard branches when no animator is present
    window._animator = None
    window._toggle_playback()
    window._reset_playback()
    _tick_window(window)
    window._on_scrub(250)

    # Empty selection guard
    window._on_proposition_selected(None, None)
    window.close()


def test_main_window_empty_dag_branch(qapp: QApplication) -> None:
    window = EuclidMainWindow(EuclidDAG())
    assert window._catalog_tree.topLevelItemCount() == 0
    assert "0" in window._master_sub_footer.text()
    assert window._animator is None
    window.close()

def test_main_window_replay_from_end_and_selection_stops_timer(qapp: QApplication) -> None:
    dag = build_euclid_catalog()
    window = EuclidMainWindow(dag)
    window.show()
    qapp.processEvents()

    assert window._animator is not None
    window._on_scrub(1000)
    window._toggle_playback()
    assert window._playing is True
    assert window._animator.step_index == 0

    child_item = _first_child_item(window)
    window._catalog_tree.setCurrentItem(child_item)
    qapp.processEvents()
    assert window._playing is False
    assert window._play_btn.text() == "Play"

    window._animator = None
    window._playing = True
    window._timer.start()
    window._on_tick()
    assert window._playing is False
    assert not window._timer.isActive()
    window.close()