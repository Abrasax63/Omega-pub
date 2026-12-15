# Omega — spécification du banc F1 et tests d'intégrité (v2)
**Date : 15 décembre 2026**  
**Statut : Phase 0 v2 implémentée et testée localement ; aucun apprentissage, aucun poids modifié, aucun transfert évalué.**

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
- Le générateur reste synthétique et étroit ; les familles nommées ne suffisent pas à établir l'absence de tout raccourci statistique.

## Résultats logiciels exécutés localement
- 15 tests unitaires : **15/15 réussis**.
- Audit exécutable : 9 contrôles exercés réussis, 0 échec ; aucun apprentissage.
- Nouveaux contrôles : séparation du payload modèle, ordre prédiction→label, correspondance d'index, interpolation de dérive, indépendance/reproductibilité des flux pseudo-aléatoires.
- INT-06, INT-07, INT-09 et INT-10 restent non testables sans runner F1 et intégration évaluateur.

## Limites non levées
1. Le contrôle API n'est pas une isolation mémoire/processus contre un code malveillant.
2. Le test statistique antérieur de reconnaissance des profils doit être rejoué sur la version v2, avec protocole et résultats archivés ; aucun chiffre de la v1 ne doit être reporté comme résultat v2.
3. Il faut mesurer la séparabilité source/dev/transfer sur les seules covariables et comparer à des détecteurs de raccourcis préenregistrés.
4. Le terme bilinéaire de transfert est une famille de transfert synthétique unique ; il ne suffit pas à démontrer généralisation compositionnelle large.
5. Les seuils de succès, métriques, budgets complets et marges de non-infériorité restent à préenregistrer.

## Décision
Phase 0 v2 est **implémentée et testée localement** comme banc logiciel. Le benchmark scientifique F1 n'est pas validé. Ne pas implémenter le runner d'apprentissage et ne pas entraîner avant un nouvel audit statistique, une isolation effective du runner, la validation indépendante du générateur et une autorisation distincte.

## Statut RAVI-2
- **DÉMONTRÉ** : ordre prédiction→révélation de label imposé par l'API évaluateur dans les tests.
- **CALCUL EXACT** : contrôle de rotation orthogonale conservant le produit scalaire.
- **SIMULÉ** : génération déterministe et tests logiciels locaux.
- **INDÉTERMINÉ** : absence de raccourcis statistiques v2, transfert causal, acquisition et rétention F1.
- **NON EFFECTUÉ** : entraînement, mise à jour de poids, évaluation de transfert, runner F1.
