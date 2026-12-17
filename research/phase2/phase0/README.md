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


## Audit contradictoire du noyau F1 — 17 décembre 2026

L'audit du code a identifié deux insuffisances de conception dans la première version du prototype :
1. Le checkpoint liait l'état aux matrices de `omega`, mais pas à tous les paramètres de l'optimiseur (taux, momentum, clipping et bornes de `phi`). Deux configurations différentes pouvaient donc relire le même état sans rejet.
2. Le checkpoint ne liait pas l'état à l'identité du code, du benchmark, de la graine, du split et de l'épisode.

Correction sur cette branche : le schéma 2 du checkpoint lie maintenant l'état à l'empreinte de toute la configuration F1 et à une provenance explicite (`code_sha`, `benchmark_sha`, `seed`, `split`, `episode_index`). Le décodage valide le schéma, la configuration, la provenance, les dimensions, les valeurs finies et les bornes de `phi`.

L'audit confirme également que `LearningSignals` est une simple structure de données Python : elle ne prouve pas l'origine des signaux. `Episode` et `EvaluatorSession` ne sont pas une frontière de sécurité contre l'introspection Python. Avant toute expérience d'apprentissage, un runner devra utiliser un processus learner isolé (démarrage `spawn`, sérialisation stricte des seules observations et feedbacks autorisés, aucun objet évaluateur ni cible dans le processus learner). Cette isolation n'est pas encore implémentée.

L'ablation/restauration remplace uniquement `phi` dans un objet immuable ; les tests vérifient que `theta`, momentum et compteur restent identiques. Cela établit une propriété logicielle locale, pas une preuve d'effet causal sur la performance.

**Limites restantes :** les valeurs de `LearningSignals` ne sont pas attestées par une source ; l'isolation de processus n'existe pas ; la provenance du checkpoint est fournie par l'appelant et doit être reliée à des hashes vérifiés par le runner. Aucun apprentissage ni transfert n'a été exécuté.


## Validation CI du correctif — 17 décembre 2026

Le run GitHub Actions [50006109717](https://github.com/Abrasax63/Omega-pub/actions/runs/50006109717), sur le commit de code `b49f7a3d2e61b121072d31674933719a6b940dab`, a réussi :
- tests Phase 0 : 16/16 ;
- tests du noyau F1 : 7/7 ;
- audit covariables : exécuté et artefact archivé (ID 17094005564).

L'artefact a été téléchargé et inspecté. Il reproduit les chiffres de l'audit v3 : profil 18,88 % (ExtraTrees), p=0,0693 ; split 37,00 % (ExtraTrees), p=0,4950. Le digest SHA-256 de l'archive est `b3310fb210b9e964556de2403aa4ba43e5a05c165b098928eee52c47c9756a27`.

La validation porte sur le commit de code `b49f7a3...`; les mises à jour documentaires ultérieures ne changent pas le code testé. Tests logiciels réussis ≠ preuve d'acquisition ou de transfert F1.


## Process-isolation harness (no training)

- `omega_f1_isolated_runner.py` keeps `Episode`, `EvaluatorSession` and targets in the parent process.
- It starts a fresh learner interpreter with `-I -S`; communication is strict JSON over stdin/stdout, never Python pickle.
- The worker receives only the current observation before prediction. The parent reveals the corresponding label only after the prediction, then sends a residual as explicitly permitted historical feedback.
- `omega_f1_learner_worker.py` is a constant-prediction protocol fixture. It does not learn, update `theta`/`phi), compute gradients or run F1.
- `test_omega_f1_isolated_runner.py` checks the message order on source and development episodes.
- This is process separation, not an OS sandbox. The worker can still access filesystem/network resources unless a future container/sandbox restricts them. Do not execute untrusted learner code with this harness alone.

The CI workflow now also runs `python -m unittest -v test_omega_f1_isolated_runner`.


## Runner IPC — validation CI du 17 décembre 2026

Le harness de processus isolé a été exécuté dans GitHub Actions [run 50006812600](https://github.com/Abrasax63/Omega-pub/actions/runs/50006812600), commit `a08a88fecd70011c82f05c665031cd83781dcdf9` : 16/16 tests Phase 0, 7/7 tests du noyau F1 et 2/2 tests IPC réussis. L'audit covariables a également été exécuté et archivé. Le worker fixture n'effectue aucune mise à jour ni aucun apprentissage.

Ce résultat valide le protocole de processus et l'ordre observation → prédiction → révélation → feedback historique pour ce worker déterministe. Il ne prouve pas une sandbox OS, la sécurité face à du code hostile, ni l'absence de fuite statistique par les covariables ou feedbacks autorisés.


## Durcissement du répertoire de travail et validation finale

Le worker est désormais lancé depuis un répertoire temporaire vide, plutôt que depuis le répertoire contenant les sources du benchmark. Cela réduit l'accès accidentel par chemin relatif, sans prétendre empêcher un accès absolu au système de fichiers.

GitHub Actions [run 50007139992](https://github.com/Abrasax63/Omega-pub/actions/runs/50007139992), commit de code `b4b2051cb762640e383fa5662a58fdfa1885c471`, conclusion success : Phase 0 16/16, noyau F1 7/7, IPC isolé 2/2 ; audit covariables exécuté et artefact archivé (ID 17094441027, SHA-256 archive `1728bd65bd397518e8a8f14a6794d5bf0d3c88ef6a81bf7174f395da61ed41f5`).


## Learner F1 connecté — première intégration logicielle

Le module omega_f1_trainable_learner.py ajoute un prédicteur linéaire en ligne à quatre entrées relié à omega_f1_kernel.step. L'ordre imposé est observation → prédiction → feedback résiduel → gradient exact de la perte quadratique → signaux → transition F1. Aucun objet évaluateur ni cible brute n'est importé par ce module.

Définitions actuelles, toutes postérieures au feedback sauf l'activité observable :
- error = tanh(abs(residual) / 2) ;
- conflict = (1 - cosine(gradient_t, gradient_(t-1))) / 2, avec 0.5 en absence de direction comparable ;
- activity = tanh(norm(x) / sqrt(d)) ;
- gradient_norm = tanh(norm(gradient) / sqrt(d)).

Les constantes de normalisation et la configuration omega sont des choix de fixture explicites, non calibrés et non validés scientifiquement. Ils ne doivent pas être optimisés après consultation du développement ou du transfert. start_new_task() réinitialise theta et le momentum tout en conservant phi ; c'est la propriété logicielle minimale nécessaire pour tester la persistance d'une règle lente entre tâches.

**Limites décisives :**
- Le worker Docker omega_f1_learning_worker.py est maintenant relié au learner et au noyau via IPC JSON ; seuls le worker, omega_f1_kernel.py et omega_f1_trainable_learner.py sont montés en lecture seule. La validation CI de ce chemin d'apprentissage isolé reste en attente.
- omega reste gelé et défini manuellement. F1 adapte phi, trois coefficients de l'opérateur, mais ne construit ni ne modifie encore omega.
- Aucun épisode Phase 0, aucun A/C/E, aucun apprentissage sur source/dev et aucun transfert n'a été exécuté.
- Les tests unitaires peuvent valider l'intégration mathématique et l'ordre des appels ; ils ne démontrent ni gain d'apprentissage, ni utilité causale de phi, ni méta-apprentissage autonome.

Le prochain verrou technique est l'intégration du learner dans le worker isolé avec provenance et checkpoints réels. Après cela seulement : test mécanique sur une fixture synthétique indépendante du benchmark, puis protocole source/dev préenregistré. Le split transfer demeure interdit d'accès.
