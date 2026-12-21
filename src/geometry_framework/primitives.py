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
    
@dataclass(frozen=True)
class Point2D:
    """Immutable 2D Euclidean point."""

    x: float
    y: float
    label: str = ""

    def __post_init__(self) -> None:
        px = _validate_finite_number(self.x, "x")
        py = _validate_finite_number(self.y, "y")
        if not isinstance(self.label, str):
            raise GeometryValidationError("label must be a string.")
        object.__setattr__(self, "x", px)
        object.__setattr__(self, "y", py)

    def to_vec(self) -> Vec2:
        """Convert point to position vector from origin."""
        return Vec2(self.x, self.y)

    def translate(self, offset: Vec2, label: str | None = None) -> Point2D:
        """Translate point by *offset* vector."""
        if not isinstance(offset, Vec2):
            raise GeometryValidationError("offset must be a Vec2.")
        next_label = self.label if label is None else label
        return Point2D(self.x + offset.x, self.y + offset.y, next_label)

    def distance_to(self, other: Point2D) -> float:
        """Euclidean distance to *other*."""
        if not isinstance(other, Point2D):
            raise GeometryValidationError("other must be a Point2D.")
        return math.hypot(self.x - other.x, self.y - other.y)

    def is_close(self, other: Point2D, eps: float = EPS) -> bool:
        """Check whether *other* lies within *eps* of this point."""
        return self.distance_to(other) <= eps

    def midpoint(self, other: Point2D, label: str = "") -> Point2D:
        """Compute midpoint between this point and *other*."""
        if not isinstance(other, Point2D):
            raise GeometryValidationError("other must be a Point2D.")
        return Point2D((self.x + other.x) * 0.5, (self.y + other.y) * 0.5, label)


@dataclass(frozen=True)
class Line2D:
    """Infinite 2D line defined by two distinct points."""

    a: Point2D
    b: Point2D

    def __post_init__(self) -> None:
        if not isinstance(self.a, Point2D) or not isinstance(self.b, Point2D):
            raise GeometryValidationError("Line2D endpoints must be Point2D instances.")
        if self.a.is_close(self.b):
            raise GeometryValidationError("Line2D requires two distinct points.")

    def direction(self) -> Vec2:
        """Return unit direction vector from *a* to *b*."""
        return (self.b.to_vec() - self.a.to_vec()).normalized()

    def length(self) -> float:
        """Return segment length between defining points *a* and *b*."""
        return self.a.distance_to(self.b)

    def contains_point(self, point: Point2D, eps: float = EPS) -> bool:
        """Return True if *point* is collinear with and on the line within *eps*."""
        if not isinstance(point, Point2D):
            raise GeometryValidationError("point must be a Point2D.")
        ab = self.b.to_vec() - self.a.to_vec()
        ap = point.to_vec() - self.a.to_vec()
        area_twice = abs(ab.cross(ap))
        return area_twice <= eps * max(1.0, ab.norm())


@dataclass(frozen=True)
class Circle2D:
    """2D circle defined by center and positive radius."""

    center: Point2D
    radius: float

    def __post_init__(self) -> None:
        if not isinstance(self.center, Point2D):
            raise GeometryValidationError("center must be a Point2D.")
        radius_val = _validate_finite_number(self.radius, "radius")
        if radius_val <= EPS:
            raise GeometryValidationError("radius must be strictly positive.")
        object.__setattr__(self, "radius", radius_val)

    def contains_point(self, point: Point2D, eps: float = EPS) -> bool:
        """Return True if *point* lies on the circumference within *eps*."""
        if not isinstance(point, Point2D):
            raise GeometryValidationError("point must be a Point2D.")
        return abs(self.center.distance_to(point) - self.radius) <= eps


def orientation(a: Point2D, b: Point2D, c: Point2D, eps: float = EPS) -> int:
    """Return +1 (CCW), -1 (CW), or 0 (collinear) for ordered points."""
    cross_val = (b.to_vec() - a.to_vec()).cross(c.to_vec() - a.to_vec())
    if cross_val > eps:
        return 1
    if cross_val < -eps:
        return -1
    return 0


def intersect_lines(line1: Line2D, line2: Line2D, eps: float = EPS) -> Point2D | None:
    """Return intersection of two lines, or None if parallel/coincident."""
    p = line1.a.to_vec()
    r = line1.b.to_vec() - p
    q = line2.a.to_vec()
    s = line2.b.to_vec() - q

    denom = r.cross(s)
    if abs(denom) <= eps:
        return None

    t = (q - p).cross(s) / denom
    inter = p + r * t
    return Point2D(inter.x, inter.y)


def intersect_circles(c1: Circle2D, c2: Circle2D, eps: float = EPS) -> tuple[Point2D, ...]:
    """Return 0, 1, or 2 intersection points between two circles."""
    d_vec = c2.center.to_vec() - c1.center.to_vec()
    dist = d_vec.norm()

    if dist <= eps:
        return ()
    if dist > c1.radius + c2.radius + eps:
        return ()
    if dist < abs(c1.radius - c2.radius) - eps:
        return ()

    a = (c1.radius * c1.radius - c2.radius * c2.radius + dist * dist) / (2.0 * dist)
    h_sq = max(0.0, c1.radius * c1.radius - a * a)
    h = math.sqrt(h_sq)

    unit_d = d_vec * (1.0 / dist)
    perp = unit_d.perpendicular()
    base = c1.center.to_vec() + unit_d * a

    if h <= eps:
        return (Point2D(base.x, base.y),)

    p1 = base + perp * h
    p2 = base - perp * h
    return (Point2D(p1.x, p1.y), Point2D(p2.x, p2.y))


def intersect_line_circle(
    line: Line2D, circle: Circle2D, eps: float = EPS
) -> tuple[Point2D, ...]:
    """Return 0, 1, or 2 intersection points between a line and a circle."""
    p = line.a.to_vec()
    d = (line.b.to_vec() - p).normalized()
    f = p - circle.center.to_vec()

    b = 2.0 * f.dot(d)
    c = f.dot(f) - circle.radius * circle.radius
    discriminant = b * b - 4.0 * c

    if discriminant < -eps:
        return ()

    if abs(discriminant) <= eps:
        t = -b * 0.5
        pt = p + d * t
        return (Point2D(pt.x, pt.y),)

    sqrt_disc = math.sqrt(max(0.0, discriminant))
    t1 = (-b - sqrt_disc) * 0.5
    t2 = (-b + sqrt_disc) * 0.5
    pt1 = p + d * t1
    pt2 = p + d * t2
    return (Point2D(pt1.x, pt1.y), Point2D(pt2.x, pt2.y))