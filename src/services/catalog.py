"""Built-in catalog of foundational Book I propositions from Euclid's Elements."""

from __future__ import annotations

from src.geometry_framework import (
    Circle2D,
    GeometryValidationError,
    Line2D,
    Point2D,
    intersect_circles,
    intersect_lines,
)

from .proof_dag import EuclidDAG, ProofNode, ProofStep, StepKind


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


def build_euclid_catalog(
    a: Point2D = Point2D(0.0, 0.0, "A"),
    b: Point2D = Point2D(4.0, 0.0, "B"),
) -> EuclidDAG:
    """Create and populate the default Euclid Book I DAG."""
    dag = EuclidDAG()
    dag.register(build_prop_i_1(a, b))
    dag.register(build_prop_i_10_midpoint(a, b))
    return dag
