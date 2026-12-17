"""Minimal F1 mechanics prototype with validated, provenance-bound checkpoints.

This is mechanics/instrumentation, not a trained learner. LearningSignals are
untrusted inputs at this API boundary: only a separately isolated learner
process may construct them from permitted observations and past feedback.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
import math
from typing import Mapping, Sequence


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


def _canonical_bytes(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class LearningSignals:
    """Untrusted normalized feedback; no provenance/security is implied by this type."""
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
    """Frozen G_omega and update-family configuration."""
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
        phi0, lo, hi = (_finite(v, n) for v, n in (
            (self.phi_initial, "phi_initial"),
            (self.phi_lower, "phi_lower"),
            (self.phi_upper, "phi_upper")))
        if any(len(v) != 3 for v in (phi0, lo, hi)):
            raise ValueError("phi must have exactly three coefficients")
        if any(not lo[i] <= phi0[i] <= hi[i] or lo[i] >= hi[i] for i in range(3)):
            raise ValueError("invalid phi initial value or bounds")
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

    def fingerprint(self) -> str:
        # Bind every frozen constant, not just G_omega's matrices.
        payload = {
            "schema": 2,
            "omega_input": self.omega_input,
            "omega_recurrent": self.omega_recurrent,
            "omega_bias": self.omega_bias,
            "eta": self.eta,
            "momentum_decay": self.momentum_decay,
            "clip_floor": self.clip_floor,
            "clip_span": self.clip_span,
            "phi_initial": self.phi_initial,
            "phi_lower": self.phi_lower,
            "phi_upper": self.phi_upper,
        }
        return _sha256(_canonical_bytes(payload))

    def omega_fingerprint(self) -> str:
        """Fingerprint only frozen modifier parameters, for immutability audits."""
        payload = {"input": self.omega_input, "recurrent": self.omega_recurrent, "bias": self.omega_bias}
        return _sha256(_canonical_bytes(payload))


@dataclass(frozen=True)
class KernelState:
    theta: tuple[float, ...]
    phi: tuple[float, float, float]
    momentum: tuple[float, ...]
    step: int = 0

    def __post_init__(self):
        theta = _finite(self.theta, "theta")
        phi = _finite(self.phi, "phi")
        momentum = _finite(self.momentum, "momentum")
        if len(phi) != 3 or len(theta) != len(momentum):
            raise ValueError("state dimensions are inconsistent")
        if isinstance(self.step, bool) or not isinstance(self.step, int) or self.step < 0:
            raise ValueError("step must be a non-negative integer")
        object.__setattr__(self, "theta", theta)
        object.__setattr__(self, "phi", phi)
        object.__setattr__(self, "momentum", momentum)


@dataclass(frozen=True)
class CheckpointProvenance:
    """Minimum immutable experiment identity required by this kernel checkpoint."""
    code_sha: str
    benchmark_sha: str
    seed: int
    split: str
    episode_index: int

    def __post_init__(self):
        if not self.code_sha or not self.benchmark_sha or not self.split:
            raise ValueError("code_sha, benchmark_sha and split are required")
        if isinstance(self.seed, bool) or not isinstance(self.seed, int) or self.seed < 0:
            raise ValueError("seed must be a non-negative integer")
        if isinstance(self.episode_index, bool) or not isinstance(self.episode_index, int) or self.episode_index < 0:
            raise ValueError("episode_index must be a non-negative integer")

    def as_dict(self):
        return {"code_sha": self.code_sha, "benchmark_sha": self.benchmark_sha,
                "seed": self.seed, "split": self.split, "episode_index": self.episode_index}


def initial_state(config: F1Config, theta: Sequence[float]) -> KernelState:
    return KernelState(_finite(theta, "theta"), config.phi_initial, tuple(0.0 for _ in theta), 0)


def _project_phi(values, config: F1Config):
    return tuple(min(config.phi_upper[i], max(config.phi_lower[i], values[i])) for i in range(3))


def step(config: F1Config, state: KernelState, gradient: Sequence[float],
         signals: LearningSignals) -> KernelState:
    """Pure transition. Caller must ensure signals came from the permitted learner stream."""
    grad = _finite(gradient, "gradient")
    if len(grad) != len(state.theta) or len(state.momentum) != len(state.theta):
        raise ValueError("gradient, theta and momentum dimensions must match")
    if any(not config.phi_lower[i] <= state.phi[i] <= config.phi_upper[i] for i in range(3)):
        raise ValueError("state phi lies outside configured bounds")
    z = signals.vector()
    delta = []
    for i in range(3):
        activation = config.omega_bias[i]
        activation += sum(config.omega_input[i][j] * z[j] for j in range(4))
        activation += sum(config.omega_recurrent[i][j] * state.phi[j] for j in range(3))
        delta.append(math.tanh(activation))
    phi_next = _project_phi(tuple(state.phi[i] + delta[i] for i in range(3)), config)
    momentum_next = tuple(config.momentum_decay * state.momentum[i]
                          + (1.0 - config.momentum_decay) * grad[i] for i in range(len(grad)))
    # phi[0]: current-gradient gain; phi[1]: momentum gain; phi[2]: clipping allowance.
    update = tuple(phi_next[0] * grad[i] + phi_next[1] * momentum_next[i] for i in range(len(grad)))
    norm = math.sqrt(sum(v * v for v in update))
    clip_limit = config.clip_floor + config.clip_span * phi_next[2]
    scale = min(1.0, clip_limit / norm) if norm > 0.0 else 1.0
    theta_next = tuple(state.theta[i] - config.eta * scale * update[i] for i in range(len(grad)))
    return KernelState(theta_next, phi_next, momentum_next, state.step + 1)


def encode_checkpoint(state: KernelState, config: F1Config,
                      provenance: CheckpointProvenance) -> bytes:
    if any(not config.phi_lower[i] <= state.phi[i] <= config.phi_upper[i] for i in range(3)):
        raise ValueError("cannot checkpoint phi outside configured bounds")
    payload = {
        "schema": 2,
        "config_fingerprint": config.fingerprint(),
        "omega_fingerprint": config.omega_fingerprint(),
        "provenance": provenance.as_dict(),
        "state": {"theta": state.theta, "phi": state.phi,
                  "momentum": state.momentum, "step": state.step},
    }
    return _canonical_bytes(payload)


def decode_checkpoint(raw: bytes, config: F1Config,
                      expected_provenance: CheckpointProvenance) -> KernelState:
    try:
        payload = json.loads(raw.decode())
        if payload.get("schema") != 2:
            raise ValueError("unsupported checkpoint schema")
        if payload.get("config_fingerprint") != config.fingerprint():
            raise ValueError("checkpoint belongs to a different F1 configuration")
        if payload.get("omega_fingerprint") != config.omega_fingerprint():
            raise ValueError("checkpoint belongs to a different frozen omega")
        if payload.get("provenance") != expected_provenance.as_dict():
            raise ValueError("checkpoint provenance does not match expected experiment")
        data = payload["state"]
        state = KernelState(tuple(data["theta"]), tuple(data["phi"]),
                            tuple(data["momentum"]), data["step"])
        if any(not config.phi_lower[i] <= state.phi[i] <= config.phi_upper[i] for i in range(3)):
            raise ValueError("checkpoint phi lies outside configured bounds")
        return state
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError("malformed checkpoint") from exc


def ablate_phi(state: KernelState, config: F1Config) -> KernelState:
    """Replace only phi with configured initial value."""
    return replace(state, phi=config.phi_initial)


def restore_phi(state: KernelState, acquired_phi: Sequence[float], config: F1Config) -> KernelState:
    """Restore only the saved phi vector, leaving theta, momentum and step untouched."""
    phi = _finite(acquired_phi, "acquired_phi")
    if len(phi) != 3 or any(not config.phi_lower[i] <= phi[i] <= config.phi_upper[i] for i in range(3)):
        raise ValueError("acquired phi must be length 3 and within configured bounds")
    return replace(state, phi=phi)


def same_except_phi(left: KernelState, right: KernelState) -> bool:
    return left.theta == right.theta and left.momentum == right.momentum and left.step == right.step
