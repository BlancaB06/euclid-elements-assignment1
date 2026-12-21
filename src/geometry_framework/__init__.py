"""Public exports for the custom Euclidean geometry framework."""

from .errors import GeometryValidationError
from .primitives import (
    EPS,
    Circle2D,
    Line2D,
    Point2D,
    Vec2,
    intersect_circles,
    intersect_line_circle,
    intersect_lines,
    orientation,
)

__all__ = [
    "EPS",
    "Circle2D",
    "GeometryValidationError",
    "Line2D",
    "Point2D",
    "Vec2",
    "intersect_circles",
    "intersect_line_circle",
    "intersect_lines",
    "orientation",
]