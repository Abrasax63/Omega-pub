# Omega — spécification cible d'architecture et comparaison des familles
**Date : 15 décembre 2026**  
**Statut : conception / hypothèses ; non implémenté, non entraîné, non validé.**

## 1. Décision de conception

Ne pas choisir immédiatement une nouvelle architecture et ne pas remplacer le noyau 649 paramètres par intuition.

Le noyau 649 paramètres reste une baseline gelée. Le présent document définit les propriétés qu'une architecture candidate doit posséder pour être considérée comme alignée sur le cahier des charges Omega. Il compare des familles de conception sans prétendre qu'une famille est déjà supérieure.

Question centrale : le système peut-il acquérir une modification de son propre mécanisme d'apprentissage, la conserver, puis la réutiliser avec un avantage causal sur des tâches nouvelles, sans dépendre d'un optimiseur externe qui réalise à sa place la modification ?

## 2. Définition opérationnelle du « mécanisme d'apprentissage »

Pour cet audit, le mécanisme d'apprentissage est l'ensemble des opérations qui transforment l'expérience récente en changement durable de l'état fonctionnel du système :
- quelles erreurs/observations sont prises en compte ;
- comment elles sont pondérées selon le contexte ;
- quelles représentations ou paramètres sont modifiés ;
- comment les modifications sont bornées et stabilisées ;
- comment les effets sont conservés, corrigés ou annulés ;
- comment une stratégie acquise est réutilisée sur une tâche nouvelle.

Une amélioration de performance avec un optimiseur fixe n'est pas une amélioration démontrée du mécanisme d'apprentissage. Une modification de l'état interne n'est pas suffisante non plus : elle doit causer un bénéfice transférable, sans régression inacceptable.

## 3. Propriétés indispensables d'une architecture candidate

### P1 — Deux échelles d'évolution identifiables

Le système doit distinguer :
- l'adaptation rapide à une tâche ou expérience particulière ;
- l'évolution plus lente de la manière dont il apprend.

Cette séparation peut être réalisée par des paramètres, états récurrents ou variables fonctionnelles internes. Elle ne doit pas être confondue avec une mémoire externe qui stocke des solutions.

### P2 — Contrôle endogène de la plasticité

Le noyau doit pouvoir déterminer, à partir de signaux internes disponibles, comment adapter son état :
- intensité et localisation des mises à jour ;
- choix entre stabilisation, adaptation et réorganisation ;
- prise en compte du risque d'interférence ;
- arrêt, correction ou retour arrière local.

Le contrôleur peut être initialement entraîné ou configuré pendant la phase de recherche. Mais, pour démontrer la capacité visée, la modification testée doit ensuite être produite et conservée par le système lui-même, sans qu'un optimiseur extérieur choisisse à sa place la nouvelle règle pendant le test décisif.

### P3 — Persistance fonctionnelle

La modification de procédure doit survivre à la fin de l'épisode qui l'a produite. Elle doit être réutilisable après changement de tâche, et pas seulement refléter un état temporaire ou une activation transitoire.

### P4 — Transfert causal

La modification doit améliorer le traitement d'une famille de tâches non utilisées pour la construire. Le test doit comparer le même système avec et sans cette modification, sous budgets appariés.

### P5 — Plasticité bornée et non-régression

L'adaptation ne doit pas être considérée comme une réussite si elle détruit les compétences antérieures. Le coût sur les anciennes compétences, le coût de calcul, la taille de l'état auxiliaire et la stabilité doivent être mesurés explicitement.

### P6 — Observabilité suffisante

Il doit être possible de tracer :
- le signal qui a déclenché la modification ;
- la partie de l'état interne modifiée ;
- la règle ou transformation résultante ;
- la durée de conservation ;
- les situations où elle est réutilisée ;
- les cas où elle échoue ou doit être annulée.

Sans cette traçabilité, les explications post-hoc ne permettent pas d'attribuer le gain au mécanisme proposé.

## 4. Familles architecturales à comparer

### A. Optimiseur fixe + réseau adaptatif (baseline)

Le réseau change ses poids, mais la règle de mise à jour est imposée de l'extérieur.

- Avantage : simple, reproductible, référence indispensable.
- Limite : ne démontre pas l'apprentissage autonome de la règle.
- Usage : baseline obligatoire, notamment le noyau 649 paramètres.

### B. Optimiseur appris externe (learned optimizer / méta-apprentissage)

Un réseau auxiliaire apprend à produire des mises à jour pour un autre réseau.

- Avantage : permet d'étudier si une procédure de mise à jour apprise transfère.
- Limite : si le contrôleur reste externe au noyau cible ou si la procédure est imposée au moment du test, le résultat ne démontre pas encore l'autonomie interne visée.
- Usage : témoin mécanistique utile, pas preuve finale d'Omega.

### C. Contrôleur de plasticité endogène

Le noyau contient un état lent et un mécanisme de contrôle qui utilise les signaux d'activité, d'erreur et de conflit pour régler ses propres dynamiques d'adaptation.

- Avantage : place la sélection et la modulation des mises à jour dans le système étudié.
- Risque : le contrôleur peut seulement apprendre une heuristique locale, surajuster les tâches d'entraînement ou déplacer le coût vers des états auxiliaires.
- Usage : candidat le plus directement aligné sur l'objectif, mais non validé.

### D. Réorganisation structurelle endogène

Le système peut modifier ses chemins de traitement, ses couplages ou ses sous-structures fonctionnelles en fonction de l'expérience.

- Avantage : permet de tester une plasticité qui ne se réduit pas à une petite modification de poids.
- Risque : complexité et coût de contrôle ; une sélection structurelle externe serait un oracle et non une capacité interne.
- Usage : piste complémentaire, à comparer après définition des mesures de coût et de réversibilité.

**Aucune famille n'est déclarée gagnante.** C et D peuvent être combinées ultérieurement, mais une combinaison immédiate rendrait l'attribution causale difficile.

## 5. Candidat conceptuel minimal : noyau à double dynamique

La proposition la plus parcimonieuse à examiner est une architecture à deux dynamiques couplées :

1. **État rapide** : porte les adaptations liées aux tâches courantes.
2. **État lent de plasticité** : encode les paramètres ou règles qui gouvernent comment l'état rapide est modifié.
3. **Contrôleur interne** : lit un résumé borné de l'activité, des erreurs et des conflits ; il ajuste l'état lent et/ou choisit parmi un petit ensemble d'opérateurs de mise à jour.
4. **Mécanisme de stabilisation** : limite les changements, mesure leur effet sur les compétences précédentes et permet une correction locale.
5. **Boucle de réutilisation** : l'état lent modifié influence réellement l'apprentissage d'une nouvelle tâche.

Schéma fonctionnel, non code :
- expérience → signaux locaux ;
- signaux locaux + état lent → choix/modulation de l'opérateur d'adaptation ;
- opérateur → évolution de l'état rapide ;
- retour d'expérience → mise à jour éventuelle de l'état lent ;
- tâche nouvelle → test de réutilisation de la règle acquise.

L'état lent fait partie du système neuronal expérimental et son coût est comptabilisé. Il ne s'agit pas d'une base externe de solutions, d'un journal RAG, ni d'un agent qui choisit des outils.

Le candidat ne sera retenu que si l'état lent conserve une règle fonctionnelle transférable, et pas seulement un identifiant de tâche ou une table de réponses.

## 6. Récompense, erreur et information : variables à dissocier

Ne pas comparer seulement « positif / neutre / négatif » : ces catégories peuvent changer simultanément la valence, l'information disponible et la distribution des mises à jour.

Décomposer les signaux :
- **contenu informationnel** : quelle information sur la qualité ou l'erreur est fournie ;
- **valence** : signe ou polarité associé au résultat ;
- **règle d'usage** : transformation du signal en mise à jour ;
- **évaluateur** : mécanisme qui juge la réussite.

Un test de valence doit garder l'information et la règle d'usage contrôlées. Un test de méta-apprentissage doit ensuite vérifier que le système modifie lui-même la règle d'usage et transfère cette modification. Ces deux questions ne doivent pas être mélangées dans un seul premier essai.

## 7. Comparaison causale minimale à préenregistrer ultérieurement

Aucun entraînement n'est autorisé par cette spécification. Avant tout essai, le protocole devra fixer les tâches, graines, données, budgets, seuils et critères d'arrêt.

Bras conceptuels :
- **A — règle fixe** : baseline à optimiseur fixe.
- **B — règle apprise externe** : contrôleur appris mais imposé de l'extérieur au test.
- **C — règle endogène** : le noyau produit et conserve sa propre modification de procédure.
- **D — contrôle placebo de modification** : même quantité d'état/mise à jour, mais modification non pertinente ou permutée.
- **E — oracle diagnostique** : modification optimale fournie de l'extérieur, uniquement pour mesurer la marge possible ; jamais comptée comme réussite intrinsèque.

Mesures primaires :
1. transfert sur tâches inédites ;
2. non-régression sur compétences anciennes ;
3. coût total (calcul, mémoire/état auxiliaire, mises à jour, paramètres) ;
4. persistance de la modification après changement de tâche ;
5. attribution causale du gain à la modification interne.

Un résultat positif doit battre A, B et D sur les tâches inédites à budget apparié, sans se confondre avec E. Un simple gain sur les tâches d'entraînement est insuffisant.

## 8. Critères de réfutation et d'arrêt

Réfuter l'hypothèse d'amélioration transférable si l'un des cas suivants est observé :
- le gain disparaît lorsque le contrôleur externe est retiré ;
- la modification n'est pas conservée après la tâche source ;
- le gain n'existe que sur des tâches proches de l'entraînement ;
- le placebo obtient le même résultat ;
- l'effet s'explique par davantage de calcul, de données, de paramètres ou d'état auxiliaire ;
- le gain sur tâches nouvelles s'accompagne d'une perte ancienne au-delà du seuil préenregistré ;
- la procédure interne n'est pas la cause du gain dans une intervention d'ablation/restitution.

Si les bras sont mal appariés ou les checkpoints non authentifiés, verdict INDÉTERMINÉ, pas réussite ni réfutation.

## 9. Conditions de provenance

Avant toute expérience :
- identité et hash des scripts, données, checkpoints et configuration ;
- graines et ordre d'exécution enregistrés ;
- séparation stricte entraînement / validation / test inédit ;
- aucun accès du contrôleur ou de l'opérateur aux labels du test ;
- calcul des budgets sur l'ensemble du cycle, y compris le coût du contrôleur ;
- réplication sur plusieurs initialisations ;
- conservation des échecs et des essais bloqués ;
- protocole préenregistré avant de consulter les résultats de test.

## 10. Décision présente

- Architecture 649 paramètres : **baseline conservée, architecture finale non validée**.
- Famille A : **baseline nécessaire**.
- Famille B : **témoin utile, pas preuve suffisante**.
- Famille C : **candidat prioritaire à spécifier**, non implémenté.
- Famille D : **piste secondaire**, non implémentée.
- Récompense positive/négative : **question distincte, à isoler plus tard**.
- Nouvelle expérience : **NON LANCÉE**.
- Nouvelle architecture : **NON CHOISIE**.

Le verrou avant tout code est de définir un test minimal où la règle de mise à jour, et non seulement les poids de la tâche, est la variable causale. Si aucun protocole ne peut séparer cette hypothèse des contrôles à budget égal, il faut rester au stade de conception.

## 11. Limites

Cette spécification est une proposition conceptuelle basée sur l'audit d'architecture et la matrice d'antériorité du 15 décembre. Elle ne constitue pas une revue exhaustive de la littérature sur le méta-apprentissage, ni une validation empirique. Les familles B–D sont des catégories de conception connues au niveau général ; leur adaptation à Omega reste à étudier. Aucun code, poids ou résultat expérimental n'a été produit par ce document.
