"""Step-by-step animation orchestration for Euclidean proof playback."""

from __future__ import annotations

from dataclasses import dataclass

from src.geometry_framework import EPS, GeometryValidationError

from .proof_dag import ProofNode, ProofStep


@dataclass(frozen=True)
class AnimationFrame:
    """Snapshot of the active proof step and normalized progress in [0.0, 1.0]."""

    prop_id: str
    step_index: int
    total_steps: int
    progress: float
    step: ProofStep
    completed_steps: tuple[ProofStep, ...]


class ProofAnimator:
    """Deterministic timeline controller for playing and scrubbing a ProofNode."""

    def __init__(self, node: ProofNode) -> None:
        self._node = node
        self._step_index: int = 0
        self._progress: float = 0.0

    @property
    def node(self) -> ProofNode:
        """Return the proof being animated."""
        return self._node

    @property
    def step_index(self) -> int:
        """Return zero-based index of the current step."""
        return self._step_index

    @property
    def progress(self) -> float:
        """Return normalized progress [0.0, 1.0] inside the current step."""
        return self._progress

    def total_duration(self) -> float:
        """Return total duration across all steps in seconds."""
        return sum(step.duration_s for step in self._node.steps)

    def seek(self, step_index: int, progress: float = 0.0) -> AnimationFrame:
        """Jump to a specific step and progress value."""
        total = len(self._node.steps)
        if step_index < 0 or step_index >= total:
            raise GeometryValidationError(
                f"step_index must be in [0, {total - 1}], got {step_index}."
            )
        self._step_index = step_index
        self._progress = self._clamp_progress(progress)
        return self.current_frame()

    def advance(self, delta_seconds: float) -> AnimationFrame:
        """Advance playback by *delta_seconds*, clamping at the final step."""
        if delta_seconds < 0.0:
            raise GeometryValidationError("delta_seconds must be non-negative.")

        remaining = delta_seconds
        steps = self._node.steps
        last_idx = len(steps) - 1

        while remaining > EPS and self._step_index < last_idx:
            current_step = steps[self._step_index]
            left_in_step = (1.0 - self._progress) * current_step.duration_s
            if remaining + EPS < left_in_step:
                self._progress = self._clamp_progress(
                    self._progress + remaining / current_step.duration_s
                )
                remaining = 0.0
            else:
                remaining -= left_in_step
                self._step_index += 1
                self._progress = 0.0

        if self._step_index == last_idx:
            last_step = steps[last_idx]
            self._progress = self._clamp_progress(
                self._progress + remaining / last_step.duration_s
            )

        return self.current_frame()

    def reset(self) -> AnimationFrame:
        """Reset playback to the beginning of the proof."""
        self._step_index = 0
        self._progress = 0.0
        return self.current_frame()

    def current_frame(self) -> AnimationFrame:
        """Build an immutable frame snapshot for the GUI layer."""
        steps = self._node.steps
        current = steps[self._step_index]
        completed = steps[: self._step_index]
        return AnimationFrame(
            prop_id=self._node.prop_id,
            step_index=self._step_index,
            total_steps=len(steps),
            progress=self._progress,
            step=current,
            completed_steps=completed,
        )

    @staticmethod
    def _clamp_progress(value: float) -> float:
        if value <= 0.0:
            return 0.0
        if value >= 1.0:
            return 1.0
        return value
