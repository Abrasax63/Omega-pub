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

## Audit adversarial complémentaire — transfert v2 (15 décembre)
Un diagnostic covariables seules, ciblant spécifiquement les deux classes du split transfer, a révélé une fuite de profil majeure. Le profil transféré « rotated » applique une rotation fixe de 0,37 radian aux deux coordonnées uniformes, dont le support carré est transformé géométriquement. Le label de profil est donc fortement prédictible sans cible.

Sur 100 épisodes (50/classe), validation croisée stratifiée 5 plis, baseline 50 % :
- 8 pas : ExtraTrees 63 %, RandomForest 72 % ;
- 16 pas : 84 %, 81 % ;
- 32 pas : 96 %, 94 % ;
- 64 pas : 98 %, 99 %.

Aucun label, poids latent ou métadonnée n'a été utilisé comme caractéristique. Les scripts et le protocole détaillé sont archivés dans :
- `phase0/audit_rotated_transfer_shortcut.py`
- `OMEGA_F1_ROTATED_TRANSFER_SHORTCUT_AUDIT_2026-12-15.md`

**Conséquence : le contraste actuel rotated/non-rotated est confondu avec une signature observable dans les covariables.** Le diagnostic multiclasses précédent proche du hasard ne détectait pas ce raccourci binaire spécifique. Le split transfer v2 ne peut pas servir de preuve de transfert compositionnel.

## Limites non levées
1. Le contrôle API n'est pas une isolation mémoire/processus contre un code malveillant.
2. La séparabilité source/dev/transfer sur les seules covariables doit encore être auditée avec des détecteurs multiples et des intervalles de confiance.
3. Le générateur doit être corrigé pour rendre la distribution des entrées indépendante de la transformation cachée ; transformation et famille de tâche doivent être échantillonnées indépendamment.
4. Le terme bilinéaire reste une seule famille synthétique ; il ne suffit pas à démontrer une généralisation compositionnelle large.
5. Les seuils de succès, métriques, budgets complets et marges de non-infériorité restent à préenregistrer.

## Décision
Phase 0 v2 est **implémentée et testée localement** comme banc logiciel, mais son transfert est désormais **RÉFUTÉ comme contraste non confondu**. Ne pas implémenter le runner d'apprentissage et ne pas entraîner. La prochaine étape est une v3 du générateur et un audit indépendant de ses distributions ; toute exécution d'apprentissage nécessitera une autorisation distincte.

## Statut RAVI-2
- **DÉMONTRÉ** : ordre prédiction→révélation de label imposé par l'API évaluateur dans les tests.
- **CALCUL EXACT** : rotation orthogonale conjointe préserve le produit scalaire.
- **SIMULÉ** : diagnostic covariables seules ; classification des deux profils de transfert atteint 98–99 % à 64 pas avec deux ensembles d'arbres.
- **RÉFUTÉ** : le contraste actuel rotated/non-rotated est un test propre de transfert compositionnel.
- **INDÉTERMINÉ** : absence générale de raccourcis v2, transfert causal après correction, acquisition et rétention F1.
- **NON EFFECTUÉ** : entraînement, mise à jour de poids, évaluation de transfert, runner F1.
