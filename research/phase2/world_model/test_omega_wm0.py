"""Mechanics tests for Omega WM0; no benchmark or transfer claim."""
import math
import unittest

import torch

from omega_wm0 import OnlineWorldModel, WM0Config


class WM0Tests(unittest.TestCase):
    def make_model(self, **overrides):
        values = {
            "state_dim": 3,
            "action_dim": 2,
            "hidden_dim": 16,
            "replay_capacity": 12,
            "batch_size": 4,
            "seed": 17,
            "device": "cpu",
        }
        values.update(overrides)
        return OnlineWorldModel(WM0Config(**values))

    def test_prediction_has_expected_shape_and_finite_values(self):
        model = self.make_model()
        prediction = model.predict((0.1, -0.2, 0.3), (0.0, 1.0))
        self.assertEqual(len(prediction), 3)
        self.assertTrue(all(math.isfinite(value) for value in prediction))
        self.assertGreater(model.parameter_count, 0)
        self.assertEqual(model.status()["parameter_count"], model.parameter_count)

    def test_initialization_does_not_reset_callers_global_rng(self):
        torch.manual_seed(1234)
        expected = torch.rand(4)
        torch.manual_seed(1234)
        self.make_model()
        actual = torch.rand(4)
        self.assertTrue(torch.equal(expected, actual))

    def test_observed_transitions_update_model_after_warmup(self):
        model = self.make_model()
        before = [parameter.detach().clone() for parameter in model.model.parameters()]
        losses = []
        for index in range(10):
            state = (index / 10.0, 0.2, -0.1)
            action = (0.5, -0.25)
            next_state = (state[0] + 0.1, state[1] - 0.05, state[2] + 0.02)
            losses.append(model.observe(state, action, next_state))
        self.assertEqual(model.observations, 10)
        self.assertEqual(model.updates, 7)
        self.assertIsNotNone(model.last_loss)
        self.assertTrue(any(
            not torch.equal(old, new.detach())
            for old, new in zip(before, model.model.parameters())
        ))

    def test_episode_boundary_preserves_weights_optimizer_and_replay(self):
        model = self.make_model()
        for index in range(6):
            state = (index / 10.0, 0.2, -0.1)
            model.observe(state, (0.5, -0.25),
                          (state[0] + 0.1, state[1] - 0.05, state[2] + 0.02))

        weights_before = [p.detach().clone() for p in model.model.parameters()]
        optimizer_state_before = len(model.optimizer.state)
        updates_before = model.updates
        replay_before = len(model.replay)

        model.end_episode()

        self.assertEqual(model.episodes, 1)
        self.assertEqual(model.updates, updates_before)
        self.assertEqual(len(model.replay), replay_before)
        self.assertEqual(len(model.optimizer.state), optimizer_state_before)
        for before, after in zip(weights_before, model.model.parameters()):
            self.assertTrue(torch.equal(before, after.detach()))

    def test_replay_is_bounded(self):
        model = self.make_model(replay_capacity=5, batch_size=2)
        for index in range(9):
            state = (float(index), 0.0, 0.0)
            model.observe(state, (0.0, 0.0), (float(index + 1), 0.0, 0.0))
        self.assertEqual(len(model.replay), 5)

    def test_invalid_observation_is_rejected_before_storage(self):
        model = self.make_model()
        with self.assertRaises(ValueError):
            model.observe((0.0, float("nan"), 0.0), (0.0, 0.0), (0.0, 0.0, 0.0))
        self.assertEqual(model.observations, 0)
        self.assertEqual(len(model.replay), 0)


if __name__ == "__main__":
    unittest.main()
