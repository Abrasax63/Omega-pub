"""Deterministic synthetic partially-observed dynamics for the Omega x JEPA bench.

This is a data-generation and split-integrity layer, not a JEPA implementation
or evidence of learning. Hidden family/task metadata is kept outside episodes.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Iterable

import numpy as np

FAMILIES = ("linear", "switching", "delayed", "state_action")


@dataclass(frozen=True)
class Episode:
    observations: np.ndarray  # [T+1, obs_dim]
    actions: np.ndarray       # [T, action_dim]
    targets: np.ndarray       # [T, obs_dim], next observations
    episode_id: str

    def __post_init__(self):
        if self.observations.ndim != 2 or self.actions.ndim != 2 or self.targets.ndim != 2:
            raise ValueError("episode arrays must be rank 2")
        if len(self.observations) != len(self.actions) + 1:
            raise ValueError("observations must contain exactly one more row than actions")
        if self.targets.shape != self.observations[1:].shape:
            raise ValueError("targets must equal observations[1:]")
        if not all(np.isfinite(a).all() for a in (self.observations, self.actions, self.targets)):
            raise ValueError("episode arrays must be finite")
        if not np.array_equal(self.targets, self.observations[1:]):
            raise ValueError("targets must be the next-observation sequence")


@dataclass(frozen=True)
class SplitManifest:
    development_families: tuple[str, ...]
    transfer_families: tuple[str, ...]
    seeds: tuple[int, ...]
    horizon: int
    obs_dim: int
    action_dim: int
    schema: int = 1

    def validate(self):
        if set(self.development_families) & set(self.transfer_families):
            raise ValueError("development and transfer families overlap")
        all_families = set(self.development_families) | set(self.transfer_families)
        if not all_families or not all_families <= set(FAMILIES):
            raise ValueError("unknown or empty family set")
        if not self.development_families or not self.transfer_families:
            raise ValueError("both development and transfer splits must be non-empty")
        if not self.seeds or any(isinstance(s, bool) or not isinstance(s, int) or s < 0 for s in self.seeds):
            raise ValueError("seeds must be non-negative integers")
        if self.horizon < 2 or self.obs_dim < 2 or self.action_dim < 1:
            raise ValueError("invalid dimensions or horizon")
        return self

    def fingerprint(self) -> str:
        payload = {"schema": self.schema, "development_families": self.development_families,
                   "transfer_families": self.transfer_families, "seeds": self.seeds,
                   "horizon": self.horizon, "obs_dim": self.obs_dim,
                   "action_dim": self.action_dim}
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(raw).hexdigest()


def _stable_matrix(rng: np.random.Generator, n: int, radius: float = 0.72):
    m = rng.normal(0.0, 0.25, size=(n, n))
    eig = max(abs(np.linalg.eigvals(m)))
    return m * (radius / max(float(eig), 1e-8))


def generate_episode(family: str, seed: int, horizon: int = 64,
                     obs_dim: int = 4, action_dim: int = 2,
                     noise: float = 0.01,
                     dynamics_seed: int | None = None) -> Episode:
    """Generate one partially observed task; family label is deliberately not returned."""
    if family not in FAMILIES:
        raise ValueError(f"unknown family: {family}")
    if (isinstance(seed, bool) or not isinstance(seed, int) or seed < 0
            or horizon < 2 or obs_dim < 2 or action_dim < 1 or not np.isfinite(noise) or noise < 0):
        raise ValueError("invalid generator arguments")
    # Separate RNG streams prevent changes in action sampling from changing dynamics.
    # dynamics_seed lets several episodes share one fixed environment while varying
    # initial conditions and action sequences. This is essential for a clean
    # within-environment train/validation test; default behavior remains unchanged.
    task_seed = seed if dynamics_seed is None else dynamics_seed
    if isinstance(task_seed, bool) or not isinstance(task_seed, int) or task_seed < 0:
        raise ValueError("dynamics_seed must be a non-negative integer")
    dyn_rng = np.random.default_rng(np.random.SeedSequence([task_seed, FAMILIES.index(family), 11]))
    init_rng = np.random.default_rng(np.random.SeedSequence([seed, FAMILIES.index(family), 17]))
    act_rng = np.random.default_rng(np.random.SeedSequence([seed, FAMILIES.index(family), 29]))
    latent_dim = obs_dim + 2  # strictly larger than observation dimension
    a0 = _stable_matrix(dyn_rng, latent_dim)
    b = dyn_rng.normal(0.0, 0.18, size=(latent_dim, action_dim))
    projection = dyn_rng.normal(0.0, 1.0, size=(obs_dim, latent_dim))
    projection /= np.maximum(np.linalg.norm(projection, axis=1, keepdims=True), 1e-8)
    x = np.zeros((horizon + 1, latent_dim), dtype=np.float64)
    actions = act_rng.uniform(-1.0, 1.0, size=(horizon, action_dim))
    x[0] = init_rng.normal(0.0, 0.3, size=latent_dim)
    lag = np.zeros(latent_dim)
    for t in range(horizon):
        z = x[t]
        if family == "linear":
            nxt = a0 @ z + b @ actions[t]
        elif family == "switching":
            # State-dependent regime transition, not a seed-only coefficient shift.
            regime = int(z[0] > 0.0)
            a1 = a0.T * 0.85
            nxt = (a0 if regime == 0 else a1) @ z + b @ actions[t]
        elif family == "delayed":
            nxt = 0.62 * (a0 @ z) + 0.28 * lag + b @ actions[t]
        else:  # state_action: action effect changes with latent state
            interaction = np.outer(z, actions[t]).sum(axis=1)
            nxt = a0 @ z + b @ actions[t] + 0.12 * interaction
        nxt = nxt + dyn_rng.normal(0.0, noise, size=latent_dim)
        lag, x[t + 1] = z.copy(), nxt
    observed = x @ projection.T
    # Return copies; no family, dynamics matrices, or generator state crosses boundary.
    opaque_id = hashlib.sha256(f"{family}:{seed}".encode()).hexdigest()[:16]
    return Episode(observed.copy(), actions.copy(), observed[1:].copy(), opaque_id)


def build_manifest(development_families: Iterable[str] = ("linear", "switching"),
                   transfer_families: Iterable[str] = ("delayed", "state_action"),
                   seeds: Iterable[int] = (0, 1, 2), horizon: int = 64,
                   obs_dim: int = 4, action_dim: int = 2) -> SplitManifest:
    manifest = SplitManifest(tuple(development_families), tuple(transfer_families),
                             tuple(seeds), horizon, obs_dim, action_dim)
    return manifest.validate()


def generate_split(manifest: SplitManifest, split: str, noise: float = 0.01):
    manifest.validate()
    if split == "development":
        families = manifest.development_families
    elif split == "transfer":
        families = manifest.transfer_families
    else:
        raise ValueError("split must be 'development' or 'transfer'")
    # Task keys are orchestration metadata; do not pass them to a learner.
    return [(f"{split}-{family}-{seed}", generate_episode(
        family, seed, manifest.horizon, manifest.obs_dim, manifest.action_dim, noise))
        for family in families for seed in manifest.seeds]


def enforce_feedback_budget(requested: int, allowed: int) -> int:
    """Fail closed: an arm cannot silently consume more target feedback."""
    if (isinstance(requested, bool) or isinstance(allowed, bool)
            or not isinstance(requested, int) or not isinstance(allowed, int)
            or requested < 0 or allowed < 0):
        raise ValueError("feedback budgets must be non-negative integers")
    if requested > allowed:
        raise PermissionError(f"feedback budget exceeded: requested={requested}, allowed={allowed}")
    return requested
