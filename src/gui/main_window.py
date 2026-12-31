from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSlider,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.services import AnimationFrame, EuclidDAG, ProofAnimator, ProofNode

from .canvas import ProofCanvas


class EuclidMainWindow(QMainWindow):
    """Master/detail desktop window reflecting Euclid's dependency tree and wireframe."""

    def __init__(self, dag: EuclidDAG, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Euclid's Elements Explorer")
        self.resize(1360, 840)

        self._dag = dag
        self._animator: ProofAnimator | None = None
        self._playing = False

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_tick)

        self._main_header = QLabel("EUCLID'S ELEMENTS — BOOK I DEPENDENCY EXPLORER")
        self._main_header.setStyleSheet("font-weight: 600; padding: 2px 0;")

        self._master_sub_header = QLabel("Sub-header: Dependency Tree (Roots → Proofs)")
        self._catalog_tree = QTreeWidget()
        self._catalog_tree.setHeaderHidden(True)
        self._catalog_tree.setMinimumWidth(260)
        self._catalog_tree.setIndentation(12)
        self._catalog_tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._catalog_tree.setTextElideMode(Qt.TextElideMode.ElideNone)
        self._catalog_tree.header().setStretchLastSection(False)
        self._catalog_tree.header().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self._master_sub_footer = QLabel("Sub-footer: 0 nodes")

        self._detail_sub_header = QLabel("Select a proposition")
        self._detail_sub_header.setStyleSheet("font-weight: 600;")
        self._deps_label = QLabel("Prerequisites: -")
        self._deps_label.setWordWrap(True)

        self._statement_scroll = QScrollArea()
        self._statement_scroll.setWidgetResizable(True)
        self._statement_scroll.setMinimumHeight(44)
        self._statement_scroll.setMaximumHeight(64)
        self._statement_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self._statement_label = QLabel("")
        self._statement_label.setWordWrap(True)
        self._statement_label.setAlignment(
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft
        )
        self._statement_scroll.setWidget(self._statement_label)

        self._canvas = ProofCanvas()
        self._canvas.setMinimumHeight(420)

        self._steps_list = QListWidget()
        self._steps_list.setMinimumHeight(96)
        self._steps_list.setMaximumHeight(136)

        self._step_label = QLabel("Step: -")
        self._step_label.setMinimumHeight(24)
        self._step_label.setWordWrap(True)

        self._play_btn = QPushButton("Play")
        self._play_btn.setMinimumWidth(84)
        self._reset_btn = QPushButton("Reset")
        self._reset_btn.setMinimumWidth(84)
        self._scrubber = QSlider(Qt.Orientation.Horizontal)
        self._scrubber.setRange(0, 1000)

        self._detail_sub_footer = QLabel("Sub-footer: Algorithm playback")
        self._main_footer = QLabel("Main footer: 3-tier architecture • DAG-driven proofs")

        self._build_layout()
        self._wire_signals()
        self._populate_catalog()

    def _build_layout(self) -> None:
        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(12, 10, 12, 10)
        outer.setSpacing(8)
        outer.addWidget(self._main_header)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        left_widget = QWidget()
        left_panel = QVBoxLayout(left_widget)
        left_panel.setContentsMargins(0, 0, 6, 0)
        left_panel.setSpacing(6)
        left_panel.addWidget(self._master_sub_header)
        left_panel.addWidget(self._catalog_tree, stretch=1)
        left_panel.addWidget(self._master_sub_footer)

        right_content = QWidget()
        right_panel = QVBoxLayout(right_content)
        right_panel.setContentsMargins(6, 0, 4, 0)
        right_panel.setSpacing(8)
        right_panel.addWidget(self._detail_sub_header)
        right_panel.addWidget(self._deps_label)
        right_panel.addWidget(self._statement_scroll)
        right_panel.addWidget(self._canvas, stretch=5)
        right_panel.addWidget(self._steps_list, stretch=1)
        right_panel.addWidget(self._step_label)

        controls = QHBoxLayout()
        controls.setSpacing(8)
        controls.addWidget(self._play_btn)
        controls.addWidget(self._reset_btn)
        controls.addWidget(self._scrubber, stretch=1)
        right_panel.addLayout(controls)
        right_panel.addWidget(self._detail_sub_footer)

        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        right_scroll.setWidget(right_content)

        splitter.addWidget(left_widget)
        splitter.addWidget(right_scroll)
        splitter.setSizes([310, 1050])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        outer.addWidget(splitter, stretch=1)
        outer.addWidget(self._main_footer)
        self.setCentralWidget(root)

    def _wire_signals(self) -> None:
        self._catalog_tree.currentItemChanged.connect(self._on_proposition_selected)
        self._play_btn.clicked.connect(self._toggle_playback)
        self._reset_btn.clicked.connect(self._reset_playback)
        self._scrubber.sliderMoved.connect(self._on_scrub)

    def _visual_parent_id(
        self,
        node: ProofNode,
        items_by_id: dict[str, QTreeWidgetItem],
        max_depth: int = 4,
    ) -> str | None:
        if not node.prerequisites:
            return None
        parent_id = node.prerequisites[-1]
        if parent_id not in items_by_id:
            return None

        # Plafonează adâncimea vizuală pentru lanțurile lungi (ex. I.22 -> I.25)
        chain = [parent_id]
        seen = {node.prop_id, parent_id}
        curr = parent_id
        while True:
            curr_node = self._dag.get(curr)
            if not curr_node.prerequisites:
                break
            nxt = curr_node.prerequisites[-1]
            if nxt not in items_by_id or nxt in seen:
                break
            chain.append(nxt)
            seen.add(nxt)
            curr = nxt

        if len(chain) <= max_depth:
            return parent_id
        return chain[max_depth - 1]

    def _populate_catalog(self) -> None:
        nodes = self._dag.all_nodes()
        items_by_id: dict[str, QTreeWidgetItem] = {}

        for node in nodes:
            item = QTreeWidgetItem([f"{node.prop_id} — {node.title}"])
            item.setData(0, Qt.ItemDataRole.UserRole, node.prop_id)
            items_by_id[node.prop_id] = item

        for node in nodes:
            item = items_by_id[node.prop_id]
            parent_id = self._visual_parent_id(node, items_by_id, max_depth=4)
            if parent_id and parent_id in items_by_id:
                items_by_id[parent_id].addChild(item)
            else:
                self._catalog_tree.addTopLevelItem(item)

        self._catalog_tree.expandAll()
        self._master_sub_footer.setText(f"Sub-footer: {len(nodes)} nodes in DAG")

        if self._catalog_tree.topLevelItemCount() > 0:
            self._catalog_tree.setCurrentItem(self._catalog_tree.topLevelItem(0))

    def _on_proposition_selected(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        if current is None:
            return
        prop_id = str(current.data(0, Qt.ItemDataRole.UserRole))
        node: ProofNode = self._dag.get(prop_id)
        self._animator = ProofAnimator(node)
        self._playing = False
        self._timer.stop()
        self._play_btn.setText("Play")

        self._detail_sub_header.setText(f"Book {node.book}, {node.prop_id}: {node.title}")
        deps = ", ".join(node.prerequisites) if node.prerequisites else "None (Root)"
        self._deps_label.setText(f"Prerequisites: {deps}")
        self._statement_label.setText(node.statement)

        self._steps_list.clear()
        for idx, step in enumerate(node.steps, start=1):
            self._steps_list.addItem(f"{idx}. {step.title} [{step.justification}]")

        self._apply_frame(self._animator.current_frame())

    def _toggle_playback(self) -> None:
        if self._animator is None:
            return
        if self._playing:
            self._playing = False
            self._timer.stop()
            self._play_btn.setText("Play")
        else:
            if (
                self._animator.step_index == len(self._animator.node.steps) - 1
                and self._animator.progress >= 1.0
            ):
                self._animator.reset()
            self._playing = True
            self._timer.start()
            self._play_btn.setText("Pause")

    def _reset_playback(self) -> None:
        self._playing = False
        self._timer.stop()
        self._play_btn.setText("Play")
        if self._animator is None:
            return
        self._apply_frame(self._animator.reset())

    def _on_scrub(self, value: int) -> None:
        if self._animator is None:
            return
        total_steps = len(self._animator.node.steps)
        if total_steps == 0:
            return
        ratio = max(0.0, min(1.0, value / 1000.0))
        scaled = ratio * total_steps
        step_index = min(total_steps - 1, int(scaled))
        progress = 1.0 if value >= 1000 else scaled - step_index
        self._apply_frame(self._animator.seek(step_index, progress))

    def _on_tick(self) -> None:
        if self._animator is None:
            self._playing = False
            self._timer.stop()
            self._play_btn.setText("Play")
            return

        dt_s = self._timer.interval() / 1000.0
        frame = self._animator.advance(dt_s)
        self._apply_frame(frame)

        at_end = (
            frame.step_index == len(self._animator.node.steps) - 1
            and frame.progress >= 1.0
        )
        if at_end:
            self._playing = False
            self._timer.stop()
            self._play_btn.setText("Play")

    def _apply_frame(self, frame: AnimationFrame) -> None:
        self._canvas.set_frame(frame)
        self._step_label.setText(
            f"Step {frame.step_index + 1}/{frame.total_steps}: {frame.step.title} "
            f"({frame.progress * 100:.0f}%)"
        )
        self._steps_list.setCurrentRow(frame.step_index)

        total_steps = max(1, frame.total_steps)
        overall = (frame.step_index + frame.progress) / total_steps
        slider_pos = int(max(0.0, min(1.0, overall)) * 1000)
        self._scrubber.blockSignals(True)
        self._scrubber.setValue(slider_pos)
        self._scrubber.blockSignals(False)