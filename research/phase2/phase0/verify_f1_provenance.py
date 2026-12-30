"""Write a content-derived F1 identity manifest for the exact CI checkout."""
import json
import os
from pathlib import Path
import sys

from omega_f1_sandbox import verified_experiment_identity


ROOT = Path(__file__).resolve().parents[3]
EXPECTED = os.environ.get("GITHUB_SHA")
IMAGE = os.environ.get("OMEGA_F1_SANDBOX_IMAGE")
if not EXPECTED:
    raise SystemExit("GITHUB_SHA is required; refusing unverifiable provenance")
if not IMAGE or "@sha256:" not in IMAGE:
    raise SystemExit("digest-pinned OMEGA_F1_SANDBOX_IMAGE is required")

identity = verified_experiment_identity(
    ROOT,
    expected_commit=EXPECTED,
    code_paths=[
        "research/phase2/phase0/omega_f1_sandbox.py",
        "research/phase2/phase0/omega_f1_isolated_runner.py",
        "research/phase2/phase0/omega_f1_learner_worker.py",
        "research/phase2/phase0/omega_f1_learning_worker.py",
        "research/phase2/phase0/omega_f1_kernel.py",
        "research/phase2/phase0/omega_f1_trainable_learner.py",
        "research/phase2/phase0/test_omega_f1_trainable_learner.py",
        "research/phase2/phase0/test_omega_f1_sandbox.py",
        "research/phase2/phase0/omega_f1_sequence_worker.py",
        "research/phase2/phase0/omega_f1_sequence_sandbox.py",
        "research/phase2/phase0/test_omega_f1_cross_task_state.py",
        "research/phase2/phase0/verify_f1_provenance.py",
        ".github/workflows/omega-f1-phase0-validation.yml",
    ],
    benchmark_paths=[
        "research/phase2/phase0/omega_f1_phase0.py",
        "research/phase2/phase0/audit_phase0_covariates.py",
    ],
    seed=0,
    split="provenance-preflight",
    episode_index=0,
)
manifest = {
    "git_commit_sha": identity.git_commit_sha,
    "code_sha": identity.provenance.code_sha,
    "benchmark_sha": identity.provenance.benchmark_sha,
    "code_manifest": identity.code_manifest,
    "benchmark_manifest": identity.benchmark_manifest,
    "sandbox_image_digest": IMAGE,
    "python_version": sys.version,
    "training_performed": False,
}
output = Path(__file__).with_name("f1_provenance_manifest.json")
output.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
print(json.dumps(manifest, sort_keys=True, indent=2))
