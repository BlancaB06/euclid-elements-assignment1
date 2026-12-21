"""Headless integration tests for ProofCanvas and EuclidMainWindow."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QRect
from PySide6.QtGui import QPaintEvent
from PySide6.QtWidgets import QApplication

from src.geometry_framework import Circle2D, Line2D, Point2D
from src.gui import EuclidMainWindow, ProofCanvas
from src.services import AnimationFrame, EuclidDAG, ProofStep, StepKind, build_euclid_catalog


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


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
    window = EuclidMainWindow(dag)
    window.show()
    qapp.processEvents()

    assert window._catalog_list.count() == 2
    assert window._animator is not None

    # Play -> Pause -> Play
    window._toggle_playback()
    assert window._playing is True
    assert window._play_btn.text() == "Pause"

    window._toggle_playback()
    assert window._playing is False
    assert window._play_btn.text() == "Play"

    window._toggle_playback()
    window._on_tick()
    assert window._animator.progress > 0.0

    # Scrub through start, middle, and end
    window._on_scrub(0)
    assert window._animator.step_index == 0
    window._on_scrub(500)
    assert window._animator.step_index >= 0
    window._on_scrub(1000)
    assert window._animator.step_index == len(window._animator.node.steps) - 1
    assert window._animator.progress == 1.0

    # Tick at end stops playback
    window._playing = True
    window._timer.start()
    window._on_tick()
    assert window._playing is False
    assert window._play_btn.text() == "Play"

    # Reset playback
    window._reset_playback()
    assert window._animator.step_index == 0
    assert window._animator.progress == 0.0

    # Switch proposition in catalog
    window._catalog_list.setCurrentRow(1)
    qapp.processEvents()
    assert window._animator.node.prop_id == "I.10"

    # Guard branches when no animator is present
    window._animator = None
    window._toggle_playback()
    window._reset_playback()
    window._on_tick()
    window._on_scrub(250)

    # Empty selection guard
    window._on_proposition_selected(None, None)
    window.close()


def test_main_window_empty_dag_branch(qapp: QApplication) -> None:
    window = EuclidMainWindow(EuclidDAG())
    assert window._catalog_list.count() == 0
    assert window._animator is None
    window.close()