"""Fail-closed Docker isolation and content-derived provenance for F1."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Iterable

from omega_f1_kernel import CheckpointProvenance
from omega_f1_phase0 import Episode, EvaluatorSession
from omega_f1_isolated_runner import (
    IsolationProtocolError, _json_line, _read_message,
)

_IMAGE_DIGEST = re.compile(r"^[A-Za-z0-9._/:+-]+@sha256:[0-9a-f]{64}$")


def _canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def content_manifest(root: str | Path, relative_paths: Iterable[str]) -> dict[str, str]:
    root_path = Path(root).resolve(strict=True)
    manifest = {}
    for relative in sorted(set(relative_paths)):
        candidate = (root_path / relative).resolve(strict=True)
        if root_path not in candidate.parents or not candidate.is_file():
            raise ValueError(f"manifest path must be a file inside repository: {relative}")
        manifest[relative] = sha256_file(candidate)
    if not manifest:
        raise ValueError("manifest must contain at least one file")
    return manifest


def manifest_digest(manifest: dict[str, str]) -> str:
    return hashlib.sha256(_canonical(manifest)).hexdigest()


@dataclass(frozen=True)
class VerifiedExperimentIdentity:
    provenance: CheckpointProvenance
    git_commit_sha: str
    code_manifest: dict[str, str]
    benchmark_manifest: dict[str, str]


def verified_experiment_identity(
    root: str | Path, *, expected_commit: str, code_paths: Iterable[str],
    benchmark_paths: Iterable[str], seed: int, split: str, episode_index: int,
) -> VerifiedExperimentIdentity:
    """Derive checkpoint hashes from checked-out bytes and verify the checkout SHA."""
    if not re.fullmatch(r"[0-9a-f]{40}", expected_commit):
        raise ValueError("expected_commit must be a full Git SHA")
    completed = subprocess.run(
        ["git", "-C", str(Path(root).resolve()), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=5,
    )
    actual_commit = completed.stdout.strip()
    if actual_commit != expected_commit:
        raise ValueError("checked-out Git commit does not match expected_commit")
    code = content_manifest(root, code_paths)
    benchmark = content_manifest(root, benchmark_paths)
    provenance = CheckpointProvenance(
        code_sha=manifest_digest(code),
        benchmark_sha=manifest_digest(benchmark),
        seed=seed, split=split, episode_index=episode_index,
    )
    return VerifiedExperimentIdentity(provenance, actual_commit, code, benchmark)


def validate_pinned_image(image: str) -> str:
    """Require immutable OCI digest; mutable tags are deliberately rejected."""
    if not _IMAGE_DIGEST.fullmatch(image):
        raise ValueError("sandbox image must be pinned by @sha256:<64 lowercase hex>")
    return image


def run_docker_sandboxed_episode(
    episode: Episode, worker_path: str | Path, *, image: str,
    timeout: float = 3.0, memory_limit: str = "256m",
    cpu_limit: str = "1.0", pids_limit: int = 32,
    support_files: Iterable[str | Path] = (), training_expected: bool = False,
) -> dict:
    """Run a worker with explicitly mounted support modules in a restricted container."""
    validate_pinned_image(image)
    if not shutil.which("docker"):
        raise RuntimeError("Docker CLI unavailable; refusing unsandboxed fallback")
    if timeout <= 0 or pids_limit < 1:
        raise ValueError("timeout and pids_limit must be positive")
    worker = Path(worker_path).resolve(strict=True)
    if not worker.is_file():
        raise FileNotFoundError(worker)
    supports = [Path(p).resolve(strict=True) for p in support_files]
    if any(not p.is_file() or p.suffix != ".py" for p in supports):
        raise ValueError("support_files must be existing Python source files")
    names = [p.name for p in supports]
    if len(set(names)) != len(names) or worker.name in names:
        raise ValueError("support file basenames must be unique and distinct from worker")

    with tempfile.TemporaryDirectory(prefix="omega-f1-docker-") as workdir:
        command = [
            "docker", "run", "--rm", "--pull=never", "-i",
            "--network=none", "--read-only",
            "--memory", memory_limit, "--cpus", cpu_limit,
            "--pids-limit", str(pids_limit),
            "--cap-drop=ALL", "--security-opt=no-new-privileges",
            "--user=65534:65534",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
            "--mount", f"type=bind,src={worker},dst=/worker.py,readonly",
            *[arg for p in supports for arg in ("--mount", f"type=bind,src={p},dst=/{p.name},readonly")],
            "--entrypoint", "python", image, "-I", "-S", "/worker.py",
        ]
        env = {"PATH": os.defpath}
        process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding="utf-8",
            bufsize=1, cwd=workdir, env=env,
        )
        import selectors
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        session = EvaluatorSession(episode)
        predictions, feedback_count = [], 0
        try:
            for index in range(episode.steps):
                observation = session.observation(index)
                process.stdin.write(_json_line({
                    "type": "observation", "index": observation.index,
                    "covariates": list(observation.covariates),
                }))
                process.stdin.flush()
                reply = _read_message(process, selector, timeout)
                if set(reply) != {"type", "index", "prediction"} or reply["type"] != "prediction":
                    raise IsolationProtocolError("unexpected prediction schema")
                if reply["index"] != index or isinstance(reply["index"], bool):
                    raise IsolationProtocolError("prediction index mismatch")
                prediction = float(reply["prediction"])
                if not __import__("math").isfinite(prediction):
                    raise IsolationProtocolError("prediction must be finite")
                session.submit_prediction(index, prediction)
                target = session.reveal_after_prediction(index)
                process.stdin.write(_json_line({
                    "type": "feedback", "index": index,
                    "residual": float(target - prediction),
                }))
                process.stdin.flush()
                ack = _read_message(process, selector, timeout)
                if ack != {"type": "feedback_ack", "index": index}:
                    raise IsolationProtocolError("feedback acknowledgement mismatch")
                predictions.append(prediction)
                feedback_count += 1
            process.stdin.write(_json_line({"type": "stop"}))
            process.stdin.flush()
            done = _read_message(process, selector, timeout)
            expected_done = {"type": "done", "observations": episode.steps, "feedbacks": episode.steps}
            if training_expected:
                expected_done["learner_updates"] = episode.steps
            if done != expected_done:
                raise IsolationProtocolError("worker completion summary mismatch")
            process.stdin.close()
            exit_code = process.wait(timeout=timeout)
            if exit_code != 0:
                raise IsolationProtocolError(f"sandbox learner exited with code {exit_code}")
            return {
                "steps": episode.steps, "predictions": predictions,
                "feedback_count": feedback_count, "worker_exit_code": exit_code,
                "sandbox": "docker-no-network-readonly-resource-limited",
                "training_performed": bool(training_expected),
                "learner_updates": done.get("learner_updates", 0),
            }
        finally:
            selector.close()
            if process.poll() is None:
                process.kill()
                process.wait()
            for pipe in (process.stdin, process.stdout, process.stderr):
                if pipe and not pipe.closed:
                    pipe.close()
