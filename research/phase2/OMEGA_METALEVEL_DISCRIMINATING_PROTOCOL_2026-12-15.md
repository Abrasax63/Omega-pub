# Omega — protocole discriminant de fermeture méta-niveau
**Date : 15 décembre 2026**  
**Statut : proposition de protocole pré-enregistrable ; non exécuté, non implémenté, non autorisé pour entraînement.**

## 1. Objet et question de décision

Ce protocole doit déterminer si un noyau peut acquérir en ligne une amélioration de sa propre procédure d'apprentissage, la conserver et la réutiliser sur des tâches nouvelles, et distinguer trois fermetures possibles du méta-niveau :

- **F1 — contrôleur de modification fixe :** un mécanisme initial fixe peut modifier la règle d'apprentissage du noyau ; le mécanisme qui produit cette modification n'apprend pas lui-même.
- **F2 — modification récursive :** le système peut modifier durablement des paramètres qui gouvernent aussi sa propre production de modifications.
- **F3 — méta-optimisation externe :** un optimiseur extérieur apprend la règle ou le contrôleur. Contrôle fort de méta-apprentissage, mais pas preuve d'autonomie intrinsèque.

La question n'est pas de savoir si un réseau peut choisir un taux d'apprentissage ou améliorer une tâche. Elle est de savoir si une modification acquise par le système change causalement sa capacité à apprendre ensuite.

**Décision à prendre :** F1 suffit-il à produire un gain transférable et durable ? Si oui, la récursion F2 apporte-t-elle un gain additionnel net, ou seulement plus de degrés de liberté et de dérive ?

## 2. Hypothèses concurrentes et prédictions réfutables

- **H1 — adaptation de procédure transférable :** F1 apprend une modification utile qui persiste et améliore l'apprentissage de tâches inédites. Prédiction : C-F1 dépasse les contrôles fixes et placebo à ressources appariées ; l'ablation supprime le gain et la restauration le rétablit.
- **H2 — méta-apprentissage externe suffisant :** F3 explique le gain ; F1 n'apporte pas de bénéfice supplémentaire à coût égal. Prédiction : F3 égale ou dépasse F1, tandis que F1 rejoint A ou le placebo.
- **H3 — sélection ou réglage local :** le gain provient du choix entre règles préexistantes, d'un réglage local, d'un accès aux tâches de test ou d'un budget supérieur. Prédiction : placebo/permutation ou contrôle de fuite reproduit le gain, ou le gain disparaît sur familles réellement inédites.
- **H4 — récursion instable :** F2 modifie le mécanisme de modification, mais augmente la dérive, l'oubli ou le coût sans gain de transfert robuste. Prédiction : F2 est plus variable, perd des compétences antérieures ou échoue à la restauration exacte.
- **H5 — modification fonctionnelle utile mais non nécessairement récursive :** F1 fonctionne ; F2 n'améliore pas significativement la robustesse ou l'efficacité. Dans ce cas, la récursion n'est pas justifiée.

Ces hypothèses ne présument pas que F1 ou F2 est réalisable dans le noyau actuel.

## 3. Unité expérimentale : apprendre à apprendre, pas apprendre la réponse

Construire un environnement synthétique minimal avec plusieurs familles de tâches. Les tâches doivent partager une structure de difficulté d'apprentissage (par exemple, une famille de transformations ou de règles de mise à jour utiles), mais les réponses des tâches sources ne doivent pas être directement réutilisables comme réponses aux tâches cibles.

Séparer strictement :
1. **tâches de développement** : servent à vérifier le fonctionnement du banc et à régler les hyperparamètres ; elles ne comptent jamais comme preuve ;
2. **tâches sources** : expériences qui peuvent provoquer la modification du mécanisme ;
3. **tâches de transfert inédites** : familles, graines et instances jamais présentées pendant le développement ni la production de la modification ;
4. **tâches de rétention** : compétences acquises avant la modification, réévaluées après transfert.

Le générateur doit permettre un split par famille structurelle, et pas seulement un split aléatoire d'exemples. Les identifiants de familles et graines de transfert sont scellés avant l'entraînement. Aucun holdout déjà consommé dans Omega ne peut être réutilisé comme test décisif.

**Test de validité préalable :** un modèle qui reçoit les réponses des tâches sources, mais dont la règle d'apprentissage reste fixe, ne doit pas obtenir le même gain de transfert que le mécanisme testé. Si c'est le cas, l'environnement mesure une connaissance de tâche ou une fuite, pas une amélioration de la manière d'apprendre.

## 4. Bras expérimentaux

Tous les bras utilisent le même noyau de tâche et la même interface d'observation. Les différences portent uniquement sur l'origine et la persistance de la modification.

| Bras | Mécanisme | Rôle |
|---|---|---|
| A | Règle fixe, aucune adaptation méta en ligne | Baseline minimale |
| B | Optimiseur/règle méta-appris hors ligne sur tâches de développement | Contrôle fort F3 |
| C | F1 : mécanisme de modification fixe, modification de règle produite en ligne par le noyau | Test de méta-adaptation endogène |
| D | F2 : le système peut aussi modifier le mécanisme qui produit les modifications | Test récursif |
| E | Placebo apparié : mêmes dimensions et budgets, modification permutée, décalée ou non pertinente | Contrôle de spécificité |
| F | Oracle externe fournissant la modification optimale sur chaque tâche | Borne diagnostique, jamais comptée comme autonomie |

Le bras B doit être un contrôle sérieux : une implémentation documentée d'optimiseur appris ou de règle de plasticité apprise, et non une baseline artificiellement faible. Les méthodes publiées de méta-optimisation et de plasticité apprise montrent que ces contrôles sont indispensables (voir références en §11).

Le bras E doit être décliné en deux contrôles distincts :
- **E1 permutation** des modifications entre graines/familles, sans accès à l'étiquette de transfert ;
- **E2 modification nulle ou aléatoire** de même norme et même coût, pour contrôler le simple effet d'une perturbation.

## 5. Appariement des ressources et provenance

Pour chaque bras, enregistrer et publier :
- paramètres entraînables du noyau, du contrôleur et du méta-mécanisme ;
- taille de l'état persistant et de l'état transitoire ;
- nombre exact d'exemples, d'updates, de passes et d'appels de fonction ;
- FLOPs ou proxy de calcul clairement défini, temps CPU/GPU, mémoire de pointe ;
- nombre d'essais de recherche d'hyperparamètres et coût total de cette recherche ;
- graines, ordre des tâches, versions du code, environnement, checkpoints et données.

Deux lectures doivent être rapportées :
1. **budget total apparié** : contrôleur, état, recherche et calcul inclus ;
2. **courbe coût-performance** : gain en fonction du coût total, sans cacher un surcoût sous le seul nombre de paramètres du noyau.

Si l'appariement exact est impossible, le résultat ne peut être qualifié de victoire ; il est rapporté comme comparaison à budget différent. L'oracle F est explicitement hors compétition.

Les poids initiaux, le générateur, les splits et le code doivent être identifiés par hash. Les checkpoints doivent être enregistrés avant la modification, après la modification, après ablation et après restauration.

## 6. Déroulement en phases

### Phase 0 — validation du banc (développement seulement)
- vérifier que A apprend les tâches sources ;
- vérifier que les familles de transfert sont effectivement distinctes ;
- mesurer les fuites possibles entre tâche source et tâche cible ;
- vérifier que B fonctionne comme contrôle méta-appris ;
- calibrer les métriques et la variance entre graines.

Aucun résultat de cette phase ne compte comme preuve d'Omega.

### Phase 1 — acquisition de modification
- entraîner chaque bras sur le même flux source et le même budget ;
- pour C et D, enregistrer la modification acquise à intervalles prédéfinis ;
- ne pas permettre d'accès aux tâches de transfert, à leurs réponses, ni à leurs scores ;
- figer la modification à la fin de la phase.

Le système doit produire une modification identifiable : delta de paramètres de règle, opérateur, ou état fonctionnel qui change la transformation des observations/erreurs en mises à jour. Une simple hausse de performance sans objet de modification traçable ne suffit pas.

### Phase 2 — persistance et transfert
- retirer l'accès aux tâches sources ;
- conserver le noyau et la modification acquise ;
- présenter les familles de transfert inédites avec le même budget d'adaptation à tous les bras ;
- mesurer vitesse d'apprentissage, performance finale, robustesse et rétention.

Aucun réglage de la modification à partir du score de transfert n'est autorisé.

### Phase 3 — intervention causale
Sur les mêmes checkpoints C et D :
1. évaluer avec la modification acquise intacte ;
2. ablater uniquement cette modification, sans réinitialiser les poids de tâche ni le reste de l'état ;
3. réévaluer sur les mêmes tâches de transfert avec graines appariées ;
4. restaurer exactement le delta acquis depuis son hash ;
5. réévaluer une troisième fois.

L'ablation doit être localisée et ne doit pas détruire arbitrairement l'état de tâche. Si le mécanisme ne permet pas de séparer la modification acquise du reste de l'état, le test causal est **non identifiable** et le résultat reste indéterminé.

### Phase 4 — stabilité et interférence
- ajouter une seconde séquence source différente ;
- mesurer si la nouvelle modification conserve la précédente capacité de transfert ;
- tester la rétention des tâches antérieures ;
- suivre la dérive du mécanisme et la perte de plasticité.

Cette phase ne doit être engagée que si les phases précédentes passent les critères de validité.

## 7. Mesures primaires et secondaires

### Primaires
1. **Gain d'efficacité d'apprentissage** : aire sous la courbe performance/updates sur les tâches de transfert, comparée à A et B.
2. **Transfert structurel** : performance sur familles jamais vues, pas uniquement nouvelles graines d'une famille connue.
3. **Effet causal** : différence intact – ablation, puis restauration du gain après remise du delta exact.
4. **Non-régression** : changement de performance sur les compétences antérieures.
5. **Coût total** : calcul, état, paramètres, données et recherche inclus.

### Secondaires
- variance entre graines ;
- vitesse de convergence ;
- robustesse aux changements d'ordre et de distribution ;
- stabilité de la modification dans le temps ;
- diversité et réutilisabilité des modifications acquises.

Ne pas agréger ces mesures dans un score composite arbitraire avant d'avoir défini les seuils et priorités.

## 8. Critères de décision à pré-enregistrer

Les seuils numériques doivent être fixés après la phase 0, sur les tâches de développement uniquement, avant de révéler le moindre résultat des tâches de transfert. Ils doivent être publiés avec les scripts et hashes.

**Succès F1 provisoire (C) :**
- dépasse A et B sur le critère primaire de transfert à budget total apparié ;
- le gain apparaît sur plusieurs familles inédites et plusieurs graines ;
- l'ablation réduit le gain au niveau du contrôle fixe/placebo ;
- la restauration du delta rétablit le gain dans la marge de variabilité préétablie ;
- aucune dégradation de rétention au-delà de la marge de non-infériorité fixée ;
- aucun accès ou réglage à partir des tâches de transfert.

**Succès spécifique F2 (D) :**
- satisfait tous les critères de F1 ;
- apporte un bénéfice additionnel reproductible par rapport à C ;
- ce bénéfice n'est pas expliqué par plus de calcul, d'état, de paramètres ou de recherche ;
- ne présente pas de hausse inacceptable de dérive ou de perte de compétences.

**Réfutation de la nécessité de F2 :** C réussit et D ne donne pas de gain additionnel net. La récursion est alors écartée, même si elle est techniquement possible.

**Réfutation de l'hypothèse forte d'auto-amélioration :**
- aucun gain de transfert de C/D par rapport à A/B ;
- placebo équivalent ;
- effet non causal à l'ablation/restauration ;
- gain limité aux tâches sources ou à leurs variantes proches ;
- coût additionnel supérieur au bénéfice selon le critère pré-enregistré ;
- perte de compétences antérieures au-delà du seuil.

**Indéterminé :**
- variance trop élevée ;
- ablation non isolable ;
- provenance incomplète ;
- contrôle B non valide ;
- fuite entre sources et tâches de transfert ;
- budget non apparié.

Ne pas convertir un résultat indéterminé en succès partiel.

## 9. Limites et risques de conception

- **Circularité du signal de récompense :** si le système reçoit directement le score de transfert ou une récompense calculée à partir des tâches futures, le test est contaminé.
- **Fuite par le générateur :** des tâches de surface différentes peuvent partager une solution mémorisable. Le split par familles doit être validé.
- **Optimisation cachée :** un contrôleur fixe peut sélectionner une règle pré-écrite ; cela démontre sélection/adaptation dans un espace imposé, pas découverte libre d'une procédure.
- **Ablation destructive :** enlever tout l'état lent peut casser la mémoire de tâche ; seule la modification isolable doit être ablatée.
- **Effet de taille :** comparer un noyau 649 paramètres à un système doté d'un grand contrôleur sans comptabiliser ce dernier invalide la comparaison.
- **Régression méta-niveau :** F2 peut reporter le problème à un niveau supérieur. Ce protocole ne prétend pas résoudre une régression infinie ; il teste une fermeture récursive explicitement bornée.
- **Surajustement au benchmark :** les familles de transfert doivent rester cachées et être générées après gel des protocoles.

## 10. Compatibilité avec l'état d'Omega et décision d'exécution

Le noyau Omega inspecté à 649 paramètres utilise une procédure d'optimisation externe (Adam ou mise à jour de type Jacobien/Gauss–Newton) ; il ne possède pas, dans le code examiné, de mécanisme démontré permettant d'isoler, conserver et ablater une règle d'apprentissage acquise en ligne.

En conséquence :
- ce protocole **ne peut pas être exécuté honnêtement sur le noyau actuel sans instrumentation et modification architecturale** ;
- il ne faut pas simuler F1/F2 en ajoutant simplement un contrôleur externe et présenter cela comme une capacité existante ;
- la baseline 649 paramètres doit rester gelée et être évaluée comme A ;
- B doit être implémenté comme contrôle de recherche distinct ;
- C et D exigent une architecture expérimentale séparée, versionnée, avec mécanisme explicite de modification et d'isolation du delta ;
- aucun code, poids ou checkpoint Omega ne doit être modifié dans le cadre de ce document.

**Décision : protocole à discuter et à valider avant implémentation.** Il ne constitue pas une autorisation d'entraînement.

## 11. Références utiles au protocole

1. Andrychowicz et al. (2016), *Learning to learn by gradient descent by gradient descent*, NeurIPS. https://proceedings.neurips.cc/paper/2016/hash/fb87582825f9d28a8d42c5e5e5e8b23d-Abstract.html
2. Miconi, Clune & Stanley (2018), *Differentiable plasticity: training plastic neural networks with backpropagation*, ICML. https://proceedings.mlr.press/v80/miconi18a.html
3. Irie et al. (2022), *A Modern Self-Referential Weight Matrix That Learns to Modify Itself*, PMLR. https://proceedings.mlr.press/v162/irie22b/irie22b.pdf
4. Kirsch & Schmidhuber (2022), *Self-Referential Meta Learning*. https://openreview.net/pdf?id=WAcLlCixQP7
5. Dohare et al. (2024), *Loss of plasticity in deep continual learning*, Nature. https://www.nature.com/articles/s41586-024-07711-7
6. Vettoruzzo et al. (2025), *Learning to learn without forgetting using attention*, PMLR 274. https://proceedings.mlr.press/v274/vettoruzzo25a.html
7. *Brain-inspired learning in artificial neural networks: A review* (2024), Applied Physics Reviews. https://pubs.aip.org/aip/aml/article/2/2/021501/3291446/Brain-inspired-learning-in-artificial-neural

Les références justifient les contrôles de méta-apprentissage, de plasticité et de stabilité. Elles ne valident pas ce protocole, qui reste une proposition conçue pour Omega.

## 12. Verdict RAVI-2

- **REFORMULATION :** la cible est désormais exprimée comme une modification acquise de la transformation qui gouverne les mises à jour futures, avec transfert et intervention causale.
- **LITTÉRATURE :** les familles de contrôle F3 et les antériorités de plasticité/auto-référence existent.
- **CONJECTURÉ :** F1 pourrait être un premier niveau testable ; F2 pourrait apporter une amélioration additionnelle.
- **INDÉTERMINÉ :** faisabilité technique dans une architecture Omega et existence d'un gain causal.
- **NON EFFECTUÉ :** aucune implémentation, aucun entraînement, aucune simulation, aucune mesure.
- **Décision :** ne pas exécuter avant validation des tâches, seuils, contrôle B et stratégie d'ablation.