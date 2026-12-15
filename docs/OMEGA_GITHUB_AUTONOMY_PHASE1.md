# Omega GitHub autonomy — phase 1

## What this installs

A daily GitHub Actions runner that executes **at most one already-preregistered finite probe** from the existing Omega fast-cycle catalogue. It reuses the provenance and V19 mathematical verifiers, performs their regression tests, stages source-grounded hypotheses without promoting them, and records the result in a dedicated state branch.

## Exact scope

- Schedule: daily at 03:17 UTC, plus manual `workflow_dispatch`.
- Runtime cap: 20 minutes per run; one queue item per run.
- Compute: GitHub-hosted CPU runner, Python 3.11.
- No paid inference API, no LLM inference, no model-weight updates.
- No changes to `main` by the workflow.
- No PR merge, deletion, or scientific-claim certification.
- Persistent ledger and result JSON are committed only to `automation/omega-research-state-v1-20261215`.
- Failed/incomplete probes do not advance the completed ledger; missing or inconsistent state fails closed.

## What it does not yet do

This is **not autonomous scientific discovery**. The existing queue contains seven preregistered finite regression probes. The deterministic reflector and finite symbolic synthesizer can stage candidate hypotheses, but those candidates are not automatically turned into new experiments. Once the queue is exhausted, scheduled runs will have no new scientific probe to execute.

A genuine open-ended research loop still requires a capable inference model, an independent evaluation channel, and a policy for safely converting proposed hypotheses into preregistered tests. No such model is configured here; no API key or paid service is assumed.

## Activation

The workflow is proposed in a draft PR targeting `main`. GitHub scheduled workflows only run from the default branch, so the daily schedule remains inactive until the PR is reviewed and merged by the repository owner. The isolated state branch is created separately and does not alter `main`.

## Provenance

The engine and source branches are pinned by branch names in the workflow:
- `experiment/omega-fast-cycle-15min-2026-11-22`
- `work/omega-provenance-lab`
- `work/omega-math-brick-pilot-2026-11-14`
- `experiment/omega-100-2026-11-18`

Before treating results as scientific findings, retain the original protocol, input hashes, result hashes, exact scope, and an independent decisive test. Passing a regression probe is not a new discovery.
