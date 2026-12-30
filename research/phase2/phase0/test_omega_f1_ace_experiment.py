import unittest
from unittest.mock import patch

from omega_f1_kernel import KernelState, LearningSignals, step as real_step
from omega_f1_phase0 import generate_episode
import omega_f1_ace_experiment as ace


class AceExperimentTests(unittest.TestCase):
    def test_run_is_deterministic_and_pairs_equal_budgets(self):
        kwargs = dict(
            source_seeds=(1000, 1001),
            development_seeds=(2000, 2001),
            transfer_seeds=(9000, 9001),
            steps=8,
        )
        first = ace.run_ace(**kwargs)
        second = ace.run_ace(**kwargs)
        self.assertEqual(first, second)
        for split in ("source", "development", "transfer"):
            self.assertEqual(len(first["records"][split]), 2)
            for record in first["records"][split]:
                self.assertEqual(record["updates"], {"A": 8, "C": 8, "E": 8})
        self.assertTrue(first["synthetic_fixture_only"])
        self.assertEqual(first["scientific_claims_certified"], 0)

    def test_fixed_rule_arm_keeps_phi_at_its_initial_value(self):
        result = ace.run_ace(
            source_seeds=(1000,), development_seeds=(2000,),
            transfer_seeds=(9000,), steps=8,
        )
        initial = list(ace.f1_config().phi_initial)
        self.assertEqual(result["final_phi"]["A"], initial)
        self.assertNotEqual(result["final_phi"]["C"], initial)

    def test_placebo_uses_only_previous_c_signal(self):
        episode = generate_episode("source", 1000, steps=8)
        states = {
            arm: ace._initial_state(
                ace._fixed_phi_config() if arm == "A" else ace.f1_config(), None
            )
            for arm in ("A", "C", "E")
        }
        scripted = []
        c_signals = []
        for index in range(episode.steps):
            a = LearningSignals(0.01 * index, 0.2, 0.3, 0.4)
            c = LearningSignals(0.1 + 0.01 * index, 0.2, 0.3, 0.4)
            e = LearningSignals(0.8, 0.7, 0.6, 0.5)
            scripted.extend((a, c, e))
            c_signals.append(c)
        applied_e = []

        def capture(config, state, gradient, signals):
            if len(applied_e) < episode.steps and state is states.get("E"):
                applied_e.append(signals)
            return real_step(config, state, gradient, signals)

        # Track E explicitly by the configured E state object before each update.
        original_step = ace.step
        def tracked_step(config, state, gradient, signals):
            if config == ace.f1_config() and state is states["E"]:
                applied_e.append(signals)
            return real_step(config, state, gradient, signals)

        with patch.object(ace, "derive_signals", side_effect=scripted), \
                patch.object(ace, "step", side_effect=tracked_step):
            ace.run_episode(episode, states)

        expected = [ace.NEUTRAL_SIGNAL, *c_signals[:-1]]
        self.assertEqual(applied_e, expected)

    def test_seed_ranges_are_enforced_before_any_episode_runs(self):
        with self.assertRaisesRegex(ValueError, "source seed"):
            ace.run_ace(
                source_seeds=(9000,), development_seeds=(2000,),
                transfer_seeds=(9001,), steps=8,
            )

    def test_empty_split_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least one seed"):
            ace.run_ace(source_seeds=(), development_seeds=(2000,),
                        transfer_seeds=(9000,), steps=8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
