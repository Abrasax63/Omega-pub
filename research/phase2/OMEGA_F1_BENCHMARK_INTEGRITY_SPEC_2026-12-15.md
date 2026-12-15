# Omega — spécification du banc F1 et tests d'intégrité (v2)
**Date : 15 décembre 2026**  
**Statut : Phase 0 v2 implémentée et testée localement ; audit complémentaire a révélé un raccourci majeur dans le transfert ; benchmark scientifique non validé. Aucun apprentissage, aucun poids modifié, aucun transfert F1 évalué.**

## Objet et frontière de preuve
Le test F1 doit établir si un état lent `φ`, modifié en ligne par un mécanisme interne fixe `Gω`, encode une règle de mise à jour réutilisable et apporte un gain causal sur des tâches inédites. Il ne prouve ni F2, ni découverte libre d'algorithme, ni intelligence générale. Le noyau 649 paramètres reste une baseline séparée.

## Phase 0 v2 — implémentation
- `ModelObservation(index, covariates)` est le payload distinct destiné au modèle.
- `Episode` et les cibles restent dans le périmètre évaluateur.
- `EvaluatorSession` impose une prédiction soumise avant la révélation du label correspondant et interdit la double consommation d'un pas.
- Limite : cette séparation est une discipline d'API Python, pas une sandbox de sécurité. Un futur runner doit isoler le processus du modèle des objets évaluateur.
- Flux pseudo-aléatoires indépendants pour poids de tâche, covariables et bruit cible.
- Corrélation temporelle et conditionnement tirés de plages chevauchantes entre splits ; le nom de profil n'est jamais fourni au modèle.
- Dérive graduelle réellement interpolée ; changement abrupt conservé comme contrôle distinct.
- Les tâches de transfert incluent une interaction cible croisée (terme bilinéaire) ; la rotation orthogonale préservant la fonction est conservée uniquement comme contrôle de représentation.

## Résultats logiciels exécutés localement
- 15 tests unitaires : **15/15 réussis**.
- Audit exécutable : 9 contrôles exercés réussis, 0 échec ; aucun apprentissage.
- Nouveaux contrôles : séparation du payload modèle, ordre prédiction→label, correspondance d'index, interpolation de dérive, indépendance/reproductibilité des flux pseudo-aléatoires.
- INT-06, INT-07, INT-09 et INT-10 restent non testables sans runner F1 et intégration évaluateur.

## Audit adversarial complémentaire — transfert v2 et correction (15 décembre)

Le générateur initial affectait un angle de 0 au profil `transfer_composed_shift` et un angle fixe de 0,37 radian au profil `transfer_rotated_composed_shift`. Cette rotation fixe modifie la distribution observable des deux premières covariables et révèle le profil sans utiliser les cibles.

Le diagnostic initial a été reproduit indépendamment avec les caractéristiques et hyperparamètres exacts du script `phase0/audit_rotated_transfer_shortcut.py` : 100 épisodes, 50 par classe, 5 plis stratifiés, ExtraTrees et RandomForest (300 arbres, min_samples_leaf=1, max_features=None). Résultats :

| Pas | Angle fixe : ExtraTrees | Angle fixe : RandomForest | Angle aléatoire : ExtraTrees | Angle aléatoire : RandomForest |
|---:|---:|---:|---:|---:|
| 8 | 63 % | 72 % | 48 % | 55 % |
| 16 | 84 % | 81 % | 41 % | 45 % |
| 32 | 96 % | 94 % | 41 % | 40 % |
| 64 | 98 % | 99 % | 41 % | 46 % |

Baseline 50 %. L'angle fixe reproduit exactement les scores de l'audit initial. Avec un angle tiré indépendamment par épisode, les scores de ces deux détecteurs restent proches du hasard ou en dessous dans cet échantillon. Cela retire la signature forte, sans démontrer l'absence de tout raccourci.

### Correction commise sur la branche

- Angle de rotation indépendant par épisode, même loi uniforme [-0,37 ; 0,37] pour tous les splits.
- Fusion des deux profils de transfert en une seule famille `transfer_composed_shift`, car ils partageaient le même mécanisme cible et ne différaient que par la rotation artificiellement corrélée à leur étiquette.
- Interaction cible bilinéaire conservée.
- Test unitaire ajouté pour vérifier la variabilité de l'angle entre épisodes.

Cette correction retire le confondant connu. Elle applique la rotation à tous les splits et exige donc un nouvel audit covariables seules source/dev/transfer. Les tests du dernier commit corrigé ne sont pas encore exécutés sur le code exact.

## Audit covariables seules après correction — 3 splits

Sur 300 épisodes synthétiques (100 par split), avec six profils après fusion des deux classes transfer, un diagnostic local utilisant moyenne, écart-type, quantiles 10/50/90 % et produits temporels adjacents a été conduit en validation croisée répétée 5×3. Exactitude équilibrée :

- Profil, hasard uniforme 16,7 % : ExtraTrees 16,5 % (écart-type 1,8), RandomForest 17,0 % (2,4), régression logistique 16,1 % (3,1).
- Split, hasard uniforme 33,3 % : ExtraTrees 33,0 % (5,3), RandomForest 33,1 % (6,4), régression logistique 32,3 % (5,4).

Ces scores ne montrent pas de détectabilité supérieure au hasard avec les caractéristiques et modèles testés. Les écarts-types sont ceux des 15 plis/répétitions, pas des intervalles de confiance populationnels. Audit exploratoire sur reconstruction locale du générateur corrigé ; pas encore une exécution du fichier exact depuis GitHub ni une preuve générale d'absence de fuite.

## Limites non levées
1. Le contrôle API n'est pas une isolation mémoire/processus contre un code malveillant.
2. Le premier audit covariables seules source/dev/transfer est proche du hasard pour trois détecteurs, mais doit être confirmé sur le code exact et complété par d'autres représentations et intervalles de confiance.
3. La rotation fixe a été remplacée sur la branche par une rotation aléatoire commune à tous les splits ; l'indépendance statistique effective reste à auditer sur le code exact.
4. Le terme bilinéaire reste une seule famille synthétique ; il ne suffit pas à démontrer une généralisation compositionnelle large.
5. Les seuils de succès, métriques, budgets complets et marges de non-infériorité restent à préenregistrer.

## Décision
Phase 0 v2 est un prototype logiciel ; le générateur corrigé est maintenant modifié sur la branche, mais sa suite de tests n'a pas encore été exécutée sur ce nouveau commit. Le contraste antérieur est **À REEXAMINER** après correction. Ne pas implémenter le runner d'apprentissage et ne pas entraîner avant audit complet du code exact ; toute exécution d'apprentissage nécessitera une autorisation distincte.

## Statut RAVI-2
- **DÉMONTRÉ** : ordre prédiction→révélation de label imposé par l'API évaluateur dans les tests.
- **CALCUL EXACT** : rotation orthogonale conjointe préserve le produit scalaire.
- **SIMULÉ (reproduction indépendante du script initial)** : classification du profil de transfert à 63–99 % avec rotation fixe ; 40–55 % avec rotation aléatoire dans ce diagnostic.
- **À REEXAMINER** : les deux profils transfer étaient confondus par une rotation fixe ; ils ont été fusionnés et la rotation est maintenant aléatoire par épisode. Tests exacts et audit complet restent à effectuer.
- **INDÉTERMINÉ** : absence générale de raccourcis v2, transfert causal après correction, acquisition et rétention F1.
- **NON EFFECTUÉ** : entraînement, mise à jour de poids, évaluation de transfert, runner F1.
