"""Compact JEPA-inspired latent predictor (prototype, not a full JEPA reproduction).

The target encoder is an EMA copy of the online encoder. The predictor receives
the current observation embedding and action, and predicts the next-observation
embedding. A VICReg-style variance/covariance term is used as an explicit
anti-collapse guard. This is a small controlled benchmark component, not a
claim that JEPA or Omega has learned a general learning strategy.
"""
from __future__ import annotations

from dataclasses import dataclass
import copy

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F


@dataclass
class TrainReport:
    initial_val_loss: float
    final_val_loss: float
    final_train_loss: float
    latent_std_mean: float
    latent_std_min: float
    action_ablation_delta: float
    epochs: int


class MLPEncoder(nn.Module):
    def __init__(self, obs_dim: int, latent_dim: int, hidden_dim: int):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(obs_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, latent_dim),
        )

    def forward(self, x):
        return self.net(x)


class LatentPredictor(nn.Module):
    """Predict target-encoder embedding of next observation from current obs/action."""

    def __init__(
        self,
        obs_dim: int,
        action_dim: int,
        latent_dim: int = 32,
        hidden_dim: int = 64,
        ema: float = 0.99,
        variance_floor: float = 0.5,
    ):
        super().__init__()
        if min(obs_dim, action_dim, latent_dim, hidden_dim) <= 0:
            raise ValueError("dimensions must be positive")
        if not 0.0 <= ema < 1.0 or variance_floor <= 0:
            raise ValueError("invalid EMA or variance floor")
        self.encoder = MLPEncoder(obs_dim, latent_dim, hidden_dim)
        self.target_encoder = copy.deepcopy(self.encoder)
        for parameter in self.target_encoder.parameters():
            parameter.requires_grad_(False)
        self.predictor = nn.Sequential(
            nn.Linear(latent_dim + action_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, latent_dim),
        )
        self.ema = float(ema)
        self.variance_floor = float(variance_floor)

    def forward(self, observation, action):
        context = self.encoder(observation)
        return self.predictor(torch.cat((context, action), dim=-1))

    @torch.no_grad()
    def update_target(self):
        for target, online in zip(
            self.target_encoder.parameters(), self.encoder.parameters()
        ):
            target.mul_(self.ema).add_(online, alpha=1.0 - self.ema)

    def loss(self, observation, action, next_observation,
             variance_weight: float = 0.15, covariance_weight: float = 0.01):
        prediction = self(observation, action)
        with torch.no_grad():
            target = self.target_encoder(next_observation)

        # The target is stop-gradient. Regularization acts on the online
        # next-state embedding, preventing a constant representation.
        online_next = self.encoder(next_observation)
        prediction_loss = F.mse_loss(prediction, target)
        centered = online_next - online_next.mean(dim=0, keepdim=True)
        std = torch.sqrt(centered.var(dim=0, unbiased=False) + 1e-4)
        variance_loss = F.relu(self.variance_floor - std).mean()
        covariance = centered.T @ centered / max(1, centered.shape[0])
        off_diagonal = covariance - torch.diag(torch.diag(covariance))
        covariance_loss = off_diagonal.square().sum() / max(1, online_next.shape[1])
        total = (prediction_loss + variance_weight * variance_loss
                 + covariance_weight * covariance_loss)
        return total, {
            "prediction": prediction_loss.detach(),
            "variance": variance_loss.detach(),
            "covariance": covariance_loss.detach(),
        }


def episodes_to_arrays(episodes):
    observations, actions, next_observations = [], [], []
    for episode in episodes:
        observations.append(episode.observations[:-1])
        actions.append(episode.actions)
        next_observations.append(episode.targets)
    if not observations:
        raise ValueError("at least one episode is required")
    return tuple(
        np.concatenate(values, axis=0).astype(np.float32)
        for values in (observations, actions, next_observations)
    )


def _tensor(array, device):
    return torch.as_tensor(array, dtype=torch.float32, device=device)


def evaluate(model, arrays, batch_size: int = 512,
             action_override: str | None = None, device: str = "cpu"):
    observations, actions, next_observations = arrays
    model.eval()
    total, count = 0.0, 0
    with torch.no_grad():
        for start in range(0, len(observations), batch_size):
            obs = _tensor(observations[start:start + batch_size], device)
            act = _tensor(actions[start:start + batch_size], device)
            nxt = _tensor(next_observations[start:start + batch_size], device)
            if action_override == "zero":
                act = torch.zeros_like(act)
            elif action_override == "shuffle":
                act = act[torch.randperm(len(act), device=device)]
            elif action_override is not None:
                raise ValueError("action_override must be None, 'zero', or 'shuffle'")
            target = model.target_encoder(nxt)
            prediction = model(obs, act)
            total += F.mse_loss(prediction, target, reduction="sum").item()
            count += target.numel()
    return total / count


def train_predictor(
    train_episodes,
    validation_episodes,
    latent_dim: int = 32,
    hidden_dim: int = 64,
    epochs: int = 160,
    batch_size: int = 128,
    learning_rate: float = 3e-4,
    seed: int = 0,
    device: str = "cpu",
):
    if epochs < 1 or batch_size < 2:
        raise ValueError("epochs must be positive and batch_size >= 2")
    torch.manual_seed(seed)
    np.random.seed(seed)
    train = episodes_to_arrays(train_episodes)
    validation = episodes_to_arrays(validation_episodes)
    model = LatentPredictor(
        train[0].shape[1], train[1].shape[1], latent_dim, hidden_dim
    ).to(device)
    trainable = list(model.encoder.parameters()) + list(model.predictor.parameters())
    optimizer = torch.optim.AdamW(trainable, lr=learning_rate, weight_decay=1e-5)

    # Retain an untrained copy. At evaluation it is compared against the same
    # final EMA target encoder, so the before/after losses share a target space.
    initial_model = copy.deepcopy(model)
    final_train_loss = float("nan")
    rng = np.random.default_rng(seed)
    for _ in range(epochs):
        model.train()
        order = rng.permutation(len(train[0]))
        batch_losses = []
        for start in range(0, len(order), batch_size):
            indices = order[start:start + batch_size]
            if len(indices) < 2:
                continue
            obs, act, nxt = (_tensor(values[indices], device) for values in train)
            optimizer.zero_grad(set_to_none=True)
            loss, _ = model.loss(obs, act, nxt)
            loss.backward()
            nn.utils.clip_grad_norm_(trainable, 1.0)
            optimizer.step()
            model.update_target()
            batch_losses.append(loss.item())
        if batch_losses:
            final_train_loss = float(np.mean(batch_losses))

    final_loss = evaluate(model, validation, device=device)
    initial_model.target_encoder.load_state_dict(model.target_encoder.state_dict())
    initial_loss = evaluate(initial_model, validation, device=device)

    model.eval()
    with torch.no_grad():
        validation_targets = _tensor(validation[2], device)
        latent = model.encoder(validation_targets)
        latent_std = latent.std(dim=0, unbiased=False)
    zero_action_loss = evaluate(
        model, validation, action_override="zero", device=device
    )
    report = TrainReport(
        initial_val_loss=initial_loss,
        final_val_loss=final_loss,
        final_train_loss=final_train_loss,
        latent_std_mean=float(latent_std.mean().item()),
        latent_std_min=float(latent_std.min().item()),
        action_ablation_delta=zero_action_loss - final_loss,
        epochs=epochs,
    )
    return model, report
