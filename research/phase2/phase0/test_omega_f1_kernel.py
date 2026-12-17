import unittest

from omega_f1_kernel import (
    CheckpointProvenance, F1Config, LearningSignals, ablate_phi,
    decode_checkpoint, encode_checkpoint, initial_state, restore_phi,
    same_except_phi, step,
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
        eta=0.05, momentum_decay=0.8, clip_floor=0.1, clip_span=1.0,
    )


def provenance():
    return CheckpointProvenance("code-test-sha", "benchmark-test-sha", 17, "source", 0)


class F1KernelTests(unittest.TestCase):
    def test_one_transition_is_pure_and_deterministic(self):
        cfg = fixture_config()
        state = initial_state(cfg, (0.4, -0.2))
        signals = LearningSignals(0.7, 0.2, 0.5, 0.6)
        gradient = (0.3, -0.4)
        first = step(cfg, state, gradient, signals)
        self.assertEqual(first, step(cfg, state, gradient, signals))
        self.assertEqual(state, initial_state(cfg, (0.4, -0.2)))
        self.assertEqual(first.step, 1)
        self.assertNotEqual(first.theta, state.theta)
        self.assertNotEqual(first.phi, state.phi)

    def test_phi_is_projected_to_declared_bounds(self):
        cfg = fixture_config()
        state = initial_state(cfg, (0.0,))
        for _ in range(20):
            state = step(cfg, state, (100.0,), LearningSignals(1.0, 1.0, 1.0, 1.0))
        self.assertTrue(all(0.0 <= x <= 1.0 for x in state.phi))

    def test_frozen_omega_fingerprint_is_stable(self):
        cfg = fixture_config()
        before = cfg.omega_fingerprint()
        step(cfg, initial_state(cfg, (0.2,)), (0.5,), LearningSignals(0.2, 0.1, 0.3, 0.5))
        self.assertEqual(before, cfg.omega_fingerprint())

    def test_checkpoint_roundtrip_binds_full_config_and_provenance(self):
        cfg = fixture_config()
        state = step(cfg, initial_state(cfg, (0.2, -0.1)), (0.4, 0.3),
                     LearningSignals(0.4, 0.2, 0.5, 0.6))
        raw = encode_checkpoint(state, cfg, provenance())
        self.assertEqual(decode_checkpoint(raw, cfg, provenance()), state)
        changed_cfg = F1Config(
            omega_input=cfg.omega_input, omega_recurrent=cfg.omega_recurrent,
            omega_bias=cfg.omega_bias, eta=0.051, momentum_decay=cfg.momentum_decay,
            clip_floor=cfg.clip_floor, clip_span=cfg.clip_span,
            phi_initial=cfg.phi_initial, phi_lower=cfg.phi_lower, phi_upper=cfg.phi_upper)
        with self.assertRaisesRegex(ValueError, "configuration"):
            decode_checkpoint(raw, changed_cfg, provenance())
        wrong_provenance = CheckpointProvenance("other-code", "benchmark-test-sha", 17, "source", 0)
        with self.assertRaisesRegex(ValueError, "provenance"):
            decode_checkpoint(raw, cfg, wrong_provenance)

    def test_checkpoint_rejects_malformed_and_out_of_bounds_state(self):
        cfg = fixture_config()
        with self.assertRaisesRegex(ValueError, "malformed"):
            decode_checkpoint(b"{bad", cfg, provenance())
        invalid_state = type(initial_state(cfg, (0.2,)) )((0.2,), (2.0, 0.0, 0.5), (0.0,), 0)
        with self.assertRaisesRegex(ValueError, "bounds"):
            encode_checkpoint(invalid_state, cfg, provenance())

    def test_ablation_and_restoration_change_phi_only(self):
        cfg = fixture_config()
        state = initial_state(cfg, (0.1, 0.2))
        for _ in range(3):
            state = step(cfg, state, (0.3, -0.2), LearningSignals(0.8, 0.4, 0.6, 0.5))
        acquired_phi = state.phi
        ablated = ablate_phi(state, cfg)
        self.assertTrue(same_except_phi(state, ablated))
        self.assertEqual(ablated.phi, cfg.phi_initial)
        restored = restore_phi(ablated, acquired_phi, cfg)
        self.assertEqual(restored, state)
        self.assertTrue(same_except_phi(state, restored))

    def test_invalid_signals_dimensions_and_nonfinite_state_are_rejected(self):
        cfg = fixture_config()
        state = initial_state(cfg, (0.1, 0.2))
        with self.assertRaises(ValueError):
            step(cfg, state, (0.1,), LearningSignals(0.2, 0.1, 0.3, 0.4))
        with self.assertRaises(ValueError):
            step(cfg, state, (0.1, 0.2), LearningSignals(1.2, 0.1, 0.3, 0.4))
        with self.assertRaises(ValueError):
            initial_state(cfg, (float("nan"),))


if __name__ == "__main__":
    unittest.main(verbosity=2)
