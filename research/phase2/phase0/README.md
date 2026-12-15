# Omega F1 — Phase 0 fixtures (v2)

Phase 0 implements evaluator/model interface fixtures and deterministic synthetic episode generation only.

- Python standard library only.
- No model, optimizer, training loop, F1 controller, parameter update, or transfer evaluation.
- The learner-facing payload is a `ModelObservation(index, covariates)`; the evaluator retains the `Episode` and labels.
- `EvaluatorSession` enforces the sequence: observation → submitted prediction → matching label reveal. This is an API boundary, not a security sandbox. A future runner must keep evaluator objects outside the learner process/object graph.
- Random streams for task weights, covariates, and target noise are derived independently from the episode seed.
- Covariate correlation and conditioning are drawn from overlapping ranges across splits; named profile identity is not directly provided to the learner.
- `source_gradual_drift` interpolates continuously across the episode; `dev_abrupt_drift` changes once at the midpoint.
- Transfer profiles introduce a target-side cross-feature interaction. The episode-specific coordinate rotation is sampled from the same range in every split/profile; a fixed profile-specific angle was removed because it exposed profile identity in covariates.
- This change is committed but has not yet been tested on the exact branch commit. It removes one deterministic confounder; it does not establish that all covariate-only shortcuts are absent.
- The 63–99% transfer-profile classification figures were reproduced independently with the original audit's exact features and classifier settings. After randomizing the angle per episode, the same diagnostic scored 40–55%. The two transfer labels were therefore collapsed into one family; absence of other shortcuts is not established.

Run:

```bash
python -m unittest -v test_omega_f1_phase0.py
python omega_f1_phase0.py
```

The tests establish software/API properties only. They do not prove that F1 can acquire a learning rule, transfer it, retain prior skills, or improve Omega. INT-06, INT-07, INT-09 and INT-10 remain untestable until a runner and evaluator integration exist.
