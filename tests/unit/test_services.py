"""Unit tests for the Euclid services layer (DAG, catalog, animator)."""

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
    assert order == ["I.1", "I.10"]
    assert [n.prop_id for n in dag.all_nodes()] == ["I.1", "I.10"]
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