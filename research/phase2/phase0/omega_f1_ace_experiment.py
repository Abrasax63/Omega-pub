"""Pre-registered A/C/E mechanics on synthetic Phase 0 episodes.

This runner is a deterministic fixture experiment. It does not claim a scientific
result and does not inspect hidden labels before the evaluator reveals them.
"""
from __future__ import annotations

from dataclasses import replace
import math
import random
from typing import Iterable, Sequence

from omega_f1_kernel import KernelState, LearningSignals, step
from omega_f1_phase0 import EvaluatorSession, Episode, fingerprint, generate_episode
from omega_f1_trainable_learner import derive_signals, f1_config

PROTOCOL_ID = "F1-ACE-CAUSAL-PLACEBO-1"
DEFAULT_SOURCE_SEEDS = tuple(range(1000, 1100))
DEFAULT_DEVELOPMENT_SEEDS = tuple(range(2000, 2100))
DEFAULT_TRANSFER_SEEDS = tuple(range(9000, 9100))
DEFAULT_STEPS = 64
NEUTRAL_SIGNAL = LearningSignals(0.0, 0.5, 0.0, 0.0)


def _fixed_phi_config():
    """Use the same update family while disabling all phi transitions for arm A."""
    base = f1_config()
    return replace(
        base,
        omega_input=((0.0, 0.0, 0.0, 0.0),) * 3,
        omega_recurrent=((0.0, 0.0, 0.0),) * 3,
        omega_bias=(0.0, 0.0, 0.0),
    )


def _initial_state(config, prior: KernelState | None, feature_dim: int = 4) -> KernelState:
    phi = config.phi_initial if prior is None else prior.phi
    step_index = 0 if prior is None else prior.step
    return KernelState((0.0,) * feature_dim, phi, (0.0,) * feature_dim, step_index)


def _mse(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else math.nan


def _paired_bootstrap(records: Sequence[dict], left: str, right: str) -> dict:
    differences = [row["mse"][left] - row["mse"][right] for row in records]
    if not differences:
        raise ValueError("paired bootstrap requires records")
    rng = random.Random(20261230)
    boot_means = []
    for _ in range(10_000):
        sample = [differences[rng.randrange(len(differences))]
                  for _ in range(len(differences))]
        boot_means.append(_mse(sample))
    boot_means.sort()
    return {
        "n": len(differences),
        "mean_mse_difference_left_minus_right": _mse(differences),
        "ci95_percentile": [boot_means[249], boot_means[9749]],
        "bootstrap_replicates": 10_000,
        "bootstrap_seed": 20261230,
    }


def run_episode(episode: Episode, states: dict[str, KernelState]) -> tuple[dict[str, KernelState], dict]:
    """Run one paired episode; each arm predicts before any label is revealed."""
    configs = {"A": _fixed_phi_config(), "C": f1_config(), "E": f1_config()}
    sessions = {arm: EvaluatorSession(episode) for arm in ("A", "C", "E")}
    previous_gradients: dict[str, tuple[float, ...] | None] = {arm: None for arm in sessions}
    previous_c_signal: LearningSignals | None = None
    losses = {arm: [] for arm in sessions}
    updates = {arm: 0 for arm in sessions}

    for index in range(episode.steps):
        observations = {arm: sessions[arm].observation(index) for arm in sessions}
        predictions = {
            arm: sum(w * x for w, x in zip(states[arm].theta, observations[arm].covariates))
            for arm in sessions
        }
        for arm in sessions:
            sessions[arm].submit_prediction(index, predictions[arm])

        # The evaluator releases the same target only after all three predictions.
        targets = {arm: sessions[arm].reveal_after_prediction(index) for arm in sessions}
        residuals = {arm: targets[arm] - predictions[arm] for arm in sessions}
        gradients = {
            arm: tuple(-residuals[arm] * x for x in observations[arm].covariates)
            for arm in sessions
        }
        own_signals = {
            arm: derive_signals(
                residuals[arm], observations[arm].covariates, gradients[arm],
                previous_gradients[arm],
            )
            for arm in sessions
        }

        for arm in sessions:
            losses[arm].append(residuals[arm] ** 2)
            if arm == "A":
                signals = own_signals[arm]  # Signals are observed, but phi is frozen.
            elif arm == "C":
                signals = own_signals[arm]
            else:
                # Causal placebo: E receives only C's previous-step signal. The
                # first step uses a fixed neutral vector; no future signal is read.
                signals = previous_c_signal or NEUTRAL_SIGNAL
            states[arm] = step(configs[arm], states[arm], gradients[arm], signals)
            previous_gradients[arm] = gradients[arm]
            updates[arm] += 1

        previous_c_signal = own_signals["C"]

    return states, {
        "seed": episode.metadata.seed,
        "split": episode.metadata.split,
        "profile": episode.metadata.profile,
        "mse": {arm: _mse(values) for arm, values in losses.items()},
        "updates": updates,
    }


def _run_split(
    split: str,
    seeds: Iterable[int],
    steps: int,
    states: dict[str, KernelState],
) -> tuple[dict[str, KernelState], list[dict]]:
    records = []
    for seed in seeds:
        episode = generate_episode(split, seed, steps=steps)
        states, record = run_episode(episode, states)
        records.append(record)
    return states, records


def run_ace(
    source_seeds: Sequence[int] = DEFAULT_SOURCE_SEEDS,
    development_seeds: Sequence[int] = DEFAULT_DEVELOPMENT_SEEDS,
    transfer_seeds: Sequence[int] = DEFAULT_TRANSFER_SEEDS,
    steps: int = DEFAULT_STEPS,
) -> dict:
    """Run fixed-budget source -> development -> feedback-limited transfer.

    Development is diagnostic only and never selects parameters. All arms get
    identical observations, revealed targets, task order, and update counts.
    Transfer permits one label reveal after each prediction; it permits no
    hyperparameter search, oracle access, or meta-feedback between transfer tasks.
    """
    if steps < 8:
        raise ValueError("steps must be >= 8")
    if not source_seeds or not development_seeds or not transfer_seeds:
        raise ValueError("all preregistered splits must contain at least one seed")
    if len(set(source_seeds)) != len(source_seeds) or \
            len(set(development_seeds)) != len(development_seeds) or \
            len(set(transfer_seeds)) != len(transfer_seeds):
        raise ValueError("seed lists must not contain duplicates")

    expected = {
        "source": (1000, 1100, set(source_seeds)),
        "development": (2000, 2100, set(development_seeds)),
        "transfer": (9000, 9100, set(transfer_seeds)),
    }
    for split, (lo, hi, values) in expected.items():
        if not values or any(not lo <= seed < hi for seed in values):
            raise ValueError(f"{split} seed outside its preregistered range")

    configs = {"A": _fixed_phi_config(), "C": f1_config(), "E": f1_config()}
    states = {arm: _initial_state(configs[arm], None) for arm in ("A", "C", "E")}
    states, source = _run_split("source", source_seeds, steps, states)
    states, development = _run_split("development", development_seeds, steps, states)
    states, transfer = _run_split("transfer", transfer_seeds, steps, states)

    ca = _paired_bootstrap(transfer, "A", "C")
    ec = _paired_bootstrap(transfer, "E", "C")
    mse_a = _mse([row["mse"]["A"] for row in transfer])
    mse_c = _mse([row["mse"]["C"] for row in transfer])
    relative_gain_c_vs_a = (mse_a - mse_c) / mse_a if mse_a else 0.0
    full_preregistered_run = (
        tuple(source_seeds) == DEFAULT_SOURCE_SEEDS
        and tuple(development_seeds) == DEFAULT_DEVELOPMENT_SEEDS
        and tuple(transfer_seeds) == DEFAULT_TRANSFER_SEEDS
        and steps == DEFAULT_STEPS
    )
    criteria_met = (
        full_preregistered_run
        and relative_gain_c_vs_a >= 0.05
        and ca["ci95_percentile"][0] > 0.0
        and ec["ci95_percentile"][0] > 0.0
    )

    result = {
        "protocol_id": PROTOCOL_ID,
        "synthetic_fixture_only": True,
        "feedback_policy": "one reveal after each prediction in every arm and split",
        "steps_per_episode": steps,
        "seed_lists": {
            "source": list(source_seeds),
            "development": list(development_seeds),
            "transfer": list(transfer_seeds),
        },
        "records": {"source": source, "development": development, "transfer": transfer},
        "transfer_analysis": {
            "primary_metric": "paired per-episode prequential MSE",
            "C_vs_A": ca,
            "C_vs_E": ec,
            "relative_gain_C_vs_A": relative_gain_c_vs_a,
            "full_preregistered_run": full_preregistered_run,
            "criteria_met": criteria_met if full_preregistered_run else None,
            "status": ("CRITERIA_MET_ON_SYNTHETIC_FIXTURE" if criteria_met
                       else "NOT_DEMONSTRATED_ON_SYNTHETIC_FIXTURE")
                     if full_preregistered_run else "PARTIAL_TEST_RUN_NO_CONFIRMATORY_DECISION",
        },
        "final_phi": {arm: list(state.phi) for arm, state in states.items()},
        "training_performed": True,
        "scientific_claims_certified": 0,
    }
    result["result_sha256"] = fingerprint(result)
    return result


if __name__ == "__main__":
    import json
    print(json.dumps(run_ace(), sort_keys=True, indent=2))
