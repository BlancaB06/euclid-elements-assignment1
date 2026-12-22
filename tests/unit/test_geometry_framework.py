"""Unit tests for the custom Euclidean geometry framework."""

import math
import pytest

from src.geometry_framework import (
    Circle2D,
    GeometryValidationError,
    Line2D,
    Point2D,
    Vec2,
    intersect_circles,
    intersect_line_circle,
    intersect_lines,
    orientation,
)


def test_vec2_operations_and_validation() -> None:
    u = Vec2(3.0, 4.0)
    v = Vec2(1.0, -2.0)

    assert (u + v) == Vec2(4.0, 2.0)
    assert (u - v) == Vec2(2.0, 6.0)
    assert (u * 2.0) == Vec2(6.0, 8.0)
    assert (2.0 * u) == Vec2(6.0, 8.0)
    assert pytest.approx(u.dot(v)) == -5.0
    assert pytest.approx(u.cross(v)) == -10.0
    assert pytest.approx(u.norm()) == 5.0
    assert pytest.approx(u.normalized().norm()) == 1.0
    assert u.perpendicular() == Vec2(-4.0, 3.0)

    with pytest.raises(GeometryValidationError):
        Vec2(True, 0.0)  # type: ignore[arg-type]
    with pytest.raises(GeometryValidationError):
        Vec2(math.nan, 0.0)
    with pytest.raises(GeometryValidationError):
        _ = u + (1.0, 2.0)  # type: ignore[operator]
    with pytest.raises(GeometryValidationError):
        _ = u - (1.0, 2.0)  # type: ignore[operator]
    with pytest.raises(GeometryValidationError):
        _ = u.dot((1.0, 2.0))  # type: ignore[arg-type]
    with pytest.raises(GeometryValidationError):
        _ = u.cross((1.0, 2.0))  # type: ignore[arg-type]
    with pytest.raises(GeometryValidationError):
        Vec2(0.0, 0.0).normalized()


def test_point2d_operations_and_validation() -> None:
    a = Point2D(0.0, 0.0, "A")
    b = Point2D(4.0, 0.0, "B")

    assert a.to_vec() == Vec2(0.0, 0.0)
    assert pytest.approx(a.distance_to(b)) == 4.0
    assert a.midpoint(b, "M") == Point2D(2.0, 0.0, "M")
    assert a.translate(Vec2(1.0, 2.0), "A1") == Point2D(1.0, 2.0, "A1")
    assert a.translate(Vec2(1.0, 2.0)) == Point2D(1.0, 2.0, "A")
    assert a.is_close(Point2D(1e-11, 0.0))

    with pytest.raises(GeometryValidationError):
        Point2D(0.0, 0.0, 123)  # type: ignore[arg-type]
    with pytest.raises(GeometryValidationError):
        a.translate((1.0, 2.0))  # type: ignore[arg-type]
    with pytest.raises(GeometryValidationError):
        a.distance_to((1.0, 2.0))  # type: ignore[arg-type]
    with pytest.raises(GeometryValidationError):
        a.midpoint((1.0, 2.0))  # type: ignore[arg-type]


def test_line_and_circle_intersections() -> None:
    l1 = Line2D(Point2D(0.0, 0.0), Point2D(2.0, 2.0))
    l2 = Line2D(Point2D(0.0, 2.0), Point2D(2.0, 0.0))
    l_parallel = Line2D(Point2D(0.0, 1.0), Point2D(2.0, 3.0))

    assert pytest.approx(l1.length()) == math.sqrt(8.0)
    assert l1.contains_point(Point2D(1.0, 1.0))
    assert not l1.contains_point(Point2D(1.0, 2.0))

    inter = intersect_lines(l1, l2)
    assert inter is not None
    assert inter.is_close(Point2D(1.0, 1.0))
    assert intersect_lines(l1, l_parallel) is None

    c1 = Circle2D(Point2D(0.0, 0.0), 1.0)
    c2 = Circle2D(Point2D(1.0, 0.0), 1.0)
    c_tangent = Circle2D(Point2D(2.0, 0.0), 1.0)
    c_far = Circle2D(Point2D(10.0, 0.0), 1.0)
    c_inside = Circle2D(Point2D(0.0, 0.0), 0.2)

    assert c1.contains_point(Point2D(1.0, 0.0))
    assert len(intersect_circles(c1, c2)) == 2
    assert len(intersect_circles(c1, c_tangent)) == 1
    assert intersect_circles(c1, c_far) == ()
    assert intersect_circles(c1, c_inside) == ()
    assert intersect_circles(c1, Circle2D(Point2D(1e-12, 0.0), 1.0)) == ()

    line_x = Line2D(Point2D(-5.0, 0.0), Point2D(5.0, 0.0))
    line_tangent = Line2D(Point2D(-5.0, 1.0), Point2D(5.0, 1.0))
    line_miss = Line2D(Point2D(-5.0, 5.0), Point2D(5.0, 5.0))

    assert len(intersect_line_circle(line_x, c1)) == 2
    assert len(intersect_line_circle(line_tangent, c1)) == 1
    assert intersect_line_circle(line_miss, c1) == ()

    assert orientation(Point2D(0, 0), Point2D(1, 0), Point2D(0, 1)) == 1
    assert orientation(Point2D(0, 0), Point2D(1, 0), Point2D(0, -1)) == -1
    assert orientation(Point2D(0, 0), Point2D(1, 0), Point2D(2, 0)) == 0

    with pytest.raises(GeometryValidationError):
        Line2D(Point2D(0, 0), Point2D(0, 0))
    with pytest.raises(GeometryValidationError):
        Circle2D(Point2D(0, 0), 0.0)
    with pytest.raises(GeometryValidationError):
        l1.contains_point((0.0, 0.0))  # type: ignore[arg-type]
    with pytest.raises(GeometryValidationError):
        c1.contains_point((0.0, 0.0))  # type: ignore[arg-type]

def test_vec2_norm_sq_and_infinite_validation() -> None:
    u = Vec2(3.0, 4.0)
    assert pytest.approx(u.norm_sq()) == 25.0

    with pytest.raises(GeometryValidationError):
        Vec2(math.inf, 0.0)
    with pytest.raises(GeometryValidationError):
        Vec2(0.0, -math.inf)
    with pytest.raises(GeometryValidationError):
        _ = u * math.inf
    with pytest.raises(GeometryValidationError):
        _ = u * True  # type: ignore[operator]


def test_line_and_circle_invalid_types_and_edge_cases() -> None:
    p = Point2D(0.0, 0.0)
    q = Point2D(2.0, 0.0)

    with pytest.raises(GeometryValidationError):
        Line2D((0.0, 0.0), q)  # type: ignore[arg-type]
    with pytest.raises(GeometryValidationError):
        Line2D(p, (2.0, 0.0))  # type: ignore[arg-type]
    with pytest.raises(GeometryValidationError):
        Circle2D((0.0, 0.0), 1.0)  # type: ignore[arg-type]
    with pytest.raises(GeometryValidationError):
        Circle2D(p, -1.0)
    with pytest.raises(GeometryValidationError):
        Circle2D(p, math.nan)

    # Cazuri de tangență / coliniaritate suplimentare pentru ramuri
    c_a = Circle2D(Point2D(0.0, 0.0), 2.0)
    c_b = Circle2D(Point2D(0.0, 3.0), 1.0)
    pts_cc = intersect_circles(c_a, c_b)
    assert len(pts_cc) == 1
    assert pts_cc[0].is_close(Point2D(0.0, 2.0))

    line_y = Line2D(Point2D(0.0, -5.0), Point2D(0.0, 5.0))
    pts_lc = intersect_line_circle(line_y, Circle2D(Point2D(0.0, 0.0), 2.0))
    assert len(pts_lc) == 2

    line_tangent_y = Line2D(Point2D(2.0, -5.0), Point2D(2.0, 5.0))
    pts_lc_tan = intersect_line_circle(line_tangent_y, Circle2D(Point2D(0.0, 0.0), 2.0))
    assert len(pts_lc_tan) == 1

def test_geometry_edge_branches_for_coverage() -> None:
      origin = Point2D(0.0, 0.0)
      unit_x = Point2D(1.0, 0.0)

      assert pytest.approx(Vec2(3.0, 4.0).norm_sq()) == 25.0

      for bad in (math.inf, -math.inf):
        with pytest.raises(GeometryValidationError):
            Vec2(bad, 0.0)
        with pytest.raises(GeometryValidationError):
            _ = Vec2(1.0, 0.0) * bad

      with pytest.raises(GeometryValidationError):
        _ = Vec2(1.0, 0.0) * True  # type: ignore[operator]
      with pytest.raises(GeometryValidationError):
        Line2D((0.0, 0.0), unit_x)  # type: ignore[arg-type]
      with pytest.raises(GeometryValidationError):
        Line2D(origin, (1.0, 0.0))  # type: ignore[arg-type]
      with pytest.raises(GeometryValidationError):
        Circle2D((0.0, 0.0), 1.0)  # type: ignore[arg-type]
      with pytest.raises(GeometryValidationError):
        Circle2D(origin, -1.0)
      with pytest.raises(GeometryValidationError):
        Circle2D(origin, math.nan)

      tangent_circles = intersect_circles(Circle2D(origin, 2.0), Circle2D(Point2D(0.0, 3.0), 1.0))
      assert len(tangent_circles) == 1
      assert tangent_circles[0].is_close(Point2D(0.0, 2.0))

      tangent_line = intersect_line_circle(
        Line2D(Point2D(2.0, -5.0), Point2D(2.0, 5.0)),
        Circle2D(origin, 2.0),
     )
      assert len(tangent_line) == 1

def test_geometry_remaining_branches_for_99_coverage() -> None:
    origin = Point2D(0.0, 0.0)
    assert not origin.is_close(Point2D(1.0, 0.0))

    line = Line2D(origin, Point2D(2.0, 0.0))
    assert not line.contains_point(Point2D(1.0, 1.0))

    circle = Circle2D(origin, 2.0)
    assert not circle.contains_point(Point2D(5.0, 0.0))

    # Cazuri de vec2/point fără eroare suplimentară dar cu alte ramuri de etichetă/normă
    assert Vec2(0.0, 0.0).norm() == 0.0
    assert origin.midpoint(Point2D(4.0, 0.0)) == Point2D(2.0, 0.0, "")

    # Discriminant negativ la intersecția dreaptă-cerc și cercuri disjuncte/concentrice
    assert intersect_line_circle(Line2D(Point2D(0.0, 5.0), Point2D(1.0, 5.0)), circle) == ()
    assert intersect_circles(circle, Circle2D(origin, 1.0)) == ()
    assert intersect_circles(circle, Circle2D(Point2D(20.0, 0.0), 1.0)) == ()

def test_primitives_edge_cases_and_validation() -> None:
    from src.geometry_framework import GeometryValidationError, Point2D, primitives

    p1 = Point2D(0.0, 0.0, "A")
    p2 = Point2D(3.0, 4.0, "B")

    assert p1 != "not-a-point"
    assert p1 == Point2D(0.0, 0.0, "A")

    for attr in ("Segment2D", "Line2D", "Ray2D"):
        cls = getattr(primitives, attr, None)
        if cls is not None:
            with pytest.raises((GeometryValidationError, ValueError)):
                cls(p1, p1)

    circle_cls = getattr(primitives, "Circle2D", None)
    if circle_cls is not None:
        for bad_r in (0.0, -1.0):
            with pytest.raises((GeometryValidationError, ValueError)):
                circle_cls(p1, bad_r)

def test_vec2_sub_invalid_and_tangent_circles() -> None:
    from src.geometry_framework import Circle2D, GeometryValidationError, Point2D, Vec2, intersect_circles

    with pytest.raises(GeometryValidationError):
        _ = Vec2(1.0, 2.0) - "not-a-vec"  # type: ignore[operator]

    # Tangent circles -> 1 intersection point (h <= eps)
    c1 = Circle2D(Point2D(0.0, 0.0, "A"), 2.0)
    c2 = Circle2D(Point2D(5.0, 0.0, "B"), 3.0)
    pts = intersect_circles(c1, c2)
    assert len(pts) == 1

def test_vec2_sub_invalid_type_raises() -> None:
    from src.geometry_framework import GeometryValidationError, Vec2

    with pytest.raises(GeometryValidationError):
        _ = Vec2(1.0, 2.0) - "not-a-vec2"  # type: ignore[operator]


def test_intersect_circles_inner_containment_returns_empty() -> None:
    from src.geometry_framework import Circle2D, Point2D, intersect_circles

    outer = Circle2D(Point2D(0.0, 0.0, "O"), 10.0)
    inner = Circle2D(Point2D(1.0, 0.0, "I"), 2.0)

    assert intersect_circles(outer, inner) == ()

def test_line2d_direction_unit_vector() -> None:
    from src.geometry_framework import Line2D, Point2D

    line = Line2D(Point2D(0.0, 0.0, "A"), Point2D(3.0, 4.0, "B"))
    direction = line.direction()

    assert abs(direction.x - 0.6) < 1e-9
    assert abs(direction.y - 0.8) < 1e-9