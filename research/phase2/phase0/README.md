# Omega F1 — Phase 0 fixtures

This package implements deterministic synthetic task generation and Phase 0 integrity checks only.

- Python standard library only.
- No model, optimizer, training loop, parameter update, F1 controller, or transfer evaluation is implemented.
- `Episode.model_input(index)` exposes only the current covariate vector; labels and task metadata remain evaluator-side. Do not pass the evaluator-side Episode object to the model.
- Source, development, and transfer use disjoint seed intervals and disjoint named profile families.
- Transfer profiles are held-out joint regimes; one includes a prediction-preserving orthogonal coordinate rotation.

Run:

```bash
python -m unittest -v test_omega_f1_phase0.py
python omega_f1_phase0.py
```

Phase 0 leaves INT-06, INT-07, INT-09 and INT-10 untestable until an F1 runner and evaluator exist. They are not reported as passed.
