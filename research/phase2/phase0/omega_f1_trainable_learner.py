"""Minimal online linear learner wired to the F1 state transition.

The evaluator is not imported. The learner receives one feature vector, emits a
prediction, and only then accepts the residual for that prediction. All four
signals are derived locally after that feedback arrives.
"""
from __future__ import annotations

import math
from typing import Sequence

from omega_f1_kernel import F1Config, KernelState, LearningSignals, initial_state, step


def _norm(values: Sequence[float]) -> float:
    return math.sqrt(sum(float(v) * float(v) for v in values))


def _unit_interval_tanh(value: float) -> float:
    if not math.isfinite(value):
        raise ValueError("signal source must be finite")
    return math.tanh(max(0.0, value))


def f1_config() -> F1Config:
    """Fixed, explicit fixture; not tuned against Phase 0 or transfer."""
    return F1Config(
        omega_input=(
            (0.20, -0.10, 0.15, 0.05),
            (-0.10, 0.20, 0.05, 0.10),
            (0.05, 0.05, -0.10, 0.20),
        ),
        omega_recurrent=(
            (0.10, 0.00, 0.00),
            (0.00, 0.10, 0.00),
            (0.00, 0.00, 0.10),
        ),
        omega_bias=(0.0, -0.1, 0.1),
        eta=0.03,
        momentum_decay=0.8,
        clip_floor=0.05,
        clip_span=0.20,
        phi_initial=(0.5, 0.0, 0.5),
        phi_lower=(0.0, 0.0, 0.0),
        phi_upper=(1.0, 1.0, 1.0),
    )


def derive_signals(
    residual: float,
    covariates: Sequence[float],
    gradient: Sequence[float],
    previous_gradient: Sequence[float] | None,
) -> LearningSignals:
    """Derive signals only after residual feedback for the pending prediction.

    error: bounded absolute residual.
    conflict: directional disagreement between consecutive gradients; 0.5 when
              no previous gradient or either direction has zero norm.
    activity: bounded RMS-like magnitude of the observed feature vector.
    gradient_norm: bounded magnitude of the actual task gradient.
    """
    residual = float(residual)
    x = tuple(float(v) for v in covariates)
    grad = tuple(float(v) for v in gradient)
    if not math.isfinite(residual) or not x or not grad:
        raise ValueError("residual, covariates and gradient must be finite/non-empty")
    if not all(math.isfinite(v) for v in x + grad):
        raise ValueError("covariates and gradient must be finite")

    error = _unit_interval_tanh(abs(residual) / 2.0)
    activity = _unit_interval_tanh(_norm(x) / math.sqrt(len(x)))
    gradient_norm = _unit_interval_tanh(_norm(grad) / math.sqrt(len(grad)))

    if previous_gradient is None:
        conflict = 0.5
    else:
        prev = tuple(float(v) for v in previous_gradient)
        if len(prev) != len(grad) or not all(math.isfinite(v) for v in prev):
            raise ValueError("previous_gradient has invalid shape or values")
        ng, np = _norm(grad), _norm(prev)
        if ng == 0.0 or np == 0.0:
            conflict = 0.5
        else:
            cosine = sum(a * b for a, b in zip(grad, prev)) / (ng * np)
            cosine = min(1.0, max(-1.0, cosine))
            conflict = 0.5 * (1.0 - cosine)

    return LearningSignals(error, conflict, activity, gradient_norm)


class OnlineLinearF1Learner:
    """Four-feature linear predictor whose online updates pass through F1."""

    def __init__(self, feature_dim: int = 4, theta_initial: Sequence[float] | None = None):
        if isinstance(feature_dim, bool) or not isinstance(feature_dim, int) or feature_dim < 1:
            raise ValueError("feature_dim must be a positive integer")
        self.config = f1_config()
        self.state: KernelState = initial_state(
            self.config,
            tuple(theta_initial) if theta_initial is not None else (0.0,) * feature_dim,
        )
        self.feature_dim = feature_dim
        if len(self.state.theta) != feature_dim:
            raise ValueError("theta_initial dimension mismatch")
        self._pending: tuple[float, ...] | None = None
        self._pending_prediction: float | None = None
        self._previous_gradient: tuple[float, ...] | None = None
        self.last_signals: LearningSignals | None = None
        self.last_gradient: tuple[float, ...] | None = None

    def predict(self, covariates: Sequence[float]) -> float:
        if self._pending is not None:
            raise RuntimeError("feedback for the pending prediction is required first")
        x = tuple(float(v) for v in covariates)
        if len(x) != self.feature_dim or not all(math.isfinite(v) for v in x):
            raise ValueError("covariates must be finite and match feature_dim")
        prediction = sum(w * v for w, v in zip(self.state.theta, x))
        self._pending = x
        self._pending_prediction = prediction
        return prediction

    def reveal_feedback(self, residual: float) -> KernelState:
        """Consume target-minus-prediction residual after prediction has been emitted."""
        if self._pending is None or self._pending_prediction is None:
            raise RuntimeError("a prediction must be emitted before feedback")
        residual = float(residual)
        if not math.isfinite(residual):
            raise ValueError("residual must be finite")
        x = self._pending
        # Gradient of 0.5 * (prediction - target)^2 w.r.t. theta.
        gradient = tuple(-residual * value for value in x)
        signals = derive_signals(residual, x, gradient, self._previous_gradient)
        self.state = step(self.config, self.state, gradient, signals)
        self._previous_gradient = gradient
        self.last_gradient = gradient
        self.last_signals = signals
        self._pending = None
        self._pending_prediction = None
        return self.state

    def start_new_task(self, theta_initial: Sequence[float] | None = None) -> KernelState:
        """Reset task-specific predictor/momentum while retaining slow rule state phi."""
        if self._pending is not None:
            raise RuntimeError("cannot switch tasks while feedback is pending")
        theta = tuple(float(v) for v in theta_initial) if theta_initial is not None else (0.0,) * self.feature_dim
        if len(theta) != self.feature_dim or not all(math.isfinite(v) for v in theta):
            raise ValueError("theta_initial must be finite and match feature_dim")
        self.state = KernelState(
            theta=theta,
            phi=self.state.phi,
            momentum=(0.0,) * self.feature_dim,
            step=self.state.step,
        )
        self._previous_gradient = None
        self.last_gradient = None
        self.last_signals = None
        return self.state

    @property
    def awaiting_feedback(self) -> bool:
        return self._pending is not None
