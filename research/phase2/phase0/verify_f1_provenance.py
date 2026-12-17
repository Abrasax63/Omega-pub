"""Print content-derived F1 experiment identity for the exact CI checkout."""
import json
import os
from pathlib import Path

from omega_f1_sandbox import verified_experiment_identity


ROOT = Path(__file__).resolve().parents[3]
EXPECTED = os.environ.get("GITHUB_SHA")
if not EXPECTED:
    raise SystemExit("GITHUB_SHA is required; refusing unverifiable provenance")

identity = verified_experiment_identity(
    ROOT,
    expected_commit=EXPECTED,
    code_paths=[
        "research/phase2/phase0/omega_f1_sandbox.py",
        "research/phase2/phase0/omega_f1_isolated_runner.py",
        "research/phase2/phase0/omega_f1_learner_worker.py",
        "research/phase2/phase0/omega_f1_kernel.py",
    ],
    benchmark_paths=[
        "research/phase2/phase0/omega_f1_phase0.py",
        "research/phase2/phase0/audit_phase0_covariates.py",
    ],
    seed=0,
    split="provenance-preflight",
    episode_index=0,
)
print(json.dumps({
    "git_commit_sha": identity.git_commit_sha,
    "code_sha": identity.provenance.code_sha,
    "benchmark_sha": identity.provenance.benchmark_sha,
    "code_manifest": identity.code_manifest,
    "benchmark_manifest": identity.benchmark_manifest,
    "training_performed": False,
}, sort_keys=True, indent=2))
