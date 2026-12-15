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

Une inspection du générateur a identifié un confondant structurel : le profil `transfer_rotated_composed_shift` recevait un angle fixe de 0,37 radian, tandis que `transfer_composed_shift` recevait zéro. Une rotation fixe d'un carré de covariables modifie sa distribution observable. Le label de profil pouvait donc être partiellement prédit sans utiliser les cibles.

**Rectification importante :** les chiffres 63–99 % précédemment consignés dans une version de cette spécification ne sont pas reproduits par le diagnostic indépendant que nous avons pu refaire à partir des formules du générateur. Ils ne doivent pas être considérés comme vérifiés ni cités comme résultat établi.

Diagnostic indépendant ciblant les 100 épisodes du split transfer (50 par profil), caractéristiques descriptives des covariables seulement, validation croisée stratifiée répétée (5 plis × 3 répétitions, random_state=20261215), baseline 50 %. ExtraTrees : 80 arbres, min_samples_leaf=2, max_features=sqrt, random_state=1. RandomForest : 100 arbres, mêmes min_samples_leaf/max_features/random_state. Résultats en exactitude moyenne (écart-type entre plis/répétitions) :

| Pas | Angle fixe : ExtraTrees | Angle fixe : RandomForest | Angle aléatoire : ExtraTrees | Angle aléatoire : RandomForest |
|---:|---:|---:|---:|---:|
| 8 | 56,0 % (12,1) | 53,7 % (9,0) | 55,3 % (7,6) | 54,0 % (9,5) |
| 16 | 41,7 % (8,7) | 47,0 % (10,3) | 47,7 % (11,7) | 51,0 % (10,4) |
| 32 | 49,7 % (11,3) | 50,3 % (10,1) | 48,7 % (12,0) | 49,7 % (10,4) |
| 64 | 60,7 % (9,1) | 64,3 % (9,6) | 42,0 % (8,5) | 42,7 % (11,4) |

Les valeurs ci-dessus proviennent d'une réimplémentation indépendante des formules du générateur et du diagnostic, pas de l'exécution du fichier Python exact depuis la branche. Elles ne reproduisent pas les résultats 63–99 % annoncés précédemment. Elles montrent un signal modeste et instable avec angle fixe, qui disparaît ou s'inverse dans cet échantillon après randomisation. L'absence de raccourci n'est donc pas démontrée ; d'autres détecteurs et des intervalles de confiance par épisodes indépendants restent nécessaires.

### Correction de générateur préparée sur la branche

Le générateur tire désormais un angle de rotation indépendant pour chaque épisode, avec la même loi uniforme [-0,37 ; 0,37] dans tous les splits et profils. La rotation ne révèle plus directement le nom de profil. Le terme bilinéaire cible est conservé. Un test unitaire supplémentaire vérifie que les angles sont variables au sein de chaque classe alternée du split transfer.

Cette correction retire le confondant déterministe identifié ; elle ne suffit pas à valider le benchmark. Elle modifie aussi les distributions des tâches source et development, car la rotation est appliquée à tous les splits. Il faut donc refaire l'audit complet source/dev/transfer sur le code exact, avec plusieurs détecteurs et un protocole préenregistré.

## Limites non levées
1. Le contrôle API n'est pas une isolation mémoire/processus contre un code malveillant.
2. La séparabilité source/dev/transfer sur les seules covariables doit encore être auditée avec des détecteurs multiples et des intervalles de confiance.
3. La rotation fixe a été remplacée sur la branche par une rotation aléatoire commune à tous les splits ; l'indépendance statistique effective reste à auditer sur le code exact.
4. Le terme bilinéaire reste une seule famille synthétique ; il ne suffit pas à démontrer une généralisation compositionnelle large.
5. Les seuils de succès, métriques, budgets complets et marges de non-infériorité restent à préenregistrer.

## Décision
Phase 0 v2 est un prototype logiciel ; le générateur corrigé est maintenant modifié sur la branche, mais sa suite de tests n'a pas encore été exécutée sur ce nouveau commit. Le contraste antérieur est **À REEXAMINER** après correction. Ne pas implémenter le runner d'apprentissage et ne pas entraîner avant audit complet du code exact ; toute exécution d'apprentissage nécessitera une autorisation distincte.

## Statut RAVI-2
- **DÉMONTRÉ** : ordre prédiction→révélation de label imposé par l'API évaluateur dans les tests.
- **CALCUL EXACT** : rotation orthogonale conjointe préserve le produit scalaire.
- **SIMULÉ (réimplémentation indépendante des formules)** : diagnostic covariables seules ; résultats modestes et instables consignés ci-dessus. Les chiffres 63–99 % précédemment annoncés ne sont pas reproduits et sont retirés.
- **À REEXAMINER** : le contraste rotated/non-rotated avant correction était confondu par une rotation fixe ; la correction est commise sur la branche mais n'a pas encore passé la suite de tests ni l'audit statistique complet.
- **INDÉTERMINÉ** : absence générale de raccourcis v2, transfert causal après correction, acquisition et rétention F1.
- **NON EFFECTUÉ** : entraînement, mise à jour de poids, évaluation de transfert, runner F1.
