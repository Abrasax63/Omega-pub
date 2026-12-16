# F1 minimal kernel — implementation note

**Status: implemented as a mechanics prototype; unit execution pending. No learning experiment performed.**

## What was implemented

`phase0/omega_f1_kernel.py` provides:
- immutable configuration for a frozen `G_omega` (input matrix, recurrent matrix, bias);
- fast task state `theta`, slow rule state `phi), and momentum state;
- four bounded learner-visible signals: normalized error, conflict, activity and gradient norm;
- a pure transition that computes a bounded `phi'` through a fixed tanh map, then applies a three-coefficient update family to `theta`;
- canonical checkpoint serialization bound to the exact `omega` fingerprint;
- `phi)-only ablation/restoration helpers and an explicit equality guard for all non-`phi` state.

The three `phi` coefficients are fixed by this prototype as gradient gain, momentum gain and clipping allowance. This is a deliberately narrow family, not a claim of free algorithm discovery.

## What was deliberately not implemented

- no optimizer or training of `omega`;
- no task selection, task IDs, labels, hidden targets or transfer scores in the kernel interface;
- no benchmark runner and no use of Phase 0 episodes;
- no A/C/E/B/F experiment, no hyperparameter search, no transfer claim;
- no modification of the 649-parameter baseline or its weights.

## Adversarial caveats

1. The four signals are supplied through an API. A future learner process must compute them from permitted observations; merely omitting task IDs from this Python dataclass is not a security boundary.
2. The modifier matrices and scalar constants are explicit frozen parameters. Their test values are arbitrary fixtures. Any scientific run must define their origin, initialization, parameter budget and selection protocol before data access.
3. `phi) can change because the fixed map responds to signals; this is a state adaptation mechanism, not yet evidence that the system learned a better update rule.
4. The prototype's `theta) update is a mechanics test only. No performance result can be inferred from it.
5. The checkpoint stores the evolving state and `omega) fingerprint; a full experimental checkpoint must additionally bind task seed, data provenance, code hashes, configuration and any external optimizer state.

## Next validation gates

- exact CI execution of both test files;
- adversarial review of signal construction and checkpoint completeness;
- process isolation between learner and evaluator;
- freeze the operator family and all initialization/bounds;
- only then propose a separately authorized, preregistered A/C/E pilot.

**RAVI-2:** IMPLEMENTED (software mechanics); TESTED only after exact CI succeeds; SCIENTIFIC CLAIM: INDETERMINATE; F1 acquisition/transfer: NOT EXECUTED.
