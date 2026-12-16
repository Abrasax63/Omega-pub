import unittest

from omega_f1_kernel import (
    F1Config, LearningSignals, ablate_phi, decode_checkpoint, encode_checkpoint,
    initial_state, restore_phi, same_except_phi, step,
)


def fixture_config():
    return F1Config(
        omega_input=((0.20, -0.10, 0.15, 0.05),
                     (-0.10, 0.20, 0.05, 0.10),
                     (0.05, 0.05, -0.10, 0.20)),
        omega_recurrent=((0.10, 0.00, 0.00),
                         (0.00, 0.10, 0.00),
                         (0.00, 0.00, 0.10)),
        omega_bias=(0.0, -0.1, 0.1),
        eta=0.05,
        momentum_decay=0.8,
        clip_floor=0.1,
        clip_span=1.0,
    )


class F1KernelTests(unittest.TestCase):
    def test_one_transition_is_pure_and_deterministic(self):
        cfg = fixture_config()
        state = initial_state(cfg, (0.4, -0.2))
        signals = LearningSignals(0.7, 0.2, 0.5, 0.6)
        gradient = (0.3, -0.4)
        first = step(cfg, state, gradient, signals)
        second = step(cfg, state, gradient, signals)
        self.assertEqual(first, second)
        self.assertEqual(state, initial_state(cfg, (0.4, -0.2)))
        self.assertEqual(first.step, 1)
        self.assertNotEqual(first.theta, state.theta)
        self.assertNotEqual(first.phi, state.phi)

    def test_phi_is_projected_to_declared_bounds(self):
        cfg = fixture_config()
        state = initial_state(cfg, (0.0,))
        extreme = LearningSignals(1.0, 1.0, 1.0, 1.0)
        for _ in range(20):
            state = step(cfg, state, (100.0,), extreme)
        self.assertTrue(all(0.0 <= x <= 1.0 for x in state.phi))

    def test_frozen_omega_fingerprint_is_stable(self):
        cfg = fixture_config()
        before = cfg.omega_fingerprint()
        state = initial_state(cfg, (0.2,))
        step(cfg, state, (0.5,), LearningSignals(0.2, 0.1, 0.3, 0.5))
        self.assertEqual(before, cfg.omega_fingerprint())

    def test_checkpoint_roundtrip_and_omega_binding(self):
        cfg = fixture_config()
        state = step(cfg, initial_state(cfg, (0.2, -0.1)), (0.4, 0.3),
                     LearningSignals(0.4, 0.2, 0.5, 0.6))
        raw = encode_checkpoint(state, cfg.omega_fingerprint())
        restored = decode_checkpoint(raw, cfg.omega_fingerprint())
        self.assertEqual(restored, state)
        self.assertEqual(encode_checkpoint(restored, cfg.omega_fingerprint()), raw)
        with self.assertRaises(ValueError):
            decode_checkpoint(raw, "different-frozen-omega")

    def test_ablation_and_restoration_change_phi_only(self):
        cfg = fixture_config()
        state = initial_state(cfg, (0.1, 0.2))
        for _ in range(3):
            state = step(cfg, state, (0.3, -0.2),
                         LearningSignals(0.8, 0.4, 0.6, 0.5))
        acquired_phi = state.phi
        ablated = ablate_phi(state, cfg.phi_initial)
        self.assertTrue(same_except_phi(state, ablated))
        self.assertEqual(ablated.phi, cfg.phi_initial)
        restored = restore_phi(ablated, acquired_phi)
        self.assertEqual(restored, state)
        self.assertTrue(same_except_phi(state, restored))

    def test_invalid_signals_and_dimensions_are_rejected(self):
        cfg = fixture_config()
        state = initial_state(cfg, (0.1, 0.2))
        with self.assertRaises(ValueError):
            step(cfg, state, (0.1,), LearningSignals(0.2, 0.1, 0.3, 0.4))
        with self.assertRaises(ValueError):
            step(cfg, state, (0.1, 0.2), LearningSignals(1.2, 0.1, 0.3, 0.4))


if __name__ == "__main__":
    unittest.main(verbosity=2)
