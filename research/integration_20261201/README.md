# Omega — reprise vérifiée et couplage neuronal, 1 décembre 2026

**L'objectif global n'est pas atteint.** Ce lot comporte une expérience neuronale nouvelle, deux diagnostics sans nouvel entraînement, des recomptages de sources et une sauvegarde de reprise. Les résultats négatifs sont conservés. Aucun changement de `main`, fusion, tâche récurrente ou API payante.

## Résultat principal exécuté : INTEGRATION-01

Le couplage protection géométrique × réparation compacte réduit l'erreur finale, mais ralentit l'acquisition et échoue au critère préinscrit. **Statut : EMPIRIQUE pour les observations ; RÉFUTÉ pour l'hypothèse quantitative sur ce protocole.** Aucune réfutation générale d'Omega.

16 réseaux de départ, huit graines appariées par régime, sept bras, huit transitions : 112 trajectoires, 28 672 mises à jour comparatives et 4 800 de préapprentissage partagé. Noyau neuronal réel : MLP tanh, 1 284 paramètres modifiables ; entrées et tâches synthétiques, aucun Qwen exécuté dans cette expérience. Les deux régimes d'une même graine utilisent des générateurs reliés ; ne pas compter 16 graines indépendantes pour un effet universel.

MSE moyenne finale, plus bas = meilleur :

| Bras | Domaines relativement distincts | Domaines chevauchants |
|---|---:|---:|
| SGD | 0,106951 | 0,083480 |
| Protection géométrique seule | 0,100804 | 0,080875 |
| Réparation compacte seule | 0,098608 | 0,080825 |
| Couplage | **0,095287** | **0,078587** |
| Géométrie tournée + réparation | 0,098594 | 0,079921 |
| Réparation à résidus permutés + géométrie | 0,117528 | 0,093049 |

Sources primaires : [données résumées](factorial_summary.json), [protocole](PREREG.md), [script](run_factorial.py), `factorial_results.json.gz` pour tous les résultats par événement et tâche.

Le couplage réduit la MSE de **10,91 % / 5,86 %** contre SGD, avec 8/8 victoires par régime. Mais il ne conserve qu'environ **84,9 % / 74,0 %** du progrès d'acquisition SGD, sous le seuil de 90 %. Face à chaque mécanisme isolé, le seuil de gain de 5 % n'est pas conjointement franchi. Interaction additive moyenne **−0,002826 / −0,000367**, intervalles bootstrap descriptifs entièrement négatifs : gains partiellement redondants, pas de super-additivité observée. Ces intervalles portent sur huit graines, sans correction de multiplicité ni réplication externe.

Intervention causale avant/après chaque réparation : l'erreur des anciennes tâches diminue en moyenne, mais celle de la tâche courante augmente dans **64/64 événements par régime** du couplage. Ce n'est pas une simple comparaison de trajectoires. Le témoin qui calcule puis jette la réparation donne des poids exactement identiques à la protection seule. Les 112 modèles sauvegardés ont été rechargés et leurs **1 008 pertes finales recomputées sans écart** : [audit](saved_weight_audit.json).

Les poids finaux s'évaluent sans banque ni correcteur à l'inférence. Cela établit que ces résultats fonctionnels sont portés par les poids obtenus, **pas** que le modèle a appris à gérer lui-même ses transformations. La protection, la sélection et la réparation restent des procédures externes pendant l'acquisition. Le schéma de normes de pas fourni par la trajectoire SGD est également une ressource expérimentale externe.

## Contre-épreuve exécutée : INTEGRATION-02

Hypothèse : préserver la fonction courante au premier ordre par projection de la réparation sur un noyau de Jacobienne permettrait de conserver le bénéfice ancien. **Le seuil conjoint échoue.** Sur 16 états sauvegardés, sans nouvel entraînement, les dommages courants sont réduits de **86,9 % / 85,2 %**, mais il ne reste que **21,4 % / −3,5 %** du bénéfice ancien. La réduction négative signifie une dégradation moyenne. À norme identique, la direction projetée ne bat la simple contraction scalaire sur le bénéfice ancien dans aucune des huit graines de chaque régime.

La contrainte est presque exacte pour la prédiction linéaire locale sur les 16 ancres ; des écarts fonctionnels persistent sur les audits non utilisés pour calculer la Jacobienne. **Une géométrie localement stable n'est pas une garantie fonctionnelle globale.** Cohorte déjà consommée : diagnostic explicatif, pas confirmation indépendante. [Protocole](JACOBIAN_PREREG.md), [données](jacobian_results.json), [script](diagnose_jacobian.py).

## Meilleur mécanisme réutilisable retrouvé

La covariance cumulative des activations utilisée pour filtrer la lecture est le candidat opérationnel le plus étayé parmi les LOCAL04–06 recomptés ici. LOCAL06 : réduction NMSE vs SGD plastique **20,38 % / 10,92 %**, 16/16 victoires par régime ; LOCAL05 : **18,81 % / 12,35 %**, également 16/16. LOCAL04 montre que le témoin covariance d'entrées est meilleur en moyenne que les moments de gradients proposés. **EMPIRIQUE local**, sur caractéristiques issues de 64 canaux d'un bloc Qwen et tâches synthétiques. Cela n'établit ni apprentissage du Qwen complet, ni avantage des poids préentraînés sur des caractéristiques aléatoires dans tous ces protocoles. [Recomptage](local_reaudit.json), [calcul indépendant des résumés](audit_local_sources.py).

LOCAL06 ne valide pas le transport de covariance ; LOCAL11 ne valide ni sélection active ni super-additivité ; LOCAL12 ne valide pas son invariant relationnel proposé. REORG21/21b valide un meilleur alignement affine dans le MLP, mais échoue au critère de compression à 32 ancres. Un alignement utilisant un suffixe historique est un diagnostic d'accessibilité, pas une réparation intrinsèque. Les scripts d'audit REORG21 et LOCAL11 ont été réexécutés sur les archives, sans nouvel apprentissage ; 27 manifestes retrouvés sont cohérents : [contrôles](manifest_checks.json). Les empreintes seules ne certifient pas les conclusions.

## Qwen entier : audit et nouveau diagnostic, sans appel au modèle

Sources privées conservées sur [la branche de préservation](https://github.com/Abrasax63/Omega-/tree/experiment/omega-research-preservation-2026-12-01/research/preservation_20261201). Les données privées restent dans ce dépôt privé.

MQ-RECOVERY02, [run 46699073397](https://github.com/Abrasax63/Omega-/actions/runs/46699073397), artefact 15515925918 : **480 tableaux d'activations recomptés**, écart maximal 6,46e-9 avec les coordonnées archivées. Le critère descriptif initial est retrouvé, sur 29/32 paires admissibles. La lecture correcte de chiffres forcés tombe à 9/58 quand la source cible et l'état terminal sont échangés, contre 56/58 et 52/58 pour les deux contrôles. Cela ne départage pas relecture du contexte et stockage distribué. Zéro nouvel apprentissage ; aucune compétence certifiée.

Diagnostic supplémentaire **RECOVERY02-PROBE**, préspécifié avant son calcul, sur la cohorte déjà étudiée : lecture linéaire ajustée sur trois groupes d'objets, test sur le quatrième, quatre plis. Sur la dernière couche et les 64 cas sans filtre d'admissibilité : **61/64** propres, **61/64** après échange local, **7/64** après échange de la source cible, **59/64** pour chacun des contrôles, **3/64** pour échange complet. Maximum des vingt témoins à labels d'ajustement permutés : **36/64**. Le critère diagnostique est franchi. Il existe donc ici une information linéairement lisible transférant entre les quatre groupes, au-delà de la seule projection sur un axe propre à chaque paire. Cette sonde externe ne constitue pas un nouveau mécanisme interne de Qwen, ni une nouvelle cohorte, ni une réplication indépendante.

MQ-COOPERATION01, repeat/t8 : **680 sorties reclassées**, zéro divergence. Le critère d'interaction AC est retrouvé dans cet artefact (9 pertes excédentaires, contre −1 pour le contrôle aléatoire, 5 groupes positifs). Mais le score de base d'inversion n'est que 5/34 et certaines ablations l'améliorent. Cela établit une interaction causale non additive dans ce test, **pas une synergie d'apprentissage validée**. Les trois autres artefacts de ce run n'ont pas été recomptés ici.

## FOUNDATIONS, mémoire et couverture

PR251 toujours brouillon, ouverte, non fusionnée, tête `6fdd50b04d363b20fe2c6f06454045c8ef6cf2e0`. À cette tête, [CI teacher](https://github.com/Abrasax63/Omega-pub/actions/runs/45491673846) et [CI intégration hors ligne](https://github.com/Abrasax63/Omega-pub/actions/runs/45491683546) réussies ; jobs et étapes vérifiés. Localement : 8 tests teacher réussis après restauration de la dépendance sensor au commit public épinglé, 3 tests de contrat SFT atomique réussis. L'échec initial d'import local est conservé. Aucun entraînement FOUNDATIONS lancé. Une CI verte ne prouve pas disponibilité d'un corpus neuf complet, séparation de toutes les cohortes historiques, faisabilité de toutes les compositions ou apprentissage effectif.

Le contrat vérifie identité canonique des graphes, triples et quotas entre lots fournis ; il ne certifie pas l'absence de contamination du préentraînement. Les interfaces SFT historiques concernent SmolLM2/LoRA Python et des contrats atomiques distincts, pas une chaîne prête à entraîner automatiquement Qwen. Ne pas réutiliser un holdout consommé comme validation neuve.

42 fichiers sources ont été récupérés, dont REORG01–21 et LOCAL01–12, ainsi que CONSOLIDATION02/03. L'espace « Omega — Apprentissage autonome » a été lu et son instantané préservé. **Récupéré n'est pas revérifié intégralement** : les expériences anciennes et leurs checkpoints n'ont pas tous été rejoués ; toutes les branches/PR/conversations et la base historique de mémoire ne sont pas couvertes. CONSOLIDATION02/03 fournit notamment des limites de liaison rôle/objet, pas une preuve de compétence relationnelle robuste.

## Coûts, reprise et distance à l'objectif

INTEGRATION01 : environ **20,96 s** de calcul de script dans cet environnement, incluant audits et sauvegardes ; mesure non isolée par méthode. 1 284 paramètres, soit 5 136 octets de poids float32. Le couplage ajoute **5 324 octets** de préconditionneurs et **2 048 octets** de traces, hors schéma de normes SGD, gradients, pools, données, optimiseur initial, audit, copies et états temporaires. La mémoire totale n'est donc pas égale à celle du noyau seul. Pic RSS et compteurs dans [factorial_summary.json](factorial_summary.json). Le diagnostic Jacobien matérialise des matrices 64×600 ; son calcul n'est pas gratuit. Énergie, carbone, FLOP et tokens de l'assistant **non mesurés**. Zéro token d'inférence LLM nouvellement généré dans ce lot. Aucun gain de coût global n'est démontré.

[Suivi longitudinal](competence_longitudinal.csv) : 896 événements, pertes anciennes/courantes, dérive interne, paramètres et ressources auxiliaires. Réorganisation interne et changements de poids sont observables ; recomposition inédite, généralisation hors distribution, réduction du coût d'acquisition et réplication indépendante de l'ensemble restent **INDÉTERMINÉS**. La perte fonctionnelle ancienne reste non nulle. Pas de pourcentage artificiel d'avancement de l'objectif.

Décision : réutiliser la covariance cumulative comme témoin fort et les diagnostics causaux comme instruments de mesure ; ne promouvoir ni le couplage actuel ni la projection Jacobienne. Garder trois pistes : protection/plasticité sur noyau réel ; reconstruction compacte avec interventions ; découverte d'invariants transférables avec contrôles négatifs. Le prochain test doit écarter les conflits de fonctions du générateur avant d'accumuler de nouvelles variantes de protection : [prochain protocole, non exécuté](NEXT_EXPERIMENT.md).

Reprise : `python hydrate.py`, puis `python analyze_factorial.py` et `python verify_saved_weights.py`. Les `.pt` sont des checkpoints de ce lot ; ne charger avec pickle que ceux dont l'origine et l'empreinte ont été vérifiées. Sources privées : utiliser le manifeste et `restore_bundle.py` de la branche privée. Les préinscriptions ont été enregistrées localement avant calcul, puis publiées avec les résultats ; **pas d'horodatage indépendant préalable revendiqué**.
