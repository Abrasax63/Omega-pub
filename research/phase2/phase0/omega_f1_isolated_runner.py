"""Parent-side JSON IPC harness. Evaluator objects and targets stay in this process."""
from __future__ import annotations

import json
import math
import os
import selectors
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from omega_f1_phase0 import Episode, EvaluatorSession


class IsolationProtocolError(RuntimeError):
    pass


def _json_line(value: dict[str, Any]) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"


def _read_message(process: subprocess.Popen, selector: selectors.BaseSelector, timeout: float):
    events = selector.select(timeout)
    if not events:
        raise TimeoutError("learner worker did not answer before timeout")
    line = process.stdout.readline()
    if not line:
        raise IsolationProtocolError(f"learner worker exited early (code={process.poll()})")
    try:
        value = json.loads(line)
    except json.JSONDecodeError as exc:
        raise IsolationProtocolError("learner emitted invalid JSON") from exc
    if not isinstance(value, dict) or not isinstance(value.get("type"), str):
        raise IsolationProtocolError("learner message must be a typed JSON object")
    return value


def run_isolated_episode(episode: Episode, worker_path: str | Path | None = None,
                         timeout: float = 3.0) -> dict[str, Any]:
    """Run a protocol-only learner; no training or model update occurs.

    The learner is a fresh interpreter, started with isolated Python flags.
    Only JSON observations and post-prediction residual feedback cross IPC.
    This is process separation, not an OS sandbox: filesystem/network access
    still requires external restriction before running untrusted code.
    """
    if timeout <= 0 or not math.isfinite(timeout):
        raise ValueError("timeout must be finite and positive")
    worker = Path(worker_path or Path(__file__).with_name("omega_f1_learner_worker.py")).resolve()
    if not worker.is_file():
        raise FileNotFoundError(worker)
    env = {"PATH": os.defpath}
    workdir = tempfile.TemporaryDirectory(prefix="omega-f1-learner-")
    process = subprocess.Popen(
        [sys.executable, "-I", "-S", str(worker)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", bufsize=1, cwd=workdir.name, env=env,
    )
    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ)
    session = EvaluatorSession(episode)
    predictions = []
    feedback_count = 0
    try:
        for index in range(episode.steps):
            observation = session.observation(index)
            # Strict allow-list: index and current covariates only.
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
            if not math.isfinite(prediction):
                raise IsolationProtocolError("prediction must be finite")
            session.submit_prediction(index, prediction)
            target = session.reveal_after_prediction(index)
            residual = float(target - prediction)
            # Target-derived feedback is revealed only after the matching prediction.
            process.stdin.write(_json_line({
                "type": "feedback", "index": index, "residual": residual,
            }))
            process.stdin.flush()
            ack = _read_message(process, selector, timeout)
            if set(ack) != {"type", "index"} or ack["type"] != "feedback_ack" or ack["index"] != index:
                raise IsolationProtocolError("feedback acknowledgement mismatch")
            predictions.append(prediction)
            feedback_count += 1
        process.stdin.write(_json_line({"type": "stop"}))
        process.stdin.flush()
        done = _read_message(process, selector, timeout)
        if done != {"type": "done", "observations": episode.steps, "feedbacks": episode.steps}:
            raise IsolationProtocolError("worker completion summary mismatch")
        process.stdin.close()
        exit_code = process.wait(timeout=timeout)
        if exit_code != 0:
            raise IsolationProtocolError(f"learner worker failed with exit code {exit_code}")
        return {
            "steps": episode.steps,
            "predictions": predictions,
            "feedback_count": feedback_count,
            "worker_exit_code": exit_code,
            "training_performed": False,
            "evaluator_objects_sent": False,
            "hidden_targets_sent": False,
        }
    finally:
        selector.close()
        if process.poll() is None:
            process.kill()
            process.wait()
        if process.stdin and not process.stdin.closed:
            process.stdin.close()
        if process.stdout:
            process.stdout.close()
        if process.stderr:
            process.stderr.close()
        workdir.cleanup()
