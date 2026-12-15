# Omega — audit contradictoire de la cible méta-apprentissage
**Date : 15 décembre 2026**  
**Statut : audit documentaire / conception ; aucune implémentation, aucun entraînement, aucun résultat expérimental nouveau.**

## 1. Verdict exécutif

La proposition précédente — un état rapide pour apprendre une tâche et un état lent qui modifie la manière d'apprendre — est une bonne décomposition fonctionnelle, mais **elle n'est pas une architecture nouvelle en soi**.

Elle recoupe plusieurs familles déjà publiées :
- les *learned optimizers* qui apprennent une règle de mise à jour ;
- la plasticité différentiable et les règles synaptiques apprises ;
- les réseaux à états multiples et règles de mise à jour méta-apprises ;
- les architectures auto-référentielles qui modifient leurs propres poids ou leur propre procédure.

La conséquence est importante : Omega ne doit pas revendiquer comme nouveauté « deux dynamiques », « apprendre une règle d'apprentissage » ou « modifier ses poids en cours d'exécution ». Ces idées ont des antériorités substantielles.

Le verrou pertinent pour Omega est plus exigeant et plus précis : **un noyau qui, au cours d'une expérience continue et sans méta-optimiseur qui lui dicte la modification, acquiert une amélioration identifiable de sa propre dynamique d'apprentissage, la conserve, puis la réutilise sur une distribution de tâches réellement nouvelle, tout en maîtrisant l'oubli et le coût total.** Les sources consultées ne suffisent pas à établir que ce problème est résolu en général ; elles interdisent toutefois de le présenter comme un territoire vierge.

Décision : conserver la double dynamique comme schéma de travail, mais retirer toute prétention de nouveauté architecturale. Ne pas coder ni entraîner avant d'avoir défini un protocole qui sépare nettement l'adaptation en ligne, la méta-optimisation hors ligne et l'auto-modification récursive.

## 2. Antériorités qui changent l'évaluation

### 2.1 Optimiseurs appris : la règle de mise à jour est déjà un objet apprenable

Andrychowicz et al. (NeurIPS 2016) montrent qu'un optimiseur peut être représenté par un réseau récurrent appris, entraîné conjointement avec le système qu'il optimise. Ils rapportent une généralisation à de nouvelles tâches de structure similaire. Cela couvre déjà l'idée générale d'apprendre une procédure de mise à jour plutôt que de fixer Adam/SGD.

Maheswaranathan et al. (2020) analysent les mécanismes internes d'optimiseurs appris et y retrouvent notamment momentum, clipping, calendriers de taux d'apprentissage et adaptation du taux. Cela rappelle qu'un comportement apparemment nouveau peut être une recombinaison de mécanismes connus ; il faut donc analyser le mécanisme, pas seulement constater un gain.

**Conséquence Omega :** un contrôleur neuronal qui ajuste les gradients, les taux ou les opérateurs de mise à jour n'est pas en soi une nouveauté. La comparaison à un optimiseur appris est obligatoire.

### 2.2 Plasticité différentiable : des règles locales apprises existent déjà

Miconi, Clune et Stanley (ICML 2018) apprennent par rétropropagation des coefficients de plasticité et des connexions à dynamique hebbienne. Le réseau conserve ensuite une capacité d'adaptation à de nouvelles expériences. Le mécanisme de plasticité est lui-même paramétré et optimisé pendant une phase d'entraînement.

**Conséquence Omega :** un état lent qui encode des coefficients de plasticité, ou une règle locale modulant les poids rapides, risque de n'être qu'une variante de plasticité apprise. Il faut démontrer ce qui est appris pendant la vie du système, et non uniquement ce qui a été optimisé avant son déploiement.

### 2.3 Règles d'apprentissage distribuées dans la dynamique neuronale

Sandler et al. (ICML 2021), avec *Meta-Learning Bidirectional Update Rules*, proposent des neurones et synapses à états multiples dont les mises à jour sont paramétrées par un « genome » de faible dimension appris au méta-niveau. Leur cadre n'exige pas de gradients explicitement reçus par les neurones et rapporte des résultats sur des tâches nouvelles.

Kirsch et Schmidhuber (atelier NeurIPS 2020) décrivent *Variable Shared Meta-Learning* : partage de paramètres et parcimonie permettent à une dynamique récurrente d'exprimer des algorithmes d'apprentissage, y compris des variantes de rétropropagation et des règles apprises.

**Conséquence Omega :** déplacer la règle d'apprentissage « à l'intérieur » du réseau ne suffit pas. Des règles internes, distribuées et méta-apprises ont déjà été étudiées. La question décisive devient : comment le système modifie-t-il cette règle à partir de son expérience propre, et comment prouver que cette modification se transfère ?

### 2.4 Auto-référence et auto-modification récursive

Irie et al. (ICML 2022) présentent une matrice de poids auto-référentielle (SRWM) capable de modifier ses propres poids en fonctionnement au moyen de mises à jour par produits extérieurs et règle delta. L'article évalue cette famille en few-shot supervisé et en apprentissage par renforcement multi-tâches.

Kirsch et Schmidhuber, *Self-Referential Meta Learning* (2022), étudient des systèmes qui se modifient sans méta-optimisation explicite, et insistent notamment sur le rôle du partage de paramètres pour réutiliser une fonctionnalité. Il s'agit d'une antériorité particulièrement proche de l'ambition d'auto-amélioration récursive.

**Conséquence Omega :** « le réseau modifie ses propres poids » ou « le méta-apprenant peut lui-même être modifié » ne constitue pas un critère de nouveauté. Omega doit préciser son critère de réussite au-delà de l'auto-modification : amélioration durable de la manière d'apprendre, transférée à des tâches non vues et évaluée sous contrainte de non-régression et de ressources.

### 2.5 Continual learning : plasticité et oubli restent des problèmes ouverts

Dohare et al. (Nature 2024) montrent une perte de plasticité dans des réseaux profonds soumis à un apprentissage continu et rapportent que des méthodes injectant continuellement de la diversité, dont *continual backpropagation*, peuvent maintenir cette plasticité dans leurs cadres expérimentaux.

Vettoruzzo et al. (CoLLAs / PMLR 2025) proposent un optimiseur Transformer méta-appris pour réduire l'oubli dans l'apprentissage continu, avec évaluations sur SplitMNIST, RotatedMNIST et SplitCIFAR-100.

**Conséquence Omega :** la double dynamique ne résout pas automatiquement l'oubli. Un état lent peut stabiliser une règle, mais peut aussi devenir rigide, surajuster les tâches déjà vues ou dégrader la plasticité. Le maintien de la capacité à apprendre doit être mesuré séparément de la rétention des tâches.

## 3. Comparaison avec la proposition Omega

| Proposition Omega | Antériorité la plus proche | Ce qui ne serait pas suffisant |
|---|---|---|
| État rapide + état lent | plasticité différentiable ; réseaux à états multiples | Deux variables d'état ne prouvent aucun apprentissage de règle |
| Contrôleur de plasticité | learned optimizer ; règles méta-apprises | Ajuster un taux, un masque ou un opérateur connu |
| Modification interne de la règle | VS-ML ; SRWM ; self-referential meta-learning | Déplacer une règle fixe ou méta-apprise dans le réseau |
| Conservation de la modification | continual learning / plasticité | Garder des coefficients sans démontrer leur réutilisation fonctionnelle |
| Transfert à des tâches nouvelles | learned optimizers / méta-apprentissage | Tester seulement des tâches proches de la distribution d'entraînement |
| Ressources maîtrisées | problème transversal | Ne compter que les paramètres du noyau en omettant contrôleur, état, calcul et recherche |

La spécification actuelle décrit donc une **famille de mécanismes candidats**, pas encore une architecture suffisamment définie pour être codée sans ambiguïté.

## 4. Le point conceptuel à corriger : deux échelles ne prouvent pas deux apprentissages

La séparation rapide/lente est utile pour instrumenter le système, mais elle peut masquer trois situations très différentes :

1. **Adaptation rapide seulement :** l'état lent est fixe ; le système apprend des tâches avec une règle pré-entraînée.
2. **Méta-adaptation paramétrique :** l'état lent change, mais seulement dans une famille de paramètres ou d'opérateurs pré-définis. C'est déjà une forme de méta-apprentissage / plasticité apprise.
3. **Modification de la procédure d'apprentissage :** l'expérience conduit à une transformation durable de la manière dont le système produit ses mises à jour, et cette transformation modifie les apprentissages futurs.

Seule la troisième correspond au verrou fort retenu pour Omega. Même là, il faut éviter une définition circulaire : si un contrôleur codé à l'avance choisit entre cinq règles codées à l'avance, le système sélectionne une règle, mais ne démontre pas qu'il a appris à construire ou transformer son mécanisme.

Une règle peut être représentée par un état neuronal et rester malgré tout imposée par la conception initiale. « Endogène » doit donc désigner l'origine causale de la modification au cours de l'expérience, pas simplement l'emplacement mémoire où elle est stockée.

## 5. Le problème de régression méta-niveau

Toute architecture qui modifie sa règle d'apprentissage utilise elle-même un mécanisme qui produit cette modification. Si ce mécanisme doit également être appris, on peut répéter la question à un niveau supérieur.

Ce n'est pas une réfutation : une dynamique auto-référentielle peut fermer cette boucle par partage de paramètres, récursion ou règle locale. Mais la spécification Omega ne dit pas encore quelle fermeture est utilisée.

Il faut donc choisir explicitement une hypothèse de fermeture, et l'évaluer :
- **F1 — noyau de modification fixe :** un mécanisme initial stable modifie la règle rapide. C'est une première étape utile, mais pas une auto-amélioration sans limite.
- **F2 — modification récursive partagée :** le même mécanisme peut modifier les paramètres qui gouvernent ses propres modifications. Plus proche de l'auto-référence, mais risque de dérive et de perte de stabilité.
- **F3 — méta-optimisation externe :** une procédure hors du noyau apprend le contrôleur. Utile comme contrôle de référence, mais ne compte pas comme preuve d'autonomie intrinsèque au test décisif.

La première expérience ne doit pas mélanger F1 et F2. La comparaison avec F3 est nécessaire pour quantifier ce que l'endogénéité apporte réellement.

## 6. Reformulation plus rigoureuse de la cible

Remplacer la formulation architecturale « réseau à double dynamique » par une spécification comportementale :

> À partir d'une séquence d'expériences, le noyau doit produire une modification identifiable de la transformation qui gouverne ses mises à jour futures. Cette modification doit persister après la tâche source, améliorer l'apprentissage d'une famille de tâches tenue à l'écart, survivre à une intervention causale (ablation puis restauration), et ne pas être explicable par davantage de données, de calcul, de paramètres, d'état auxiliaire, un oracle ou une sélection externe.

Cette définition ne présuppose ni deux états, ni un contrôleur, ni un optimiseur neuronal. Elle permet de comparer honnêtement :
- une règle apprise externe ;
- une plasticité locale apprise ;
- une matrice auto-référentielle ;
- un contrôleur endogène ;
- une éventuelle architecture Omega différente.

Le mécanisme le plus simple qui satisfait le critère doit être préféré à une architecture plus complexe.

## 7. Protocole discriminant à définir ultérieurement — pas encore préenregistré

Avant tout code ou entraînement, fixer un environnement minimal où les tâches partagent une structure cachée de mise à jour, mais où les solutions de tâche ne se transfèrent pas directement. La modification utile doit concerner la façon d'apprendre, pas la réponse.

Comparer au minimum :

- **A — règle fixe :** noyau de référence, règle d'apprentissage inchangée.
- **B — méta-règle apprise hors ligne :** optimiseur appris / plasticité apprise, contrôle fort de la littérature.
- **C — règle modifiable en ligne :** le noyau produit et conserve une modification pendant l'expérience.
- **D — placebo apparié :** même nombre de mises à jour et même taille d'état, mais modification permutée ou non pertinente.
- **E — oracle externe :** modification optimale fournie de l'extérieur, borne diagnostique seulement.

Épreuve causale obligatoire pour C :
1. mesurer le comportement du noyau après acquisition de la modification ;
2. ablater uniquement la modification acquise, sans réinitialiser le reste ;
3. mesurer la disparition éventuelle du gain ;
4. restaurer exactement la modification et mesurer le retour du gain.

Critères primaires :
- gain d'efficacité d'apprentissage sur tâches nouvelles ;
- persistance après changement de tâche ;
- perte sur compétences antérieures ;
- coût total de calcul, mémoire/état, paramètres et mises à jour ;
- effet causal de l'ablation/restauration.

Critères d'arrêt :
- C ne dépasse pas A et B à budget apparié ;
- D reproduit le gain ;
- gain limité aux tâches proches ou déjà vues ;
- absence d'effet ablation/restauration ;
- perte ancienne au-delà du seuil ;
- provenance/checkpoints incomplets ;
- coût de la méta-dynamique omis.

Ce protocole est une proposition de travail, pas une expérience autorisée ni exécutée. Les familles de tâches et seuils doivent être choisis après audit des tâches et scripts déjà utilisés dans Omega, afin de ne pas réutiliser un holdout consommé.

## 8. Conséquences pour Omega et décision

1. **Conserver le noyau 649 paramètres comme baseline gelée.** Rien dans la littérature consultée ne justifie de le remplacer par intuition.
2. **Ne pas implémenter maintenant le schéma à double dynamique.** Il est trop sous-spécifié et ses idées de base ont des antériorités directes.
3. **Ne pas confondre auto-modification et auto-amélioration.** Le critère est le bénéfice causal transférable de la modification acquise.
4. **Faire de la fermeture méta-niveau une décision explicite.** F1 est le point de départ le plus contrôlable ; F2 ne doit être abordé qu'après avoir défini un test qui distingue vraiment la récursion.
5. **Comparer à des références fortes, pas seulement à Adam.** Learned optimizer, plasticité apprise et auto-référence doivent figurer dans l'analyse de nouveauté.
6. **Ne pas revendiquer de nouveauté scientifique à ce stade.** La nouveauté éventuelle devra être établie par une différence mécanistique précise et des résultats reproductibles.

### Verdict RAVI-2 provisoire

- **LITTÉRATURE :** des approches publiées couvrent les optimiseurs appris, la plasticité apprise, les règles neuronales multi-états et l'auto-modification récursive.
- **REFORMULATION :** la double dynamique rapide/lente est une décomposition utile, mais non une nouveauté suffisante.
- **INDÉTERMINÉ :** existence d'un mécanisme Omega apportant une amélioration causale durable de l'apprentissage en continu, avec non-régression et ressources maîtrisées.
- **NON EFFECTUÉ :** implémentation, entraînement, expérience, comparaison quantitative sur code Omega.
- **Décision :** poursuivre par un protocole discriminant et un audit de fermeture méta-niveau ; ne pas construire le modèle avant.

## 9. Sources externes

1. Andrychowicz et al., 2016, *Learning to learn by gradient descent by gradient descent*, NeurIPS. https://proceedings.neurips.cc/paper/2016/hash/fb87582825f9d28a8d42c5e5e5e8b23d-Abstract.html
2. Miconi, Clune & Stanley, 2018, *Differentiable plasticity: training plastic neural networks with backpropagation*, ICML / PMLR. https://proceedings.mlr.press/v80/miconi18a.html
3. Maheswaranathan et al., 2020, *Reverse engineering learned optimizers reveals known and novel mechanisms*, NeurIPS Meta-Learning Workshop. https://meta-learn.github.io/2020/papers/35_paper.pdf
4. Kirsch & Schmidhuber, 2020, *Meta-Learning Backpropagation And Improving It* (Variable Shared Meta-Learning), NeurIPS Meta-Learning Workshop. https://meta-learn.github.io/2020/papers/34_paper.pdf
5. Sandler et al., 2021, *Meta-Learning Bidirectional Update Rules*, ICML / PMLR 139. https://proceedings.mlr.press/v139/sandler21a.html
6. Kirsch & Schmidhuber, 2022, *Self-Referential Meta Learning*. https://openreview.net/pdf?id=WAcLlCixQP7
7. Irie et al., 2022, *A Modern Self-Referential Weight Matrix That Learns to Modify Itself*, PMLR 162. https://proceedings.mlr.press/v162/irie22b/irie22b.pdf
8. Dohare et al., 2024, *Loss of plasticity in deep continual learning*, Nature 632, 768–774. https://www.nature.com/articles/s41586-024-07711-7
9. Son, Lee & Kim, 2025, *When Meta-Learning Meets Online and Continual Learning: A Survey*, IEEE TPAMI 47(1), 413–432. https://doi.org/10.1109/TPAMI.2024.3463709
10. Vettoruzzo et al., 2025, *Learning to learn without forgetting using attention*, CoLLAs / PMLR 274. https://proceedings.mlr.press/v274/vettoruzzo25a.html

Les résultats cités sont ceux rapportés par les articles ; aucune de ces expériences n'a été reproduite dans le cadre du présent audit. Cet inventaire n'est pas une revue systématique exhaustive.
