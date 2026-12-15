# Omega — Phase 2 : récupération, conservation et recomposition

**Date : 2026-12-15**  
**Statut : AUDIT DOCUMENTAIRE EFFECTUÉ · PROTOCOLE PROPOSÉ · EXÉCUTION BLOQUÉE PAR LA PROVENANCE**  
**Branche :** `research/phase2-recovery-recombination-20261215`  
**Aucun poids, code d'entraînement ou checkpoint modifié. Aucun entraînement lancé.**

## 1. Décision de recherche

Ne pas lancer une nouvelle expérience générale de replay, de projection de gradients, de régularisation d'importance ou d'augmentation du nombre de paramètres. Ces familles ont déjà été testées avec des échecs ou des limites documentés.

Le verrou à plus forte valeur d'information est désormais :

> Lorsqu'une compétence autrefois maîtrisée devient fonctionnellement inaccessible après des apprentissages ultérieurs, l'état neuronal conserve-t-il une information exploitable qui permet de la récupérer avec moins d'information supervisée qu'un réseau neuf, sans dégrader les compétences encore accessibles ?

Cette formulation sépare :
- **conservation** : la compétence reste mesurable après les apprentissages ultérieurs ;
- **récupérabilité** : une compétence perdue en performance peut être réapprise plus efficacement depuis l'état antérieur ;
- **recombinaison** : les compétences conservées ou récupérées peuvent servir à produire une compétence composée sans recevoir directement son étiquette.

Le protocole ci-dessous porte sur la récupérabilité. Il ne prétend pas mesurer la recombinaison ; celle-ci sera un test ultérieur distinct, si le premier verrou est résolu.

## 2. Antériorités contrôlées et non-répétition

### 2.1 Acquisition séquentielle à 649 paramètres

Le rapport du 3 décembre indique que le replay à quota fixe acquiert la neuvième opération sur 6/6 bases, mais qu'aucune ne conserve simultanément les huit anciennes dans les marges strictes. L'ancrage des pentes locales ne franchit pas le critère d'acquisition stricte (0/6). Le candidat est plus coûteux en CPU que le replay (2,15×).

Source : [Omega_Acquisition_649 — rapport de résultats](https://chatgpt.com/library?file_id=libfile_199f20caf5608191856005b14529955a&account_id=personal).

### 2.2 Couverture et prolongement du replay

- Le replay par quadrants améliore l'erreur moyenne des anciennes opérations, mais obtient 0/15 rétentions strictes ; la cubique échoue dans les 15/15 tirages.
- Le croisement quota 8/16, règle algébrique et durée 160/320 ne produit aucun état qui conserve simultanément les neuf opérations sur les 120 états évalués.
- L'analyse ciblée montre que l'ajout de la neuvième tâche détériore l'erreur de la cubique sur 30/30 comparaisons IID et 29/30 OOD.

Sources :
- [Couverture du replay](https://chatgpt.com/library?file_id=libfile_a3792d6ad2408191a4b91a9722442f8f&account_id=personal)
- [Règle, durée et diversité](https://chatgpt.com/library?file_id=libfile_bb400682d1848191b09571fa00fc78f9&account_id=personal)
- [Interférence cubique](https://chatgpt.com/library?file_id=libfile_39062a6ef5f081918762a6f1094290b8&account_id=personal)

### 2.3 Récupération assistée ELASTICITY-08

Le pilote du 7 décembre rapporte, sur 649 paramètres, 21/33 compétences présentes avant récupération, 12 perdues, 9 récupérées et 30/33 présentes après récupération ; le témoin neuf apparié obtient 0/33. Les deux autres tailles rapportent 7/14 et 0/32 récupérations.

Limites explicitement documentées :
- 64 mises à jour Adam, un seul taux d'apprentissage ;
- 128 paires corrigées par ancienne tâche ;
- aucun ancien poids réinjecté dans le bras de récupération ;
- pas de douzième opération utilisée ;
- pas d'audit indépendant complet du moteur et de toutes les archives ;
- le résultat ne démontre ni mémoire spécifique, ni récupération spontanée, ni acquisition cumulative.

Source : [ELASTICITY-08 — protocole et résultats](https://chatgpt.com/library?file_id=libfile_5722efd6edac81919d9b47e6c465ac30&account_id=personal).

### 2.4 Treizième opération et conflit de gradients

L'audit du 7 décembre conclut qu'aucune méthode archivée examinée ne maîtrise les treize compétences simultanément. Il interdit de répéter à l'identique le balayage direct/replay/importance à 64 pas, le rehearsal sélectif avec poids 2/4 et la projection fonctionnelle 32 pas sur les mêmes graines et seuils.

L'identité exacte du checkpoint utilisé dans certaines expériences de la treizième opération n'était pas établie. Une reproduction numérique du diagnostic de conflit de gradients a retrouvé les valeurs à l'arrondi flottant près, mais ne prouve pas l'identité de tous les checkpoints de l'expérience initiale.

Sources :
- [Audit des 13 opérations](https://chatgpt.com/library?file_id=libfile_61daa646afd4819183ade4a230a8be62&account_id=personal)
- [Reproduction du diagnostic de gradients](https://chatgpt.com/library?file_id=libfile_145945575c208191994c06ec6c194b37&account_id=personal)
- [État de provenance partielle](https://chatgpt.com/library?file_id=libfile_a5ccaf9f21588191b617500045a3e4af&account_id=personal)

### 2.5 Sélection et recomposition

L'essai de la onzième opération rapporte 9/12 réussites strictes sur trois panels avec code choisi et recherche, contre 2/12 avec code fixe et recherche. Cependant, le code est sélectionné à l'extérieur du noyau à partir des exemples ; ce résultat ne démontre pas une recomposition spontanée par le noyau.

Source : [Sélection de la onzième opération](https://chatgpt.com/library?file_id=libfile_5ed56ecdc89c81918bf7749de34c8920&account_id=personal).

## 3. Hypothèse unique à tester : ELASTICITY-09

**Hypothèse H1 — récupérabilité dépendante de l'état.** À budget de calcul et nombre de présentations identiques, un checkpoint préentraîné qui a auparavant maîtrisé une compétence puis l'a perdue devrait récupérer cette compétence avec moins d'exemples corrigés distincts qu'un réseau neuf de même architecture. Cette récupération doit être spécifique aux exemples correctement étiquetés, et non apparaître avec des étiquettes permutées.

Ce test n'autorise pas à conclure à une « mémoire » localisée ou à une représentation latente précise. Un résultat positif établirait seulement un effet causal de l'état préentraîné sur la récupérabilité dans le périmètre testé.

### Population et admissibilité

- Architecture primaire : noyau à 649 paramètres.
- Utiliser les trois départs indépendants de CAPACITY-07 uniquement après vérification de leur provenance exacte.
- Une compétence est admissible comme « oubliée » seulement si elle passe les critères sur les panels de qualification antérieurs, puis échoue sur les deux panels gelés après l'apprentissage séquentiel.
- Les compétences encore présentes servent de contrôles de non-régression.
- Exiger au moins quatre compétences oubliées communes aux trois départs. Si ce minimum n'est pas atteint, arrêter et revoir le plan ; ne pas sélectionner a posteriori une cohorte favorable.

### Bras appariés

Pour chaque compétence oubliée admissible et chaque départ :

1. **Préentraîné + étiquettes correctes** : réapprentissage à partir du checkpoint oublié.
2. **Préentraîné + étiquettes permutées** : même entrée, même nombre d'exemples, mêmes présentations et mêmes mises à jour, mais correspondance entrée-cible détruite.
3. **Réseau neuf + étiquettes correctes** : architecture et budget identiques, initialisation neuve.

Doses d'information : 2, 8 et 32 exemples distincts corrigés par compétence. Pour comparer l'information disponible plutôt que le nombre d'opérations, chaque bras reçoit le même nombre total de présentations et de mises à jour ; les exemples sont réutilisés lorsque la dose distincte est plus faible. La graine, l'ordre des minibatches, le nombre de mises à jour, la taille des lots, l'optimiseur et le temps CPU sont enregistrés.

Le bras à zéro exemple est une mesure sans mise à jour, pas un bras d'entraînement.

### Mesures primaires

- Récupération d'une compétence oubliée : seuils absolus franchis sur les deux panels gelés.
- Rétention stricte : chaque ancienne compétence encore présente reste dans les marges préenregistrées par rapport au checkpoint de départ.
- Spécificité : le bras à étiquettes correctes doit dépasser le bras à étiquettes permutées.
- Avantage d'état : le bras préentraîné doit dépasser le réseau neuf à dose et calcul égaux.
- Interférence : mesurer séparément l'effet sur les compétences conservées et sur la douzième opération, sans prétendre qu'elle est acquise si elle ne l'est pas au départ.

### Règle de décision

- **H1 soutenue dans le périmètre** : avantage du préentraîné sur le réseau neuf et sur les étiquettes permutées, reproduit sur les trois départs, sans dégradation hors marges des compétences conservées.
- **H1 réfutée dans le périmètre** : aucun avantage du préentraîné, ou avantage expliqué par le bras à étiquettes permutées, ou régression de rétention qui franchit les marges.
- **INDÉTERMINÉ** : cohorte insuffisante, provenance incomplète, échec des contrôles positifs, ou résultats discordants entre départs.

Les seuils numériques de performance et de dérive doivent être copiés des protocoles primaires correspondants après vérification de leur identité ; ils ne seront pas réinventés dans cette préinscription.

## 4. Verrou préalable : provenance

**État : BLOQUÉ — pas de nouvel entraînement.**

Avant tout calcul :
1. retrouver les octets exacts des archives CAPACITY-07, ELASTICITY-08 et les tags de reprise ;
2. vérifier SHA-256 des checkpoints, données, scripts, tags et manifestes ;
3. établir la correspondance exacte entre les checkpoints déclarés par ELASTICITY-08 et ceux utilisés dans les expériences ultérieures ;
4. relancer uniquement les contrôles d'inférence et de scores de départ, sans mise à jour des poids ;
5. comparer les sorties et décisions aux rapports archivés.

Les hashes récupérés le 7 décembre pour un checkpoint et un jeu de données ne suffisent pas à établir l'identité complète du run. La reproduction des gradients ne remplace pas ce contrôle.

Si une source manque ou si l'identité échoue, l'expérience reste BLOQUÉE. Ne pas substituer silencieusement un checkpoint voisin.

## 5. Après ELASTICITY-09 : recomposition

La recomposition ne sera pas fusionnée dans le test de récupération. Si H1 est soutenue, un protocole séparé évaluera si deux compétences apprises peuvent produire une compétence composée sur des entrées inédites, sans étiquette de la compétence composée et sans code sélectionné par un oracle externe.

Le test devra distinguer :
- composition calculée par le noyau ;
- composition fournie par une règle ou un routeur externe ;
- simple interpolation ou mémorisation des exemples ;
- généralisation sur des compositions et domaines tenus à l'écart.

Aucune expérience de recomposition n'est préinscrite ici, car les antécédents C28/C29, COUPLAGE-05, ÉMERGENCE-02 et la sélection de la onzième opération doivent encore être comparés au niveau des protocoles et des entrées exactes.

## 6. Statut de cette livraison

- Audit documentaire des résultats disponibles : **EFFECTUÉ**.
- Déduplication des pistes principales : **EFFECTUÉE sur les rapports retrouvés**, non exhaustive sur les archives privées non accessibles.
- Hypothèse H1 : **CONJECTURÉE**.
- Protocole ELASTICITY-09 : **PROPOSÉ / PRÉINSCRIT DOCUMENTAIREMENT**, non scellé par empreinte indépendante.
- Provenance complète : **INDÉTERMINÉE / BLOQUANTE**.
- Entraînement : **NON EXÉCUTÉ**.
- Modification de `main` : **AUCUNE**.

La prochaine action admissible est la clôture du verrou de provenance, pas un nouveau balayage d'hyperparamètres.
