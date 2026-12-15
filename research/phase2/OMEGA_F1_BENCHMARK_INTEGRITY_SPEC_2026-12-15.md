# Omega — spécification du banc F1 et des tests d'intégrité
**Date : 15 décembre 2026**  
**Statut : conception expérimentale ; aucun code exécuté, aucun entraînement, aucun poids modifié, aucun jeu de transfert consommé.**

## 1. Objet et frontière de preuve

Ce document transforme l'architecture F1 minimale en protocole de banc vérifiable. La question n'est pas de savoir si un optimiseur réglé extérieurement améliore une tâche. Elle est de savoir si un état interne lent, modifié au fil de l'expérience par un mécanisme fixe, encode une règle de mise à jour réutilisable et apporte un gain causal sur des tâches inédites.

La preuve recherchée est volontairement limitée :
- **F1** : le mécanisme de mise à jour de la règle est fixe pendant l'expérience ; son état lent `φ` évolue en ligne et persiste.
- **Pas F2** : les paramètres du mécanisme `ω` ne sont pas eux-mêmes appris ou modifiés.
- **Pas de découverte libre d'algorithme** : la famille d'opérateurs `U` est définie avant l'expérience.
- **Pas de preuve d'intelligence générale** : un succès établirait une adaptation de règle bornée dans ce banc, pas l'objectif complet d'Omega.

Le noyau 649 paramètres reste une baseline séparée. Le banc F1 doit être une architecture expérimentale distincte et versionnée.

## 2. Unité expérimentale et tâche

### 2.1 Épisode d'apprentissage

Une tâche est un problème de régression en ligne synthétique, construit à partir d'une fonction cible et d'un régime de données. Le modèle reçoit des exemples successifs, produit une prédiction, observe l'erreur autorisée, puis met à jour son état rapide `θ`.

Les tâches varient selon des facteurs générés et enregistrés :
- conditionnement de la matrice de caractéristiques ;
- niveau de bruit d'observation ;
- fréquence de changement de régime de la cible ;
- corrélation temporelle des exemples ;
- présence ou absence d'une perturbation/interférence contrôlée.

Les distributions de ces facteurs et les graines sont fixées avant le lancement. Les identifiants d'épisode, noms de familles, graines, paramètres du générateur et étiquettes de split ne sont jamais fournis au mécanisme F1.

### 2.2 Pourquoi cette famille

Ce banc permet d'observer un compromis réel entre vitesse d'adaptation, stabilité sous bruit et réaction à un changement de régime. Une règle de mise à jour fixe peut être correcte dans un régime et médiocre dans un autre. Une politique de mise à jour qui exploite des signaux locaux peut, en principe, apprendre à moduler un petit ensemble d'opérateurs.

Ce choix est un instrument minimal, pas une affirmation que la régression synthétique représente toutes les compétences visées par Omega. Il faudra ultérieurement un transfert vers une famille computationnelle distincte si F1 réussit.

### 2.3 Critère primaire

Le critère primaire est la perte cumulée normalisée sur une fenêtre de transfert, calculée sur les prédictions faites **avant** chaque mise à jour (prequential loss). Les critères secondaires sont :
- perte finale et vitesse d'adaptation après changement de régime ;
- variance entre graines ;
- stabilité des mises à jour et fréquence de saturation/clipping ;
- rétention d'une tâche source réévaluée sans réentraînement ;
- coût complet : paramètres, état, opérations, exemples, mises à jour, mémoire et temps.

Aucun seuil numérique de succès n'est fixé ici : il doit être déterminé sur le seul split de développement, puis gelé avant l'ouverture du transfert.

## 3. Séparation des données et anti-fuite

Créer trois ensembles générés par des espaces de graines et des plages de paramètres disjoints :

1. **Source/adaptation** : seul ensemble sur lequel `φ` peut évoluer.
2. **Développement** : utilisé pour choisir les hyperparamètres, les seuils et vérifier le fonctionnement du banc. Il ne contribue pas à l'état final `φ*`.
3. **Transfert verrouillé** : familles de régimes et graines gardées hors de la conception, du réglage et de toute décision adaptative.

Le transfert doit inclure :
- des combinaisons inédites de facteurs déjà rencontrés séparément ;
- des transformations de représentation (permutation/rotation déterministe des coordonnées, avec transformation cohérente de la cible) ;
- au moins une famille dont la distribution conjointe diffère des tâches source, sans changer la définition de l'objectif.

Le mécanisme ne reçoit jamais :
- l'identifiant de tâche ou de split ;
- les paramètres du générateur ;
- les performances de transfert ;
- une récompense calculée à partir du transfert ;
- le nom de la condition expérimentale.

Les générateurs et les splits doivent être testés par un audit indépendant de recouvrement. Si une tâche de transfert peut être identifiée à partir d'un identifiant, d'un ordre fixe ou d'une métadonnée, le banc est invalide. Les graines de transfert sont conservées hors des fichiers accessibles au processus d'adaptation jusqu'au gel des artefacts.

## 4. Signaux autorisés et état F1

À chaque pas, les seuls signaux accessibles à `Gω` sont des statistiques locales définies avant le test, par exemple :
- gradient courant normalisé ;
- norme du gradient ;
- produit scalaire/cosinus avec le gradient précédent ;
- variation locale de perte observée ;
- indicateur borné de saturation de la mise à jour.

Les signaux doivent être calculés à partir des données déjà observées. Ils ne peuvent contenir ni cible future, ni score agrégé d'évaluation, ni identifiant de régime.

Décomposition :
- `θ` : état rapide portant les paramètres de la compétence/tâche ;
- `φ` : petit état lent persistant portant les coefficients de la règle de mise à jour ;
- `ω` : paramètres gelés de `Gω`, sans mise à jour pendant F1.

Le domaine de `φ` est borné et sa dimension est annoncée avant entraînement. Les coefficients contrôlent uniquement une famille restreinte d'opérateurs préenregistrés (par exemple amplitude, inertie locale et clipping). Aucun code généré, accès à un catalogue d'optimiseurs, branchement sur un identifiant de tâche ou recherche hyperparamétrique en ligne n'est permis.

Point de vigilance : si `Gω` est entièrement une règle écrite à la main qui choisit directement le bon réglage à partir d'un signal explicitement révélateur du régime, l'expérience ne démontre pas une acquisition de règle. Le protocole doit donc inclure des tâches où les signaux locaux sont ambigus au pas isolé et où leur historique apporte l'information utile. Cette propriété doit être vérifiée par analyse du générateur avant l'expérience.

## 5. Bras de comparaison

Tous les bras utilisent les mêmes initialisations de `θ`, mêmes séquences de données, mêmes graines appariées, mêmes budgets de mises à jour et mêmes évaluations.

- **A — règle fixe** : règle de mise à jour gelée, sans état lent adaptatif.
- **C — F1 candidat** : `Gω` fixe ; `φ` évolue uniquement pendant la phase source puis est gelé avant transfert.
- **E — placebo** : même dimension et même budget d'évolution de `φ`, mais signaux temporels permutés ou décorrélés selon une procédure préenregistrée. Il conserve les coûts et la capacité d'état sans conserver l'information causale utile.
- **B — contrôle méta-optimiseur externe** : contrôle de performance, mais explicitement classé F3 ; son coût complet est comptabilisé.
- **F — oracle diagnostique** : connaît le régime générateur. Il donne une borne diagnostique, jamais une comparaison de capacité autonome.

Le contrôle E doit être conçu pour ne pas devenir une condition plus difficile artificiellement : permutation, conservation des distributions marginales et appariement du nombre de mises à jour doivent être vérifiés. Si cela échoue, E ne permet aucune conclusion causale.

## 6. Déroulement en phases — sans exécution à ce stade

### Phase 0 — tests logiciels et d'intégrité, sans apprentissage
- construire les générateurs et les tests de split ;
- vérifier l'absence de métadonnées interdites dans les entrées de `Gω` ;
- vérifier que `ω` est immuable ;
- vérifier les bornes et dimensions de `φ` ;
- vérifier la séparation mémoire entre `θ` et `φ` ;
- vérifier le gel de `φ*` au passage source → transfert ;
- vérifier que l'évaluateur calcule la perte prequential sans transmettre son résultat au mécanisme ;
- tester sauvegarde/rechargement exacts et empreintes des états.

### Phase 1 — validation du banc sur développement
Vérifier que les tâches distinguent effectivement les règles fixes et que le critère primaire est sensible. Ajuster uniquement sur développement. Si aucune règle fixe ne présente de compromis mesurable, revoir le générateur avant d'entraîner F1.

### Phase 2 — acquisition source
Exécuter A, C et E sur les mêmes séquences source. B et F ne sont ajoutés qu'après validation de leur implémentation et de leur budget. Enregistrer chaque transition d'état et toutes les ressources.

### Phase 3 — gel et transfert
Geler `θ`, `φ*`, `ω`, le code, les hyperparamètres et les seuils. Évaluer le transfert sans mise à jour de `φ`, sans feedback et sans accès de l'entraîneur aux scores avant la fin de toutes les évaluations.

### Phase 4 — intervention causale
Sur une copie exacte du checkpoint de C :
1. évaluer avec `φ*` ;
2. remplacer uniquement `φ*` par son état initial `φ₀` ;
3. réévaluer avec les mêmes `θ`, `ω`, données, ordre et graines ;
4. restaurer bit-à-bit `φ*` ;
5. réévaluer une troisième fois.

L'effet attribuable à `φ` doit disparaître à l'ablation et revenir à la restauration, dans la marge de variabilité préenregistrée. Si d'autres états changent, l'intervention est invalide.

## 7. Tests d'intégrité obligatoires

| ID | Test | Condition de réussite |
|---|---|---|
| INT-01 | Immutabilité de `ω` | empreinte identique à chaque étape |
| INT-02 | Isolation `θ/φ` | écriture de `φ` ne modifie aucun octet de `θ` |
| INT-03 | Bornes de `φ` | aucun état hors du domaine préenregistré |
| INT-04 | Entrées autorisées | schéma strict ; aucune métadonnée interdite |
| INT-05 | Séparation des splits | graines/plages disjointes, recouvrement nul selon audit |
| INT-06 | Gel pré-transfert | empreintes de `θ`, `φ`, `ω` et code constantes durant transfert |
| INT-07 | Évaluateur non connecté | aucune voie de retour des scores vers F1 |
| INT-08 | Checkpoint exact | sauvegarde/rechargement bit-à-bit de tous les états |
| INT-09 | Ablation/restauration | seul `φ` varie ; restauration identique |
| INT-10 | Budget complet | tous les coûts et états auxiliaires comptabilisés |
| INT-11 | Déterminisme de replay | même checkpoint + même flux = mêmes transitions, à tolérance numérique préétablie |
| INT-12 | Placebo apparié | distributions marginales et budget préservés |

Tout échec sur INT-01 à INT-09 bloque l'entraînement. Un échec INT-10 ou INT-12 bloque l'interprétation comparative. Les tolérances numériques doivent être définies en fonction du backend avant les tests.

## 8. Analyse adversariale et critères de verdict

### Succès F1
F1 ne peut être retenu que si :
- C dépasse A et E sur le critère primaire, sur plusieurs familles de transfert et plusieurs graines ;
- le gain se maintient après transformations de représentation ;
- l'intervention sur `φ` supprime le gain et sa restauration le rétablit ;
- la rétention source respecte la marge de non-infériorité ;
- le coût total ne rend pas le bénéfice nul selon le critère préenregistré ;
- aucun signal interdit ni feedback de transfert n'a été utilisé.

B est un contrôle de performance et de coût, pas une condition nécessaire pour prouver que C apprend quelque chose ; il est néanmoins utile pour situer le gain face à une méta-optimisation extérieure.

### Réfutation ou échec
- C ≈ E : pas d'évidence que l'information temporelle utile pilote l'adaptation.
- C ≈ A : pas de bénéfice de transfert détectable.
- Gain limité aux sources ou variantes proches : généralisation non établie.
- Ablation sans effet : `φ` n'est pas causalement responsable du gain.
- Restauration sans récupération : causalité non confirmée.
- Gain accompagné d'une perte source hors marge : compromis non acceptable.
- Coût supérieur au bénéfice : mécanisme non efficient dans ce cadre.

### Indéterminé
Fuite possible, splits contaminés, checkpoint non exact, budget non apparié, variance excessive, contrôle placebo mal calibré ou impossibilité d'isoler `φ`.

Ne pas reformuler un résultat indéterminé en succès partiel.

## 9. Conditions de passage à l'implémentation

L'implémentation ne commence qu'après :
1. revue et validation du générateur et des splits ;
2. fixation des dimensions et bornes de `φ` ;
3. définition opérationnelle des signaux autorisés ;
4. définition du contrôle placebo ;
5. pré-enregistrement des métriques et marges ;
6. approbation explicite de l'utilisateur pour coder puis, séparément, pour entraîner et ouvrir le transfert.

Les tests de Phase 0 peuvent être développés sans entraînement, mais ils ne doivent pas modifier le noyau 649 paramètres ni les poids d'Omega. Toute expérience d'apprentissage nécessite une autorisation distincte.

## 10. Limites et verdict RAVI-2

- **REFORMULATION :** banc de test centré sur une règle de mise à jour acquise, persistante et causalement réutilisée.
- **CONJECTURÉ :** un état lent `φ` peut encoder une adaptation utile au-delà d'une règle fixe.
- **IMPLÉMENTÉ :** générateur synthétique déterministe, splits source/développement/transfert à intervalles de graines et familles nommées disjoints, accès séquentiel au seul vecteur courant, rotation orthogonale sur une famille de transfert, contrôles d'empreintes et checkpoint.
- **TESTÉ LOCALEMENT :** 11 tests unitaires réussis ; 8 contrôles d'intégrité exercés réussis, 0 échec. Les tests incluent la conservation de la prédiction sous rotation et la détection d'une modification imbriquée d'état.
- **NON TESTABLE À CE STADE :** INT-06 (gel pré-transfert), INT-07 (absence de retour évaluateur→F1), INT-09 (ablation/restauration) et INT-10 (budget complet), car aucun runner F1 ni évaluateur connecté n'existe.
- **NON EFFECTUÉ :** aucun entraînement, aucune mise à jour de poids, aucune évaluation de transfert, aucune mesure de capacité F1.
- **INDÉTERMINÉ :** le générateur permettra-t-il de distinguer acquisition réelle, mémorisation de régime et simple réglage local.
- **Décision :** Phase 0 logicielle implémentée et testée localement ; la phase d'apprentissage reste bloquée. Aucun entraînement n'est autorisé par ce document.

La preuve F1 restera locale au banc tant qu'elle n'aura pas été reproduite sur une famille computationnelle indépendante.