# F1 — préparation contrôlée des bras A/C/E et verrou d'exécution

**Statut au 17 décembre 2026 : protocole préparatoire seulement. Aucun bras n'a été entraîné, aucun résultat A/C/E n'existe, aucun transfert n'a été consommé.**

## 1. Objet

Préparer une comparaison falsifiable entre :
- **A — règle fixe** : état lent `phi` maintenu à sa valeur initiale ; le même opérateur de mise à jour `U` est utilisé, sans adaptation de `phi`.
- **C — F1 adaptatif** : `G_omega` reste gelé ; `phi` est modifié en ligne à partir des seuls signaux autorisés, puis persiste entre épisodes source. L'état rapide `theta` est réinitialisé à chaque nouvelle tâche.
- **E — placebo temporel** : mêmes tâches, mêmes gradients, mêmes signaux et même nombre de transitions que C, mais les vecteurs de signaux sont permutés selon une permutation préenregistrée à l'intérieur de chaque épisode. Cela conserve leur distribution empirique et détruit leur alignement temporel avec la trajectoire de tâche. La graine de permutation est dérivée de la graine d'épisode et publiée avant exécution.

Le bras B (méta-optimiseur externe) et le bras F (oracle) ne sont pas inclus dans cette première préparation. Ils ne doivent pas être ajoutés après observation des résultats A/C/E.

## 2. Contrôles communs obligatoires

Pour chaque triplet apparié A/C/E :
- mêmes épisodes, ordre, observations, cibles historiques révélées, initialisation de `theta`, dimensions et nombre d'updates ;
- mêmes fonctions de perte, règles de calcul du gradient, normalisation des signaux et budgets ;
- même configuration gelée `omega`, même `eta`, momentum, clipping et bornes de `phi` ;
- même budget de recherche d'hyperparamètres : zéro pendant l'essai confirmatoire ;
- aucun identifiant de split, profil, seed, index futur ou score d'évaluation fourni au learner ;
- aucun choix de paramètres après consultation du transfert ;
- journal par étape : hash du code, hash du benchmark, seed, split, épisode, compteur d'updates, `theta`, `phi`, gradient, signaux autorisés, coût et checkpoint.

Les checkpoints doivent être liés à la configuration F1 complète et aux hashes calculés depuis les octets du dépôt, pas à des chaînes de provenance saisies par le programme appelant.

## 3. Séquence proposée — sans exécution

1. **Phase d'intégration** : connecter le noyau F1 à un learner explicite et déterministe. Le modèle de prédiction, la perte, le calcul du gradient et chaque composante des quatre signaux doivent être spécifiés avant tout apprentissage.
2. **Tests mécaniques** : vérifier A/C/E sur épisodes synthétiques minuscules, avec cibles connues, sans utiliser le split transfer ; tester reproductibilité, budgets égaux, checkpoints, ablation/restauration et absence de métadonnées interdites.
3. **Pré-enregistrement** : figer les seeds source/development, l'ordre, les métriques, les marges de non-infériorité, le seuil de gain, la permutation placebo, les règles d'arrêt et les hashes.
4. **Essai source/dev** : uniquement après validation de l'intégration et approbation explicite. Les résultats development ne servent qu'à vérifier les seuils préenregistrés ; ils ne permettent pas de retoucher les hyperparamètres confirmatoires.
5. **Transfert** : conserver le split transfer intact jusqu'à une décision explicite distincte. Aucune lecture exploratoire du transfert n'est autorisée pendant la préparation.

## 4. Verrou scientifique à résoudre avant A/C/E

Le noyau `omega_f1_kernel.py` est une transition mécanique, pas encore un learner complet :
- `theta` est un vecteur générique ; aucun modèle de prédiction ni calcul de perte/gradient n'est connecté au générateur Phase 0 ;
- les signaux `error`, `conflict`, `activity` et `gradient_norm` sont validés en plage [0,1], mais leurs définitions opérationnelles et leur normalisation à partir du flux autorisé ne sont pas encore implémentées ;
- le worker IPC courant est une fixture à prédiction constante ; il n'importe pas le noyau F1 et ne met à jour ni `theta` ni `phi`.

Il serait donc trompeur de déclarer les bras A/C/E « prêts à entraîner ». Ils sont définis au niveau du protocole, pas encore au niveau d'un système expérimental exécutable.

## 5. Ambiguïté du transfert « sans feedback »

Le protocole directeur mentionne un transfert inédit « sans feedback ». Or `phi` ne modifie que la règle de mise à jour ; il ne modifie pas directement la fonction de prédiction. Sans aucune cible révélée ni feedback pendant le transfert, aucune mise à jour `theta) ne peut utiliser la règle acquise. Une évaluation strictement sans feedback mesure alors une prédiction zéro-shot, pas l'utilité de la règle d'apprentissage.

Il faut distinguer deux questions, sans les confondre :
- **transfert zéro-shot strict** : aucun label ni résidu pendant l'épisode ; mesure la performance immédiate de l'état transmis, mais ne teste pas l'usage de la règle d'apprentissage ;
- **transfert de règle** : feedback intra-tâche identique et limité pour A/C/E, mais aucun méta-feedback, réglage externe ou recherche d'hyperparamètres sur les tâches de transfert ; mesure si la règle acquise accélère l'adaptation. Cette seconde variante modifie la contrainte « sans feedback » et exige donc une décision explicite avant tout essai.

Aucun choix n'est fait ici. Le transfert reste intact.

## 6. Isolation OS et provenance

Le nouveau module `omega_f1_sandbox.py` :
- refuse les images Docker désignées par un tag mutable ; exige un digest OCI `@sha256` ;
- utilise `--pull=never` afin que le lancement ne résolve pas une image différente ;
- désactive le réseau du conteneur ;
- monte le système de fichiers racine en lecture seule et le seul worker en lecture seule ;
- impose un utilisateur non privilégié, retire les capacités Linux, active `no-new-privileges`, et fixe des limites CPU, mémoire, processus et `/tmp` ;
- échoue sans Docker ; aucun repli vers le runner non sandboxé n'est permis.

Le workflow CI résout l'image Python officielle vers un digest avant le test, affiche ce digest et le transmet au runner ; l'exécution elle-même utilise ce digest et `--pull=never`. Le digest doit être conservé avec les artefacts du run pour permettre la reproduction exacte de l'environnement.

Le vérificateur de provenance :
- compare `GITHUB_SHA` au `git rev-parse HEAD` du checkout ;
- calcule SHA-256 des fichiers code et benchmark réellement présents ;
- dérive les empreintes globales des manifestes canoniques ;
- construit `CheckpointProvenance` avec ces empreintes, seed, split et index d'épisode.

Ces mécanismes doivent encore passer le workflow CI exact avant d'être considérés comme testés. La sandbox Docker réduit les surfaces d'accès, mais ne constitue pas une preuve formelle contre les vulnérabilités du noyau, du daemon ou de l'image de base.

## 7. Critères de décision préenregistrés — à compléter avant entraînement

Aucun seuil numérique n'est inventé dans ce document. Avant l'expérience, il faudra fixer :
- métrique primaire et agrégation par seed/épisode ;
- gain minimal C−A pertinent ;
- marge de non-infériorité sur chaque compétence antérieure ;
- comparaison C−E et test de permutation ;
- budget maximal d'updates, FLOPs/proxy, temps, mémoire et coût de recherche ;
- nombre de graines indépendantes et méthode d'intervalle de confiance ;
- règles d'arrêt et traitement des runs interrompus.

**Règle de falsification** : si C ne dépasse pas A au budget égal, si E obtient un gain comparable, si l'effet disparaît à l'ablation de `phi`, s'il ne revient pas à la restauration, ou si le gain se paie par une régression hors marge, l'hypothèse F1 n'est pas validée.

## 8. Verdict RAVI-2

- **IMPLÉMENTÉ** : runner de processus IPC existant ; nouveau runner Docker fail-closed ; calcul de provenance par empreintes de contenu ; tests unitaires de validation des manifestes et du pinning.
- **À TESTER EN CI** : exécution effective dans Docker, résolution du digest, vérification du checkout et hashes calculés sur le commit réel.
- **SPÉCIFIÉ** : rôles A/C/E et contrôles appariés.
- **NON IMPLÉMENTÉ** : learner relié au noyau, calcul des quatre signaux, exécution A/C/E.
- **INDÉTERMINÉ** : acquisition d'une règle utile, effet causal, transfert, rétention et amélioration intrinsèque.
- **NON EFFECTUÉ** : entraînement, lecture du transfert, modification de `omega`, fusion de la PR ou modification de `main`.

**Décision : ne pas lancer A/C/E tant que l'intégration learner/signaux, le choix du type de transfert et la validation CI du sandbox ne sont pas terminés.**


## Mise à jour de validation — 17 décembre 2026

Le workflow [50009852574](https://github.com/Abrasax63/Omega-pub/actions/runs/50009852574) a exécuté le nouveau sandbox de base sur le commit `c206d529de9c583bbc4f9389b174fda6d2eb29de` :
- Phase 0 : 16/16 ;
- noyau F1 : 7/7 ;
- IPC : 2/2 ;
- sandbox/provenance : 5/5, dont un worker exécuté dans un conteneur Docker ;
- audit covariables : exécuté et archivé, ID `17094762996`.

Image de sandbox résolue puis utilisée par digest : `python@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34`. Le runner a utilisé `--pull=never`, réseau désactivé, racine en lecture seule, worker monté en lecture seule, utilisateur non privilégié, capacités retirées et limites CPU/mémoire/processus. La vérification de provenance a comparé `GITHUB_SHA` au checkout et calculé les empreintes des fichiers réellement présents :
- code : `11f5c9e5705d918158d16f9d16fbf0bef96eb640e77864d4c86bd7e4f4e2afe3` ;
- benchmark : `65e642d1fbe7ab9eeef59d5ac4340a155551f3e079ae41f3d1cd297b9a86e8bc`.

Cette CI valide le chemin de base du conteneur et le calcul des hashes. Le test adversarial complémentaire (tentatives de réseau, écriture système et lecture d'un fichier hôte non monté) a été ajouté après ce run et reste à valider dans une exécution CI ultérieure. Le worker exécuté reste une fixture constante : aucun apprentissage ni mise à jour de `theta` ou `phi`.


## Validation finale du sandbox — 17 décembre 2026

Après un premier échec de timeout du test adversarial dans le run 50010441002, la sonde a été rendue déterministe : elle vérifie que le conteneur ne présente que l'interface loopback, qu'une écriture dans la racine système échoue, que l'utilisateur n'est pas root et qu'un fichier hôte non monté est inaccessible.

Le run [50010964705](https://github.com/Abrasax63/Omega-pub/actions/runs/50010964705), commit `85e31ae9b928352167fdbb6bb0c84ce814d74721`, a réussi :
- Phase 0 : 16/16 ;
- noyau F1 : 7/7 ;
- IPC : 2/2 ;
- sandbox/provenance : 6/6, dont les tests de conteneur et la sonde adversariale ;
- audit covariables : exécuté ;
- artefact combiné audit + manifeste de provenance : ID `17095701071`.

Provenance du run :
- image : `python@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34` ;
- commit checkouté : `85e31ae9b928352167fdbb6bb0c84ce814d74721` ;
- code SHA : `a0a5cf2049dc3170d4ae20cc4deb75efed5bfcc1e15531e9d68456c0e6072863` ;
- benchmark SHA : `65e642d1fbe7ab9eeef59d5ac4340a155551f3e079ae41f3d1cd297b9a86e8bc` ;
- Python : `3.11.18`.

La sonde établit le comportement de cette configuration de conteneur sur les trois tentatives testées ; elle ne prouve pas une sécurité formelle contre les vulnérabilités du noyau, du daemon ou de l'image. Le worker demeure une fixture constante. Aucun apprentissage A/C/E ni transfert n'a été exécuté.
