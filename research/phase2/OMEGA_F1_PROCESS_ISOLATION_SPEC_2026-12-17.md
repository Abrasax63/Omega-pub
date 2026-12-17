# F1 — protocole d'isolation learner/évaluateur (harness sans apprentissage)

## But

Établir une frontière de processus et un protocole de messages explicite avant tout essai F1. Ce harness vérifie l'ordre des messages et l'absence de transfert direct des objets évaluateur/cibles. Il ne constitue pas un sandbox système contre un programme hostile.

## Architecture actuelle

- Le processus parent conserve `Episode`, `EvaluatorSession` et les cibles.
- Le learner est un interpréteur Python distinct lancé avec `-I -S` via `subprocess` ; aucun objet Python n'est sérialisé ou transmis.
- Le canal IPC est du JSON ligne par ligne, pas du pickle.
- Avant prédiction, le learner reçoit uniquement `{type, index, covariates}`.
- Le parent valide la prédiction, la soumet à `EvaluatorSession`, puis révèle le label côté parent.
- Après cette révélation, le parent transmet uniquement le résidu historique `target - prediction` sous la forme `{type, index, residual}`.
- Le worker impose une machine d'états : observation → prédiction → feedback → observation suivante ; les champs inconnus sont rejetés.
- Le worker fixture produit volontairement une prédiction constante. Aucun gradient, état F1, entraînement, sélection de tâche ou mise à jour de `phi` n'est exécuté.

## Pourquoi le résidu est transmis

Le résidu est une forme de feedback supervisé issu d'une cible déjà révélée après la prédiction correspondante. Il peut permettre de reconstruire cette cible avec la prédiction ; ce n'est pas une fuite de label futur, mais une information de supervision explicitement autorisée. Toute autre donnée de cible doit rester côté évaluateur.

## Limites de sécurité

Le processus distinct empêche l'introspection directe des objets Python du parent et évite l'héritage mémoire d'un fork. En revanche, `-I -S` n'interdit pas l'accès au système de fichiers, au réseau, aux variables système non filtrées ou aux ressources de la machine. Le runner utilise un environnement minimal et un répertoire de travail dédié, mais ce n'est pas une isolation OS. Avant d'exécuter du code learner non fiable, il faudra un conteneur/sandbox avec filesystem en lecture seule et réduit, réseau désactivé, limites CPU/mémoire/temps, et IPC seul autorisé.

## Tests

- schéma strict des messages côté worker ;
- ordre observation/prédiction/révélation-feedback ;
- aucun objet `Episode`, `EvaluatorSession`, cible ou métadonnée de tâche envoyé ;
- arrêt uniquement sans feedback en attente ;
- test de deux épisodes, sans entraînement.

## Statut

Harness d'isolation de processus **implémenté et testé en CI (2/2 tests)**. Propriété limitée au canal IPC et à l'absence d'objet Python partagé. Pas de preuve de résistance à un learner hostile, pas d'entraînement F1 et pas de résultat scientifique.


## Exécution CI exacte

Run [50006812600](https://github.com/Abrasax63/Omega-pub/actions/runs/50006812600), commit `a08a88fecd70011c82f05c665031cd83781dcdf9`, conclusion success : Phase 0 16/16, noyau F1 7/7, isolation IPC 2/2. Le test vérifie les échanges sur deux épisodes synthétiques (source et development). Aucune cible brute ni objet évaluateur n'est transmis au processus learner ; un résidu supervisé est envoyé seulement après la prédiction correspondante. Aucun apprentissage n'a été exécuté.


## Durcissement du répertoire de travail et validation finale

Le worker est désormais lancé depuis un répertoire temporaire vide, plutôt que depuis le répertoire contenant les sources du benchmark. Cela réduit l'accès accidentel par chemin relatif, sans prétendre empêcher un accès absolu au système de fichiers.

GitHub Actions [run 50007139992](https://github.com/Abrasax63/Omega-pub/actions/runs/50007139992), commit de code `b4b2051cb762640e383fa5662a58fdfa1885c471`, conclusion success : Phase 0 16/16, noyau F1 7/7, IPC isolé 2/2 ; audit covariables exécuté et artefact archivé (ID 17094441027, SHA-256 archive `1728bd65bd397518e8a8f14a6794d5bf0d3c88ef6a81bf7174f395da61ed41f5`).
