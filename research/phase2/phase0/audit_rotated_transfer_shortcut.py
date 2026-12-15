"""Historical reproduction of the Phase 0 v2 fixed-rotation confounder.

This script intentionally reconstructs the OLD binary rotated/unrotated setup.
It is not an audit of the current v3 generator; use audit_phase0_covariates.py
for the current six-profile/three-split fixtures.
"""
import hashlib
import json
import math
import random

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score


def _rng(seed, stream):
    digest = hashlib.sha256(f"{seed}:{stream}".encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def covariates(seed, steps=64):
    rx = _rng(seed, "covariates")
    rho = rx.uniform(0.15, 0.65)
    condition = rx.uniform(0.85, 1.35)
    previous = 0.0
    rows = []
    rotated = ((seed - 9000) % 2) == 1
    angle = 0.37 if rotated else 0.0
    cosine, sine = math.cos(angle), math.sin(angle)
    for t in range(steps):
        eps = rx.gauss(0, 1)
        previous = rho * previous + math.sqrt(1-rho*rho) * eps
        x = (
            rx.uniform(-1, 1),
            rx.uniform(-1, 1),
            math.sin(2*math.pi*t/steps),
            previous,
        )
        x = (x[0], x[1]/condition, x[2], x[3]/math.sqrt(condition))
        if rotated:
            x = (
                cosine*x[0] - sine*x[1],
                sine*x[0] + cosine*x[1],
                x[2],
                x[3],
            )
        rows.append(x)
    return np.asarray(rows)


def features(array):
    result = []
    for coordinate in (0, 1):
        values = array[:, coordinate]
        result.extend((
            np.mean(values),
            np.std(values),
            np.quantile(values, 0.01),
            np.quantile(values, 0.05),
            np.quantile(values, 0.95),
            np.quantile(values, 0.99),
            np.max(np.abs(values)),
        ))
    result.extend((
        np.mean(np.abs(array[:, 0]) + np.abs(array[:, 1])),
        np.mean(array[:, 0]**2 + array[:, 1]**2),
        np.mean(np.abs(array[:, 0] * array[:, 1])),
        np.mean((np.abs(array[:, 0]) > 0.8) & (np.abs(array[:, 1]) > 0.8)),
    ))
    return result


def main():
    seeds = range(9000, 9100)
    labels = np.asarray([(seed - 9000) % 2 for seed in seeds])
    folds = StratifiedKFold(
        n_splits=5, shuffle=True, random_state=20261215
    )
    classifiers = {
        "ExtraTrees": ExtraTreesClassifier(
            n_estimators=300, min_samples_leaf=1,
            max_features=None, random_state=1
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=300, min_samples_leaf=1,
            max_features=None, random_state=1
        ),
    }
    results = {}
    for prefix in (8, 16, 32, 64):
        matrix = np.asarray([
            features(covariates(seed)[:prefix]) for seed in seeds
        ])
        baseline = cross_val_score(
            DummyClassifier(strategy="prior"), matrix, labels, cv=folds
        )
        results[str(prefix)] = {
            "baseline_mean": float(baseline.mean()),
            "classifiers": {},
        }
        for name, classifier in classifiers.items():
            scores = cross_val_score(classifier, matrix, labels, cv=folds)
            results[str(prefix)]["classifiers"][name] = {
                "fold_accuracy": scores.tolist(),
                "mean_accuracy": float(scores.mean()),
            }
    return {
        "episodes": 100,
        "classes": ["unrotated", "rotated"],
        "features": "covariates only; no targets, latent weights, or metadata",
        "cv": "5-fold stratified, shuffled, random_state=20261215",
        "results": results,
    }


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
