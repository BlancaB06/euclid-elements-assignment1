"""Core 2D Euclidean primitives and algebraic operations built from scratch."""

from __future__ import annotations

from dataclasses import dataclass
import math

from .errors import GeometryValidationError

EPS: float = 1e-9


def _validate_finite_number(value: object, name: str) -> float:
    """Validate that *value* is a real finite number (excluding booleans)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise GeometryValidationError(
            f"{name} must be a finite number, got {type(value).__name__}."
        )
    numeric = float(value)
    if not math.isfinite(numeric):
        raise GeometryValidationError(f"{name} must be finite, got {numeric}.")
    return numeric


@dataclass(frozen=True)
class Vec2:
    """Immutable 2D Euclidean vector."""

    x: float
    y: float

    def __post_init__(self) -> None:
        vx = _validate_finite_number(self.x, "x")
        vy = _validate_finite_number(self.y, "y")
        object.__setattr__(self, "x", vx)
        object.__setattr__(self, "y", vy)

    def __add__(self, other: Vec2) -> Vec2:
        if not isinstance(other, Vec2):
            raise GeometryValidationError("Can only add Vec2 to Vec2.")
        return Vec2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Vec2) -> Vec2:
        if not isinstance(other, Vec2):
            raise GeometryValidationError("Can only subtract Vec2 from Vec2.")
        return Vec2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> Vec2:
        factor = _validate_finite_number(scalar, "scalar")
        return Vec2(self.x * factor, self.y * factor)

    def __rmul__(self, scalar: float) -> Vec2:
        return self * scalar

    def dot(self, other: Vec2) -> float:
        """Compute the dot product with *other*."""
        if not isinstance(other, Vec2):
            raise GeometryValidationError("Dot product requires another Vec2.")
        return self.x * other.x + self.y * other.y

    def cross(self, other: Vec2) -> float:
        """Compute the 2D scalar cross product (z-component) with *other*."""
        if not isinstance(other, Vec2):
            raise GeometryValidationError("Cross product requires another Vec2.")
        return self.x * other.y - self.y * other.x

    def norm_sq(self) -> float:
        """Return squared Euclidean length."""
        return self.dot(self)

    def norm(self) -> float:
        """Return Euclidean length."""
        return math.hypot(self.x, self.y)

    def normalized(self, eps: float = EPS) -> Vec2:
        """Return unit vector in the same direction or raise if near zero."""
        length = self.norm()
        if length <= eps:
            raise GeometryValidationError("Cannot normalize a zero-length vector.")
        return Vec2(self.x / length, self.y / length)

    def perpendicular(self) -> Vec2:
        """Return a 90-degree counterclockwise rotated vector."""
        return Vec2(-self.y, self.x)