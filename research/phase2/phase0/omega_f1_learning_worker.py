"""Docker worker connecting the isolated JSON protocol to the trainable F1 learner."""
from __future__ import annotations

import json
import math
import sys

sys.path.insert(0, "/")

from omega_f1_trainable_learner import OnlineLinearF1Learner


def emit(value):
    sys.stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


def main():
    learner = OnlineLinearF1Learner(feature_dim=4)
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
            if not isinstance(covariates, list) or len(covariates) != 4:
                return 6
            if not all(isinstance(x, (int, float)) and math.isfinite(float(x)) for x in covariates):
                return 7
            prediction = learner.predict(covariates)
            emit({"type": "prediction", "index": index, "prediction": prediction})
            pending = index
            observations += 1
        elif kind == "feedback":
            if pending is None or set(message) != {"type", "index", "residual"}:
                return 8
            if message["index"] != pending or not math.isfinite(float(message["residual"])):
                return 9
            learner.reveal_feedback(float(message["residual"]))
            emit({"type": "feedback_ack", "index": pending})
            pending = None
            feedbacks += 1
        elif kind == "stop":
            if set(message) != {"type"} or pending is not None:
                return 10
            emit({"type": "done", "observations": observations, "feedbacks": feedbacks, "learner_updates": learner.state.step})
            return 0
        else:
            return 11
    return 12


if __name__ == "__main__":
    raise SystemExit(main())
