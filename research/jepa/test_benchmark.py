import numpy as np
import pytest

from benchmark import (FAMILIES, build_manifest, enforce_feedback_budget,
                       generate_episode, generate_split)


def test_generator_is_deterministic_and_well_shaped():
    a = generate_episode("linear", 7, horizon=12)
    b = generate_episode("linear", 7, horizon=12)
    assert np.array_equal(a.observations, b.observations)
    assert np.array_equal(a.actions, b.actions)
    assert a.observations.shape == (13, 4)
    assert a.observations.shape[1] < 6  # latent state has obs_dim + 2 coordinates
    assert a.actions.shape == (12, 2)
    assert np.array_equal(a.targets, a.observations[1:])
    assert not hasattr(a, "family")
    assert a.episode_id == b.episode_id
    assert "linear" not in a.episode_id


@pytest.mark.parametrize("family", FAMILIES)
def test_all_families_are_finite_and_reproducible(family):
    ep = generate_episode(family, 3, horizon=9)
    assert np.isfinite(ep.observations).all()
    assert np.isfinite(ep.targets).all()
    assert np.isfinite(ep.actions).all()
    assert len(ep.episode_id) == 16


def test_structural_split_is_disjoint_and_manifest_hashed():
    m = build_manifest()
    assert not set(m.development_families) & set(m.transfer_families)
    assert m.fingerprint() == build_manifest().fingerprint()
    dev, transfer = generate_split(m, "development"), generate_split(m, "transfer")
    assert len(dev) == len(transfer) == 6
    assert {x[0].split("-")[1] for x in dev}.isdisjoint(
        {x[0].split("-")[1] for x in transfer})


def test_manifest_rejects_family_leakage():
    with pytest.raises(ValueError):
        build_manifest(("linear", "switching"), ("switching", "delayed"))


def test_unknown_split_and_family_rejected():
    with pytest.raises(ValueError):
        generate_episode("unknown", 0)
    with pytest.raises(ValueError):
        generate_split(build_manifest(), "validation")


def test_feedback_budget_fails_closed():
    assert enforce_feedback_budget(3, 3) == 3
    with pytest.raises(PermissionError):
        enforce_feedback_budget(4, 3)
    with pytest.raises(ValueError):
        enforce_feedback_budget(-1, 3)
