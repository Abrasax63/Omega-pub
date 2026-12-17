# Omega F1 — Phase 0 fixtures and minimal kernel mechanics

Phase 0 implements evaluator/model interface fixtures and deterministic synthetic episode generation. A separate minimal F1 mechanics module now exercises the proposed fast/slow state transition contract without training on the Phase 0 benchmark.

## Phase 0 benchmark fixtures

- Python standard library only for the fixture generator and unit tests.
- No benchmark learner, training loop, F1 evaluation, or transfer evaluation.
- The learner-facing payload is a `ModelObservation(index, covariates)`; the evaluator retains the `Episode` and labels.
- `EvaluatorSession` enforces observation → submitted prediction → matching label reveal. This is an API boundary, not a security sandbox. A future runner must isolate the learner process from evaluator objects.
- Random streams for task weights, covariates, and target noise are derived independently from the episode seed.
- Covariate correlation and conditioning are drawn from overlapping ranges across splits; named profile identity is not directly provided to the learner.
- Transfer profiles introduce a target-side cross-feature interaction. Episode-specific coordinate rotation is sampled from the same range in every split/profile.
- Source and development profile labels are split-specific; profile and split labels are structurally related and must not be interpreted as independent leakage tests.

## Minimal F1 mechanics prototype

- `omega_f1_kernel.py` implements a pure, deterministic state transition with fast task state `theta`, bounded slow rule state `phi`, and frozen modifier parameters `omega`.
- `phi` has three explicitly documented coefficients: current-gradient gain, momentum gain, and clipping allowance. All modifier matrices, bounds and scalar constants are supplied explicitly; the fixture values in tests are not claimed to be scientifically optimal.
- `G_omega` is a fixed tanh map over four normalized learner-visible signals and the current `phi`. No task identifier, target label, transfer score, or evaluator object is accepted by the kernel interface.
- Checkpoints bind state to a fingerprint of frozen `omega`. Ablation and restoration helpers replace only `phi`; tests check that `theta`, momentum and step remain unchanged.
- The module is mechanics/instrumentation only. It does not update `omega`, train a learner, compare A/C/E arms, consume Phase 0 episodes, or demonstrate that `phi` improves learning or transfers.
- The fixed modifier and operator family are an experimental candidate, not a validated architecture. The chosen fixture coefficients are arbitrary test fixtures, not a pre-registration.

## Commands

From this directory:

```bash
python -m unittest -v test_omega_f1_phase0.py
python -m unittest -v test_omega_f1_kernel.py
python omega_f1_phase0.py
python audit_phase0_covariates.py
```

The Phase 0 fixture and kernel mechanics tests use only the Python standard library. The covariate audit requires NumPy and scikit-learn.

The GitHub Actions workflow `.github/workflows/omega-f1-phase0-validation.yml` runs both exact test files and the committed covariate audit on pushes to the Phase 2 branch. It pins Python 3.11, NumPy 2.2.6 and scikit-learn 1.7.2, and uploads the audit JSON as an artifact.

## Current audit status and limits

A local exploratory diagnostic over 300 generated episodes found weak, inconclusive profile prediction (18.2–18.9% balanced accuracy for six profiles; chance 16.7%) and split prediction of 34.3–38.3% for three splits (chance 33.3%). A 100-permutation ExtraTrees test gave p=0.069 for profile and p=0.495 for split. These figures came from a local reimplementation of the generator, not from running the committed audit script. They do not certify absence of leakage. The exact committed audit ran successfully in GitHub Actions run 49863536432 (300 episodes, 24 features, scikit-learn 1.7.2). Its measured balanced accuracies were 18.88% / 18.81% / 18.23% for six-profile prediction and 37.00% / 34.33% / 38.33% for three-split prediction (ExtraTrees / RandomForest / LogisticRegression). Permutation tests: profile p=0.0693, split p=0.4950 (100 permutations). The weak profile signal remains inconclusive; this is not proof of no leakage.

The exact CI run passed 16 Phase 0 tests and 6 F1 mechanics tests. The unit tests establish software/API and state-transition properties only. They do not prove that F1 can acquire a useful learning rule, transfer it, retain prior skills, or improve Omega. No F1 benchmark training, A/C/E comparison, transfer evaluation, or `omega` update has been performed.


## Validation CI du correctif — 17 décembre 2026

Le run GitHub Actions [50006109717](https://github.com/Abrasax63/Omega-pub/actions/runs/50006109717), sur le commit de code `b49f7a3d2e61b121072d31674933719a6b940dab`, a réussi :
- tests Phase 0 : 16/16 ;
- tests du noyau F1 : 7/7 ;
- audit covariables : exécuté et artefact archivé (ID 17094005564).

L'artefact a été téléchargé et inspecté. Il reproduit les chiffres de l'audit v3 : profil 18,88 % (ExtraTrees), p=0,0693 ; split 37,00 % (ExtraTrees), p=0,4950. Le digest SHA-256 de l'archive est `b3310fb210b9e964556de2403aa4ba43e5a05c165b098928eee52c47c9756a27`.

La validation porte sur le commit de code `b49f7a3...`; les mises à jour documentaires ultérieures ne changent pas le code testé. Tests logiciels réussis ≠ preuve d'acquisition ou de transfert F1.


## Runner IPC — validation CI du 17 décembre 2026

Le harness de processus isolé a été exécuté dans GitHub Actions [run 50006812600](https://github.com/Abrasax63/Omega-pub/actions/runs/50006812600), commit `a08a88fecd70011c82f05c665031cd83781dcdf9` : 16/16 tests Phase 0, 7/7 tests du noyau F1 et 2/2 tests IPC réussis. L'audit covariables a également été exécuté et archivé. Le worker fixture n'effectue aucune mise à jour ni aucun apprentissage.

Ce résultat valide le protocole de processus et l'ordre observation → prédiction → révélation → feedback historique pour ce worker déterministe. Il ne prouve pas une sandbox OS, la sécurité face à du code hostile, ni l'absence de fuite statistique par les covariables ou feedbacks autorisés.
