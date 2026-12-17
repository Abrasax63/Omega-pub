import math
import unittest

from omega_f1_trainable_learner import (
    OnlineLinearF1Learner,
    derive_signals,
)


class TrainableF1LearnerTests(unittest.TestCase):
    def test_signals_are_finite_and_normalized(self):
        signals = derive_signals(
            residual=1.25,
            covariates=(0.2, -0.4, 0.6, 0.1),
            gradient=(-0.25, 0.5, -0.75, -0.125),
            previous_gradient=(0.3, -0.2, 0.1, 0.4),
        )
        for value in signals.vector():
            self.assertTrue(math.isfinite(value))
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)

    def test_conflict_detects_directional_reversal(self):
        aligned = derive_signals(1.0, (1.0, 0.0), (1.0, 0.0), (2.0, 0.0))
        opposed = derive_signals(1.0, (1.0, 0.0), (1.0, 0.0), (-2.0, 0.0))
        self.assertAlmostEqual(aligned.conflict, 0.0)
        self.assertAlmostEqual(opposed.conflict, 1.0)

    def test_no_state_update_before_feedback(self):
        learner = OnlineLinearF1Learner()
        before = learner.state
        prediction = learner.predict((0.2, -0.1, 0.4, 0.3))
        self.assertEqual(prediction, 0.0)
        self.assertEqual(learner.state, before)
        self.assertTrue(learner.awaiting_feedback)
        with self.assertRaises(RuntimeError):
            learner.predict((0.1, 0.2, 0.3, 0.4))

    def test_feedback_updates_task_state_and_slow_phi(self):
        learner = OnlineLinearF1Learner()
        x = (0.2, -0.1, 0.4, 0.3)
        before = learner.state
        prediction = learner.predict(x)
        after = learner.reveal_feedback(1.0 - prediction)
        self.assertEqual(after.step, before.step + 1)
        self.assertNotEqual(after.theta, before.theta)
        self.assertNotEqual(after.phi, before.phi)
        self.assertFalse(learner.awaiting_feedback)
        self.assertIsNotNone(learner.last_signals)
        self.assertIsNotNone(learner.last_gradient)

    def test_new_task_resets_fast_state_and_preserves_slow_phi(self):
        learner = OnlineLinearF1Learner()
        prediction = learner.predict((0.2, -0.1, 0.4, 0.3))
        learner.reveal_feedback(1.0 - prediction)
        acquired_phi = learner.state.phi
        prior_step = learner.state.step
        reset = learner.start_new_task()
        self.assertEqual(reset.theta, (0.0, 0.0, 0.0, 0.0))
        self.assertEqual(reset.momentum, (0.0, 0.0, 0.0, 0.0))
        self.assertEqual(reset.phi, acquired_phi)
        self.assertEqual(reset.step, prior_step)
        self.assertIsNone(learner.last_gradient)
        self.assertIsNone(learner.last_signals)

    def test_task_switch_is_blocked_while_feedback_pending(self):
        learner = OnlineLinearF1Learner()
        learner.predict((0.2, -0.1, 0.4, 0.3))
        with self.assertRaises(RuntimeError):
            learner.start_new_task()

    def test_feedback_cannot_arrive_without_prediction(self):
        learner = OnlineLinearF1Learner()
        with self.assertRaises(RuntimeError):
            learner.reveal_feedback(0.5)

    def test_bad_observations_and_feedback_are_rejected(self):
        learner = OnlineLinearF1Learner()
        with self.assertRaises(ValueError):
            learner.predict((1.0, 2.0))
        learner.predict((0.1, 0.2, 0.3, 0.4))
        with self.assertRaises(ValueError):
            learner.reveal_feedback(float("nan"))
        self.assertTrue(learner.awaiting_feedback)

    def test_gradient_is_exact_squared_error_gradient(self):
        learner = OnlineLinearF1Learner()
        x = (0.5, -0.25, 0.75, 0.1)
        prediction = learner.predict(x)
        learner.reveal_feedback(2.0 - prediction)
        self.assertEqual(learner.last_gradient, tuple(-2.0 * v for v in x))


if __name__ == "__main__":
    unittest.main(verbosity=2)
