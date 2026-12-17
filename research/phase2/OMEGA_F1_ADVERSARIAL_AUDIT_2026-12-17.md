# Audit contradictoire du prototype F1 — 17 décembre 2026

## Périmètre

Inspection statique du code versionné :
- `phase0/omega_f1_kernel.py`
- `phase0/test_omega_f1_kernel.py`
- `phase0/omega_f1_phase0.py`
- spécification d'intégrité Phase 0 et note d'implémentation.

Aucun entraînement, aucune consommation du split transfer, aucun accès aux cibles cachées hors du générateur évaluateur.

## Constats

### A1 — Signaux sans provenance
**CONFIRMÉ.** `LearningSignals` est instanciable directement par tout appelant. La validation de valeurs finies et de bornes [0,1] ne garantit ni l'origine ni l'absence d'information de tâche/réponse. Le type n'est pas une frontière de sécurité.

Conséquence : la propriété « Gω ne reçoit que des signaux autorisés » n'est pas démontrée par le prototype. Elle dépendra d'un runner isolant le learner et de la provenance de chaque message.

### A2 — Frontière évaluateur/learner
**CONFIRMÉ.** `EvaluatorSession` discipline l'ordre observation → prédiction → révélation, mais le module Python expose des objets introspectables ; `Episode` conserve les cibles dans le même environnement d'exécution. Ce mécanisme est une discipline d'API, pas une sandbox.

Correction requise avant F1 : processus learner séparé démarré par `multiprocessing` avec méthode `spawn`, protocole IPC à schéma strict, observations seulement avant prédiction, feedback historique explicitement révélé après prédiction. Aucun objet `Episode`, `EvaluatorSession`, cible, fichier de données évaluateur ou handle mémoire partagé dans le processus learner. Ce runner n'est pas encore écrit.

### A3 — Checkpoint incomplet dans la version initiale
**CONFIRMÉ.** Le checkpoint initial liait l'état à l'empreinte des seules matrices de `omega`, mais pas à `eta`, momentum, clipping, bornes ou configuration complète. Il ne contenait pas non plus l'identité du code, du benchmark, de la graine, du split ou de l'épisode.

**CORRIGÉ SUR LA BRANCHE ET TESTÉ EN CI.** Le schéma 2 lie désormais le checkpoint à :
- empreinte de la configuration F1 complète ;
- empreinte des paramètres gelés `omega` ;
- code SHA et benchmark SHA ;
- graine, split et index d'épisode ;
- état `theta`, `phi`, momentum et compteur.

Le décodeur rejette les schémas inconnus, les configurations/provenances différentes, les états mal formés, les valeurs non finies, les dimensions incohérentes et les `phi` hors bornes. Les hashes de provenance restent fournis par l'appelant ; le futur runner devra les calculer/vérifier, et non les accepter aveuglément.

### A4 — Ablation/restauration
**PROPRIÉTÉ LOGICIELLE LOCALE.** Les fonctions remplacent uniquement `phi` dans un `KernelState` immuable. Les tests comparent `theta`, momentum et compteur. Cela ne démontre pas encore l'effet causal de `phi` sur une métrique d'apprentissage ; il faudra une ablation/restauration sur checkpoint expérimental complet avec tous les autres états gelés.

## Modifications

- Checkpoint schema 2 avec empreinte de configuration complète et provenance explicite.
- Validation stricte du décodage et des bornes d'état.
- Tests adversariaux pour changement de configuration, provenance incorrecte, checkpoint mal formé, état hors bornes, non-finitude, et ablation/restauration.

## Portée et verdict RAVI-2

- **DÉMONTRÉ par inspection du code initial :** checkpoint insuffisamment lié à la configuration et à la provenance.
- **CORRIGÉ / À TESTER :** schéma 2 et validation des checkpoints.
- **DÉMONTRÉ par inspection :** signaux sans provenance garantie ; API évaluateur non sécurisée contre introspection.
- **IMPLÉMENTÉ ET TESTÉ :** harness de processus séparé avec IPC JSON strict ; 2/2 tests CI réussis. Ce n'est pas un sandbox OS et le worker fixture ne fait aucun apprentissage.
- **TESTS CI : RÉUSSIS** sur commit de code `b49f7a3d2e61b121072d31674933719a6b940dab`, run [50006109717](https://github.com/Abrasax63/Omega-pub/actions/runs/50006109717) : Phase 0 16/16, noyau F1 7/7 ; audit covariables exécuté et artefact inspecté.
- **INDÉTERMINÉ :** utilité de `phi`, acquisition d'une règle meilleure, transfert causal, rétention, amélioration d'Omega.
- **NON EFFECTUÉ :** apprentissage F1, A/C/E, transfert, modification de `omega`.

## Décision

Ne pas lancer le runner d'apprentissage maintenant. La prochaine étape technique est de construire et tester l'isolation de processus et la vérification effective des hashes/provenance, puis de faire un audit de fuite sur le canal IPC. Le benchmark transfer reste non consommé.


## Résultat de validation CI

Run [50006109717](https://github.com/Abrasax63/Omega-pub/actions/runs/50006109717) : succès. 16 tests Phase 0 et 7 tests du noyau F1 réussis. L'audit covariables exact a été exécuté ; artefact ID 17094005564 téléchargé et inspecté. Archive SHA-256 : `b3310fb210b9e964556de2403aa4ba43e5a05c165b098928eee52c47c9756a27`.


## Runner IPC — validation CI du 17 décembre 2026

Le harness de processus isolé a été exécuté dans GitHub Actions [run 50006812600](https://github.com/Abrasax63/Omega-pub/actions/runs/50006812600), commit `a08a88fecd70011c82f05c665031cd83781dcdf9` : 16/16 tests Phase 0, 7/7 tests du noyau F1 et 2/2 tests IPC réussis. L'audit covariables a également été exécuté et archivé. Le worker fixture n'effectue aucune mise à jour ni aucun apprentissage.

Ce résultat valide le protocole de processus et l'ordre observation → prédiction → révélation → feedback historique pour ce worker déterministe. Il ne prouve pas une sandbox OS, la sécurité face à du code hostile, ni l'absence de fuite statistique par les covariables ou feedbacks autorisés.


## Durcissement du répertoire de travail et validation finale

Le worker est désormais lancé depuis un répertoire temporaire vide, plutôt que depuis le répertoire contenant les sources du benchmark. Cela réduit l'accès accidentel par chemin relatif, sans prétendre empêcher un accès absolu au système de fichiers.

GitHub Actions [run 50007139992](https://github.com/Abrasax63/Omega-pub/actions/runs/50007139992), commit de code `b4b2051cb762640e383fa5662a58fdfa1885c471`, conclusion success : Phase 0 16/16, noyau F1 7/7, IPC isolé 2/2 ; audit covariables exécuté et artefact archivé (ID 17094441027, SHA-256 archive `1728bd65bd397518e8a8f14a6794d5bf0d3c88ef6a81bf7174f395da61ed41f5`).
