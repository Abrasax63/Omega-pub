import numpy as np
import torch

from benchmark import generate_episode
from jepa_model import LatentPredictor, train_predictor


def make_episodes(family, seeds, horizon=48):
    # Hold the environment dynamics fixed while varying initial conditions
    # and action sequences. This isolates prediction learning from task changes.
    return [
        generate_episode(
            family, seed, horizon=horizon, noise=0.0, dynamics_seed=123
        )
        for seed in seeds
    ]


def test_forward_shape_and_frozen_target_encoder():
    model = LatentPredictor(4, 2, latent_dim=12, hidden_dim=24)
    observation = torch.randn(16, 4)
    action = torch.randn(16, 2)
    assert model(observation, action).shape == (16, 12)
    assert all(not parameter.requires_grad
               for parameter in model.target_encoder.parameters())


def test_heldout_prediction_improves_without_latent_collapse():
    train = make_episodes("linear", range(8))
    validation = make_episodes("linear", range(20, 24))
    _, report = train_predictor(
        train, validation, latent_dim=16, hidden_dim=32,
        epochs=180, batch_size=64, seed=4,
    )
    assert report.final_val_loss < report.initial_val_loss * 0.75, report
    assert report.latent_std_min > 0.05, report
    assert report.latent_std_mean > 0.1, report
    assert np.isfinite(report.final_train_loss)


def test_action_input_contributes_to_prediction():
    train = make_episodes("linear", range(8))
    validation = make_episodes("linear", range(20, 24))
    _, report = train_predictor(
        train, validation, latent_dim=16, hidden_dim=32,
        epochs=180, batch_size=64, seed=9,
    )
    assert report.action_ablation_delta > 1e-5, report
