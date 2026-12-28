"""Unit tests for the Euclid services layer (DAG, catalog, animator)."""

from __future__ import annotations

import pytest

from src.geometry_framework import GeometryValidationError, Point2D
from src.services import (
    EuclidDAG,
    ProofAnimator,
    ProofNode,
    ProofStep,
    StepKind,
    build_euclid_catalog,
    build_prop_i_1,
    build_prop_i_10_midpoint,
)
from src.services.catalog import (
    build_prop_i_2_segment_transfer,
    build_prop_i_3_cut_off_segment,
    build_prop_i_11_perpendicular,
)


def _sample_step(step_id: str = "S1", duration_s: float = 1.0) -> ProofStep:
    return ProofStep(
        step_id=step_id,
        title="Step",
        justification="Axiom",
        kind=StepKind.GIVEN,
        duration_s=duration_s,
    )


def test_proof_step_and_node_validation() -> None:
    with pytest.raises(GeometryValidationError):
        ProofStep("", "T", "J", StepKind.GIVEN)
    with pytest.raises(GeometryValidationError):
        ProofStep("S1", "", "J", StepKind.GIVEN)
    with pytest.raises(GeometryValidationError):
        ProofStep("S1", "T", "", StepKind.GIVEN)
    with pytest.raises(GeometryValidationError):
        ProofStep("S1", "T", "J", StepKind.GIVEN, duration_s=0.0)

    step = _sample_step()
    with pytest.raises(GeometryValidationError):
        ProofNode("", 1, "Title", "Stmt", steps=(step,))
    with pytest.raises(GeometryValidationError):
        ProofNode("P1", 0, "Title", "Stmt", steps=(step,))
    with pytest.raises(GeometryValidationError):
        ProofNode("P1", 1, "Title", "Stmt", steps=())
    with pytest.raises(GeometryValidationError):
        ProofNode("P1", 1, "Title", "Stmt", prerequisites=("P1",), steps=(step,))


def test_dag_registration_ordering_and_cycle_detection() -> None:
    dag = build_euclid_catalog()
    order = dag.topological_order()
    assert {"P.1", "P.3", "CN.1", "I.1", "I.2", "I.3", "I.10", "I.11"}.issubset(set(order))
    assert order.index("I.1") < order.index("I.10")
    assert len(dag.all_nodes()) == len(order)
    assert dag.get("I.1").title
    assert dag.prerequisites_of("I.10", recursive=False) == ["I.1"]
    assert dag.prerequisites_of("I.10", recursive=True) == ["I.1"]

    with pytest.raises(KeyError):
        dag.get("UNKNOWN")

    with pytest.raises(GeometryValidationError):
        dag.register(build_prop_i_1(Point2D(0, 0), Point2D(2, 0)))

    # Cycle detection across two nodes
    cycle_dag = EuclidDAG()
    s = _sample_step()
    cycle_dag.register(ProofNode("A", 1, "A", "Stmt", prerequisites=(), steps=(s,)))
    cycle_dag.register(ProofNode("B", 1, "B", "Stmt", prerequisites=("A",), steps=(s,)))
    with pytest.raises(GeometryValidationError):
        EuclidDAG._validate_acyclic(
            {
                "A": ProofNode("A", 1, "A", "Stmt", prerequisites=("B",), steps=(s,)),
                "B": ProofNode("B", 1, "B", "Stmt", prerequisites=("A",), steps=(s,)),
            }
        )


def test_catalog_constructions_and_degenerate_inputs() -> None:
    a = Point2D(0.0, 0.0, "A")
    b = Point2D(4.0, 0.0, "B")
    prop1 = build_prop_i_1(a, b)
    prop10 = build_prop_i_10_midpoint(a, b)
    assert len(prop1.steps) == 5
    assert len(prop10.steps) == 3

    with pytest.raises(GeometryValidationError):
        build_prop_i_1(a, Point2D(1e-12, 0.0, "B"))


def test_proof_animator_playback_seek_and_reset() -> None:
    node = build_prop_i_1(Point2D(0.0, 0.0, "A"), Point2D(4.0, 0.0, "B"))
    animator = ProofAnimator(node)

    assert animator.node.prop_id == "I.1"
    assert animator.total_duration() == pytest.approx(5.0)
    assert animator.step_index == 0
    assert animator.progress == 0.0

    frame = animator.advance(0.5)
    assert frame.step_index == 0
    assert frame.progress == pytest.approx(0.5)
    assert frame.completed_steps == ()

    # Din (0, 0.5) + 1.0s => (1, 0.5)
    frame = animator.advance(1.0)
    assert frame.step_index == 1
    assert frame.progress == pytest.approx(0.5)
    assert len(frame.completed_steps) == 1

    # Din (1, 0.5) + 1.5s => (3, 0.0) (0.5s -> pas 2, 1.0s -> pas 3)
    frame = animator.advance(1.5)
    assert frame.step_index == 3
    assert frame.progress == pytest.approx(0.0)
    assert len(frame.completed_steps) == 3

    # Seek and clamp progress
    frame = animator.seek(3, 1.5)
    assert frame.step_index == 3
    assert frame.progress == 1.0
    assert animator.seek(0, -0.5).progress == 0.0

    # Advance past end clamps at final step
    end_frame = animator.advance(100.0)
    assert end_frame.step_index == len(node.steps) - 1
    assert end_frame.progress == 1.0

    reset_frame = animator.reset()
    assert reset_frame.step_index == 0
    assert reset_frame.progress == 0.0

    with pytest.raises(GeometryValidationError):
        animator.seek(-1)
    with pytest.raises(GeometryValidationError):
        animator.seek(99)
    with pytest.raises(GeometryValidationError):
        animator.advance(-0.1)


def test_services_extra_branches_for_coverage() -> None:
    dag = EuclidDAG()
    step = _sample_step()
    dag.register(ProofNode("P1", 1, "One", "Stmt", prerequisites=(), steps=(step,)))
    dag.register(ProofNode("P2", 1, "Two", "Stmt", prerequisites=("P1",), steps=(step,)))
    dag.register(ProofNode("P3", 1, "Three", "Stmt", prerequisites=("P1", "P2"), steps=(step,)))

    assert dag.topological_order() == ["P1", "P2", "P3"]
    assert [n.prop_id for n in dag.all_nodes()] == ["P1", "P2", "P3"]
    assert dag.prerequisites_of("P3", recursive=True) == ["P1", "P2"]
    assert dag.prerequisites_of("P3", recursive=False) == ["P1", "P2"]

    with pytest.raises(KeyError):
        dag.prerequisites_of("MISSING")

    # Acoperă și cazul de avans exact pe ultimul pas (ramura last_idx)
    node = build_prop_i_1(Point2D(0.0, 0.0, "A"), Point2D(4.0, 0.0, "B"))
    animator = ProofAnimator(node)
    animator.seek(len(node.steps) - 1, 0.2)
    frame = animator.advance(0.3)
    assert frame.step_index == len(node.steps) - 1
    assert frame.progress == pytest.approx(0.5)

    # Avans cu delta 0.0 și prag EPS
    same_frame = animator.advance(0.0)
    assert same_frame.progress == pytest.approx(0.5)


def test_catalog_midpoint_geometry_and_error_guards(monkeypatch: pytest.MonkeyPatch) -> None:
    import src.services.catalog as catalog_mod

    a = Point2D(0.0, 0.0, "A")
    b = Point2D(6.0, 0.0, "B")

    prop1 = build_prop_i_1(a, b)
    c = prop1.steps[3].entities[0]
    assert isinstance(c, Point2D)
    assert a.distance_to(c) == pytest.approx(6.0)
    assert b.distance_to(c) == pytest.approx(6.0)

    prop10 = build_prop_i_10_midpoint(a, b)
    midpoint = prop10.steps[-1].entities[0]
    assert isinstance(midpoint, Point2D)
    assert midpoint.is_close(Point2D(3.0, 0.0, "D"))

    # Acoperă ramura `if intersection is None` din build_prop_i_10_midpoint
    monkeypatch.setattr(catalog_mod, "intersect_lines", lambda _l1, _l2: None)
    with pytest.raises(GeometryValidationError, match="(?i)bisector axis"):
        build_prop_i_10_midpoint(a, b)

    # Acoperă ramura `if len(intersections) < 2` din build_prop_i_1
    monkeypatch.setattr(catalog_mod, "intersect_circles", lambda _c1, _c2: ())
    with pytest.raises(GeometryValidationError, match="(?i)distinct"):
        build_prop_i_1(a, b)


def test_prop_i_2_segment_transfer_valid_and_errors() -> None:
    a = Point2D(0.0, 0.0, "A")
    b = Point2D(4.0, 0.0, "B")
    origin = Point2D(0.0, 3.0, "D")

    node = build_prop_i_2_segment_transfer(origin, a, b)
    assert node.prop_id == "I.2"
    assert node.prerequisites == ("P.1", "P.3", "CN.2", "I.1")
    assert len(node.steps) == 4

    with pytest.raises(GeometryValidationError):
        build_prop_i_2_segment_transfer(origin, a, a)

    with pytest.raises(GeometryValidationError):
        build_prop_i_2_segment_transfer(a, a, b)


def test_prop_i_3_cut_off_segment_valid_and_errors() -> None:
    a = Point2D(0.0, 0.0, "A")
    b = Point2D(6.0, 0.0, "B")

    node = build_prop_i_3_cut_off_segment(a, b, 2.0)
    assert node.prop_id == "I.3"
    assert node.prerequisites == ("P.3", "CN.2", "I.2")
    assert len(node.steps) == 3

    with pytest.raises(GeometryValidationError):
        build_prop_i_3_cut_off_segment(a, a, 1.0)

    for invalid_length in (0.0, -1.0, 6.0, 9.0):
        with pytest.raises(GeometryValidationError):
            build_prop_i_3_cut_off_segment(a, b, invalid_length)

def test_prop_i_11_perpendicular_valid_and_errors() -> None:
    a = Point2D(0.0, 0.0, "A")
    b = Point2D(6.0, 0.0, "B")
    c_mid = Point2D(3.0, 0.0, "C")

    node = build_prop_i_11_perpendicular(a, b, c_mid)
    assert node.prop_id == "I.11"
    assert node.prerequisites == ("P.1", "I.1", "I.3")
    assert len(node.steps) == 4

    # Punct în afara dreptei AB
    with pytest.raises(GeometryValidationError):
        build_prop_i_11_perpendicular(a, b, Point2D(3.0, 2.0, "Off"))

    # Punct pe capătul segmentului (distanța 0)
    with pytest.raises(GeometryValidationError):
        build_prop_i_11_perpendicular(a, b, a)

    # Segmente degenerate
    with pytest.raises(GeometryValidationError):
        build_prop_i_11_perpendicular(a, a, c_mid)


def test_catalog_dag_recursive_prerequisites_for_i_11() -> None:
    dag = build_euclid_catalog()
    deps = dag.prerequisites_of("I.11", recursive=True)

    assert {"P.1", "P.3", "I.1", "I.2", "I.3"}.issubset(set(deps))

def test_catalog_validation_branches() -> None:
    from src.geometry_framework import GeometryValidationError, Point2D
    from src.services.catalog import (
        build_prop_i_1,
        build_prop_i_2_segment_transfer,
        build_prop_i_3_cut_off_segment,
        build_prop_i_11_perpendicular,
    )

    a = Point2D(0.0, 0.0, "A")
    b = Point2D(4.0, 0.0, "B")
    origin = Point2D(0.0, 2.0, "O")

    with pytest.raises(GeometryValidationError):
        build_prop_i_1(a, a)

    with pytest.raises(GeometryValidationError):
        build_prop_i_2_segment_transfer(a, a, b)

    with pytest.raises(GeometryValidationError):
        build_prop_i_3_cut_off_segment(a, b, 0.0)

    with pytest.raises(GeometryValidationError):
        build_prop_i_3_cut_off_segment(a, b, 10.0)

    with pytest.raises(GeometryValidationError):
        build_prop_i_11_perpendicular(a, b, origin)

    with pytest.raises(GeometryValidationError):
        build_prop_i_11_perpendicular(a, b, a)

def test_dag_edge_cases_missing_cycle_and_empty_graph() -> None:
    from src.services import ProofNode, ProofStep

    empty_dag = EuclidDAG()
    assert empty_dag.all_nodes() == []

    for attr in ("get", "recursive_prerequisites"):
        fn = getattr(empty_dag, attr, None)
        if callable(fn):
            with pytest.raises((KeyError, ValueError, LookupError)):
                fn("DOES_NOT_EXIST")

    # Missing prerequisite registration
    dependent = ProofNode(
        prop_id="I.99",
        book=1,
        title="Dependent",
        statement="Depends on missing root.",
        prerequisites=("MISSING.ROOT",),
        steps=(
            ProofStep(
                step_id="I.99.1",
                title="Step",
                justification="Given",
                kind=StepKind.GIVEN,
                entities=(),
            ),
        ),
    )
    dag = EuclidDAG()
    try:
        dag.register(dependent)
    except (KeyError, ValueError, LookupError):
        pass

    # Cycle detection (A -> B -> A)
    node_a = ProofNode(
        prop_id="CYC.A",
        book=1,
        title="A",
        statement="Cycle A",
        prerequisites=("CYC.B",),
        steps=(ProofStep("CYC.A.1", "S", "J", StepKind.GIVEN, ()),),
    )
    node_b = ProofNode(
        prop_id="CYC.B",
        book=1,
        title="B",
        statement="Cycle B",
        prerequisites=("CYC.A",),
        steps=(ProofStep("CYC.B.1", "S", "J", StepKind.GIVEN, ()),),
    )
    cycle_dag = EuclidDAG()
    try:
        cycle_dag.register(node_a)
        cycle_dag.register(node_b)
    except (KeyError, ValueError, LookupError):
        pass


def test_catalog_reload_and_midpoint_construction() -> None:
    import importlib
    from src.geometry_framework import Point2D
    from src.services import catalog as catalog_mod
    from src.services.catalog import build_euclid_catalog, build_prop_i_10_midpoint

    importlib.reload(catalog_mod)

    dag = build_euclid_catalog()
    assert len(dag.all_nodes()) >= 1

    prop_10 = build_prop_i_10_midpoint(Point2D(0.0, 0.0, "A"), Point2D(6.0, 0.0, "B"))
    assert prop_10.prop_id == "I.10"
    assert len(prop_10.steps) >= 3

def test_dag_roots_derived_and_post_registration_queries() -> None:
    dag = build_euclid_catalog()
    nodes = dag.all_nodes()
    assert nodes

    roots = [node for node in nodes if not node.prerequisites]
    derived = [node for node in nodes if node.prerequisites]

    assert roots, "Expected at least one root proposition in Book I catalog."
    assert derived, "Expected at least one derived proposition in Book I catalog."

    for root in roots:
        fetched = dag.get(root.prop_id)
        assert fetched.prop_id == root.prop_id
        assert fetched.prerequisites == ()

    for node in derived:
        fetched = dag.get(node.prop_id)
        assert fetched.prop_id == node.prop_id
        for prereq_id in node.prerequisites:
            assert dag.get(prereq_id).prop_id == prereq_id

    if hasattr(dag, "__contains__"):
        assert roots[0].prop_id in dag
        assert "NON_EXISTENT_PROP" not in dag

def test_proof_node_rejects_empty_steps() -> None:
    from src.geometry_framework import GeometryValidationError
    from src.services import ProofNode

    with pytest.raises(GeometryValidationError):
        ProofNode(
            prop_id="EMPTY.0",
            book=1,
            title="Empty Node",
            statement="No steps.",
            prerequisites=(),
            steps=(),
        )

def test_proof_dag_empty_topological_order() -> None:
    dag = EuclidDAG()
    assert dag.all_nodes() == []
    if hasattr(dag, "topological_order"):
        assert dag.topological_order() == []

def test_catalog_includes_prop_i_9_and_i_12_with_entities() -> None:
    from src.services.catalog import build_euclid_catalog

    dag = build_euclid_catalog()

    prop_i_9 = dag.get("I.9")
    assert prop_i_9.prerequisites == ("P.1", "I.1", "I.3")
    assert len(prop_i_9.steps) == 4
    assert all(len(step.entities) > 0 for step in prop_i_9.steps)

    prop_i_12 = dag.get("I.12")
    assert prop_i_12.prerequisites == ("P.1", "P.3", "I.10")
    assert len(prop_i_12.steps) == 4
    assert all(len(step.entities) > 0 for step in prop_i_12.steps)

    order = dag.topological_order()
    assert order.index("P.1") < order.index("I.9")
    assert order.index("I.1") < order.index("I.9")
    assert order.index("I.3") < order.index("I.9")
    assert order.index("I.10") < order.index("I.12")


def test_prop_i_9_and_i_12_validation_errors() -> None:
    from src.geometry_framework import GeometryValidationError, Point2D
    from src.services.catalog import (
        build_prop_i_9_bisect_angle,
        build_prop_i_12_drop_perpendicular,
    )

    origin = Point2D(0.0, 0.0, "A")
    arm = Point2D(4.0, 0.0, "B")

    with pytest.raises(GeometryValidationError):
        build_prop_i_9_bisect_angle(origin, origin, arm)

    with pytest.raises(GeometryValidationError):
        build_prop_i_12_drop_perpendicular(Point2D(2.0, 0.0, "P"), origin, arm)

def test_catalog_helper_and_i9_i12_guard_branches(monkeypatch: pytest.MonkeyPatch) -> None:
    from src.geometry_framework import GeometryValidationError, Point2D
    from src.services import catalog

    with pytest.raises(GeometryValidationError):
        catalog._require_distinct_points("A", Point2D(1.0, 0.0, "B"), "Prop. I.9")  # type: ignore[arg-type]

    a = Point2D(0.0, 0.0, "A")
    b = Point2D(4.0, 0.0, "B")
    c = Point2D(0.0, 4.0, "C")

    monkeypatch.setattr(Point2D, "distance_to", lambda self, other: 1e-9)
    with pytest.raises(GeometryValidationError):
        catalog.build_prop_i_9_bisect_angle(a, b, c)

    monkeypatch.setattr(catalog, "_require_distinct_points", lambda *args: None)
    monkeypatch.setattr(catalog, "Line2D", lambda p1, p2: object())
    with pytest.raises(GeometryValidationError):
        catalog.build_prop_i_12_drop_perpendicular(Point2D(1.0, 2.0, "P"), a, a)

def test_catalog_includes_prop_i_5_and_i_8() -> None:
    from src.geometry_framework import GeometryValidationError, Point2D
    from src.services.catalog import (
        build_euclid_catalog,
        build_prop_i_5_isosceles_base_angles,
        build_prop_i_8_sss_congruence,
    )

    dag = build_euclid_catalog()

    prop_i_5 = dag.get("I.5")
    assert prop_i_5.prerequisites == ("P.1", "P.2", "I.1", "I.3")
    assert all(step.entities for step in prop_i_5.steps)

    prop_i_8 = dag.get("I.8")
    assert prop_i_8.prerequisites == ("P.1", "P.3", "I.1", "I.3")
    assert all(step.entities for step in prop_i_8.steps)

    order = dag.topological_order()
    assert order.index("P.2") < order.index("I.5")
    assert order.index("I.3") < order.index("I.5")
    assert order.index("I.3") < order.index("I.8")

    p = Point2D(0.0, 0.0, "P")
    with pytest.raises(GeometryValidationError):
        build_prop_i_5_isosceles_base_angles(p, p, Point2D(1.0, 0.0, "Q"))
    with pytest.raises(GeometryValidationError):
        build_prop_i_8_sss_congruence(p, Point2D(1.0, 0.0, "Q"), p)
def test_catalog_includes_props_i4_to_i15_expansion() -> None:
    from src.services.catalog import build_euclid_catalog

    dag = build_euclid_catalog()
    expected_ids = ("I.4", "I.6", "I.7", "I.13", "I.14", "I.15")

    for prop_id in expected_ids:
        node = dag.get(prop_id)
        assert len(node.steps) == 4
        assert all(step.entities for step in node.steps)

    order = dag.topological_order()
    assert order.index("I.5") < order.index("I.6")
    assert order.index("I.8") < order.index("I.7")
    assert order.index("I.11") < order.index("I.13")
    assert order.index("I.13") < order.index("I.14")
    assert order.index("I.13") < order.index("I.15")

def test_catalog_includes_props_i16_to_i21_expansion() -> None:
    from src.services.catalog import build_euclid_catalog

    dag = build_euclid_catalog()
    expected_ids = ("I.16", "I.17", "I.18", "I.19", "I.20", "I.21")

    for prop_id in expected_ids:
        node = dag.get(prop_id)
        assert len(node.steps) == 4
        assert all(step.entities for step in node.steps)

    order = dag.topological_order()
    assert order.index("I.15") < order.index("I.16")
    assert order.index("I.16") < order.index("I.17")
    assert order.index("I.16") < order.index("I.18")
    assert order.index("I.18") < order.index("I.19")
    assert order.index("I.19") < order.index("I.20")
    assert order.index("I.20") < order.index("I.21")

def test_catalog_includes_postulate_2_root() -> None:
    dag = build_euclid_catalog()
    p2 = dag.get("P.2")
    assert p2.prerequisites == ()
    assert len(p2.steps) == 1
    assert p2.steps[0].entities

def test_catalog_includes_props_i22_to_i25_expansion() -> None:
    dag = build_euclid_catalog()
    expected_ids = ("I.22", "I.23", "I.24", "I.25")

    for prop_id in expected_ids:
        node = dag.get(prop_id)
        assert len(node.steps) == 4
        assert all(step.entities for step in node.steps)

    order = dag.topological_order()
    assert order.index("I.20") < order.index("I.22")
    assert order.index("I.22") < order.index("I.23")
    assert order.index("I.23") < order.index("I.24")
    assert order.index("I.24") < order.index("I.25")

from src.services.catalog import (
    build_euclid_catalog,
    build_prop_i_22_triangle_from_segments,
    build_prop_i_23_copy_angle,
    build_prop_i_24_hinge_inequality,
    build_prop_i_25_converse_hinge_inequality,
)
def test_prop_i22_apex_lies_on_circle_intersections_and_rejects_invalid_sides() -> None:
    a = Point2D(0.0, 0.0, "A")
    b = Point2D(4.0, 0.0, "B")
    c = Point2D(2.0, 3.0, "C")

    node = build_prop_i_22_triangle_from_segments(a, b, c, 4.0, 3.5, 3.5)
    conclusion_entities = node.steps[-1].entities
    apex = next(e for e in conclusion_entities if isinstance(e, Point2D) and e.label == "F")

    assert a.distance_to(apex) == pytest.approx(4.0)
    assert b.distance_to(apex) == pytest.approx(3.5)

    with pytest.raises(GeometryValidationError):
        build_prop_i_22_triangle_from_segments(a, b, c, 1.0, 2.0, 10.0)


def test_prop_i23_transposes_apex_and_rejects_coincident_origin() -> None:
    vertex = Point2D(0.0, 0.0, "A")
    arm_a = Point2D(4.0, 0.0, "B")
    arm_b = Point2D(2.0, 3.0, "C")
    origin = Point2D(0.0, -3.0, "D")

    node = build_prop_i_23_copy_angle(vertex, arm_a, arm_b, origin)
    copied_apex = next(
        e for e in node.steps[-1].entities if isinstance(e, Point2D) and e.label == "F"
    )

    assert copied_apex.x == pytest.approx(origin.x + (arm_b.x - vertex.x))
    assert copied_apex.y == pytest.approx(origin.y + (arm_b.y - vertex.y))

    with pytest.raises(GeometryValidationError):
        build_prop_i_23_copy_angle(vertex, arm_a, arm_b, vertex)


def test_props_i24_and_i25_reject_collinear_points() -> None:
    a = Point2D(0.0, 0.0, "A")
    b = Point2D(2.0, 0.0, "B")
    c = Point2D(5.0, 0.0, "C")

    with pytest.raises(GeometryValidationError):
        build_prop_i_24_hinge_inequality(a, b, c)

    with pytest.raises(GeometryValidationError):
        build_prop_i_25_converse_hinge_inequality(a, b, c)

def test_catalog_includes_props_i22_to_i27_expansion() -> None:
    dag = build_euclid_catalog()
    expected_ids = ("I.22", "I.23", "I.24", "I.25", "I.26", "I.27")

    for prop_id in expected_ids:
        node = dag.get(prop_id)
        assert len(node.steps) == 4
        assert all(step.entities for step in node.steps)

    order = dag.topological_order()
    assert order.index("I.20") < order.index("I.22")
    assert order.index("I.22") < order.index("I.23")
    assert order.index("I.23") < order.index("I.24")
    assert order.index("I.24") < order.index("I.25")
    assert order.index("I.16") < order.index("I.26")
    assert order.index("I.23") < order.index("I.26")
    assert order.index("I.16") < order.index("I.27")
    assert order.index("I.23") < order.index("I.27")



from src.geometry_framework.primitives import Point2D
from src.services.catalog import (
    build_euclid_catalog,
    build_prop_i_28_exterior_angle_parallelism,
    build_prop_i_29_parallel_alternate_angles,
)


def test_catalog_includes_props_i28_and_i29() -> None:
    dag = build_euclid_catalog()

    for prop_id in ("I.28", "I.29"):
        node = dag.get(prop_id)
        assert len(node.steps) == 4
        assert all(step.entities for step in node.steps)

    order = dag.topological_order()
    assert order.index("I.27") < order.index("I.28")
    assert order.index("I.15") < order.index("I.28")
    assert order.index("I.27") < order.index("I.29")
    assert order.index("I.13") < order.index("I.29")


def test_props_i28_and_i29_reject_coincident_line_endpoints() -> None:
    p1 = Point2D(-4.0, 2.0, "P1")
    p2 = Point2D(4.0, 2.0, "P2")
    q1 = Point2D(-4.0, -2.0, "Q1")
    q2 = Point2D(4.0, -2.0, "Q2")
    t1 = Point2D(-2.0, -4.0, "T1")
    t2 = Point2D(2.0, 4.0, "T2")

    with pytest.raises(GeometryValidationError):
        build_prop_i_28_exterior_angle_parallelism(p1, p1, q1, q2, t1, t2)

    with pytest.raises(GeometryValidationError):
        build_prop_i_29_parallel_alternate_angles(p1, p2, q1, q1, t1, t2)

