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
            "Prop. I.2 & Common Notion 2",
            StepKind.CONCLUSION,
            (transferred_end, transferred_seg),
        ),
    )
    return ProofNode(
        prop_id="I.2",
        book=1,
        title="Segment Transfer",
        statement="To place a straight line equal to a given straight line at a given point.",
        prerequisites=("P.1", "P.3", "CN.2", "I.1"),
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
            "Prop. I.3 & Common Notion 2",
            StepKind.CONCLUSION,
            (cut_point, cut_seg),
        ),
    )
    return ProofNode(
        prop_id="I.3",
        book=1,
        title="Cut Off Equal Segment",
        statement="Given two unequal straight lines, to cut off from the greater a straight line equal to the less.",
        prerequisites=("P.3", "CN.2", "I.2"),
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

def build_prop_i_9_bisect_angle(
    vertex: Point2D,
    arm_a: Point2D,
    arm_b: Point2D,
) -> ProofNode:
    """Book I, Prop. 9: Bisect a given rectilineal angle."""
    _require_distinct_points(vertex, arm_a, "Prop. I.9")
    _require_distinct_points(vertex, arm_b, "Prop. I.9")

    dist_a = vertex.distance_to(arm_a)
    dist_b = vertex.distance_to(arm_b)
    radius = min(dist_a, dist_b) * 0.6
    if radius <= 1e-6:
        raise GeometryValidationError("Prop. I.9 requires non-degenerate angle arms.")

    # Evită eticheta duplicată "E" pe capătul laturii superioare (dacă e cazul).
    arm_b_display = (
        Point2D(arm_b.x, arm_b.y, "C")
        if arm_b.label == "E"
        else arm_b
    )

    ray_a = Line2D(vertex, arm_a)
    ray_b = Line2D(vertex, arm_b_display)

    # Punctele D și E exact pe cercul de rază `radius` centrat în `vertex`.
    ux_a = (arm_a.x - vertex.x) / dist_a
    uy_a = (arm_a.y - vertex.y) / dist_a
    ux_b = (arm_b.x - vertex.x) / dist_b
    uy_b = (arm_b.y - vertex.y) / dist_b

    arc_circle = Circle2D(vertex, radius)
    pt_d = Point2D(vertex.x + ux_a * radius, vertex.y + uy_a * radius, "D")
    pt_e = Point2D(vertex.x + ux_b * radius, vertex.y + uy_b * radius, "E")
    seg_de = Line2D(pt_d, pt_e)

    # Construiește triunghiul echilateral DEF prin I.1.
    eq_node = build_prop_i_1(pt_d, pt_e)
    side_len = pt_d.distance_to(pt_e)

    # Direcția exactă a bisectoarei (suma versorilor laturilor).
    bis_x = ux_a + ux_b
    bis_y = uy_a + uy_b
    bis_norm = math.hypot(bis_x, bis_y)

    mid_x = (pt_d.x + pt_e.x) * 0.5
    mid_y = (pt_d.y + pt_e.y) * 0.5

    if bis_norm > 1e-9:
        # Înălțimea triunghiului echilateral de latură `side_len`.
        height = side_len * math.sqrt(3.0) * 0.5
        apex_f = Point2D(
            mid_x + (bis_x / bis_norm) * height,
            mid_y + (bis_y / bis_norm) * height,
            "F",
        )
    else:
        # Cazul limită de unghi alungit (180°): păstrează vârful dat de I.1.
        raw_apex = eq_node.steps[3].entities[0]
        assert isinstance(raw_apex, Point2D)
        apex_f = Point2D(raw_apex.x, raw_apex.y, "F")

    side_df = Line2D(pt_d, apex_f)
    side_ef = Line2D(pt_e, apex_f)
    bisector = Line2D(vertex, apex_f)

    circle_d = Circle2D(pt_d, side_len)
    circle_e = Circle2D(pt_e, side_len)

    steps = (
        ProofStep(
            "I.9.1",
            "Given angle arms",
            "Postulate 1",
            StepKind.GIVEN,
            (vertex, arm_a, arm_b_display, ray_a, ray_b),
        ),
        ProofStep(
            "I.9.2",
            "Mark equal segments on arms",
            "Prop. I.3 & Postulate 3",
            StepKind.CIRCLE,
            (arc_circle, pt_d, pt_e, seg_de),
        ),
        ProofStep(
            "I.9.3",
            "Construct equilateral triangle on DE",
            "Prop. I.1",
            StepKind.INTERSECTION,
            (circle_d, circle_e, side_df, side_ef, apex_f),
        ),
        ProofStep(
            "I.9.4",
            "Join vertex to F",
            "Prop. I.9",
            StepKind.CONCLUSION,
            (bisector, apex_f),
        ),
    )
    return ProofNode(
        prop_id="I.9",
        book=1,
        title="Bisect a Rectilinear Angle",
        statement="To bisect a given rectilineal angle.",
        prerequisites=("P.1", "I.1", "I.3"),
        steps=steps,
    )
def build_prop_i_12_drop_perpendicular(
    point_p: Point2D,
    line_a: Point2D,
    line_b: Point2D,
) -> ProofNode:
    """Book I, Prop. 12: Drop a perpendicular to a given line from a point not on it."""
    _require_distinct_points(line_a, line_b, "Prop. I.12")

    base_line = Line2D(line_a, line_b)
    dx = line_b.x - line_a.x
    dy = line_b.y - line_a.y
    denom = dx * dx + dy * dy
    if denom <= 1e-12:
        raise GeometryValidationError("Prop. I.12 requires a valid base line.")

    t = ((point_p.x - line_a.x) * dx + (point_p.y - line_a.y) * dy) / denom
    foot_h = Point2D(line_a.x + t * dx, line_a.y + t * dy, "H")
    if foot_h.distance_to(point_p) <= 1e-6:
        raise GeometryValidationError("Prop. I.12 requires point P not on the given line.")

    sweep_radius = foot_h.distance_to(point_p) + 1.5
    sweep_circle = Circle2D(point_p, sweep_radius)
    perp_seg = Line2D(point_p, foot_h)

    steps = (
        ProofStep(
            "I.12.1",
            "Given point P and line AB",
            "Given",
            StepKind.GIVEN,
            (point_p, line_a, line_b, base_line),
        ),
        ProofStep(
            "I.12.2",
            "Sweep circle from P across AB",
            "Postulate 3",
            StepKind.CIRCLE,
            (sweep_circle,),
        ),
        ProofStep(
            "I.12.3",
            "Locate foot H on AB",
            "Prop. I.10",
            StepKind.INTERSECTION,
            (foot_h,),
        ),
        ProofStep(
            "I.12.4",
            "Draw perpendicular PH",
            "Prop. I.12",
            StepKind.CONCLUSION,
            (perp_seg, foot_h),
        ),
    )
    return ProofNode(
        prop_id="I.12",
        book=1,
        title="Perpendicular from External Point",
        statement="To a given infinite straight line, from a given point which is not on it, to draw a perpendicular straight line.",
        prerequisites=("P.1", "P.3", "I.10"),
        steps=steps,
    )
def build_prop_i_5_isosceles_base_angles(
    apex: Point2D,
    base_a: Point2D,
    base_b: Point2D,
    extension_scale: float = 1.35,
) -> ProofNode:
    """Book I, Prop. 5: In isosceles triangles, the angles at the base are equal."""
    _require_distinct_points(apex, base_a, "Prop. I.5")
    _require_distinct_points(apex, base_b, "Prop. I.5")
    _require_distinct_points(base_a, base_b, "Prop. I.5")

    side_ab = Line2D(apex, base_a)
    side_ac = Line2D(apex, base_b)
    base_bc = Line2D(base_a, base_b)

    ext_d = Point2D(
        apex.x + (base_a.x - apex.x) * extension_scale,
        apex.y + (base_a.y - apex.y) * extension_scale,
        "D",
    )
    ext_e = Point2D(
        apex.x + (base_b.x - apex.x) * extension_scale,
        apex.y + (base_b.y - apex.y) * extension_scale,
        "E",
    )
    ext_line_d = Line2D(base_a, ext_d)
    ext_line_e = Line2D(base_b, ext_e)

    steps = (
        ProofStep(
            "I.5.1",
            "Given isosceles triangle ABC",
            "Given",
            StepKind.GIVEN,
            (apex, base_a, base_b, side_ab, side_ac, base_bc),
        ),
        ProofStep(
            "I.5.2",
            "Produce sides AB and AC to D and E",
            "Postulate 1, Postulate 2 & Prop. I.3",
            StepKind.LINE,
            (ext_d, ext_e, ext_line_d, ext_line_e),
        ),
        ProofStep(
            "I.5.3",
            "Compare equal segments on extensions",
            "Prop. I.3 & I.1",
            StepKind.INTERSECTION,
            (base_a, base_b),
        ),
        ProofStep(
            "I.5.4",
            "Base angles ABC and ACB are equal",
            "Prop. I.5",
            StepKind.CONCLUSION,
            (base_bc, ext_line_d, ext_line_e),
        ),
    )
    return ProofNode(
        prop_id="I.5",
        book=1,
        title="Isosceles Triangle Base Angles",
        statement="In isosceles triangles the angles at the base are equal to one another, and, if the equal straight lines are produced further, the angles under the base will be equal.",
        prerequisites=("P.1", "P.2", "I.1", "I.3"),
        steps=steps,
    )


def build_prop_i_8_sss_congruence(
    a: Point2D,
    b: Point2D,
    c: Point2D,
    offset_x: float = 8.0,
) -> ProofNode:
    """Book I, Prop. 8: Two triangles with three equal sides are congruent."""
    _require_distinct_points(a, b, "Prop. I.8")
    _require_distinct_points(a, c, "Prop. I.8")
    _require_distinct_points(b, c, "Prop. I.8")

    ab = Line2D(a, b)
    ac = Line2D(a, c)
    bc = Line2D(b, c)

    a2 = Point2D(a.x + offset_x, a.y, "A'")
    b2 = Point2D(b.x + offset_x, b.y, "B'")
    c2 = Point2D(c.x + offset_x, c.y, "C'")

    ab2 = Line2D(a2, b2)
    ac2 = Line2D(a2, c2)
    bc2 = Line2D(b2, c2)

    circle_a = Circle2D(a, a.distance_to(c))
    circle_b = Circle2D(b, b.distance_to(c))
    circle_a2 = Circle2D(a2, a2.distance_to(c2))
    circle_b2 = Circle2D(b2, b2.distance_to(c2))

    steps = (
        ProofStep(
            "I.8.1",
            "Given triangles ABC and A'B'C' with equal bases",
            "Given",
            StepKind.GIVEN,
            (a, b, c, ab, a2, b2, c2, ab2),
        ),
        ProofStep(
            "I.8.2",
            "Sweep circles matching side lengths on both triangles",
            "Postulate 3 & Prop. I.3",
            StepKind.CIRCLE,
            (circle_a, circle_b, circle_a2, circle_b2),
        ),
        ProofStep(
            "I.8.3",
            "Coincide apex C with matching vertex C'",
            "Prop. I.1",
            StepKind.INTERSECTION,
            (c, c2),
        ),
        ProofStep(
            "I.8.4",
            "Triangles ABC and A'B'C' are congruent by SSS",
            "Prop. I.8",
            StepKind.CONCLUSION,
            (ab, ac, bc, ab2, ac2, bc2),
        ),
    )
    return ProofNode(
        prop_id="I.8",
        book=1,
        title="SSS Congruence",
        statement="If two triangles have the two sides equal to two sides respectively, and have also the base equal to the base, they will also have the angles equal.",
        prerequisites=("P.1", "P.3", "I.1", "I.3"),
        steps=steps,
    )
def build_prop_i_4_sas_congruence(
    a: Point2D,
    b: Point2D,
    c: Point2D,
    offset_x: float = 8.0,
) -> ProofNode:
    """Book I, Prop. 4: SAS congruence of two triangles."""
    _require_distinct_points(a, b, "Prop. I.4")
    _require_distinct_points(a, c, "Prop. I.4")
    _require_distinct_points(b, c, "Prop. I.4")

    ab = Line2D(a, b)
    ac = Line2D(a, c)
    bc = Line2D(b, c)

    a2 = Point2D(a.x + offset_x, a.y, "D")
    b2 = Point2D(b.x + offset_x, b.y, "E")
    c2 = Point2D(c.x + offset_x, c.y, "F")

    de = Line2D(a2, b2)
    df = Line2D(a2, c2)
    ef = Line2D(b2, c2)

    steps = (
        ProofStep("I.4.1", "Given two triangles with SAS", "Given", StepKind.GIVEN, (a, b, c, ab, ac, a2, b2, c2, de, df)),
        ProofStep("I.4.2", "Superpose base AB onto DE", "Common Notion 1", StepKind.LINE, (ab, de)),
        ProofStep("I.4.3", "Match apex C with F", "Postulate 1", StepKind.INTERSECTION, (c, c2)),
        ProofStep("I.4.4", "Base BC equals EF and angles match", "Prop. I.4", StepKind.CONCLUSION, (bc, ef)),
    )
    return ProofNode(
        prop_id="I.4",
        book=1,
        title="SAS Congruence",
        statement="If two triangles have the two sides equal to two sides respectively, and have the angles contained by the equal straight lines equal, they will also have the base equal to the base.",
        prerequisites=("P.1", "CN.1"),
        steps=steps,
    )


def build_prop_i_6_converse_isosceles(
    base_a: Point2D,
    base_b: Point2D,
    apex: Point2D,
) -> ProofNode:
    """Book I, Prop. 6: Converse of isosceles base angles."""
    _require_distinct_points(base_a, base_b, "Prop. I.6")
    _require_distinct_points(base_a, apex, "Prop. I.6")
    _require_distinct_points(base_b, apex, "Prop. I.6")

    bc = Line2D(base_a, base_b)
    ab = Line2D(base_a, apex)
    ac = Line2D(base_b, apex)
    cut_d = Point2D(base_a.x + (apex.x - base_a.x) * 0.4, base_a.y + (apex.y - base_a.y) * 0.4, "D")
    cut_line = Line2D(base_b, cut_d)

    steps = (
        ProofStep("I.6.1", "Given triangle with equal base angles", "Given", StepKind.GIVEN, (base_a, base_b, apex, bc, ab, ac)),
        ProofStep("I.6.2", "Assume AB > AC and cut DB = AC", "Prop. I.3", StepKind.CIRCLE, (cut_d,)),
        ProofStep("I.6.3", "Join DC and compare triangles", "Postulate 1 & Prop. I.4", StepKind.LINE, (cut_line,)),
        ProofStep("I.6.4", "Contradiction; thus AB = AC", "Prop. I.6", StepKind.CONCLUSION, (ab, ac, bc)),
    )
    return ProofNode(
        prop_id="I.6",
        book=1,
        title="Converse Isosceles Angles",
        statement="If in a triangle two angles be equal to one another, the sides which subtend the equal angles will also be equal to one another.",
        prerequisites=("P.1", "I.3", "I.5"),
        steps=steps,
    )
def build_prop_i_7_uniqueness_triangle(
    a: Point2D,
    b: Point2D,
    c: Point2D,
) -> ProofNode:
    """Book I, Prop. 7: Uniqueness of triangle construction on a given base."""
    _require_distinct_points(a, b, "Prop. I.7")
    _require_distinct_points(a, c, "Prop. I.7")
    _require_distinct_points(b, c, "Prop. I.7")

    ab = Line2D(a, b)
    ac = Line2D(a, c)
    bc = Line2D(b, c)
    alt_c = Point2D(c.x, -c.y if abs(c.y) > 1e-6 else 2.0, "D")
    dc = Line2D(alt_c, c)

    steps = (
        ProofStep("I.7.1", "Given base AB and sides AC, BC", "Given", StepKind.GIVEN, (a, b, c, ab, ac, bc)),
        ProofStep("I.7.2", "Suppose distinct apex D with equal sides", "Prop. I.3", StepKind.CIRCLE, (alt_c,)),
        ProofStep("I.7.3", "Join DC and apply isosceles angles", "Postulate 1 & Prop. I.5", StepKind.LINE, (dc,)),
        ProofStep("I.7.4", "Impossible; apex coincides with C", "Prop. I.7", StepKind.CONCLUSION, (ac, bc, ab)),
    )
    return ProofNode(
        prop_id="I.7",
        book=1,
        title="Uniqueness of Triangle",
        statement="On the same straight line there cannot be constructed two similar and equal triangles upon different sides.",
        prerequisites=("P.1", "I.5", "I.8"),
        steps=steps,
    )


def build_prop_i_13_straight_line_angles(
    a: Point2D,
    b: Point2D,
    foot: Point2D,
    ray_pt: Point2D,
) -> ProofNode:
    """Book I, Prop. 13: Angles formed by a ray on a straight line."""
    _require_distinct_points(a, b, "Prop. I.13")
    _require_distinct_points(foot, ray_pt, "Prop. I.13")

    base = Line2D(a, b)
    ray = Line2D(foot, ray_pt)
    perp = Line2D(foot, Point2D(foot.x, foot.y + 4.0, "E"))

    steps = (
        ProofStep("I.13.1", "Given ray CD standing on AB", "Given", StepKind.GIVEN, (a, b, foot, ray_pt, base, ray)),
        ProofStep("I.13.2", "Erect perpendicular CE at C", "Prop. I.11", StepKind.LINE, (perp,)),
        ProofStep("I.13.3", "Relate angles to right angles", "Common Notion 1", StepKind.INTERSECTION, (foot,)),
        ProofStep("I.13.4", "Sum equals two right angles", "Prop. I.13", StepKind.CONCLUSION, (base, ray, perp)),
    )
    return ProofNode(
        prop_id="I.13",
        book=1,
        title="Angles on a Straight Line",
        statement="If a straight line set up on a straight line make angles, it will make either two right angles or angles whose sum equals two right angles.",
        prerequisites=("P.1", "I.11"),
        steps=steps,
    )


def build_prop_i_14_converse_straight_line_angles(
    a: Point2D,
    b: Point2D,
    foot: Point2D,
    ray_pt: Point2D,
) -> ProofNode:
    """Book I, Prop. 14: Converse of straight-line adjacent angles."""
    _require_distinct_points(a, b, "Prop. I.14")
    _require_distinct_points(foot, ray_pt, "Prop. I.14")

    line_ab = Line2D(a, b)
    line_cd = Line2D(foot, ray_pt)
    ext_e = Point2D(2.0 * foot.x - ray_pt.x, 2.0 * foot.y - ray_pt.y, "E")
    ext_line = Line2D(foot, ext_e)
    full_line_dce = Line2D(ray_pt, ext_e)

    steps = (
        ProofStep(
            "I.14.1",
            "Given adjacent rays at C",
            "Given",
            StepKind.GIVEN,
            (a, b, foot, ray_pt, line_ab, line_cd),
        ),
        ProofStep(
            "I.14.2",
            "Produce DC through C to hypothetical E",
            "Postulate 1 & Postulate 2",
            StepKind.LINE,
            (ext_line,),
        ),
        ProofStep(
            "I.14.3",
            "Compare sum with two right angles",
            "Prop. I.13",
            StepKind.INTERSECTION,
            (foot, ext_e),
        ),
        ProofStep(
            "I.14.4",
            "DC and CE form one straight line",
            "Prop. I.14",
            StepKind.CONCLUSION,
            (line_cd, ext_line, full_line_dce),
        ),
    )
    return ProofNode(
        prop_id="I.14",
        book=1,
        title="Converse Straight-Line Angles",
        statement="If with any straight line, and at a point on it, two straight lines not lying on the same side make the adjacent angles equal to two right angles, the two straight lines will be in a straight line with one another.",
        prerequisites=("P.1", "P.2", "I.11", "I.13"),
        steps=steps,
    )
def build_prop_i_15_vertical_angles(
    a: Point2D,
    b: Point2D,
    c: Point2D,
    d: Point2D,
    center: Point2D,
) -> ProofNode:
    """Book I, Prop. 15: Vertical angles are equal."""
    _require_distinct_points(a, b, "Prop. I.15")
    _require_distinct_points(c, d, "Prop. I.15")
    _require_distinct_points(center, a, "Prop. I.15")

    ab = Line2D(a, b)
    cd = Line2D(c, d)

    steps = (
        ProofStep("I.15.1", "Given intersecting lines AB and CD", "Given", StepKind.GIVEN, (a, b, c, d, center, ab, cd)),
        ProofStep("I.15.2", "Apply Prop. I.13 on AB", "Prop. I.13", StepKind.LINE, (ab,)),
        ProofStep("I.15.3", "Apply Prop. I.13 on CD", "Prop. I.13", StepKind.LINE, (cd,)),
        ProofStep("I.15.4", "Opposite vertical angles are equal", "Prop. I.15", StepKind.CONCLUSION, (ab, cd, center)),
    )
    return ProofNode(
        prop_id="I.15",
        book=1,
        title="Vertical Angles Equal",
        statement="If two straight lines cut one another, they make the vertical angles equal to one another.",
        prerequisites=("P.1", "I.13"),
        steps=steps,
    )

def build_prop_i_16_exterior_angle(
    a: Point2D,
    b: Point2D,
    c: Point2D,
    ext_scale: float = 1.4,
) -> ProofNode:
    """Book I, Prop. 16: An exterior angle of a triangle is greater than either interior opposite angle."""
    _require_distinct_points(a, b, "Prop. I.16")
    _require_distinct_points(a, c, "Prop. I.16")
    _require_distinct_points(b, c, "Prop. I.16")

    ab = Line2D(a, b)
    bc = Line2D(b, c)
    ac = Line2D(a, c)

    ext_d = Point2D(
        b.x + (c.x - b.x) * ext_scale,
        b.y + (c.y - b.y) * ext_scale,
        "D",
    )
    mid_e = Point2D((a.x + c.x) * 0.5, (a.y + c.y) * 0.5, "E")
    ext_bc = Line2D(b, ext_d)
    median_be = Line2D(b, mid_e)

    steps = (
        ProofStep("I.16.1", "Given triangle ABC with side BC produced to D", "Given", StepKind.GIVEN, (a, b, c, ext_d, ab, bc, ext_bc)),
        ProofStep("I.16.2", "Bisect AC at E and join BE", "Prop. I.10, Postulate 1 & Postulate 2", StepKind.LINE, (mid_e, median_be)),
        ProofStep("I.16.3", "Compare vertical angles at E", "Prop. I.15", StepKind.INTERSECTION, (mid_e, ac)),
        ProofStep("I.16.4", "Exterior angle ACD exceeds interior angles", "Prop. I.16", StepKind.CONCLUSION, (ext_bc, ab, ac)),
    )
    return ProofNode(
        prop_id="I.16",
        book=1,
        title="Exterior Angle Theorem",
        statement="In any triangle, if one of the sides be produced, the exterior angle is greater than either of the interior and opposite angles.",
        prerequisites=("P.1", "P.2", "I.10", "I.15"),
        steps=steps,
    )

def build_prop_i_17_angle_sum_bound(
    a: Point2D,
    b: Point2D,
    c: Point2D,
) -> ProofNode:
    """Book I, Prop. 17: Any two angles of a triangle are less than two right angles."""
    _require_distinct_points(a, b, "Prop. I.17")
    _require_distinct_points(a, c, "Prop. I.17")
    _require_distinct_points(b, c, "Prop. I.17")

    ab = Line2D(a, b)
    bc = Line2D(b, c)
    ac = Line2D(a, c)
    ext_d = Point2D(2.0 * c.x - b.x, 2.0 * c.y - b.y, "D")
    ext_line = Line2D(b, ext_d)

    steps = (
        ProofStep("I.17.1", "Given triangle ABC", "Given", StepKind.GIVEN, (a, b, c, ab, bc, ac)),
        ProofStep("I.17.2", "Produce BC to D", "Postulate 1 & Postulate 2", StepKind.LINE, (ext_d, ext_line)),
        ProofStep("I.17.3", "Relate exterior angle to interior angles", "Prop. I.16", StepKind.INTERSECTION, (c, ext_d)),
        ProofStep("I.17.4", "Sum of ABC and ACB < two right angles", "Prop. I.13 & I.17", StepKind.CONCLUSION, (ab, bc, ac)),
    )
    return ProofNode(
        prop_id="I.17",
        book=1,
        title="Triangle Angle Sum Bound",
        statement="In any triangle two angles taken together in any manner are less than two right angles.",
        prerequisites=("P.1", "P.2", "I.13", "I.16"),
        steps=steps,
    )
def build_prop_i_18_greater_side_angle(
    a: Point2D,
    b: Point2D,
    c: Point2D,
) -> ProofNode:
    """Book I, Prop. 18: In any triangle, the greater side subtends the greater angle."""
    _require_distinct_points(a, b, "Prop. I.18")
    _require_distinct_points(a, c, "Prop. I.18")
    _require_distinct_points(b, c, "Prop. I.18")

    ab = Line2D(a, b)
    ac = Line2D(a, c)
    bc = Line2D(b, c)
    cut_d = Point2D(a.x + (c.x - a.x) * 0.65, a.y + (c.y - a.y) * 0.65, "D")
    seg_bd = Line2D(b, cut_d)

    steps = (
        ProofStep("I.18.1", "Given triangle ABC with AC > AB", "Given", StepKind.GIVEN, (a, b, c, ab, ac, bc)),
        ProofStep("I.18.2", "Cut off AD equal to AB on AC", "Prop. I.3", StepKind.CIRCLE, (cut_d,)),
        ProofStep("I.18.3", "Join BD to form isosceles ABD", "Postulate 1 & Prop. I.5", StepKind.LINE, (seg_bd,)),
        ProofStep("I.18.4", "Angle ABC is greater than ACB", "Prop. I.16 & I.18", StepKind.CONCLUSION, (ab, ac, bc)),
    )
    return ProofNode(
        prop_id="I.18",
        book=1,
        title="Greater Side Opposite Greater Angle",
        statement="In any triangle the greater side subtends the greater angle.",
        prerequisites=("P.1", "I.3", "I.5", "I.16"),
        steps=steps,
    )


def build_prop_i_19_greater_angle_side(
    a: Point2D,
    b: Point2D,
    c: Point2D,
) -> ProofNode:
    """Book I, Prop. 19: In any triangle, the greater angle subtends the greater side."""
    _require_distinct_points(a, b, "Prop. I.19")
    _require_distinct_points(a, c, "Prop. I.19")
    _require_distinct_points(b, c, "Prop. I.19")

    ab = Line2D(a, b)
    ac = Line2D(a, c)
    bc = Line2D(b, c)

    steps = (
        ProofStep("I.19.1", "Given triangle ABC with angle ABC > ACB", "Given", StepKind.GIVEN, (a, b, c, ab, ac, bc)),
        ProofStep("I.19.2", "Rule out AC = AB by isosceles property", "Prop. I.5", StepKind.INTERSECTION, (a,)),
        ProofStep("I.19.3", "Rule out AC < AB by Prop. I.18", "Prop. I.16 & I.18", StepKind.LINE, (ab, ac)),
        ProofStep("I.19.4", "Thus AC is greater than AB", "Prop. I.19", StepKind.CONCLUSION, (ac, bc, ab)),
    )
    return ProofNode(
        prop_id="I.19",
        book=1,
        title="Greater Angle Opposite Greater Side",
        statement="In any triangle the greater angle is subtended by the greater side.",
        prerequisites=("P.1", "I.5", "I.16", "I.18"),
        steps=steps,
    )


def build_prop_i_20_triangle_inequality(
    a: Point2D,
    b: Point2D,
    c: Point2D,
) -> ProofNode:
    """Book I, Prop. 20: Any two sides of a triangle are together greater than the third."""
    _require_distinct_points(a, b, "Prop. I.20")
    _require_distinct_points(a, c, "Prop. I.20")
    _require_distinct_points(b, c, "Prop. I.20")

    ab = Line2D(a, b)
    ac = Line2D(a, c)
    bc = Line2D(b, c)

    len_ac = a.distance_to(c)
    ext_d = Point2D(2.0 * a.x - c.x, 2.0 * a.y - c.y, "D")
    cut_circle = Circle2D(a, len_ac)
    ext_ca = Line2D(c, ext_d)
    join_bd = Line2D(b, ext_d)

    steps = (
        ProofStep(
            "I.20.1",
            "Given triangle ABC",
            "Given",
            StepKind.GIVEN,
            (a, b, c, ab, ac, bc),
        ),
        ProofStep(
            "I.20.2",
            "Produce CA through A to D with AD = AC",
            "Postulate 2 & Prop. I.3",
            StepKind.CIRCLE,
            (cut_circle, ext_d, ext_ca),
        ),
        ProofStep(
            "I.20.3",
            "Join BD to form triangle BCD (with isosceles ABD)",
            "Postulate 1 & Prop. I.5",
            StepKind.LINE,
            (join_bd,),
        ),
        ProofStep(
            "I.20.4",
            "BA + AC is greater than BC",
            "Prop. I.19 & I.20",
            StepKind.CONCLUSION,
            (ab, ac, bc, join_bd),
        ),
    )
    return ProofNode(
        prop_id="I.20",
        book=1,
        title="Triangle Inequality",
        statement="In any triangle two sides taken together in any manner are greater than the remaining one.",
        prerequisites=("P.1", "P.2", "I.3", "I.5", "I.19"),
        steps=steps,
    )
def build_prop_i_21_interior_triangle(
    a: Point2D,
    b: Point2D,
    c: Point2D,
    inner_d: Point2D,
) -> ProofNode:
    """Book I, Prop. 21: Construction inside a triangle has lesser sum of sides and greater angle."""
    _require_distinct_points(a, b, "Prop. I.21")
    _require_distinct_points(a, c, "Prop. I.21")
    _require_distinct_points(b, c, "Prop. I.21")
    _require_distinct_points(inner_d, b, "Prop. I.21")

    ab = Line2D(a, b)
    ac = Line2D(a, c)
    bc = Line2D(b, c)
    bd = Line2D(b, inner_d)
    cd = Line2D(c, inner_d)
    ext_e = Point2D(inner_d.x + (inner_d.x - b.x) * 0.6, inner_d.y + (inner_d.y - b.y) * 0.6, "E")
    ext_line = Line2D(b, ext_e)

    steps = (
        ProofStep("I.21.1", "Given triangle ABC and interior point D", "Given", StepKind.GIVEN, (a, b, c, inner_d, ab, ac, bc, bd, cd)),
        ProofStep("I.21.2", "Produce BD to meet AC at E", "Postulate 1", StepKind.LINE, (ext_e, ext_line)),
        ProofStep("I.21.3", "Apply triangle inequality on ABE and DEC", "Prop. I.20", StepKind.INTERSECTION, (inner_d, ext_e)),
        ProofStep("I.21.4", "BD + DC < BA + AC and BDC > BAC", "Prop. I.16 & I.21", StepKind.CONCLUSION, (bd, cd, ab, ac)),
    )
    return ProofNode(
        prop_id="I.21",
        book=1,
        title="Interior Triangle Construction",
        statement="If on one of the sides of a triangle, and from its extremities, there be constructed two straight lines meeting within the triangle, the straight lines so constructed will be less than the remaining two sides of the triangle, but will contain a greater angle.",
        prerequisites=("P.1", "I.16", "I.20"),
        steps=steps,
    )
def build_prop_i_22_triangle_from_segments(
    a: Point2D,
    b: Point2D,
    c: Point2D,
    seg_d: float,
    seg_e: float,
    seg_f: float,
) -> ProofNode:
    """Book I, Prop. 22: Construct a triangle from three segments satisfying the triangle inequality."""
    _require_distinct_points(a, b, "Prop. I.22")
    _require_distinct_points(a, c, "Prop. I.22")
    _require_distinct_points(b, c, "Prop. I.22")
    if min(seg_d, seg_e, seg_f) <= 0.0:
        raise GeometryValidationError("Prop. I.22 requires positive segment lengths.")
    if (
        seg_d + seg_e <= seg_f + 1e-9
        or seg_d + seg_f <= seg_e + 1e-9
        or seg_e + seg_f <= seg_d + 1e-9
    ):
        raise GeometryValidationError("Prop. I.22 requires triangle inequality on segments.")

    # Păstrează A ca origine și construiește capătul B' la lungimea seg_f pe direcția AB
    # (dacă B e deja la distanța seg_f, rămâne practic identic cu B).
    dx_ab = b.x - a.x
    dy_ab = b.y - a.y
    len_ab = math.hypot(dx_ab, dy_ab)
    if len_ab <= 1e-9:
        raise GeometryValidationError("Prop. I.22 requires non-zero base direction.")
    ux_ab = dx_ab / len_ab
    uy_ab = dy_ab / len_ab
    base_end = Point2D(a.x + ux_ab * seg_f, a.y + uy_ab * seg_f, "B")

    base_line = Line2D(a, base_end)
    ref_line_c = Line2D(a, c)
    circle_d = Circle2D(a, seg_d)
    circle_e = Circle2D(base_end, seg_e)

    intersections = intersect_circles(circle_d, circle_e)
    if intersections:
        # Preferă intersecția din semiplanul superior / mai departe de C ca să nu se lipească de eticheta C.
        best = max(
            intersections,
            key=lambda p: (p.y, -math.hypot(p.x - c.x, p.y - c.y)),
        )
        apex_f = Point2D(best.x, best.y, "F")
    else:
        apex_f = Point2D(a.x + seg_f * 0.5, a.y + seg_d * 0.5, "F")

    side_af = Line2D(a, apex_f)
    side_bf = Line2D(base_end, apex_f)

    steps = (
        ProofStep(
            "I.22.1",
            "Given three segments (D, E, F) and ray from A",
            "Given",
            StepKind.GIVEN,
            (a, base_end, c, base_line, ref_line_c),
        ),
        ProofStep(
            "I.22.2",
            "Cut base AB equal to F and draw circle C(A, D)",
            "Postulate 3 & Prop. I.3",
            StepKind.CIRCLE,
            (base_line, circle_d),
        ),
        ProofStep(
            "I.22.3",
            "Intersect circle C(B, E) with C(A, D) at F",
            "Postulate 3 & Prop. I.20",
            StepKind.INTERSECTION,
            (circle_e, apex_f),
        ),
        ProofStep(
            "I.22.4",
            "Join AF and BF to complete triangle ABF",
            "Postulate 1 & Prop. I.22",
            StepKind.CONCLUSION,
            (a, base_end, apex_f, base_line, side_af, side_bf),
        ),
    )
    return ProofNode(
        prop_id="I.22",
        book=1,
        title="Triangle from Three Segments",
        statement="Out of three straight lines, which are equal to three given straight lines, to construct a triangle.",
        prerequisites=("P.1", "P.3", "I.3", "I.20"),
        steps=steps,
    )
def build_prop_i_23_copy_angle(
    vertex: Point2D,
    arm_a: Point2D,
    arm_b: Point2D,
    target_origin: Point2D,
) -> ProofNode:
    """Book I, Prop. 23: Construct a rectilinear angle equal to a given angle on a given ray."""
    _require_distinct_points(vertex, arm_a, "Prop. I.23")
    _require_distinct_points(vertex, arm_b, "Prop. I.23")
    _require_distinct_points(target_origin, vertex, "Prop. I.23")
    _require_distinct_points(target_origin, arm_a, "Prop. I.23")

    vec_ab_x = arm_a.x - vertex.x
    vec_ab_y = arm_a.y - vertex.y
    vec_ac_x = arm_b.x - vertex.x
    vec_ac_y = arm_b.y - vertex.y

    len_ab = math.hypot(vec_ab_x, vec_ab_y)
    len_ac = math.hypot(vec_ac_x, vec_ac_y)
    len_bc = math.hypot(arm_b.x - arm_a.x, arm_b.y - arm_a.y)

    # Punctul E pe raza țintă la distanța AB de D (target_origin).
    target_end = Point2D(target_origin.x + vec_ab_x, target_origin.y + vec_ab_y, "E")

    # Intersecția cercurilor C(D, |AC|) și C(E, |BC|) pentru vârful F (cu fallback sigur).
    copied_apex = _intersect_or_translate_apex(
        origin=target_origin,
        end=target_end,
        radius_origin=len_ac,
        radius_end=len_bc,
        fallback_dx=vec_ac_x,
        fallback_dy=vec_ac_y,
        label="F",
    )

    orig_arm_a = Line2D(vertex, arm_a)
    orig_arm_b = Line2D(vertex, arm_b)
    helper_seg = Line2D(arm_a, arm_b)

    target_ray = Line2D(target_origin, target_end)
    copied_arm = Line2D(target_origin, copied_apex)
    copied_base = Line2D(target_end, copied_apex)

    circle_at_d = Circle2D(target_origin, len_ac)
    circle_at_e = Circle2D(target_end, len_bc)

    steps = (
        ProofStep(
            "I.23.1",
            "Given angle BAC and target ray DE",
            "Given",
            StepKind.GIVEN,
            (vertex, arm_a, arm_b, target_origin, target_end, orig_arm_a, orig_arm_b),
        ),
        ProofStep(
            "I.23.2",
            "Join BC to close reference triangle ABC and place ray DE",
            "Postulate 1",
            StepKind.LINE,
            (helper_seg, target_ray),
        ),
        ProofStep(
            "I.23.3",
            "Transfer sides AC and BC with circles at D and E to locate F",
            "Prop. I.8 & Prop. I.22",
            StepKind.INTERSECTION,
            (circle_at_d, circle_at_e, copied_apex),
        ),
        ProofStep(
            "I.23.4",
            "Join DF and EF: angle FDE equals angle BAC",
            "Prop. I.8",
            StepKind.CONCLUSION,
            (target_origin, target_end, copied_apex, target_ray, copied_arm, copied_base),
        ),
    )
    return ProofNode(
        prop_id="I.23",
        book=1,
        title="Copy Rectilinear Angle",
        statement="On a given straight line and at a point on it to construct a rectilineal angle equal to a given rectilineal angle.",
        prerequisites=("P.1", "I.8", "I.22"),
        steps=steps,
    )


def _intersect_or_translate_apex(
    *,
    origin: Point2D,
    end: Point2D,
    radius_origin: float,
    radius_end: float,
    fallback_dx: float,
    fallback_dy: float,
    label: str,
) -> Point2D:
    dx = end.x - origin.x
    dy = end.y - origin.y
    dist = math.hypot(dx, dy)
    if dist <= 1e-9 or radius_origin <= 1e-9 or radius_end <= 1e-9:
        return Point2D(origin.x + fallback_dx, origin.y + fallback_dy, label)

    # Proiecția intersecției pe axa DE.
    a = (radius_origin * radius_origin - radius_end * radius_end + dist * dist) / (2.0 * dist)
    h_sq = radius_origin * radius_origin - a * a
    if h_sq < 0.0:
        return Point2D(origin.x + fallback_dx, origin.y + fallback_dy, label)

    h = math.sqrt(h_sq)
    ux = dx / dist
    uy = dy / dist
    px = origin.x + a * ux
    py = origin.y + a * uy

    # Alege semiplanul cu y mai mare (sau cel mai apropiat de translația inițială).
    cand_1 = (px - h * uy, py + h * ux)
    cand_2 = (px + h * uy, py - h * ux)
    target_x = origin.x + fallback_dx
    target_y = origin.y + fallback_dy
    d1 = math.hypot(cand_1[0] - target_x, cand_1[1] - target_y)
    d2 = math.hypot(cand_2[0] - target_x, cand_2[1] - target_y)
    fx, fy = cand_1 if d1 <= d2 else cand_2
    return Point2D(fx, fy, label)
def _require_non_collinear(
    a: Point2D,
    b: Point2D,
    c: Point2D,
    context: str,
) -> None:
    cross = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)
    if abs(cross) <= 1e-9:
        raise GeometryValidationError(f"{context} requires non-collinear points.")

def _build_comparison_triangle(
    a: Point2D,
    b: Point2D,
    c: Point2D,
    dx: float = 5.5,
    angle_factor: float = 0.55,
) -> tuple[Point2D, Point2D, Point2D, Line2D, Line2D, Line2D]:
    side_ab = a.distance_to(b)
    side_ac = a.distance_to(c)

    d = Point2D(a.x + dx, a.y, "D")
    e = Point2D(d.x + side_ab, d.y, "E")
    f = Point2D(
        d.x + side_ac * angle_factor,
        d.y + side_ac * 0.65,
        "F",
    )
    return d, e, f, Line2D(d, e), Line2D(d, f), Line2D(e, f)

def build_prop_i_24_hinge_inequality(
    a: Point2D,
    b: Point2D,
    c: Point2D,
) -> ProofNode:
    """Book I, Prop. 24: Two sides equal, greater included angle implies greater third side."""
    _require_distinct_points(a, b, "Prop. I.24")
    _require_distinct_points(a, c, "Prop. I.24")
    _require_distinct_points(b, c, "Prop. I.24")
    _require_non_collinear(a, b, c, "Prop. I.24")

    ab = Line2D(a, b)
    ac = Line2D(a, c)
    bc = Line2D(b, c)
    d, e, f, de, df, ef = _build_comparison_triangle(a, b, c, dx=5.5, angle_factor=0.35)

    steps = (
        ProofStep(
            "I.24.1",
            "Given triangles with two equal pairs of sides",
            "Given",
            StepKind.GIVEN,
            (a, b, c, ab, ac, bc, d, e, f, de, df, ef),
        ),
        ProofStep(
            "I.24.2",
            "Copy greater included angle at vertex",
            "Prop. I.23",
            StepKind.LINE,
            (ab, ac, de, df),
        ),
        ProofStep(
            "I.24.3",
            "Compare bases opposite the included angles",
            "Prop. I.4 & Prop. I.5",
            StepKind.INTERSECTION,
            (bc, ef),
        ),
        ProofStep(
            "I.24.4",
            "Base opposite larger angle is greater",
            "Prop. I.20 & Prop. I.24",
            StepKind.CONCLUSION,
            (a, b, c, ab, ac, bc, d, e, f, de, df, ef),
        ),
    )
    return ProofNode(
        prop_id="I.24",
        book=1,
        title="Hinge Theorem (SAS Inequality)",
        statement="If two triangles have two sides equal to two sides respectively, but have the one that contains the angles greater than the other, they will also have the base greater than the base.",
        prerequisites=("I.4", "I.5", "I.20", "I.23"),
        steps=steps,
    )


def build_prop_i_25_converse_hinge_inequality(
    a: Point2D,
    b: Point2D,
    c: Point2D,
) -> ProofNode:
    """Book I, Prop. 25: Converse of the hinge theorem on included angles."""
    _require_distinct_points(a, b, "Prop. I.25")
    _require_distinct_points(a, c, "Prop. I.25")
    _require_distinct_points(b, c, "Prop. I.25")
    _require_non_collinear(a, b, c, "Prop. I.25")

    ab = Line2D(a, b)
    ac = Line2D(a, c)
    bc = Line2D(b, c)
    d, e, f, de, df, ef = _build_comparison_triangle(a, b, c, dx=5.5, angle_factor=0.30)

    steps = (
        ProofStep(
            "I.25.1",
            "Given triangles with two equal sides and unequal bases",
            "Given",
            StepKind.GIVEN,
            (a, b, c, ab, ac, bc, d, e, f, de, df, ef),
        ),
        ProofStep(
            "I.25.2",
            "Assume included angles are equal",
            "Prop. I.4",
            StepKind.INTERSECTION,
            (ab, ac, de, df),
        ),
        ProofStep(
            "I.25.3",
            "Rule out smaller included angle",
            "Prop. I.24",
            StepKind.LINE,
            (bc, ef),
        ),
        ProofStep(
            "I.25.4",
            "Angle opposite greater base is greater",
            "Prop. I.25",
            StepKind.CONCLUSION,
            (a, b, c, ab, ac, bc, d, e, f, de, df, ef),
        ),
    )
    return ProofNode(
        prop_id="I.25",
        book=1,
        title="Converse Hinge Theorem",
        statement="If two triangles have two sides equal to two sides respectively, but have the base greater than the base, they will also have the one of the angles contained by the straight lines greater than the other.",
        prerequisites=("I.4", "I.24"),
        steps=steps,
    )

def build_prop_i_26_aas_asa_congruence(
    a: Point2D,
    b: Point2D,
    c: Point2D,
    dx: float = 5.5,
) -> ProofNode:
    """Book I, Prop. 26: AAS / ASA triangle congruence."""
    _require_distinct_points(a, b, "Prop. I.26")
    _require_distinct_points(a, c, "Prop. I.26")
    _require_distinct_points(b, c, "Prop. I.26")
    _require_non_collinear(a, b, c, "Prop. I.26")

    d = Point2D(a.x + dx, a.y, "D")
    e = Point2D(b.x + dx, b.y, "E")
    f = Point2D(c.x + dx, c.y, "F")

    t1 = (a, b, c, Line2D(a, b), Line2D(a, c), Line2D(b, c))
    t2 = (d, e, f, Line2D(d, e), Line2D(d, f), Line2D(e, f))

    steps = (
        ProofStep("I.26.1", "Given two triangles with two equal angles and one side", "Given", StepKind.GIVEN, t1 + t2),
        ProofStep("I.26.2", "Assume unequal third sides and cut equal segment", "Prop. I.3", StepKind.LINE, (Line2D(d, f), Line2D(e, f))),
        ProofStep("I.26.3", "Apply SAS congruence to contradict exterior angle", "Prop. I.4 & I.16", StepKind.INTERSECTION, (c, f)),
        ProofStep("I.26.4", "Triangles are congruent in remaining sides and angle", "Prop. I.26", StepKind.CONCLUSION, t1 + t2),
    )
    return ProofNode(
        prop_id="I.26",
        book=1,
        title="AAS / ASA Congruence",
        statement="If two triangles have two angles equal to two angles respectively, and one side equal to one side, then they also have the remaining sides equal and the remaining angle equal.",
        prerequisites=("I.4", "I.16", "I.23"),
        steps=steps,
    )


def build_prop_i_27_alternate_interior_angles_parallel(
    p1: Point2D,
    p2: Point2D,
    q1: Point2D,
    q2: Point2D,
    t1: Point2D,
    t2: Point2D,
) -> ProofNode:
    """Book I, Prop. 27: Equal alternate interior angles imply parallel lines."""
    _require_distinct_points(p1, p2, "Prop. I.27")
    _require_distinct_points(q1, q2, "Prop. I.27")
    _require_distinct_points(t1, t2, "Prop. I.27")

    line_ab = Line2D(p1, p2)
    line_cd = Line2D(q1, q2)
    transversal = Line2D(t1, t2)

    steps = (
        ProofStep("I.27.1", "Given transversal cutting two lines with equal alternate angles", "Given", StepKind.GIVEN, (p1, p2, q1, q2, t1, t2, line_ab, line_cd, transversal)),
        ProofStep("I.27.2", "Suppose lines meet at a point forming a triangle", "Postulate 2", StepKind.INTERSECTION, (t1, t2)),
        ProofStep("I.27.3", "Compare exterior and interior opposite angles", "Prop. I.16", StepKind.LINE, (line_ab, line_cd)),
        ProofStep("I.27.4", "Lines do not meet and are parallel", "Prop. I.27", StepKind.CONCLUSION, (line_ab, line_cd, transversal)),
    )
    return ProofNode(
        prop_id="I.27",
        book=1,
        title="Alternate Interior Angles Parallelism",
        statement="If a straight line falling on two straight lines makes the alternate angles equal to one another, the straight lines will be parallel to one another.",
        prerequisites=("I.16", "I.23"),
        steps=steps,
    )
def build_prop_i_28_exterior_angle_parallelism(
    p1: Point2D,
    p2: Point2D,
    q1: Point2D,
    q2: Point2D,
    t1: Point2D,
    t2: Point2D,
) -> ProofNode:
    """Book I, Prop. 28: Exterior or same-side interior angle condition for parallel lines."""
    _require_distinct_points(p1, p2, "Prop. I.28")
    _require_distinct_points(q1, q2, "Prop. I.28")
    _require_distinct_points(t1, t2, "Prop. I.28")

    line_ab = Line2D(p1, p2)
    line_cd = Line2D(q1, q2)
    transversal = Line2D(t1, t2)

    steps = (
        ProofStep(
            "I.28.1",
            "Given transversal with equal exterior and interior angles",
            "Given",
            StepKind.GIVEN,
            (p1, p2, q1, q2, t1, t2, line_ab, line_cd, transversal),
        ),
        ProofStep(
            "I.28.2",
            "Relate exterior angle to vertical opposite angle",
            "Prop. I.15",
            StepKind.LINE,
            (transversal,),
        ),
        ProofStep(
            "I.28.3",
            "Reduce to equal alternate interior angles",
            "Prop. I.27",
            StepKind.INTERSECTION,
            (p1, q1),
        ),
        ProofStep(
            "I.28.4",
            "Lines AB and CD are parallel",
            "Prop. I.28",
            StepKind.CONCLUSION,
            (line_ab, line_cd, transversal),
        ),
    )
    return ProofNode(
        prop_id="I.28",
        book=1,
        title="Exterior Angle Parallelism Criterion",
        statement=(
            "If a straight line falling on two straight lines makes the exterior angle "
            "equal to the interior and opposite angle on the same side, or the interior "
            "angles on the same side equal to two right angles, the straight lines will "
            "be parallel to one another."
        ),
        prerequisites=("I.15", "I.27"),
        steps=steps,
    )


def build_prop_i_29_parallel_alternate_angles(
    p1: Point2D,
    p2: Point2D,
    q1: Point2D,
    q2: Point2D,
    t1: Point2D,
    t2: Point2D,
) -> ProofNode:
    """Book I, Prop. 29: Transversal on parallel lines yields equal alternate angles."""
    _require_distinct_points(p1, p2, "Prop. I.29")
    _require_distinct_points(q1, q2, "Prop. I.29")
    _require_distinct_points(t1, t2, "Prop. I.29")

    line_ab = Line2D(p1, p2)
    line_cd = Line2D(q1, q2)
    transversal = Line2D(t1, t2)

    steps = (
        ProofStep(
            "I.29.1",
            "Given parallel lines AB and CD cut by transversal",
            "Given",
            StepKind.GIVEN,
            (p1, p2, q1, q2, t1, t2, line_ab, line_cd, transversal),
        ),
        ProofStep(
            "I.29.2",
            "Assume alternate angles are unequal and compare",
            "Prop. I.27",
            StepKind.INTERSECTION,
            (p2, q2),
        ),
        ProofStep(
            "I.29.3",
            "Use straight-line angle sum to contradict",
            "Prop. I.13 & I.15",
            StepKind.LINE,
            (line_ab, line_cd),
        ),
        ProofStep(
            "I.29.4",
            "Alternate interior angles are equal",
            "Prop. I.29",
            StepKind.CONCLUSION,
            (line_ab, line_cd, transversal),
        ),
    )
    return ProofNode(
        prop_id="I.29",
        book=1,
        title="Alternate Angles on Parallel Lines",
        statement=(
            "A straight line falling on parallel straight lines makes the alternate angles "
            "equal to one another, the exterior angle equal to the interior and opposite "
            "angle, and the interior angles on the same side equal to two right angles."
        ),
        prerequisites=("I.13", "I.15", "I.27"),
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
    p2_line = Line2D(a, b)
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
    postulate_2 = ProofNode(
        prop_id="P.2",
        book=1,
        title="Postulate 2",
        statement="To produce a finite straight line continuously in a straight line.",
        prerequisites=(),
        steps=(
            ProofStep(
                step_id="P.2.1",
                title="Postulate 2",
                justification="Axiomatic root",
                kind=StepKind.LINE,
                entities=(a, b, p2_line),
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
    cn_2 = _axiom_node(
        "CN.2",
        "Common Notion 2",
        "If equals be added to equals, the wholes are equal.",
    )
    for root in (postulate_1, postulate_2, postulate_3, cn_1,cn_2):
        dag.register(root)

    dag.register(build_prop_i_1(a, b))
    dag.register(build_prop_i_2_segment_transfer(origin, a, b))
    dag.register(build_prop_i_3_cut_off_segment(a, b, 2.0))
    dag.register(build_prop_i_10_midpoint(a, b))
    dag.register(build_prop_i_11_perpendicular(a, b, c_mid))

    arm_a = Point2D(6.0, 0.0, "B")
    arm_b = Point2D(4.0, 5.0, "E")
    point_p = Point2D(3.0, 4.0, "P")

    dag.register(build_prop_i_9_bisect_angle(a, arm_a, arm_b))
    dag.register(build_prop_i_12_drop_perpendicular(point_p, a, b))

    iso_apex = Point2D(3.0, 5.0, "A")
    iso_b = Point2D(1.0, 0.0, "B")
    iso_c = Point2D(5.0, 0.0, "C")

    dag.register(build_prop_i_5_isosceles_base_angles(iso_apex, iso_b, iso_c))
    dag.register(build_prop_i_8_sss_congruence(a, b, Point2D(3.0, 4.5, "C")))

    tri_c = Point2D(3.0, 4.5, "C")
    ray_d = Point2D(4.5, 3.5, "D")
    line_c = Point2D(1.0, 4.0, "F")
    line_d = Point2D(5.0, -4.0, "G")
    cross_e = Point2D(3.0, 0.0, "E")

    dag.register(build_prop_i_4_sas_congruence(a, b, tri_c))
    dag.register(build_prop_i_6_converse_isosceles(iso_b, iso_c, iso_apex))
    dag.register(build_prop_i_7_uniqueness_triangle(a, b, tri_c))
    dag.register(build_prop_i_13_straight_line_angles(a, b, c_mid, ray_d))
    dag.register(build_prop_i_14_converse_straight_line_angles(a, b, c_mid, ray_d))
    dag.register(build_prop_i_15_vertical_angles(a, b, line_c, line_d, cross_e))

    ineq_a = Point2D(0.0, 0.0, "A")
    ineq_b = Point2D(7.0, 0.0, "B")
    ineq_c = Point2D(2.5, 4.5, "C")
    inner_d = Point2D(3.2, 1.8, "D")

    dag.register(build_prop_i_16_exterior_angle(ineq_a, ineq_b, ineq_c))
    dag.register(build_prop_i_17_angle_sum_bound(ineq_a, ineq_b, ineq_c))
    dag.register(build_prop_i_18_greater_side_angle(ineq_a, ineq_b, ineq_c))
    dag.register(build_prop_i_19_greater_angle_side(ineq_a, ineq_b, ineq_c))
    dag.register(build_prop_i_20_triangle_inequality(ineq_a, ineq_b, ineq_c))
    dag.register(build_prop_i_21_interior_triangle(ineq_a, ineq_b, ineq_c, inner_d))

    prop_i_22 = build_prop_i_22_triangle_from_segments(
        Point2D(0.0, 0.0, "A"),
        Point2D(4.0, 0.0, "B"),
        Point2D(2.0, 3.0, "C"),
        4.0,
        3.5,
        3.5,
    )
    prop_i_23 = build_prop_i_23_copy_angle(
        Point2D(0.0, 0.0, "A"),
        Point2D(4.0, 0.0, "B"),
        Point2D(2.0, 3.0, "C"),
        Point2D(0.0, -3.0, "D"),
    )
    prop_i_24 = build_prop_i_24_hinge_inequality(
        Point2D(0.0, 0.0, "A"),
        Point2D(4.0, 0.0, "B"),
        Point2D(2.0, 3.0, "C"),
    )
    prop_i_25 = build_prop_i_25_converse_hinge_inequality(
        Point2D(0.0, 0.0, "A"),
        Point2D(4.0, 0.0, "B"),
        Point2D(2.0, 3.0, "C"),
    )
    for node in (
        prop_i_22,
        prop_i_23,
        prop_i_24,
        prop_i_25

    ):
        dag.register(node)

        prop_i_26 = build_prop_i_26_aas_asa_congruence(
        Point2D(0.0, 0.0, "A"),
        Point2D(4.0, 0.0, "B"),
        Point2D(2.0, 3.0, "C"),
    )
    dag.register(prop_i_26)

    prop_i_27 = build_prop_i_27_alternate_interior_angles_parallel(
        Point2D(-4.0, 2.0, "P1"),
        Point2D(4.0, 2.0, "P2"),
        Point2D(-4.0, -2.0, "Q1"),
        Point2D(4.0, -2.0, "Q2"),
        Point2D(-2.0, -4.0, "T1"),
        Point2D(2.0, 4.0, "T2"),
    )
    dag.register(prop_i_27)
    prop_i_28 = build_prop_i_28_exterior_angle_parallelism(
        Point2D(-4.0, 2.0, "P1"),
        Point2D(4.0, 2.0, "P2"),
        Point2D(-4.0, -2.0, "Q1"),
        Point2D(4.0, -2.0, "Q2"),
        Point2D(-2.0, -4.0, "T1"),
        Point2D(2.0, 4.0, "T2"),
    )
    dag.register(prop_i_28)

    prop_i_29 = build_prop_i_29_parallel_alternate_angles(
        Point2D(-4.0, 2.0, "P1"),
        Point2D(4.0, 2.0, "P2"),
        Point2D(-4.0, -2.0, "Q1"),
        Point2D(4.0, -2.0, "Q2"),
        Point2D(-2.0, -4.0, "T1"),
        Point2D(2.0, 4.0, "T2"),
    )
    dag.register(prop_i_29)
    return dag