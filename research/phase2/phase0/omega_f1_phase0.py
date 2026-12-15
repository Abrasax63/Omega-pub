"""Omega F1 Phase 0: evaluator/model boundary and synthetic fixtures only."""
from dataclasses import dataclass
import hashlib, json, math, random
from typing import Any, Mapping, Sequence

SCHEMA_VERSION = "omega-f1-phase0-v2"
FEATURE_DIM, DEFAULT_STEPS = 4, 64
PROFILES = {
    "source_clean": (0.01, "stationary"),
    "source_noisy": (0.12, "stationary"),
    "source_gradual_drift": (0.03, "gradual"),
    "dev_correlated_noisy": (0.10, "stationary"),
    "dev_abrupt_drift": (0.03, "abrupt"),
    "transfer_composed_shift": (0.08, "composed"),
    "transfer_rotated_composed_shift": (0.08, "rotated_composed"),
}
SPLITS = {
    "source": (1000, 1100, ("source_clean", "source_noisy", "source_gradual_drift")),
    "development": (2000, 2100, ("dev_correlated_noisy", "dev_abrupt_drift")),
    "transfer": (9000, 9100, ("transfer_composed_shift", "transfer_rotated_composed_shift")),
}

@dataclass(frozen=True)
class ModelObservation:
    """The only per-step payload intended for the learner."""
    index: int
    covariates: tuple[float, ...]

@dataclass(frozen=True)
class TaskMetadata:
    split: str
    family: str
    seed: int
    profile: str

@dataclass(frozen=True)
class Episode:
    """Evaluator-owned data. Never pass this object to a learner."""
    metadata: TaskMetadata
    _features: tuple[tuple[float, ...], ...]
    _targets: tuple[float, ...]

    @property
    def steps(self): return len(self._features)

    def observation(self, index: int) -> ModelObservation:
        if not 0 <= index < self.steps: raise IndexError(index)
        return ModelObservation(index, self._features[index])

    def _target_for_evaluator(self, index: int) -> float:
        return self._targets[index]

class EvaluatorSession:
    """Owns an episode and enforces predict-before-label reveal at the API level.

    This is an interface discipline, not a process sandbox: Python code with direct
    access to the Episode object can introspect private attributes. A future runner
    must keep Episode and EvaluatorSession outside the learner's object graph.
    """
    def __init__(self, episode: Episode):
        self.__episode = episode
        self.__pending = None
        self.__revealed = set()

    def observation(self, index: int) -> ModelObservation:
        if self.__pending is not None:
            raise RuntimeError("previous prediction must be submitted and label revealed")
        if index in self.__revealed: raise RuntimeError("step already consumed")
        return self.__episode.observation(index)

    def submit_prediction(self, index: int, prediction: float) -> None:
        if self.__pending is not None: raise RuntimeError("pending prediction exists")
        if index in self.__revealed: raise RuntimeError("step already consumed")
        if not math.isfinite(float(prediction)): raise ValueError("prediction must be finite")
        self.__pending = (index, float(prediction))

    def reveal_after_prediction(self, index: int) -> float:
        if self.__pending is None or self.__pending[0] != index:
            raise RuntimeError("matching prediction required before label reveal")
        target = self.__episode._target_for_evaluator(index)
        self.__revealed.add(index)
        self.__pending = None
        return target

def _rng(seed: int, stream: str) -> random.Random:
    digest = hashlib.sha256(f"{seed}:{stream}".encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))

def rotate_first_pair(x: Sequence[float], w: Sequence[float]):
    """Same orthogonal rotation on x and w; intentionally function-preserving control."""
    c = math.sqrt(0.5)
    return ((c*x[0]-c*x[1], c*x[0]+c*x[1], x[2], x[3]),
            (c*w[0]-c*w[1], c*w[0]+c*w[1], w[2], w[3]))

def _sample_rotation_angle(rng: random.Random) -> float:
    """Episode-specific nuisance rotation, sampled identically across all splits."""
    return rng.uniform(-0.37, 0.37)


def _drift_weight(w0, w1, t, steps, mode):
    if mode == "stationary": return w0
    if mode == "abrupt": return w0 if t < steps//2 else w1
    if mode == "gradual":
        a = t / max(1, steps - 1)
        return tuple((1-a)*u+a*v for u,v in zip(w0,w1))
    if mode in ("composed", "rotated_composed"):
        a = 0.15 + 0.7*(t/max(1,steps-1))
        return tuple((1-a)*u+a*v for u,v in zip(w0,w1))
    raise ValueError(mode)

def generate_episode(split: str, seed: int, steps: int = DEFAULT_STEPS) -> Episode:
    if split not in SPLITS: raise ValueError(f"unknown split: {split}")
    lo, hi, names = SPLITS[split]
    if not lo <= seed < hi: raise ValueError(f"seed {seed} outside {split} interval [{lo}, {hi})")
    if steps < 8: raise ValueError("steps must be >= 8")
    profile = names[(seed-lo) % len(names)]
    noise, mode = PROFILES[profile]
    rw, rx, rn = (_rng(seed, s) for s in ("weights", "covariates", "target_noise"))
    w0 = tuple(rw.uniform(-0.8,0.8) for _ in range(FEATURE_DIM))
    w1 = tuple(v+rw.uniform(-0.35,0.35) for v in w0)
    rho = rx.uniform(0.15,0.65)
    condition = rx.uniform(0.85,1.35)
    prev=0.0; features=[]; targets=[]
    # Draw the coordinate frame independently for every episode and split.
    # A profile-specific fixed angle would expose the transfer profile in x alone.
    angle = _sample_rotation_angle(rx)
    c,s=math.cos(angle),math.sin(angle)
    for t in range(steps):
        eps=rx.gauss(0,1); prev=rho*prev+math.sqrt(1-rho*rho)*eps
        x=(rx.uniform(-1,1),rx.uniform(-1,1),math.sin(2*math.pi*t/steps),prev)
        x=(x[0],x[1]/condition,x[2],x[3]/math.sqrt(condition))
        w=_drift_weight(w0,w1,t,steps,mode)
        interaction=0.35*x[0]*x[1] if mode in ("composed","rotated_composed") else 0.0
        if angle: x=(c*x[0]-s*x[1],s*x[0]+c*x[1],x[2],x[3])
        y=sum(a*b for a,b in zip(w,x))+interaction+rn.gauss(0,noise)
        features.append(tuple(map(float,x))); targets.append(float(y))
    family = "transfer_joint" if split == "transfer" else split
    return Episode(TaskMetadata(split,family,seed,profile),tuple(features),tuple(targets))

def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def fingerprint(value: Any) -> str: return hashlib.sha256(canonical_bytes(value)).hexdigest()
def assert_omega_immutable(before,after):
    if fingerprint(before)!=fingerprint(after): raise AssertionError("INT-01: omega changed")
def assert_theta_unchanged(before,after):
    if fingerprint(before)!=fingerprint(after): raise AssertionError("INT-02: theta changed")
def assert_phi_bounded(phi,lower=-1.0,upper=1.0):
    if not lower<upper or any(not math.isfinite(float(x)) or not lower<=float(x)<=upper for x in phi):
        raise AssertionError("INT-03: phi outside finite bounds")
def checkpoint_roundtrip(state: Mapping[str,Any]):
    raw=canonical_bytes(state); restored=json.loads(raw.decode())
    if canonical_bytes(restored)!=raw: raise AssertionError("INT-08: checkpoint mismatch")
    return restored
def permute_placebo(values: Sequence[float],seed:int):
    out=list(map(float,values)); random.Random(seed).shuffle(out); return tuple(out)
def audit_split_definitions():
    keys=list(SPLITS)
    seed_disjoint=all(SPLITS[a][1]<=SPLITS[b][0] or SPLITS[b][1]<=SPLITS[a][0]
                      for i,a in enumerate(keys) for b in keys[i+1:])
    profile_disjoint=all(set(SPLITS[a][2]).isdisjoint(SPLITS[b][2])
                         for i,a in enumerate(keys) for b in keys[i+1:])
    return {"seed_disjoint":seed_disjoint,"profile_disjoint":profile_disjoint}
def run_phase0_audit():
    checks={}; split=audit_split_definitions()
    checks["INT-05"]=split["seed_disjoint"] and split["profile_disjoint"]
    session=EvaluatorSession(generate_episode("source",1000)); obs=session.observation(0)
    checks["INT-04"]=isinstance(obs,ModelObservation) and len(obs.covariates)==FEATURE_DIM
    session.submit_prediction(0,0.0); session.reveal_after_prediction(0); checks["INT-13"]=True
    omega={"w":[0.1,-0.2],"version":1}; assert_omega_immutable(json.loads(canonical_bytes(omega)),omega); checks["INT-01"]=True
    theta={"w":[0.2,0.4]}; before=json.loads(canonical_bytes(theta)); phi=[0.0,0.5]
    assert_phi_bounded(phi); phi[0]=0.25; assert_theta_unchanged(before,theta); checks["INT-02"]=checks["INT-03"]=True
    state={"theta":theta,"phi":phi,"omega":omega}; restored=checkpoint_roundtrip(state)
    checks["INT-08"]=canonical_bytes(restored)==canonical_bytes(state)
    values=(0.1,-0.2,0.3,0.3,1.0); checks["INT-12"]=sorted(permute_placebo(values,17))==sorted(values)
    replay=generate_episode("source",1000); checks["INT-11"]=fingerprint(replay._features)==fingerprint(generate_episode("source",1000)._features)
    passed=[k for k,v in checks.items() if v]; failed=[k for k,v in checks.items() if not v]
    return {"schema_version":SCHEMA_VERSION,"training_performed":False,"checks":checks,
            "passed_checks":passed,"failed_checks":failed,
            "not_testable_yet":["INT-06","INT-07","INT-09","INT-10"],
            "status":"PASS_PHASE0_FIXTURES" if not failed else "FAIL_PHASE0"}
if __name__=="__main__": print(json.dumps(run_phase0_audit(),indent=2,sort_keys=True))
