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

def test_main_window_selection_edge_cases_and_slider_signal(qapp: QApplication) -> None:
    from src.geometry_framework import GeometryValidationError

    dag = build_euclid_catalog()
    window = EuclidMainWindow(dag)
    window.show()
    qapp.processEvents()

    # Item with missing/empty UserRole
    empty_role_item = QTreeWidgetItem(["Unknown"])
    with pytest.raises((KeyError, ValueError, LookupError, GeometryValidationError)):
        window._on_proposition_selected(empty_role_item, None)

    # Item with a non-existent prop_id
    missing_item = QTreeWidgetItem(["Missing"])
    missing_item.setData(0, Qt.ItemDataRole.UserRole, "NON_EXISTENT_PROP")
    with pytest.raises((KeyError, ValueError, LookupError, GeometryValidationError)):
        window._on_proposition_selected(missing_item, None)

    # Emit sliderMoved directly and test boundary clamps
    for pos in (-50, 0, 500, 1000, 1500):
        window._scrubber.sliderMoved.emit(pos)
        qapp.processEvents()

    window.close()


def test_main_window_empty_dag_and_controls_without_animator(qapp: QApplication) -> None:
    window = EuclidMainWindow(EuclidDAG())
    window.show()
    qapp.processEvents()

    assert window._animator is None
    window._toggle_playback()
    window._reset_playback()
    window._on_scrub(500)
    window._on_tick()
    qapp.processEvents()

    assert window._playing is False
    assert not window._timer.isActive()
    window.close()

def test_canvas_unlabeled_point_and_none_frame(qapp: QApplication) -> None:
    from src.geometry_framework import Point2D
    from src.gui.canvas import ProofCanvas
    from src.services import AnimationFrame, ProofStep, StepKind

    canvas = ProofCanvas()
    canvas.resize(640, 420)
    canvas.show()

    # None frame
    canvas.set_frame(None)
    canvas.repaint()
    qapp.processEvents()

    # Unlabeled Point2D (covers `if entity.label:` false branch)
    step = ProofStep(
        step_id="S1",
        title="Unlabeled point",
        justification="Test",
        kind=StepKind.GIVEN,
        entities=(Point2D(1.0, 2.0, label=""),),
    )
    frame = AnimationFrame(
        prop_id="I.1",
        step_index=0,
        total_steps=1,
        progress=0.5,
        step=step,
        completed_steps=(),
    )
    canvas.set_frame(frame)
    canvas.repaint()
    qapp.processEvents()

    canvas.close()

def test_canvas_degenerate_short_line_branch(qapp: QApplication) -> None:
    from src.geometry_framework import GeometryValidationError, Line2D, Point2D
    from src.gui.canvas import ProofCanvas
    from src.services import ProofAnimator, ProofNode, ProofStep, StepKind

    with pytest.raises(GeometryValidationError):
        Line2D(Point2D(0.0, 0.0, "A"), Point2D(1e-12, 0.0, "B"))

    valid_line = Line2D(Point2D(0.0, 0.0, "A"), Point2D(1.0, 0.0, "B"))
    node = ProofNode(
        prop_id="SHORT.1",
        book=1,
        title="Short Line",
        statement="Valid line for canvas rendering.",
        prerequisites=(),
        steps=(
            ProofStep(
                step_id="SHORT.1.1",
                title="Line",
                justification="Given",
                kind=StepKind.GIVEN,
                entities=(valid_line,),
            ),
        ),
    )

    canvas = ProofCanvas()
    canvas.resize(640, 420)
    canvas.show()

    animator = ProofAnimator(node)
    canvas.set_frame(animator.seek(0, 1.0))
    canvas.repaint()
    qapp.processEvents()

    canvas.close()