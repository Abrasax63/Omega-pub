# Omega F1 — adversarial audit: transfer-profile shortcut (v3)

Date: 2026-12-15  
Scope: independent covariate-only classification of the two transfer profiles in Phase 0 v2. No targets, latent task weights, model training, Omega weight updates, or transfer holdout selection were used.

## Verdict

**The current v2 transfer split is confounded and must not be used to claim compositional transfer.** The two transfer profiles are distinguishable from the input covariates alone with very high accuracy. The earlier seven-way profile classifier near chance concealed this binary shortcut because it pooled several unrelated profile distinctions.

This is a benchmark-integrity failure, not evidence for or against F1 learning.

## Source of the shortcut

In \`generate_episode\`, the transfer profile is selected by seed parity. The \`transfer_rotated_composed_shift\` profile applies a fixed 0.37-radian rotation to the first two coordinates, while \`transfer_composed_shift\` leaves them unrotated.

The first two base coordinates are independently sampled from uniform square support, then the second coordinate is rescaled by a per-episode condition factor. A fixed rotation changes the geometry of this support. Consequently, the learner can infer which transfer profile it is facing from covariate statistics, without seeing any target.

The profile is also perfectly confounded with the rotation condition: there is no independently sampled rotation factor shared across profiles.

## Reproducible diagnostic

Script: \`phase0/audit_rotated_transfer_shortcut.py\`.

- 100 transfer episodes, seeds 9000–9099; 50 episodes per class.
- Features are computed only from the first two observed covariates: per-coordinate mean, standard deviation, 1st/5th/95th/99th percentiles and maximum absolute value, plus four joint summary statistics.
- No targets, latent weights, seed values, profile strings, or metadata enter the feature matrix.
- Five-fold stratified shuffled cross-validation; \`random_state=20261215\`.
- Classifier A: ExtraTrees, 300 trees, \`min_samples_leaf=1\`, \`max_features=None\`, \`random_state=1\`.
- Classifier B: RandomForest with the same settings.
- Baseline: prior DummyClassifier, 50% accuracy.

| Prefix length | ExtraTrees | RandomForest | Baseline |
|---:|---:|---:|---:|
| 8 | 63% | 72% | 50% |
| 16 | 84% | 81% | 50% |
| 32 | 96% | 94% | 50% |
| 64 | 98% | 99% | 50% |

Fold accuracies are preserved in the script output. The result is robust across two tree ensembles and becomes near-perfect from 32 observations.

## Interpretation

- **DEMONSTRATED (SIMULATED diagnostic):** the two transfer profile labels are highly predictable from covariates alone under the stated diagnostic.
- **REFUTED:** the current rotated-vs-unrotated pair is an adequately hidden compositional-transfer contrast.
- **NOT demonstrated:** whether any learner uses this shortcut, whether it improves prediction, or whether F1 can acquire a transferable update rule.
- The previous aggregate seven-profile diagnostic (20.2% at 64 steps) does not invalidate this finding; it addressed a different, harder multiclass classification target and masked the specific binary confound.

## Required repair before any F1 runner

1. Remove the fixed rotation as a profile identifier. Do not merely rename the profiles.
2. Make the input distribution invariant to the hidden transformation (e.g. use an isotropic base distribution for the rotated coordinates, then apply identical post-transform scaling across conditions).
3. Sample transformation parameters independently of task-family labels and seed parity; ensure each family contains matched transformed and untransformed cases.
4. Preserve a genuine target-function change: the latent interaction should be expressed in a hidden basis while the learner receives only transformed observations. Keep the function-preserving rotation as a separate control.
5. Re-run covariate-only adversaries with confidence intervals and more than one model class; also test split/family classification and simple analytic distribution diagnostics.
6. Only after these checks pass, freeze a new benchmark version and request separate approval before implementing the runner or training.

No code in the F1 generator was changed by this audit. No training was run. PR remains a draft; \`main\` is untouched.
