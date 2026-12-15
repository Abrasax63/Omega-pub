# Omega — audit adversarial de l'architecture expérimentale
**Date : 15 décembre 2026**  
**Statut : audit documentaire + inspection statique d'un noyau ; aucune nouvelle exécution, aucun entraînement, aucune modification de poids.**

## 1. Question et portée

Question : l'architecture expérimentale actuelle est-elle un bon support pour démontrer l'objectif directeur d'Omega — apprendre, conserver, recomposer et transformer des connaissances, puis améliorer ses propres mécanismes d'apprentissage et d'organisation ?

Cet audit distingue quatre familles qui ne doivent pas être confondues :
1. le noyau expérimental de régression à 649 paramètres ;
2. les variantes de capacité et leurs campagnes d'acquisition/récupération ;
3. les expériences sur modèles de langage (Qwen/LoRA et SELF-TEACH) ;
4. les MLP et modèles synthétiques utilisés pour étudier des mécanismes isolés.

Ce document n'est pas une revue exhaustive de tous les dépôts, checkpoints et rapports bruts. Les conclusions sont limitées aux sources identifiées ci-dessous.

## 2. Inspection du noyau à 649 paramètres

Le fichier `omega_core_experimental/omega_core.py` (dépôt privé Omega-, commit source `b41ff44d84df90accb43d2078b385da53aeaac5c`, blob SHA `98884af51c78c9fb285b2e02572a45dd82064966`) définit explicitement un « experimental scalar core v0.1.0; not a validated general learner ».

Architecture observée :
- projection d'entrée 4 → 8 ;
- projection QKV, attention auto-régressive/non masquée sur les positions présentes, projection de sortie ;
- deux passages résiduels attention + MLP, avec poids partagés entre les deux appels à `step` ;
- MLP 8 → 16 → 8 ;
- normalisations LayerNorm ;
- tête de sortie scalaire appliquée au premier token ;
- total déclaré : 649 paramètres.

Les fonctions d'apprentissage sont séparées du module :
- `adam_step` appelle un optimiseur Adam fourni de l'extérieur ;
- `tangent_step` calcule un Jacobien via `jacrev`, construit une mise à jour de type Gauss–Newton amortie et plafonnée, puis modifie les paramètres ;
- le modèle ne choisit ni ne modifie lui-même ces procédures dans le code inspecté.

### Conséquence

Ce noyau est un petit modèle neuronal entraînable pour des tâches numériques contrôlées. Dans l'implémentation inspectée, il n'est pas un système qui apprend à apprendre : la règle d'optimisation, le calcul du gradient/Jacobien, le plafond de mise à jour et les données/cibles sont pilotés par du code extérieur.

Il peut servir de banc d'essai pour étudier l'interférence, la plasticité et la rétention. Il ne constitue pas, à lui seul, une architecture démontrant l'auto-amélioration du mécanisme d'apprentissage.

## 3. Ce que les expériences sur ce noyau établissent — et n'établissent pas

### 3.1 Acquisition et rétention

Les campagnes historiques ont testé l'ajout de fonctions/opérations, le replay, les contraintes de gradients, la durée et la diversité des exemples, la conservation de formes symétriques/antisymétriques et différentes protections.

Le bilan archivé du 13e exercice indique qu'aucune méthode examinée ne conserve simultanément les 13 compétences. L'apprentissage direct acquiert la nouvelle opération mais perd les anciennes ; replay, répétition sélective et régularisation d'importance préservent partiellement les anciennes mais n'acquièrent pas la nouvelle dans les bras résumés. La projection fonctionnelle conserve les anciennes évaluations (36/36) mais n'acquiert aucune nouvelle compétence (0/3). L'identité exacte du checkpoint du pilote 13 opérations avec le checkpoint restauré n'est toutefois pas établie.

### 3.2 ELASTICITY-08 — récupération partielle

Le rapport archivé décrit 18 entraînements CPU appariés, 64 mises à jour Adam par bras. Sur le modèle 649 paramètres, 9 compétences sur 12 déclarées perdues ont été récupérées ; 30/33 anciennes compétences sont présentes à la fin, contre 0/33 dans le témoin neuf. Les variantes plus larges rapportent 7/14 et 0/32 récupérations.

Ce résultat est un signal empirique de récupération assistée dépendant de l'état préentraîné. Il ne démontre ni récupération spontanée, ni mémoire intrinsèque identifiée, ni acquisition cumulative. La douzième opération n'est pas acquise dans les bras de récupération ; son NMSE augmente dans 8/9 cas. Le rapport signale aussi un taux d'apprentissage unique entre tailles et l'absence d'audit indépendant complet du moteur et des archives.

### 3.3 Verdict sur la famille 649 paramètres

Ces expériences montrent que l'on peut étudier quantitativement les compromis entre acquisition, interférence et récupération dans ce micro-modèle. Elles ne montrent pas que l'architecture sait découvrir une règle d'apprentissage, la modifier elle-même, puis la transférer.

**Conclusion locale :** conserver ce noyau comme instrument expérimental contrôlé est défendable ; en faire le modèle de destination d'Omega n'est pas justifié par les résultats disponibles.

## 4. Les autres familles expérimentales ne résolvent pas automatiquement cette limite

### 4.1 MLP et systèmes synthétiques

Les expériences de boussole/observabilité, de transport de représentations, de consolidation et de composition portent sur des MLP, des systèmes finis ou des modèles construits. Elles peuvent établir des propriétés locales, des contre-exemples ou des effets sous hypothèses contrôlées. Plusieurs rapports précisent que les tâches, les observateurs, les slots, les décompositions ou les interventions sont fournis extérieurement. Elles ne constituent donc pas une preuve de transfert au noyau 649 paramètres ou à Qwen.

### 4.2 Qwen, LoRA et SELF-TEACH

Les travaux SELF-TEACH-04/05, tels que résumés dans les archives, ne montrent pas de gain autonome reproductible : SELF-TEACH-04 rapporte un niveau initial de 2/18 puis 12/18 après pratique, mais le bras B est une copie du bras pratique ; SELF-TEACH-05 rapporte 9/24 avant et après les conditions testées. Ces résultats ne démontrent pas que le modèle a appris une procédure générale d'apprentissage. Les travaux LoRA antérieurs ont montré des gains sur des familles proches de l'entraînement, mais le transfert vers de nouveaux domaines a été négatif dans le rapport de synthèse du 19 novembre.

Ces résultats ne prouvent pas que l'entraînement des poids est inutile. Ils montrent que l'entraînement de poids, pris isolément, ne suffit pas à démontrer l'objectif méta-apprentissage.

## 5. Diagnostic adversarial

### Hypothèse D1 — le problème est surtout la taille/capacité du réseau

**Non établie.** Les comparaisons 649/1 465 paramètres sur la 12e opération ne donnent pas de supériorité stable à la taille supérieure ; aucun des cinq départs indépendants ne franchit le critère préenregistré >=4/5 bases. ELASTICITY-08 ne montre pas non plus une amélioration monotone avec la taille. Il serait injustifié de conclure qu'il suffit d'augmenter le nombre de paramètres.

### Hypothèse D2 — il faut simplement de meilleurs optimisateurs ou davantage d'entraînement

**Insuffisante.** Les sweeps d'optimisation, replay, projection et durée ont déjà exploré plusieurs variantes. Les résultats montrent des compromis, pas une amélioration générale simultanée. Une meilleure optimisation peut améliorer une tâche sans apprendre une nouvelle règle d'apprentissage.

### Hypothèse D3 — le signal de récompense positif est le mécanisme manquant

**Indéterminée et conceptuellement mal isolée.** Dans le noyau inspecté, l'apprentissage documenté repose principalement sur des objectifs numériques et des procédures d'optimisation externes. Il n'y a pas de variable de récompense positive/neutre/négative qui soit un mécanisme neuronal autonome. Il faut distinguer :
- l'information contenue dans la cible ou l'erreur ;
- le signe/valence du signal ;
- la règle qui transforme ce signal en mise à jour ;
- l'évaluation externe qui décide si une mise à jour est bonne.

Récompenser positivement une sortie peut optimiser la conformité au critère sans améliorer une capacité computationnelle transférable. Inversement, un signal de récompense peut être utile s'il porte une information pertinente. Les expériences existantes ne permettent pas d'isoler ces effets.

### Hypothèse D4 — l'architecture actuelle est au mauvais niveau d'abstraction

**Soutenue par l'inspection statique, mais pas encore démontrée comme cause de l'échec.** Le modèle produit une sortie ; l'optimiseur extérieur décide comment ses poids changent. La capacité centrale visée par Omega — construire, sélectionner, conserver et transférer une modification de son propre mécanisme d'apprentissage — n'est pas représentée comme fonction interne explicite dans ce noyau.

C'est le décalage architectural le plus important identifié par cet audit.

## 6. Décision provisoire

1. **Ne pas abandonner les poids entraînables.** Ils restent nécessaires pour étudier les représentations et la plasticité.
2. **Ne pas augmenter la taille du noyau comme réponse par défaut.** Les données disponibles ne soutiennent pas cette décision.
3. **Geler le noyau 649 paramètres comme baseline expérimentale**, sans le présenter comme architecture finale.
4. **Cesser d'ajouter des heuristiques externes au noyau en les comptant comme capacités intrinsèques.** Les distinguer comme contrôles, oracles ou outils de diagnostic.
5. **Réorienter l'audit d'architecture vers le mécanisme d'apprentissage lui-même.** Une architecture candidate devra rendre observables et testables : l'état issu de l'expérience, la détection d'une limite, la proposition d'une modification de règle, la conservation de cette modification et son transfert à une tâche nouvelle.
6. **Ne pas choisir encore une architecture de remplacement.** Il manque une comparaison causale et des définitions opérationnelles suffisamment discriminantes.

## 7. Le verrou expérimental suivant — à définir, pas à exécuter

Avant tout entraînement, il faut établir si le noyau peut représenter et réutiliser une modification de procédure d'apprentissage, plutôt que seulement modifier ses poids pour une tâche.

La distinction minimale à tester ultérieurement devra opposer :
- un témoin où les poids du modèle sont entraînés avec une procédure fixe ;
- un candidat où une modification de procédure est produite à partir de l'expérience, puis conservée et réutilisée ;
- un contrôle où la même modification est fournie de l'extérieur ;
- un contrôle de simple réglage local, sans transfert.

Les ressources devront être appariées (données, mises à jour, paramètres auxiliaires, mémoire, calcul), et le test décisif devra porter sur des tâches nouvelles non utilisées pour construire la modification, avec mesure de non-régression sur les compétences antérieures. Cette formulation n'est pas encore un protocole préenregistré et aucun entraînement n'est autorisé par ce document.

## 8. Limites et statut

- Inspection statique du fichier source à 649 paramètres : **EFFECTUÉE**.
- Vérification arithmétique du compte de paramètres à partir des dimensions du code : **CALCUL EXACT** (649).
- Réexécution des expériences historiques : **NON EFFECTUÉE**.
- Audit exhaustif de tous les checkpoints, dépôts privés, rapports SELF-TEACH et données brutes : **NON EFFECTUÉ**.
- Démonstration qu'une autre architecture serait supérieure : **INDÉTERMINÉ**.
- Démonstration d'un apprentissage autonome du mécanisme d'apprentissage : **NON ÉTABLIE**.
- Nouvel entraînement / modification de poids / changement de `main` : **NON EFFECTUÉ**.

**Verdict :** l'architecture à 649 paramètres n'est pas réfutée comme banc d'essai ; elle est insuffisante comme preuve ou incarnation complète de l'objectif Omega. Le principal décalage n'est pas la taille du réseau, mais le fait que la règle d'apprentissage reste extérieure au noyau. La prochaine étape doit être une comparaison de mécanismes, pas une nouvelle campagne de réglage de poids.

## Sources internes consultées

- `omega_core_experimental/omega_core.py`, dépôt privé `Abrasax63/Omega-`, commit `b41ff44d84df90accb43d2078b385da53aeaac5c`.
- `Omega_RECONSTITUTION_STATUS_2026-12-07.json` et `Omega_RECOVERY_MANIFEST_2026-12-07.json`.
- Rapport ELASTICITY-08, `README(20261207-072048).md`.
- `Omega_AUDIT_13_OPERATIONS_2026-12-07.json`.
- `Omega_AUDIT_NON_DUPLICATION_2026-12-07.json`.
- `Omega_Apprentissage_autonome_reconstruction.md`.
- `README(20261201-210327).md` (BOUSSOLE-01/02).
- Synthèse indépendante de recherche Omega du 19 novembre 2026.
- Synthèse SELF-TEACH-04/05 présente dans le dossier de continuité ; les rapports primaires complets n'ont pas été réouverts dans cet audit.

Les sources privées ne sont pas toutes accessibles aux lecteurs du dépôt public ; les liens et identifiants de provenance doivent être complétés avant toute publication externe définitive.
