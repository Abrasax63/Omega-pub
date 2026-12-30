"""Persistent F1 worker for a sequence of tasks in one process/container.

The process owns one learner for the whole sequence. Task boundaries reset only
task-local predictor state through start_new_task(); phi and the cumulative step
counter are retained. This is a mechanics harness, not a transfer benchmark.
"""
from __future__ import annotations
import json, math, sys
sys.path.insert(0, "/")
from omega_f1_trainable_learner import OnlineLinearF1Learner
from omega_f1_kernel import ablate_phi, restore_phi, same_except_phi

def emit(value):
    sys.stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()

def main():
    learner = OnlineLinearF1Learner(feature_dim=4)
    task = None
    pending = None
    task_observations = 0
    saved_phi = None
    total_observations = 0
    total_feedbacks = 0
    while True:
        line = sys.stdin.readline()
        if not line:
            return 12
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            return 2
        if not isinstance(message, dict):
            return 3
        kind = message.get("type")
        if kind == "task_start":
            if pending is not None or set(message) != {"type", "task_index"}:
                return 4
            index = message["task_index"]
            if isinstance(index, bool) or not isinstance(index, int) or index != (0 if task is None else task + 1):
                return 5
            if task is not None:
                learner.start_new_task()
            task = index
            task_observations = 0
            emit({"type":"task_started","task_index":task,"theta":list(learner.state.theta),
                  "phi":list(learner.state.phi),"momentum":list(learner.state.momentum),
                  "step":learner.state.step})
        elif kind == "observation":
            if task is None or pending is not None or set(message) != {"type","task_index","index","covariates"}:
                return 6
            index = message["index"]
            covariates = message["covariates"]
            if message["task_index"] != task or isinstance(index,bool) or not isinstance(index,int) or index != task_observations:
                return 7
            if not isinstance(covariates,list) or len(covariates)!=4 or not all(isinstance(x,(int,float)) and math.isfinite(float(x)) for x in covariates):
                return 8
            prediction=learner.predict(covariates)
            emit({"type":"prediction","task_index":task,"index":index,"prediction":prediction})
            pending=index
            task_observations+=1
            total_observations+=1
        elif kind == "feedback":
            if task is None or pending is None or set(message)!={"type","task_index","index","residual"}:
                return 9
            residual=message["residual"]
            if message["task_index"]!=task or message["index"]!=pending or isinstance(residual,bool) or not isinstance(residual,(int,float)) or not math.isfinite(float(residual)):
                return 10
            learner.reveal_feedback(float(residual))
            emit({"type":"feedback_ack","task_index":task,"index":pending})
            pending=None
            total_feedbacks+=1
        elif kind == "ablate_phi":
            if set(message)!={"type"} or pending is not None or saved_phi is not None:
                return 14
            before=learner.state
            saved_phi=before.phi
            learner.state=ablate_phi(before,learner.config)
            if not same_except_phi(before,learner.state):
                return 15
            emit({"type":"phi_ablated","theta":list(learner.state.theta),
                  "phi":list(learner.state.phi),"momentum":list(learner.state.momentum),
                  "step":learner.state.step})
        elif kind == "restore_phi":
            if set(message)!={"type"} or pending is not None or saved_phi is None:
                return 16
            before=learner.state
            learner.state=restore_phi(before,saved_phi,learner.config)
            if not same_except_phi(before,learner.state):
                return 17
            emit({"type":"phi_restored","theta":list(learner.state.theta),
                  "phi":list(learner.state.phi),"momentum":list(learner.state.momentum),
                  "step":learner.state.step})
            saved_phi=None
        elif kind == "task_end":
            if set(message)!={"type","task_index"} or pending is not None or task is None or message["task_index"]!=task:
                return 11
            emit({"type":"task_ended","task_index":task,"theta":list(learner.state.theta),
                  "phi":list(learner.state.phi),"momentum":list(learner.state.momentum),
                  "step":learner.state.step})
        elif kind == "stop":
            if set(message)!={"type"} or pending is not None or task is None:
                return 12
            emit({"type":"done","tasks":task+1,"observations":total_observations,
                  "feedbacks":total_feedbacks,"learner_updates":learner.state.step,
                  "final_phi":list(learner.state.phi)})
            return 0
        else:
            return 13

if __name__=="__main__":
    raise SystemExit(main())
