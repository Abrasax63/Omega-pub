# Omega F1 — Phase 0 fixtures (v3)

Phase 0 implements evaluator/model interface fixtures and deterministic synthetic episode generation only.

- Python standard library only for the fixture generator and unit tests.
- No model, optimizer, training loop, F1 controller, parameter update, or transfer evaluation.
- The learner-facing payload is a `ModelObservation(index, covariates)`; the evaluator retains the `Episode` and labels.
- `EvaluatorSession` enforces the sequence: observation → submitted prediction → matching label reveal. This is an API boundary, not a security sandbox. A future runner must keep evaluator objects outside the learner process/object graph.
- Random streams for task weights, covariates, and target noise are derived independently from the episode seed.
- Covariate correlation and conditioning are drawn from overlapping ranges across splits; named profile identity is not directly provided to the learner.
- `source_gradual_drift` interpolates continuously across the episode; `dev_abrupt_drift` changes once at the midpoint.
- Transfer profiles introduce a target-side cross-feature interaction. The episode-specific coordinate rotation is sampled from the same range in every split/profile; a fixed profile-specific angle was removed because it exposed profile identity in covariates.
- The transfer family currently contains one profile. Source and development profiles are assigned only within their respective splits; profile labels and split labels are therefore structurally related and must not be interpreted as independent leakage tests.

## Commands

From this directory:

```bash
python -m unittest -v test_omega_f1_phase0.py
python omega_f1_phase0.py
python audit_phase0_covariates.py
```

The first two commands use only the Python standard library. The covariate audit requires NumPy and scikit-learn.

The GitHub Actions workflow `.github/workflows/omega-f1-phase0-validation.yml` runs the exact committed unit-test file and the covariate audit on pushes to the Phase 2 branch. It pins Python 3.11, NumPy 2.2.6 and scikit-learn 1.7.2, and uploads the audit JSON as an artifact.

## Status and limits

A local exploratory diagnostic over 300 generated episodes found weak, inconclusive profile prediction (18.2–18.9% balanced accuracy for six profiles; chance 16.7%) and split prediction of 34.3–38.3% for three splits (chance 33.3%). A 100-permutation ExtraTrees test gave p=0.069 for profile and p=0.495 for split. These figures came from a local reimplementation of the generator, not from running the committed audit script. They do not certify absence of leakage.

The tests establish software/API properties only. They do not prove that F1 can acquire a learning rule, transfer it, retain prior skills, or improve Omega. INT-06, INT-07, INT-09 and INT-10 remain untestable until a runner and evaluator integration exist.

No F1 runner, training, weight update, or transfer evaluation has been performed.
