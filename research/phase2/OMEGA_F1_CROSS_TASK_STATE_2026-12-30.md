# F1 cross-task state persistence — implementation branch

Status: implementation proposal on an isolated branch. No transfer benchmark, A/C/E, or Omega 649-parameter core is run or modified.

## Purpose

Verify a necessary software property before scientific evaluation: one isolated F1 worker remains alive across multiple task episodes. At each task boundary, task-local predictor weights `theta` and momentum reset to zero, while the slow rule state `phi` and cumulative update counter persist.

## Files

- `omega_f1_sequence_worker.py`: long-lived JSON worker; accepts task_start, observation, feedback, stop.
- `omega_f1_sequence_sandbox.py`: one Docker container/process for the full ordered task sequence. Evaluator targets remain in the parent process and are revealed only after each prediction.
- `test_omega_f1_cross_task_state.py`: local learner and worker-protocol tests; synthetic values only.

## Required invariants

1. Exactly one worker process/container per sequence.
2. Task switch is rejected while feedback is pending.
3. New task starts with zero theta and zero momentum.
4. Phi is byte-for-byte/value-for-value unchanged at the task boundary.
5. The cumulative update count is preserved and equals total historical feedbacks.
6. No Episode, target vector, evaluator object, or future task data crosses IPC.
7. No unsandboxed fallback; Docker image must be digest-pinned.
8. Any failed invariant aborts the sequence.

## Scope limits

This establishes persistence mechanics only. It does not show that phi improves learning, transfers to unseen task families, survives interference, or is causally useful. The next separate gate must compare intact, phi-ablated, and phi-restored states while holding theta, momentum, step, task order, and all other state fixed. No A/C/E or hidden transfer split is consumed here.

## Review note

The sandbox sequence runner is a first implementation candidate and must pass local protocol tests and CI before it is treated as verified. This branch is not merged into the Phase 2 branch or main.
