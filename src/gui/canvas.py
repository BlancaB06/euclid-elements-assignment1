"""Interactive PySide6 canvas for rendering Euclidean construction frames."""

from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from src.geometry_framework import Circle2D, Line2D, Point2D
from src.services import AnimationFrame, GeometricEntity, ProofStep


class ProofCanvas(QWidget):
    """Draws completed and active construction steps with normalized progress."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(640, 460)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._frame: AnimationFrame | None = None

    def set_frame(self, frame: AnimationFrame | None) -> None:
        """Update the displayed animation frame and trigger a repaint."""
        self._frame = frame
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.fillRect(self.rect(), QColor("#11161f"))

            if self._frame is None:
                return

            steps = [*self._frame.completed_steps, self._frame.step]
            bounds = self._compute_bounds(steps)
            if bounds is None:
                return

            min_x, max_x, min_y, max_y = bounds
            span_x = max(max_x - min_x, 1e-6)
            span_y = max(max_y - min_y, 1e-6)

            pad_x = 44.0
            pad_y = 36.0
            avail_w = max(self.width() - 2.0 * pad_x, 1.0)
            avail_h = max(self.height() - 2.0 * pad_y, 1.0)

            scale = min(avail_w / span_x, avail_h / span_y)
            center_x = 0.5 * (min_x + max_x)
            center_y = 0.5 * (min_y + max_y)
            mid_screen = QPointF(self.width() * 0.5, self.height() * 0.5)

            def to_screen(pt: Point2D) -> QPointF:
                return QPointF(
                    mid_screen.x() + (pt.x - center_x) * scale,
                    mid_screen.y() - (pt.y - center_y) * scale,
                )

            # Completed steps in muted slate/cyan.
            for step in self._frame.completed_steps:
                self._draw_step(painter, step, to_screen, scale, alpha=1.0, active=False)

            # Active step modulated by normalized progress.
            alpha = max(0.25, min(1.0, self._frame.progress))
            self._draw_step(painter, self._frame.step, to_screen, scale, alpha=alpha, active=True)
        finally:
            painter.end()

    @staticmethod
    def _compute_bounds(steps: list[ProofStep]) -> tuple[float, float, float, float] | None:
        points: list[tuple[float, float]] = []
        for step in steps:
            for entity in step.entities:
                if isinstance(entity, Point2D):
                    points.append((entity.x, entity.y))
                elif isinstance(entity, Circle2D):
                    r = entity.radius
                    points.extend(
                        [
                            (entity.center.x - r, entity.center.y - r),
                            (entity.center.x + r, entity.center.y + r),
                        ]
                    )
                elif isinstance(entity, Line2D):
                    points.extend([(entity.a.x, entity.a.y), (entity.b.x, entity.b.y)])

        if not points:
            return None

        return (
            min(p[0] for p in points),
            max(p[0] for p in points),
            min(p[1] for p in points),
            max(p[1] for p in points),
        )

    def _draw_step(
        self,
        painter: QPainter,
        step: ProofStep,
        to_screen,
        scale: float,
        *,
        alpha: float,
        active: bool,
    ) -> None:
        color = QColor("#4fd1c5") if active else QColor("#718096")
        color.setAlphaF(alpha)
        pen = QPen(color, 2.6 if active else 1.6)
        painter.setPen(pen)

        for entity in step.entities:
            self._draw_entity(painter, entity, to_screen, scale)

    @staticmethod
    def _draw_entity(
        painter: QPainter,
        entity: GeometricEntity,
        to_screen,
        scale: float,
    ) -> None:
        if isinstance(entity, Point2D):
            center = to_screen(entity)
            painter.drawEllipse(center, 4.5, 4.5)
            if entity.label:
                painter.drawText(center + QPointF(7.0, -5.0), entity.label)
        elif isinstance(entity, Circle2D):
            center = to_screen(entity.center)
            radius_px = entity.radius * scale
            painter.drawEllipse(center, radius_px, radius_px)
        elif isinstance(entity, Line2D):
            p_a = to_screen(entity.a)
            p_b = to_screen(entity.b)
            painter.drawLine(p_a, p_b)
            dx = p_b.x() - p_a.x()
            dy = p_b.y() - p_a.y()
            length = (dx * dx + dy * dy) ** 0.5
            if length > 1e-6:
                ux, uy = dx / length, dy / length
                ext_pen = QPen(painter.pen().color(), 1.0, Qt.PenStyle.DotLine)
                painter.setPen(ext_pen)
                painter.drawLine(
                    QPointF(p_a.x() - ux * 40.0, p_a.y() - uy * 40.0),
                    QPointF(p_b.x() + ux * 40.0, p_b.y() + uy * 40.0),
                )