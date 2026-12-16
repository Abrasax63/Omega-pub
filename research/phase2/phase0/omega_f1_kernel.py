"""Minimal, inspectable F1 mechanics prototype.

This module implements the state-transition contract only. It does not train
Omega, tune the fixed modifier, select tasks, or claim learning improvement.
All modifier parameters and operator bounds are supplied explicitly.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
import math
from typing import Sequence


def _finite(values: Sequence[float], name: str) -> tuple[float, ...]:
    out = tuple(float(v) for v in values)
    if not out or not all(math.isfinite(v) for v in out):
        raise ValueError(f"{name} must be a non-empty finite vector")
    return out


def _matrix(values: Sequence[Sequence[float]], rows: int, cols: int, name: str):
    matrix = tuple(tuple(float(v) for v in row) for row in values)
    if len(matrix) != rows or any(len(row) != cols for row in matrix):
        raise ValueError(f"{name} must have shape ({rows}, {cols})")
    if not all(math.isfinite(v) for row in matrix for v in row):
        raise ValueError(f"{name} must contain finite values")
    return matrix


@dataclass(frozen=True)
class LearningSignals:
    """Bounded learner-visible signals; deliberately contains no task ID/label."""
    error: float
    conflict: float
    activity: float
    gradient_norm: float

    def vector(self) -> tuple[float, ...]:
        values = (self.error, self.conflict, self.activity, self.gradient_norm)
        if not all(math.isfinite(float(v)) and 0.0 <= float(v) <= 1.0 for v in values):
            raise ValueError("learning signals must be finite and normalized to [0, 1]")
        return tuple(float(v) for v in values)


@dataclass(frozen=True)
class F1Config:
    """Explicit, frozen parameters for G_omega and the bounded update family."""
    omega_input: tuple[tuple[float, ...], ...]
    omega_recurrent: tuple[tuple[float, ...], ...]
    omega_bias: tuple[float, ...]
    eta: float
    momentum_decay: float
    clip_floor: float
    clip_span: float
    phi_initial: tuple[float, ...] = (0.5, 0.0, 0.5)
    phi_lower: tuple[float, ...] = (0.0, 0.0, 0.0)
    phi_upper: tuple[float, ...] = (1.0, 1.0, 1.0)

    def __post_init__(self):
        phi0 = _finite(self.phi_initial, "phi_initial")
        lo = _finite(self.phi_lower, "phi_lower")
        hi = _finite(self.phi_upper, "phi_upper")
        if len(phi0) != 3 or len(lo) != 3 or len(hi) != 3:
            raise ValueError("phi must have exactly three coefficients")
        if any(not lo[i] <= phi0[i] <= hi[i] for i in range(3)):
            raise ValueError("phi_initial must lie inside its bounds")
        if any(lo[i] >= hi[i] for i in range(3)):
            raise ValueError("each phi lower bound must be below its upper bound")
        object.__setattr__(self, "phi_initial", phi0)
        object.__setattr__(self, "phi_lower", lo)
        object.__setattr__(self, "phi_upper", hi)
        object.__setattr__(self, "omega_input", _matrix(self.omega_input, 3, 4, "omega_input"))
        object.__setattr__(self, "omega_recurrent", _matrix(self.omega_recurrent, 3, 3, "omega_recurrent"))
        bias = _finite(self.omega_bias, "omega_bias")
        if len(bias) != 3:
            raise ValueError("omega_bias must have length 3")
        object.__setattr__(self, "omega_bias", bias)
        scalars = (self.eta, self.momentum_decay, self.clip_floor, self.clip_span)
        if not all(math.isfinite(float(v)) for v in scalars):
            raise ValueError("optimizer constants must be finite")
        if self.eta <= 0 or not 0.0 <= self.momentum_decay < 1.0:
            raise ValueError("eta must be positive and momentum_decay in [0, 1)")
        if self.clip_floor <= 0 or self.clip_span < 0:
            raise ValueError("clip_floor must be positive and clip_span non-negative")

    def omega_fingerprint(self) -> str:
        payload = {
            "input": self.omega_input,
            "recurrent": self.omega_recurrent,
            "bias": self.omega_bias,
        }
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class KernelState:
    theta: tuple[float, ...]
    phi: tuple[float, float, float]
    momentum: tuple[float, ...]
    step: int = 0


def initial_state(config: F1Config, theta: Sequence[float]) -> KernelState:
    theta0 = _finite(theta, "theta")
    return KernelState(theta0, config.phi_initial, tuple(0.0 for _ in theta0), 0)


def _project_phi(values, config: F1Config):
    return tuple(min(config.phi_upper[i], max(config.phi_lower[i], values[i])) for i in range(3))


def step(config: F1Config, state: KernelState, gradient: Sequence[float],
         signals: LearningSignals) -> KernelState:
    """One pure state transition. omega is read-only; only theta and phi evolve."""
    grad = _finite(gradient, "gradient")
    if len(grad) != len(state.theta) or len(state.momentum) != len(state.theta):
        raise ValueError("gradient, theta and momentum dimensions must match")
    if len(state.phi) != 3:
        raise ValueError("phi must have exactly three coefficients")
    z = signals.vector()
    delta = []
    for i in range(3):
        activation = config.omega_bias[i]
        activation += sum(config.omega_input[i][j] * z[j] for j in range(4))
        activation += sum(config.omega_recurrent[i][j] * state.phi[j] for j in range(3))
        delta.append(math.tanh(activation))
    phi_next = _project_phi(tuple(state.phi[i] + delta[i] for i in range(3)), config)

    momentum_next = tuple(
        config.momentum_decay * state.momentum[i]
        + (1.0 - config.momentum_decay) * grad[i]
        for i in range(len(grad))
    )
    # phi[0]: current-gradient gain; phi[1]: momentum gain;
    # phi[2]: bounded clipping allowance. These semantics are fixed in this prototype.
    update = tuple(phi_next[0] * grad[i] + phi_next[1] * momentum_next[i]
                   for i in range(len(grad)))
    norm = math.sqrt(sum(v * v for v in update))
    clip_limit = config.clip_floor + config.clip_span * phi_next[2]
    scale = min(1.0, clip_limit / norm) if norm > 0.0 else 1.0
    theta_next = tuple(state.theta[i] - config.eta * scale * update[i]
                       for i in range(len(grad)))
    return KernelState(theta_next, phi_next, momentum_next, state.step + 1)


def encode_checkpoint(state: KernelState, omega_fingerprint: str) -> bytes:
    payload = {
        "schema": 1,
        "omega_fingerprint": omega_fingerprint,
        "theta": state.theta,
        "phi": state.phi,
        "momentum": state.momentum,
        "step": state.step,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def decode_checkpoint(raw: bytes, expected_omega_fingerprint: str) -> KernelState:
    payload = json.loads(raw.decode())
    if payload.get("schema") != 1:
        raise ValueError("unsupported checkpoint schema")
    if payload.get("omega_fingerprint") != expected_omega_fingerprint:
        raise ValueError("checkpoint belongs to a different frozen omega")
    state = KernelState(
        _finite(payload["theta"], "checkpoint theta"),
        tuple(_finite(payload["phi"], "checkpoint phi")),
        _finite(payload["momentum"], "checkpoint momentum"),
        int(payload["step"]),
    )
    if len(state.phi) != 3 or state.step < 0 or len(state.theta) != len(state.momentum):
        raise ValueError("invalid checkpoint state")
    return state


def ablate_phi(state: KernelState, phi_initial: Sequence[float]) -> KernelState:
    """Replace only phi; theta, momentum and step remain byte-for-byte values."""
    phi0 = _finite(phi_initial, "phi_initial")
    if len(phi0) != 3:
        raise ValueError("phi_initial must have length 3")
    return replace(state, phi=phi0)


def restore_phi(state: KernelState, acquired_phi: Sequence[float]) -> KernelState:
    """Restore only the saved phi vector, leaving all other state untouched."""
    phi = _finite(acquired_phi, "acquired_phi")
    if len(phi) != 3:
        raise ValueError("acquired_phi must have length 3")
    return replace(state, phi=phi)


def same_except_phi(left: KernelState, right: KernelState) -> bool:
    return left.theta == right.theta and left.momentum == right.momentum and left.step == right.step
