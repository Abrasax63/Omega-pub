"""Omega WM0: small action-conditioned state-space world model.

This is a minimal dynamics predictor, not a visual JEPA model, policy, planner,
or validated continual-learning system. It learns one-step state transitions
from observed (state, action, next_state) tuples. Model weights, optimizer
state, and a bounded replay buffer persist across episode boundaries.
"""
from __future__ import annotations

import math
import random
from collections import deque
from dataclasses import dataclass
from typing import Sequence

import torch
from torch import nn


def _vector(values: Sequence[float], size: int, name: str) -> tuple[float, ...]:
    result = tuple(float(value) for value in values)
    if len(result) != size:
        raise ValueError(f"{name} must have length {size}")
    if not all(math.isfinite(value) for value in result):
        raise ValueError(f"{name} must contain only finite values")
    return result


@dataclass(frozen=True)
class WM0Config:
    state_dim: int = 8
    action_dim: int = 2
    hidden_dim: int = 64
    replay_capacity: int = 4096
    batch_size: int = 32
    learning_rate: float = 1e-3
    gradient_clip: float = 1.0
    seed: int = 0
    device: str = "auto"

    def __post_init__(self):
        if min(self.state_dim, self.action_dim, self.hidden_dim,
               self.replay_capacity, self.batch_size) < 1:
            raise ValueError("dimensions and replay settings must be positive")
        if self.batch_size > self.replay_capacity:
            raise ValueError("batch_size cannot exceed replay_capacity")
        if not math.isfinite(self.learning_rate) or self.learning_rate <= 0:
            raise ValueError("learning_rate must be finite and positive")
        if not math.isfinite(self.gradient_clip) or self.gradient_clip <= 0:
            raise ValueError("gradient_clip must be finite and positive")
        if self.device not in ("auto", "cpu", "cuda"):
            raise ValueError("device must be auto, cpu, or cuda")
        if self.device == "cuda" and not torch.cuda.is_available():
            raise ValueError("CUDA was requested but is not available")


class TransitionReplay:
    """Bounded FIFO replay of observed transitions; no generated targets."""

    def __init__(self, capacity: int, seed: int = 0):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self._items = deque(maxlen=capacity)
        self._rng = random.Random(seed)

    def add(self, state, action, next_state):
        self._items.append((tuple(state), tuple(action), tuple(next_state)))

    def sample(self, count: int):
        if count < 1 or count > len(self._items):
            raise ValueError("sample count must be between 1 and replay length")
        return self._rng.sample(list(self._items), count)

    def __len__(self):
        return len(self._items)


class _DeltaPredictor(nn.Module):
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(state_dim + action_dim, hidden_dim),
            nn.SiLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.SiLU(),
            nn.Linear(hidden_dim, state_dim),
        )

    def forward(self, state, action):
        # Predicting a state delta makes the identity transition easy to express.
        return state + self.network(torch.cat((state, action), dim=-1))


class OnlineWorldModel:
    """Persistent online dynamics model with bounded experience replay."""

    def __init__(self, config: WM0Config = WM0Config()):
        self.config = config
        if config.device == "auto":
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(config.device)

        # Isolate initialization RNG so constructing WM0 does not reset the
        # caller's global random stream or alter environment/data generation.
        cuda_devices = []
        if self.device.type == "cuda":
            cuda_devices = [self.device.index if self.device.index is not None
                            else torch.cuda.current_device()]
        with torch.random.fork_rng(devices=cuda_devices):
            torch.manual_seed(config.seed)
            if self.device.type == "cuda":
                torch.cuda.manual_seed_all(config.seed)
            self.model = _DeltaPredictor(
                config.state_dim, config.action_dim, config.hidden_dim
            ).to(self.device)
        self.optimizer = torch.optim.Adam(
            self.model.parameters(), lr=config.learning_rate
        )
        self.replay = TransitionReplay(config.replay_capacity, config.seed)
        self.observations = 0
        self.updates = 0
        self.episodes = 0
        self.last_loss: float | None = None

    def predict(self, state: Sequence[float], action: Sequence[float]) -> tuple[float, ...]:
        state_values = _vector(state, self.config.state_dim, "state")
        action_values = _vector(action, self.config.action_dim, "action")
        state_tensor = torch.tensor([state_values], dtype=torch.float32, device=self.device)
        action_tensor = torch.tensor([action_values], dtype=torch.float32, device=self.device)
        self.model.eval()
        with torch.inference_mode():
            prediction = self.model(state_tensor, action_tensor)[0]
        return tuple(float(value) for value in prediction.detach().cpu().tolist())

    def observe(
        self,
        state: Sequence[float],
        action: Sequence[float],
        next_state: Sequence[float],
    ) -> float | None:
        """Store an actually observed transition, then perform at most one update."""
        state_values = _vector(state, self.config.state_dim, "state")
        action_values = _vector(action, self.config.action_dim, "action")
        next_values = _vector(next_state, self.config.state_dim, "next_state")
        self.replay.add(state_values, action_values, next_values)
        self.observations += 1

        if len(self.replay) < self.config.batch_size:
            return None

        batch = self.replay.sample(self.config.batch_size)
        states = torch.tensor(
            [item[0] for item in batch], dtype=torch.float32, device=self.device
        )
        actions = torch.tensor(
            [item[1] for item in batch], dtype=torch.float32, device=self.device
        )
        targets = torch.tensor(
            [item[2] for item in batch], dtype=torch.float32, device=self.device
        )

        self.model.train()
        self.optimizer.zero_grad(set_to_none=True)
        predictions = self.model(states, actions)
        loss = torch.mean((predictions - targets) ** 2)
        loss.backward()
        nn.utils.clip_grad_norm_(self.model.parameters(), self.config.gradient_clip)
        self.optimizer.step()

        self.updates += 1
        self.last_loss = float(loss.detach().cpu().item())
        return self.last_loss

    def end_episode(self):
        """Mark a boundary without resetting learned weights, optimizer, or replay."""
        self.episodes += 1

    @property
    def parameter_count(self) -> int:
        return sum(parameter.numel() for parameter in self.model.parameters())

    def status(self) -> dict:
        return {
            "device": str(self.device),
            "parameter_count": self.parameter_count,
            "observations": self.observations,
            "updates": self.updates,
            "episodes": self.episodes,
            "replay_size": len(self.replay),
            "replay_capacity": self.config.replay_capacity,
            "last_loss": self.last_loss,
        }
