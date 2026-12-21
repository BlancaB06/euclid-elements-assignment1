"""Master/detail desktop window for exploring Euclid's Elements."""

from __future__ import annotations

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from src.services import AnimationFrame, EuclidDAG, ProofAnimator, ProofNode

from .canvas import ProofCanvas


class EuclidMainWindow(QMainWindow):
    """Main window connecting the DAG proposition catalog to playback controls."""

    def __init__(self, dag: EuclidDAG, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Euclid's Elements Explorer")
        self.resize(1040, 620)

        self._dag = dag
        self._animator: ProofAnimator | None = None
        self._playing = False

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_tick)

        self._catalog_list = QListWidget()
        self._title_label = QLabel("Select a proposition")
        self._statement_label = QLabel("")
        self._statement_label.setWordWrap(True)
        self._step_label = QLabel("Step: -")

        self._play_btn = QPushButton("Play")
        self._reset_btn = QPushButton("Reset")
        self._scrubber = QSlider(Qt.Orientation.Horizontal)
        self._scrubber.setRange(0, 1000)

        self._canvas = ProofCanvas()

        self._build_layout()
        self._wire_signals()
        self._populate_catalog()

    def _build_layout(self) -> None:
        root = QWidget()
        layout = QHBoxLayout(root)

        left_panel = QVBoxLayout()
        left_panel.addWidget(QLabel("Propositions (DAG Order)"))
        left_panel.addWidget(self._catalog_list)
        layout.addLayout(left_panel, stretch=1)

        right_panel = QVBoxLayout()
        right_panel.addWidget(self._title_label)
        right_panel.addWidget(self._statement_label)
        right_panel.addWidget(self._canvas, stretch=1)
        right_panel.addWidget(self._step_label)

        controls = QHBoxLayout()
        controls.addWidget(self._play_btn)
        controls.addWidget(self._reset_btn)
        controls.addWidget(self._scrubber, stretch=1)
        right_panel.addLayout(controls)

        layout.addLayout(right_panel, stretch=3)
        self.setCentralWidget(root)

    def _wire_signals(self) -> None:
        self._catalog_list.currentItemChanged.connect(self._on_proposition_selected)
        self._play_btn.clicked.connect(self._toggle_playback)
        self._reset_btn.clicked.connect(self._reset_playback)
        self._scrubber.sliderMoved.connect(self._on_scrub)

    def _populate_catalog(self) -> None:
        for node in self._dag.all_nodes():
            item = QListWidgetItem(f"{node.prop_id} — {node.title}")
            item.setData(Qt.ItemDataRole.UserRole, node.prop_id)
            self._catalog_list.addItem(item)

        if self._catalog_list.count() > 0:
            self._catalog_list.setCurrentRow(0)

    def _on_proposition_selected(
        self,
        current: QListWidgetItem | None,
        _previous: QListWidgetItem | None,
    ) -> None:
        if current is None:
            return
        prop_id = str(current.data(Qt.ItemDataRole.UserRole))
        node: ProofNode = self._dag.get(prop_id)
        self._animator = ProofAnimator(node)
        self._playing = False
        self._timer.stop()
        self._play_btn.setText("Play")

        self._title_label.setText(f"Book {node.book}, Prop {node.prop_id}: {node.title}")
        self._statement_label.setText(node.statement)
        self._apply_frame(self._animator.current_frame())

    def _toggle_playback(self) -> None:
        if self._animator is None:
            return
        self._playing = not self._playing
        if self._playing:
            self._play_btn.setText("Pause")
            self._timer.start()
        else:
            self._play_btn.setText("Play")
            self._timer.stop()

    def _reset_playback(self) -> None:
        if self._animator is None:
            return
        self._playing = False
        self._timer.stop()
        self._play_btn.setText("Play")
        self._apply_frame(self._animator.reset())

    def _on_tick(self) -> None:
        if self._animator is None:
            return
        frame = self._animator.advance(self._timer.interval() / 1000.0)
        self._apply_frame(frame)
        if frame.step_index == frame.total_steps - 1 and frame.progress >= 1.0:
            self._playing = False
            self._timer.stop()
            self._play_btn.setText("Play")

    def _on_scrub(self, value: int) -> None:
        if self._animator is None:
            return
        total = len(self._animator.node.steps)
        normalized = value / 1000.0
        scaled = normalized * total
        step_idx = min(total - 1, int(scaled))
        progress = 1.0 if step_idx == total - 1 and normalized >= 1.0 else scaled - step_idx
        self._apply_frame(self._animator.seek(step_idx, progress))

    def _apply_frame(self, frame: AnimationFrame) -> None:
        self._canvas.set_frame(frame)
        self._step_label.setText(
            f"Step {frame.step_index + 1}/{frame.total_steps}: "
            f"{frame.step.title} — {frame.step.justification}"
        )
        total = frame.total_steps
        overall = (frame.step_index + frame.progress) / total
        self._scrubber.blockSignals(True)
        self._scrubber.setValue(int(overall * 1000))
        self._scrubber.blockSignals(False)
