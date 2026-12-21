"""Directed Acyclic Graph (DAG) models and validation for Euclid proofs."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from src.geometry_framework import Circle2D, GeometryValidationError, Line2D, Point2D

GeometricEntity = Point2D | Line2D | Circle2D


class StepKind(str, Enum):
    """Supported construction or reasoning step categories."""

    GIVEN = "given"
    CIRCLE = "circle"
    LINE = "line"
    INTERSECTION = "intersection"
    CONCLUSION = "conclusion"


@dataclass(frozen=True)
class ProofStep:
    """Single verifiable step inside a Euclidean proposition."""

    step_id: str
    title: str
    justification: str
    kind: StepKind
    entities: tuple[GeometricEntity, ...] = ()
    duration_s: float = 1.0

    def __post_init__(self) -> None:
        if not self.step_id.strip():
            raise GeometryValidationError("step_id must be a non-empty string.")
        if not self.title.strip():
            raise GeometryValidationError("title must be a non-empty string.")
        if not self.justification.strip():
            raise GeometryValidationError("justification must be a non-empty string.")
        if self.duration_s <= 0.0:
            raise GeometryValidationError("duration_s must be strictly positive.")


@dataclass(frozen=True)
class ProofNode:
    """Catalog entry representing a proposition or postulate in Euclid's DAG."""

    prop_id: str
    book: int
    title: str
    statement: str
    prerequisites: tuple[str, ...] = ()
    steps: tuple[ProofStep, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.prop_id.strip():
            raise GeometryValidationError("prop_id must be a non-empty string.")
        if self.book < 1:
            raise GeometryValidationError("book must be >= 1.")
        if not self.steps:
            raise GeometryValidationError("ProofNode requires at least one ProofStep.")
        if self.prop_id in self.prerequisites:
            raise GeometryValidationError(f"Proposition {self.prop_id} cannot depend on itself.")


class EuclidDAG:
    """Catalog and dependency graph for Euclidean propositions."""

    def __init__(self) -> None:
        self._nodes: dict[str, ProofNode] = {}

    def register(self, node: ProofNode) -> None:
        """Register a proposition node and verify DAG invariants."""
        if node.prop_id in self._nodes:
            raise GeometryValidationError(f"Duplicate proposition id: {node.prop_id}")

        candidate = dict(self._nodes)
        candidate[node.prop_id] = node
        self._validate_acyclic(candidate)
        self._nodes = candidate

    def get(self, prop_id: str) -> ProofNode:
        """Retrieve a registered proposition by id."""
        if prop_id not in self._nodes:
            raise KeyError(f"Unknown proposition id: {prop_id}")
        return self._nodes[prop_id]

    def all_nodes(self) -> list[ProofNode]:
        """Return propositions in topological order."""
        order = self.topological_order()
        return [self._nodes[pid] for pid in order]

    def prerequisites_of(self, prop_id: str, recursive: bool = True) -> list[str]:
        """Return direct or transitive prerequisites in dependency order."""
        node = self.get(prop_id)
        if not recursive:
            return list(node.prerequisites)

        visited: set[str] = set()
        ordered: list[str] = []

        def _dfs(current_id: str) -> None:
            current = self.get(current_id)
            for dep_id in current.prerequisites:
                if dep_id not in visited:
                    visited.add(dep_id)
                    _dfs(dep_id)
                    ordered.append(dep_id)

        _dfs(prop_id)
        return ordered

    def topological_order(self) -> list[str]:
        """Return all proposition IDs sorted so prerequisites precede dependents."""
        self._validate_acyclic(self._nodes)
        in_degree: dict[str, int] = {pid: 0 for pid in self._nodes}
        dependents: dict[str, list[str]] = {pid: [] for pid in self._nodes}

        for pid, node in self._nodes.items():
            for dep_id in node.prerequisites:
                if dep_id in self._nodes:
                    in_degree[pid] += 1
                    dependents[dep_id].append(pid)

        ready = sorted(pid for pid, deg in in_degree.items() if deg == 0)
        order: list[str] = []

        while ready:
            current = ready.pop(0)
            order.append(current)
            for nxt in sorted(dependents[current]):
                in_degree[nxt] -= 1
                if in_degree[nxt] == 0:
                    ready.append(nxt)
                    ready.sort()

        return order

    @staticmethod
    def _validate_acyclic(nodes: dict[str, ProofNode]) -> None:
        """Raise GeometryValidationError if *nodes* contains a cycle."""
        state: dict[str, int] = {}  # 0/absent=unvisited, 1=visiting, 2=visited

        def _visit(pid: str) -> None:
            current_state = state.get(pid, 0)
            if current_state == 1:
                raise GeometryValidationError(f"Cycle detected involving proposition {pid}.")
            if current_state == 2:
                return

            state[pid] = 1
            node = nodes.get(pid)
            if node is not None:
                for dep_id in node.prerequisites:
                    _visit(dep_id)
            state[pid] = 2

        for pid in nodes:
            _visit(pid)
