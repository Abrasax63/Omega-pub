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


## Addendum — sandbox OS et provenance dérivée du contenu (17 décembre 2026)

Le module `phase0/omega_f1_sandbox.py` ajoute un chemin Docker fail-closed distinct du runner subprocess initial :
- image obligatoirement désignée par digest OCI `@sha256`, tag mutable refusé ;
- `--pull=never` ;
- `--network=none`, `--read-only`, worker unique monté en lecture seule ;
- UID/GID non privilégiés, `--cap-drop=ALL`, `no-new-privileges` ;
- limites mémoire, CPU, nombre de processus et `/tmp` temporaire ;
- aucune solution de repli vers le runner non sandboxé si Docker ou le digest manque.

Le workflow résout l'image officielle Python vers un digest avant l'exécution, puis transmet ce digest au runner. Il n'est pas figé à perpétuité dans le workflow ; chaque run doit conserver le digest exact dans son manifeste de provenance.

Le script `verify_f1_provenance.py` vérifie que `GITHUB_SHA` correspond au commit réellement checkouté, calcule SHA-256 de chaque fichier source listé, puis dérive les empreintes globales des manifestes code et benchmark. Le manifeste comprend aussi le digest du conteneur et la version Python. Il est archivé avec l'audit covariables.

### Validation observée

Run [50009852574](https://github.com/Abrasax63/Omega-pub/actions/runs/50009852574), commit `c206d529de9c583bbc4f9389b174fda6d2eb29de` :
- Phase 0 16/16 ;
- noyau F1 7/7 ;
- IPC 2/2 ;
- sandbox/provenance 5/5, avec exécution du worker fixture dans Docker ;
- audit covariables exécuté, artefact ID `17094762996`.

Digest utilisé : `python@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34`.
Empreinte code : `11f5c9e5705d918158d16f9d16fbf0bef96eb640e77864d4c86bd7e4f4e2afe3`.
Empreinte benchmark : `65e642d1fbe7ab9eeef59d5ac4340a155551f3e079ae41f3d1cd297b9a86e8bc`.

Le test de base prouve que le worker fixture peut communiquer dans ce conteneur configuré. Il ne prouve pas encore toutes les propriétés d'isolation face à un programme hostile. Un test adversarial supplémentaire a depuis été ajouté pour tenter explicitement une connexion réseau, une écriture dans la racine système et la lecture d'un fichier hôte non monté ; ce test attend encore une exécution CI.

La sandbox Docker protège le worker contre les accès ordinaires au réseau et aux montages hôte non autorisés selon cette configuration. Elle ne constitue pas une preuve formelle contre une vulnérabilité du noyau, du daemon ou de l'image de base. Le worker actuel reste une fixture constante, pas un learner F1.


### Validation adversariale finale — run 50010964705

Après un premier test adversarial en timeout (run 50010441002), la sonde a été modifiée pour éviter un appel réseau bloquant et contrôler explicitement :
- une seule interface loopback dans le namespace réseau ;
- échec d'une écriture sous `/etc` sur la racine en lecture seule ;
- exécution avec UID non privilégié ;
- impossibilité de lire un fichier créé sur l'hôte mais non monté dans le conteneur.

Le run [50010964705](https://github.com/Abrasax63/Omega-pub/actions/runs/50010964705) réussit : Phase 0 16/16, noyau 7/7, IPC 2/2, sandbox/provenance 6/6, audit covariables exécuté. Artefact combiné ID `17095701071`.

Commit checkouté : `85e31ae9b928352167fdbb6bb0c84ce814d74721`.
Image : `python@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34`.
Code SHA : `a0a5cf2049dc3170d4ae20cc4deb75efed5bfcc1e15531e9d68456c0e6072863`.
Benchmark SHA : `65e642d1fbe7ab9eeef59d5ac4340a155551f3e079ae41f3d1cd297b9a86e8bc`.

Verdict précis : propriétés OS testées et réussies pour cette configuration Docker et ces probes ; pas de garantie formelle contre les vulnérabilités du kernel/daemon/image. Le learner réel n'est pas encore implémenté : seule la fixture de protocole constante a été exécutée dans le sandbox. Aucune expérience F1 n'a été lancée.
