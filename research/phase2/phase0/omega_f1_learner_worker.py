"""Minimal isolated protocol fixture. No benchmark or evaluator imports."""
from __future__ import annotations

import json
import math
import sys


def emit(value):
    sys.stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


def main():
    pending = None
    observations = 0
    feedbacks = 0
    for line in sys.stdin:
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            return 2
        if not isinstance(message, dict):
            return 3
        kind = message.get("type")
        if kind == "observation":
            if pending is not None or set(message) != {"type", "index", "covariates"}:
                return 4
            index = message["index"]
            covariates = message["covariates"]
            if isinstance(index, bool) or not isinstance(index, int) or index != observations:
                return 5
            if not isinstance(covariates, list) or not covariates:
                return 6
            if not all(isinstance(x, (int, float)) and math.isfinite(float(x)) for x in covariates):
                return 7
            # Deliberately constant prediction: this fixture tests IPC ordering, not learning.
            emit({"type": "prediction", "index": index, "prediction": 0.0})
            pending = index
            observations += 1
        elif kind == "feedback":
            if pending is None or set(message) != {"type", "index", "residual"}:
                return 8
            if message["index"] != pending or not math.isfinite(float(message["residual"])):
                return 9
            emit({"type": "feedback_ack", "index": pending})
            pending = None
            feedbacks += 1
        elif kind == "stop":
            if set(message) != {"type"} or pending is not None:
                return 10
            emit({"type": "done", "observations": observations, "feedbacks": feedbacks})
            return 0
        else:
            # Unknown fields/types (including metadata, labels, targets) are rejected.
            return 11
    return 12


if __name__ == "__main__":
    raise SystemExit(main())
