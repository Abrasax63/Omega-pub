"""Omega F1 Phase 0 fixtures. No optimizer, training loop, or weight updates."""
from dataclasses import dataclass
import hashlib, json, math, random
from typing import Any, Mapping, Sequence

SCHEMA_VERSION = "omega-f1-phase0-v1"
FEATURE_DIM, DEFAULT_STEPS = 4, 64
PROFILES = {
    "source_clean": (0.01, 0.00, 0.00, 1.0),
    "source_noisy": (0.12, 0.00, 0.00, 1.0),
    "source_slow_drift": (0.03, 0.20, 0.10, 2.0),
    "dev_correlated_noisy": (0.10, 0.00, 0.75, 1.5),
    "dev_abrupt_drift": (0.03, 0.45, 0.10, 1.0),
    "transfer_composed_shift": (0.14, 0.35, 0.70, 3.0),
    "transfer_rotated_composed_shift": (0.08, 0.30, 0.60, 2.5),
}
SPLITS = {
    "source": (1000, 1100, ("source_clean", "source_noisy", "source_slow_drift")),
    "development": (2000, 2100, ("dev_correlated_noisy", "dev_abrupt_drift")),
    "transfer": (9000, 9100, ("transfer_composed_shift", "transfer_rotated_composed_shift")),
}

@dataclass(frozen=True)
class TaskMetadata:
    split: str
    family: str
    seed: int
    profile: str

@dataclass(frozen=True)
class Episode:
    """Evaluator-side object; pass only model_input(index) to the F1 mechanism."""
    metadata: TaskMetadata
    features: tuple[tuple[float, ...], ...]
    targets: tuple[float, ...]

    def model_input(self, index: int):
        """Return only the current covariate vector, never the full future stream."""
        return self.features[index]

    def reveal_target(self, index: int) -> float:
        """Evaluator-side label access, to be called only after prediction."""
        return self.targets[index]


def rotate_first_pair(x: Sequence[float], w: Sequence[float]):
    """Apply the same orthogonal 2-D rotation to x and w; preserve w·x."""
    c = math.sqrt(0.5)
    xr = (c*x[0]-c*x[1], c*x[0]+c*x[1], x[2], x[3])
    wr = (c*w[0]-c*w[1], c*w[0]+c*w[1], w[2], w[3])
    return xr, wr


def generate_episode(split: str, seed: int, steps: int = DEFAULT_STEPS) -> Episode:
    if split not in SPLITS:
        raise ValueError(f"unknown split: {split}")
    lo, hi, names = SPLITS[split]
    if not lo <= seed < hi:
        raise ValueError(f"seed {seed} outside {split} interval [{lo}, {hi})")
    if steps < 8:
        raise ValueError("steps must be >= 8")
    profile = names[(seed - lo) % len(names)]
    noise, drift, rho, condition = PROFILES[profile]
    rng = random.Random(seed)
    w0 = [rng.uniform(-0.8, 0.8) for _ in range(FEATURE_DIM)]
    w1 = [v + rng.uniform(-0.5, 0.5) * drift for v in w0]
    prev, features, targets = 0.0, [], []
    for t in range(steps):
        eps = rng.gauss(0.0, 1.0)
        prev = rho * prev + math.sqrt(max(0.0, 1.0-rho*rho)) * eps
        raw = (rng.uniform(-1, 1), rng.uniform(-1, 1),
               math.sin(2*math.pi*t/steps), prev)
        x = (raw[0], raw[1]/condition, raw[2], raw[3]/math.sqrt(condition))
        w = w0 if t < steps//2 else w1
        if profile == "transfer_rotated_composed_shift":
            x, w = rotate_first_pair(x, w)
        y = sum(a*b for a,b in zip(w,x)) + rng.gauss(0.0,noise)
        features.append(tuple(map(float,x))); targets.append(float(y))
    family = "transfer_joint" if split == "transfer" else split
    return Episode(TaskMetadata(split,family,seed,profile),tuple(features),tuple(targets))


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def fingerprint(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()

def assert_omega_immutable(before: Any, after: Any):
    if fingerprint(before) != fingerprint(after): raise AssertionError("INT-01: omega changed")

def assert_theta_unchanged(before: Any, after: Any):
    if fingerprint(before) != fingerprint(after): raise AssertionError("INT-02: theta changed")

def assert_phi_bounded(phi: Sequence[float], lower=-1.0, upper=1.0):
    if not lower < upper or any(not math.isfinite(float(x)) or not lower <= float(x) <= upper for x in phi):
        raise AssertionError("INT-03: phi outside finite bounds")

def checkpoint_roundtrip(state: Mapping[str, Any]):
    raw=canonical_bytes(state); restored=json.loads(raw.decode())
    if canonical_bytes(restored) != raw: raise AssertionError("INT-08: checkpoint mismatch")
    return restored

def permute_placebo(values: Sequence[float], seed: int):
    out=list(map(float,values)); random.Random(seed).shuffle(out); return tuple(out)

def audit_split_definitions():
    keys=list(SPLITS)
    seed_disjoint=all(SPLITS[a][1] <= SPLITS[b][0] or SPLITS[b][1] <= SPLITS[a][0]
                      for i,a in enumerate(keys) for b in keys[i+1:])
    profile_disjoint=all(set(SPLITS[a][2]).isdisjoint(SPLITS[b][2])
                         for i,a in enumerate(keys) for b in keys[i+1:])
    return {"seed_disjoint":seed_disjoint,"profile_disjoint":profile_disjoint}

def run_phase0_audit():
    checks={}
    split=audit_split_definitions(); checks["INT-05"]=split["seed_disjoint"] and split["profile_disjoint"]
    ep=generate_episode("source",1000); current=ep.model_input(0)
    checks["INT-04"]=len(ep.features)==DEFAULT_STEPS and len(current)==FEATURE_DIM and isinstance(current,tuple)
    omega={"w":[0.1,-0.2],"version":1}; omega_before=json.loads(canonical_bytes(omega))
    assert_omega_immutable(omega_before,omega); checks["INT-01"]=True
    theta={"w":[0.2,0.4]}; before=json.loads(canonical_bytes(theta)); phi=[0.0,0.5]
    assert_phi_bounded(phi); phi[0]=0.25; assert_theta_unchanged(before,theta)
    checks["INT-02"]=checks["INT-03"]=True
    state={"theta":theta,"phi":phi,"omega":omega}; restored=checkpoint_roundtrip(state)
    checks["INT-08"]=canonical_bytes(restored)==canonical_bytes(state)
    values=(0.1,-0.2,0.3,0.3,1.0); placebo=permute_placebo(values,17)
    checks["INT-12"]=sorted(placebo)==sorted(values)
    replay=generate_episode("source",1000)
    checks["INT-11"]=fingerprint(ep.features)==fingerprint(replay.features) and fingerprint(ep.targets)==fingerprint(replay.targets)
    passed=[k for k,v in checks.items() if v]; failed=[k for k,v in checks.items() if not v]
    return {"schema_version":SCHEMA_VERSION,"training_performed":False,"checks":checks,
            "passed_checks":passed,"failed_checks":failed,
            "not_testable_yet":["INT-06","INT-07","INT-09","INT-10"],
            "status":"PASS_PHASE0_FIXTURES" if not failed else "FAIL_PHASE0"}

if __name__ == "__main__":
    print(json.dumps(run_phase0_audit(),indent=2,sort_keys=True))
