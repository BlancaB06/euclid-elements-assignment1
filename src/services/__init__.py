
"""Public exports for the Euclid services layer."""

from .animation_orchestrator import AnimationFrame, ProofAnimator
from .catalog import build_euclid_catalog, build_prop_i_1, build_prop_i_10_midpoint
from .proof_dag import EuclidDAG, GeometricEntity, ProofNode, ProofStep, StepKind

__all__ = [
    "AnimationFrame",
    "EuclidDAG",
    "GeometricEntity",
    "ProofAnimator",
    "ProofNode",
    "ProofStep",
    "StepKind",
    "build_euclid_catalog",
    "build_prop_i_1",
    "build_prop_i_10_midpoint",
]