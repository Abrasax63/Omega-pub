"""Covariate-only leakage audit for the current Omega F1 Phase 0 generator.

Diagnostic only: reads generated covariates and evaluator-side labels (profile/split).
Never reads target values, latent weights, or learner-visible metadata.
Requires numpy and scikit-learn; not part of the standard-library Phase 0 fixture.
"""
import json
import numpy as np
import sklearn
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import (
    RepeatedStratifiedKFold, StratifiedKFold, cross_val_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.base import clone

from omega_f1_phase0 import SPLITS, generate_episode


SEED = 20261215


def describe_covariates(x):
    """Fixed, preregisterable summaries; no target or profile-conditioned feature."""
    values = []
    for j in range(x.shape[1]):
        v = x[:, j]
        values.extend((
            float(np.mean(v)), float(np.std(v)),
            *map(float, np.quantile(v, (0.10, 0.50, 0.90))),
            float(np.mean(v[:-1] * v[1:])),
        ))
    return values


def collect():
    features, profiles, splits = [], [], []
    for split, (lo, hi, _) in SPLITS.items():
        for seed in range(lo, hi):
            episode = generate_episode(split, seed)
            features.append(describe_covariates(np.asarray(episode._features)))
            profiles.append(episode.metadata.profile)
            splits.append(split)
    return np.asarray(features), np.asarray(profiles), np.asarray(splits)


def permutation_test(x, y, n_permutations=100):
    """Single 5-fold ExtraTrees statistic with a label-permutation null."""
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    estimator = ExtraTreesClassifier(
        n_estimators=15, min_samples_leaf=2, max_features="sqrt",
        random_state=1, n_jobs=1,
    )

    def score(labels):
        fold_scores = []
        for train, test in folds.split(x, labels):
            fitted = clone(estimator).fit(x[train], labels[train])
            fold_scores.append(balanced_accuracy_score(
                labels[test], fitted.predict(x[test])
            ))
        return float(np.mean(fold_scores))

    observed = score(y)
    rng = np.random.default_rng(SEED + 1)
    null = [score(rng.permutation(y)) for _ in range(n_permutations)]
    p_value = (1 + sum(value >= observed for value in null)) / (n_permutations + 1)
    return {
        "observed_balanced_accuracy": observed,
        "null_quantiles_2_5_50_97_5": np.quantile(
            null, (0.025, 0.50, 0.975)
        ).tolist(),
        "permutations": n_permutations,
        "one_sided_p_value": p_value,
        "warning": "Exploratory finite-sample permutation test; not proof of no leakage.",
    }


def evaluate_models(x, y):
    cv = RepeatedStratifiedKFold(
        n_splits=5, n_repeats=3, random_state=SEED
    )
    models = {
        "ExtraTrees": ExtraTreesClassifier(
            n_estimators=100, min_samples_leaf=2,
            max_features="sqrt", random_state=1, n_jobs=1,
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=100, min_samples_leaf=2,
            max_features="sqrt", random_state=1, n_jobs=1,
        ),
        "LogisticRegression": make_pipeline(
            StandardScaler(), LogisticRegression(max_iter=2000)
        ),
    }
    output = {}
    for name, model in models.items():
        scores = cross_val_score(
            model, x, y, cv=cv, scoring="balanced_accuracy", n_jobs=1
        )
        output[name] = {
            "mean_balanced_accuracy": float(scores.mean()),
            "std_across_15_folds": float(scores.std()),
            "fold_scores": scores.tolist(),
        }
    return output


def main():
    x, profile, split = collect()
    return {
        "episodes": len(x),
        "feature_count": int(x.shape[1]),
        "features": "per-coordinate mean/std/10-50-90% quantiles/lag-1 product",
        "target_values_used": False,
        "latent_weights_used": False,
        "profile_metadata_used_as_input": False,
        "scikit_learn": sklearn.__version__,
        "cross_validation": "RepeatedStratifiedKFold 5x3, random_state=20261215",
        "profile_class_count": len(set(profile)),
        "split_class_count": len(set(split)),
        "profile_models": evaluate_models(x, profile),
        "split_models": evaluate_models(x, split),
        "profile_permutation_test": permutation_test(x, profile),
        "split_permutation_test": permutation_test(x, split),
    }


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
