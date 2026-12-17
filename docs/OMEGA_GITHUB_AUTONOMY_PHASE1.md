# Omega GitHub autonomy — phase 1

## What this installs

A daily GitHub Actions runner that executes **at most one already-preregistered finite probe** from the existing Omega fast-cycle catalogue. It reuses the provenance and V19 mathematical verifiers, performs their regression tests, stages source-grounded hypotheses without promoting them, and records the result in a dedicated state branch.

## Exact scope

- Schedule: daily at 03:17 UTC, plus manual `workflow_dispatch`.
- Runtime cap: 20 minutes per run; one queue item per run.
- Compute: GitHub-hosted CPU runner, Python 3.11.
- No paid inference API, no LLM inference, no model-weight updates.
- The workflow itself does not change `main`; it writes research state only to `automation/omega-research-state-v1-20261215`.
- No PR merge, deletion, or scientific-claim certification.
- Successful completed probes are recorded in the hash-chained ledger with their result JSON. The result artifact is published before the ledger advances; interrupted commits can therefore be retried without leaving a completed entry without evidence.
- Blocked attempts are archived separately under `omega-state/blocked-attempts/`; they do not advance the completed ledger and may be retried after the cause is corrected.
- Missing or inconsistent state fails closed.

## What it does not yet do

This is **not autonomous scientific discovery**. The existing queue contains seven preregistered finite regression probes. The deterministic reflector and finite symbolic synthesizer can stage candidate hypotheses, but those candidates are not automatically turned into new experiments. Once the queue is exhausted, scheduled runs will have no new scientific probe to execute.

A genuine open-ended research loop still requires a capable inference model, an independent evaluation channel, and a policy for safely converting proposed hypotheses into preregistered tests. No such model is configured here; no API key or paid service is assumed.

## Activation

The workflow is merged into the repository's default branch and GitHub reports it as active. Its daily schedule is configured for 03:17 UTC. The first scheduled run exposed a non-recursive result-copy command. The workflow now uses recursive archival and a crash-consistent queue revision; a successful end-to-end run must still verify the repair.

## Provenance

The engine and source snapshots are pinned to immutable commit SHAs in the workflow:
- fast-cycle engine: `c6aa6078dd5e2a27e0db59db6086cf79cc3ed6f3`
- provenance verifier: `fede758a11e8eff1b39199511d8661346b19d548`
- V19 mathematical verifier: `2a4088eb02d3f18cb0efba8a6cf6ee283ee94e78`
- Omega100 journal: `39efb844d72f56613d7a3a82f1a34cd64936a411`

Before treating results as scientific findings, retain the original protocol, input hashes, result hashes, exact scope, and an independent decisive test. Passing a regression probe is not a new discovery.
