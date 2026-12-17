import unittest

# CI fixture: verifies the strict subprocess IPC boundary and clean temporary working directory; no learner training.

from omega_f1_isolated_runner import run_isolated_episode
from omega_f1_phase0 import generate_episode


class IsolatedRunnerTests(unittest.TestCase):
    def test_spawned_learner_gets_observations_then_delayed_feedback(self):
        episode = generate_episode("source", 1000, steps=8)
        result = run_isolated_episode(episode)
        self.assertEqual(result["steps"], 8)
        self.assertEqual(result["feedback_count"], 8)
        self.assertEqual(result["worker_exit_code"], 0)
        self.assertEqual(result["predictions"], [0.0] * 8)
        self.assertFalse(result["training_performed"])
        self.assertFalse(result["evaluator_objects_sent"])
        self.assertFalse(result["hidden_targets_sent"])

    def test_worker_has_no_pending_observation_at_shutdown(self):
        episode = generate_episode("development", 2000, steps=8)
        result = run_isolated_episode(episode)
        self.assertEqual(result["feedback_count"], result["steps"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
