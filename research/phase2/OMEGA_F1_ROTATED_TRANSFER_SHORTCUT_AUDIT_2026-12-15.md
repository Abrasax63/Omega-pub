# Omega F1 — audit du raccourci de rotation dans le transfert

Date : 15 décembre 2026  
Statut : diagnostic covariables seules reproduit indépendamment ; correction du générateur commise sur la branche ; tests unitaires du dernier commit encore à exécuter.

## Défaut identifié et reproduction

Le générateur initial affectait un angle de 0 au profil `transfer_composed_shift` et un angle fixe de 0,37 radian au profil `transfer_rotated_composed_shift`. La rotation fixe transforme la distribution observable des deux premières coordonnées. Le profil était donc fortement prédictible sans les cibles.

Le diagnostic documenté dans `phase0/audit_rotated_transfer_shortcut.py` a été reproduit indépendamment avec les mêmes caractéristiques, classifieurs et paramètres :
- 100 épisodes, graines 9000–9099, 50 par classe ;
- caractéristiques issues uniquement des deux premières covariables : moyenne, écart-type, quantiles 1/5/95/99 %, maximum absolu et quatre statistiques conjointes ;
- 5 plis stratifiés, shuffle, random_state=20261215 ;
- ExtraTrees et RandomForest, 300 arbres, min_samples_leaf=1, max_features=None, random_state=1 ;
- baseline 50 %.

| Préfixe | ExtraTrees, angle fixe | RandomForest, angle fixe | ExtraTrees, angle aléatoire | RandomForest, angle aléatoire |
|---:|---:|---:|---:|---:|
| 8 | 63 % | 72 % | 48 % | 55 % |
| 16 | 84 % | 81 % | 41 % | 45 % |
| 32 | 96 % | 94 % | 41 % | 40 % |
| 64 | 98 % | 99 % | 41 % | 46 % |

Pour l'angle fixe, les résultats reproduisent exactement ceux consignés dans l'audit initial. Les scores par pli du diagnostic initial sont archivés dans le script. Pour l'angle aléatoire, les scores sont proches du hasard ou en dessous dans cet échantillon. Ce résultat ne démontre pas l'absence de tout raccourci ; il retire la signature forte créée par l'angle fixe.

## Correction de conception commise sur la branche

Le générateur a été modifié en deux étapes :
1. l'angle est maintenant tiré indépendamment pour chaque épisode, avec la même loi uniforme [-0,37 ; 0,37] dans tous les splits ;
2. les deux faux profils de transfert ont été fusionnés en une seule famille `transfer_composed_shift`, car ils partageaient le même mécanisme cible et ne différaient que par la rotation artificiellement associée à leur étiquette.

Le terme d'interaction cible bilinéaire est conservé. La rotation est un facteur de représentation aléatoire, pas un identifiant de classe. Un test unitaire vérifie que les angles varient d'un épisode à l'autre.

## Audit covariables seules après correction — trois splits

Un second diagnostic a été exécuté localement sur 300 épisodes (100 source, 100 development, 100 transfer) avec le générateur corrigé reconstitué à partir du code de branche. Les étiquettes de profil transfer ont été fusionnées en une seule classe. Les caractéristiques sont calculées sur 64 pas : moyenne, écart-type, quantiles 10/50/90 % par coordonnée et moyenne des produits temporels adjacents. Validation croisée stratifiée répétée 5 plis × 3 répétitions (random_state=20261215). Classifieurs : ExtraTrees et RandomForest (100 arbres, min_samples_leaf=2, max_features=sqrt, random_state=1) et régression logistique standardisée. La mesure principale est l'exactitude équilibrée.

| Cible prédite depuis les covariables | ExtraTrees | RandomForest | Régression logistique | Hasard uniforme |
|---|---:|---:|---:|---:|
| Profil (6 classes) | 16,5 % (ET 1,8) | 17,0 % (ET 2,4) | 16,1 % (ET 3,1) | 16,7 % |
| Split (3 classes) | 33,0 % (ET 5,3) | 33,1 % (ET 6,4) | 32,3 % (ET 5,4) | 33,3 % |

ET = écart-type des scores sur les 15 plis/répétitions, pas intervalle de confiance populationnel. Les trois détecteurs testés ne distinguent pas les profils ni les splits au-delà du hasard uniforme dans cet échantillon. C'est un résultat rassurant mais limité : un seul jeu de caractéristiques et trois classifieurs ne prouvent pas l'absence de raccourcis. Le diagnostic utilise 300 épisodes synthétiques, pas un corpus indépendant de tâches réelles.

Provenance : génération et caractéristiques ont été réimplémentées localement conformément au code vérifié sur la branche ; les tests unitaires ont également été exécutés sur une reconstruction locale du module. Il ne s'agit pas encore d'une exécution CI du fichier exact téléchargé depuis GitHub.

## Limites

- Les résultats avec angle aléatoire ci-dessus proviennent d'une réimplémentation indépendante de l'audit sur les 100 épisodes de transfert. La correction est cohérente avec le code commité, mais la suite de tests du dernier commit n'a pas encore été exécutée.
- Le premier audit source/dev/transfer après correction est proche du hasard pour trois détecteurs, mais reste limité à 300 épisodes synthétiques et un jeu de caractéristiques ; il faut confirmer sur le code exact, avec d'autres représentations et des intervalles de confiance.
- L'interaction bilinéaire constitue une famille synthétique unique ; elle ne démontre pas une généralisation compositionnelle large.
- La séparation évaluateur/modèle demeure une discipline d'API Python, pas une sandbox de processus.

## Verdict RAVI-2

- **DÉMONTRÉ par inspection et reproduction** : l'ancienne rotation fixe dépendait du profil et rendait celui-ci prédictible à partir des covariables seules.
- **SIMULÉ** : classification binaire reproduite à 63–99 % pour l'ancien générateur ; 40–55 % après rotation aléatoire dans le diagnostic indépendant.
- **CORRIGÉ SUR BRANCHE** : angle indépendant par épisode et une seule famille de transfert.
- **INDÉTERMINÉ** : absence générale de raccourcis après correction, validité du transfert compositionnel, acquisition/rétention F1.
- **NON EFFECTUÉ** : entraînement, mise à jour de poids, runner F1, évaluation d'apprentissage.

Aucune découverte scientifique sur le noyau Omega n'est revendiquée.
