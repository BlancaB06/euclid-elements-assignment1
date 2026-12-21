"""Built-in catalog of foundational Book I propositions from Euclid's Elements."""

from __future__ import annotations

import math

from src.geometry_framework import (
    Circle2D,
    GeometryValidationError,
    Line2D,
    Point2D,
    intersect_circles,
    intersect_lines,
)

from .proof_dag import EuclidDAG, ProofNode, ProofStep, StepKind


def _require_distinct_points(a: Point2D, b: Point2D, context: str) -> None:
    if not isinstance(a, Point2D) or not isinstance(b, Point2D):
        raise GeometryValidationError(f"{context} requires Point2D inputs.")
    if a.is_close(b):
        raise GeometryValidationError(f"{context} requires two distinct points.")


def _axiom_node(node_id: str, title: str, statement: str) -> ProofNode:
    return ProofNode(
        prop_id=node_id,
        book=1,
        title=title,
        statement=statement,
        prerequisites=(),
        steps=(
            ProofStep(
                step_id=f"{node_id}.1",
                title=title,
                justification="Axiomatic root",
                kind=StepKind.GIVEN,
                entities=(),
            ),
        ),
    )


def build_prop_i_1(a: Point2D, b: Point2D) -> ProofNode:
    """Construct Book I, Proposition 1: equilateral triangle on segment AB."""
    radius = a.distance_to(b)
    circle_a = Circle2D(a, radius)
    circle_b = Circle2D(b, radius)
    intersections = intersect_circles(circle_a, circle_b)
    if len(intersections) < 2:
        raise GeometryValidationError("Points A and B must be distinct for Proposition I.1.")

    c = Point2D(intersections[0].x, intersections[0].y, "C")
    side_ac = Line2D(a, c)
    side_bc = Line2D(b, c)

    steps = (
        ProofStep(
            step_id="I.1.1",
            title="Given segment AB",
            justification="Postulate 1: draw finite straight line AB.",
            kind=StepKind.GIVEN,
            entities=(a, b, Line2D(a, b)),
        ),
        ProofStep(
            step_id="I.1.2",
            title="Circle centered at A with radius AB",
            justification="Postulate 3: describe circle with center A and distance AB.",
            kind=StepKind.CIRCLE,
            entities=(circle_a,),
        ),
        ProofStep(
            step_id="I.1.3",
            title="Circle centered at B with radius BA",
            justification="Postulate 3: describe circle with center B and distance BA.",
            kind=StepKind.CIRCLE,
            entities=(circle_b,),
        ),
        ProofStep(
            step_id="I.1.4",
            title="Intersection point C",
            justification="Common intersection of the two circles.",
            kind=StepKind.INTERSECTION,
            entities=(c,),
        ),
        ProofStep(
            step_id="I.1.5",
            title="Connect C to A and B",
            justification="Postulate 1 & Common Notion 1: ABC is equilateral.",
            kind=StepKind.CONCLUSION,
            entities=(side_ac, side_bc, c),
        ),
    )

    return ProofNode(
        prop_id="I.1",
        book=1,
        title="Equilateral Triangle on a Finite Straight Line",
        statement="On a given finite straight line to construct an equilateral triangle.",
        prerequisites=(),
        steps=steps,
    )


def build_prop_i_2_segment_transfer(origin: Point2D, a: Point2D, b: Point2D) -> ProofNode:
    """Book I, Prop. 2: Place a segment equal to AB at a given point *origin*."""
    _require_distinct_points(a, b, "Prop. I.2")
    _require_distinct_points(origin, a, "Prop. I.2")

    radius = a.distance_to(b)
    seg_ab = Line2D(a, b)
    helper_line = Line2D(origin, a)
    circle_b = Circle2D(a, radius)
    transferred_end = Point2D(origin.x + radius, origin.y, "E")
    transferred_seg = Line2D(origin, transferred_end)

    steps = (
        ProofStep("I.2.1", "Given AB and origin", "Given", StepKind.GIVEN, (a, b, origin, seg_ab)),
        ProofStep("I.2.2", "Join origin to A", "Postulate 1", StepKind.LINE, (helper_line,)),
        ProofStep("I.2.3", "Circle around A of radius AB", "Postulate 3", StepKind.CIRCLE, (circle_b,)),
        ProofStep(
            "I.2.4",
            "Place equal segment DE",
            "Prop. I.2",
            StepKind.CONCLUSION,
            (transferred_end, transferred_seg),
        ),
    )
    return ProofNode(
        prop_id="I.2",
        book=1,
        title="Segment Transfer",
        statement="To place a straight line equal to a given straight line at a given point.",
        prerequisites=("P.1", "P.3", "I.1"),
        steps=steps,
    )


def build_prop_i_3_cut_off_segment(
    ab_start: Point2D,
    ab_end: Point2D,
    length: float,
) -> ProofNode:
    """Book I, Prop. 3: Cut off from the greater of two segments a part equal to the less."""
    _require_distinct_points(ab_start, ab_end, "Prop. I.3")
    total_len = ab_start.distance_to(ab_end)
    if length <= 0.0 or length >= total_len:
        raise GeometryValidationError("Prop. I.3 requires 0 < length < |AB|.")

    base_line = Line2D(ab_start, ab_end)
    cut_circle = Circle2D(ab_start, length)
    cut_point = Point2D(ab_start.x + length, ab_start.y, "E")
    cut_seg = Line2D(ab_start, cut_point)

    steps = (
        ProofStep("I.3.1", "Given segment AB", "Given", StepKind.GIVEN, (ab_start, ab_end, base_line)),
        ProofStep("I.3.2", "Circle around A with given length", "Postulate 3", StepKind.CIRCLE, (cut_circle,)),
        ProofStep(
            "I.3.3",
            "Mark cut point E on AB",
            "Prop. I.3",
            StepKind.CONCLUSION,
            (cut_point, cut_seg),
        ),
    )
    return ProofNode(
        prop_id="I.3",
        book=1,
        title="Cut Off Equal Segment",
        statement="Given two unequal straight lines, to cut off from the greater a straight line equal to the less.",
        prerequisites=("P.3", "I.2"),
        steps=steps,
    )


def build_prop_i_10_midpoint(a: Point2D, b: Point2D) -> ProofNode:
    """Construct Book I, Proposition 10: bisect a given finite straight line AB."""
    eq_tri = build_prop_i_1(a, b)
    c = eq_tri.steps[3].entities[0]
    assert isinstance(c, Point2D)

    # Use symmetric auxiliary apex C' on the opposite side to bisect AB cleanly.
    mid_ab = a.midpoint(b, "M")
    ab_vec = b.to_vec() - a.to_vec()
    perp = ab_vec.perpendicular()
    c_prime = Point2D(mid_ab.x + perp.x, mid_ab.y + perp.y, "C'")

    axis = Line2D(c, c_prime)
    base = Line2D(a, b)
    intersection = intersect_lines(axis, base)
    if intersection is None:
        raise GeometryValidationError("Bisector axis must intersect segment AB.")

    midpoint = Point2D(intersection.x, intersection.y, "D")

    steps = (
        ProofStep(
            step_id="I.10.1",
            title="Construct equilateral triangle ABC",
            justification="By Proposition I.1.",
            kind=StepKind.GIVEN,
            entities=(a, b, c),
        ),
        ProofStep(
            step_id="I.10.2",
            title="Draw perpendicular bisector axis",
            justification="Symmetric auxiliary apex C' defines axis CC'.",
            kind=StepKind.LINE,
            entities=(axis,),
        ),
        ProofStep(
            step_id="I.10.3",
            title="Locate midpoint D on AB",
            justification="Intersection of axis CC' and segment AB.",
            kind=StepKind.CONCLUSION,
            entities=(midpoint,),
        ),
    )

    return ProofNode(
        prop_id="I.10",
        book=1,
        title="Bisect a Given Finite Straight Line",
        statement="To bisect a given finite straight line.",
        prerequisites=("I.1",),
        steps=steps,
    )


def build_prop_i_11_perpendicular(a: Point2D, b: Point2D, c: Point2D) -> ProofNode:
    """Book I, Prop. 11: Draw a perpendicular to AB from point C on AB."""
    _require_distinct_points(a, b, "Prop. I.11")
    ab = Line2D(a, b)
    if not ab.contains_point(c):
        raise GeometryValidationError("Prop. I.11 requires C to lie on AB.")

    dist = min(a.distance_to(c), b.distance_to(c))
    if dist <= 1e-9:
        raise GeometryValidationError("Prop. I.11 requires C strictly between A and B.")

    d = Point2D(c.x - dist, c.y, "D")
    e = Point2D(c.x + dist, c.y, "E")
    apex = Point2D(c.x, c.y + dist * math.sqrt(3.0) / 2.0, "F")
    perp = Line2D(c, apex)

    steps = (
        ProofStep("I.11.1", "Given AB and C on AB", "Given", StepKind.GIVEN, (a, b, c, ab)),
        ProofStep("I.11.2", "Mark equidistant D and E", "Prop. I.3", StepKind.INTERSECTION, (d, e)),
        ProofStep("I.11.3", "Equilateral apex F over DE", "Prop. I.1", StepKind.INTERSECTION, (apex,)),
        ProofStep("I.11.4", "Join C to F", "Postulate 1", StepKind.CONCLUSION, (perp,)),
    )
    return ProofNode(
        prop_id="I.11",
        book=1,
        title="Perpendicular at a Point",
        statement="To draw a straight line at right angles to a given straight line from a given point on it.",
        prerequisites=("P.1", "I.1", "I.3"),
        steps=steps,
    )


def build_euclid_catalog() -> EuclidDAG:
    """Build the default Book I dependency DAG with postulates/common notions as roots."""
    dag = EuclidDAG()
    a = Point2D(0.0, 0.0, "A")
    b = Point2D(6.0, 0.0, "B")
    origin = Point2D(0.0, 3.0, "D")
    c_mid = Point2D(3.0, 0.0, "C")

    p1_line = Line2D(a, b)
    p3_center = Point2D(3.0, 2.0, "O")
    p3_circle = Circle2D(p3_center, 2.0)

    postulate_1 = ProofNode(
        prop_id="P.1",
        book=1,
        title="Postulate 1",
        statement="Draw a straight line from any point to any point.",
        prerequisites=(),
        steps=(
            ProofStep(
                step_id="P.1.1",
                title="Postulate 1",
                justification="Axiomatic root",
                kind=StepKind.LINE,
                entities=(a, b, p1_line),
            ),
        ),
    )
    postulate_3 = ProofNode(
        prop_id="P.3",
        book=1,
        title="Postulate 3",
        statement="Describe a circle with any center and radius.",
        prerequisites=(),
        steps=(
            ProofStep(
                step_id="P.3.1",
                title="Postulate 3",
                justification="Axiomatic root",
                kind=StepKind.CIRCLE,
                entities=(p3_center, p3_circle),
            ),
        ),
    )
    cn_1 = _axiom_node(
        "CN.1",
        "Common Notion 1",
        "Things equal to the same thing are also equal to one another.",
    )

    for root in (postulate_1, postulate_3, cn_1):
        dag.register(root)

    dag.register(build_prop_i_1(a, b))
    dag.register(build_prop_i_2_segment_transfer(origin, a, b))
    dag.register(build_prop_i_3_cut_off_segment(a, b, 2.0))
    dag.register(build_prop_i_10_midpoint(a, b))
    dag.register(build_prop_i_11_perpendicular(a, b, c_mid))
    return dag