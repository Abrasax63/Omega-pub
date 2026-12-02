# Index global des résultats

**Version de l'index :** 0.4  
**Dernière mise à jour :** 2026-12-02  
**Rôle :** inventaire des résultats effectivement documentés dans Omega-pub.

## Navigation

- [Reprise des travaux Work — ARE jusqu'à C62 et programmes associés](OMEGA_WORK_2026-12-02.md) — résultats, échecs, registre de non-répétition et empreintes de dix archives contrôlées.

- [Guide de lecture](GUIDE_LECTURE.md) — parcours lecteur, vérificateur et contributeur.
- [Registre transversal](REGISTRE_TRANSVERSAL.md) — recherche par identifiant, domaine, mots-clés, statut, preuve et dépendances.
- [Référentiel des statuts](STATUTS.md) — définitions des statuts.

## Règle de lecture

Une ligne n'est ajoutée que lorsqu'une fiche dédiée existe dans le dépôt. Le statut scientifique est repris de la fiche source ; le statut de publication décrit la complétude du dossier public. Ces deux statuts ne sont pas interchangeables.

## Fiches de résultats présentes dans ce dépôt

| ID | Domaine | Énoncé / titre | Version | Statut scientifique source | Statut de publication | Fiche |
|---|---|---|---|---|---|---|
| BR-R90-01 | Mathématiques / Règle 90 | Noyaux et période récurrente | 0.1 | DÉMONTRÉ (fiche interne) | EXPÉRIMENTAL — audit détaillé à joindre | [Fiche](../02_MATHEMATIQUES/temps_regle90/BR-R90-01_NOYAUX_PERIODES.md) |
| BR-R90-02 | Mathématiques / Règle 90 | Uniformité Majority–Walsh avant repliement cyclique | 0.1 | DÉMONTRÉ (fiche interne) | EXPÉRIMENTAL — audit détaillé à joindre | [Fiche](../02_MATHEMATIQUES/temps_regle90/BR-R90-02_MAJORITY_WALSH.md) |

## Résultats non encore migrés

Les fiches originales CL-DYN-01/02/03/04 restent non migrées, bien que des sources candidates aient été retrouvées ; voir la [réconciliation CL-DYN](../02_MATHEMATIQUES/defauts_recollement/RECONCILIATION_CL_DYN_01_04.md). CL-H-01, CL-OBSINF-01, CL-REFL-01 et CL-HO-01 restent à récupérer depuis leurs fiches primaires. Voir aussi [l'état de migration mathématique](../02_MATHEMATIQUES/MIGRATION_ETAT.md).

Aucun résultat C4 ou SAT n'est déclaré ici comme résultat certifié. Les dossiers expérimentaux correspondants seront inventoriés séparément après récupération de leurs définitions exécutables et rapports de vérification.

## Dépendances

Les dépendances seront renseignées dans chaque fiche et reportées ici lorsqu'une vue transversale est utile. Une dépendance non vérifiée doit rester explicitement signalée.

## Registre de reprise des recherches Omega — 2 décembre 2026

Ce registre complémentaire indexe les preuves publiques disponibles sur des branches et PR, sans les confondre avec les fiches certifiées présentes dans main. La consultation des rapports n'est pas une réexécution indépendante.

### Politique de consolidation

- main : référence documentaire durable, résultats positifs et négatifs avec statut et source ; code admis seulement après audit, tests de non-régression et contrôle des dépendances.
- develop (à créer si nécessaire) : intégration contrôlée des mécanismes candidats.
- experiment/* : protocoles gelés, essais, traces, checkpoints et résultats exploratoires. Ne pas fusionner automatiquement les PR en brouillon ni les workflows expérimentaux.
- Avant chaque nouveau cycle : consulter ce registre, les rapports sources et les résultats négatifs ; ne pas réutiliser une cohorte consommée comme validation indépendante. Pour chaque entrée future : identifiant, hypothèse, protocole, référence, métriques par famille, coûts, limites, statut, prochaine question non résolue.
- Ne publier ici que des sources publiques ou explicitement autorisées ; ne pas migrer de contenu privé par défaut.

### Résultats et limites à conserver

| Référence publique | Observation documentée | Statut / conséquence |
|---|---|---|
| [PR #82](https://github.com/Abrasax63/Omega-pub/pull/82) | Égalité local/global sur 325 468 cas dans le rejeu V19 ; divergence de projecteurs à examiner. | CALCUL EXACT rapporté, périmètre fini ; contrat des projecteurs non résolu. |
| [PR #81](https://github.com/Abrasax63/Omega-pub/pull/81) | 8 tests locaux de vérification, dont rejet de fausse généralisation. | Validation logicielle rapportée ; collecte brute et intégration non établies. |
| [PR #250](https://github.com/Abrasax63/Omega-pub/pull/250) | 24/24 tests hors ligne annoncés ; [run de référence](https://github.com/Abrasax63/Omega-pub/actions/runs/45271761146). | Validation technique rapportée par la PR ; pas de nouvelle compétence autonome certifiée. |
| [PR #251](https://github.com/Abrasax63/Omega-pub/pull/251) | Préinscription FOUNDATIONS-01 ; pas de résultat revendiqué. | INDÉTERMINÉ ; conserver le brouillon. |
| [PR #249](https://github.com/Abrasax63/Omega-pub/pull/249) | SELF-TEACH-05 : 9/24 contre 9/24 ; mêmes diagnostics dans les deux bras. | Aucun gain démontré ; ne pas réutiliser la cohorte consommée. |
| [COUPLAGE-QWEN-01](https://github.com/Abrasax63/Omega-pub/blob/experiment/couplage-neuronal-qwen-2026-12-01/experiments/couplage_neuronal/output/verdict.json) | Scores exacts nuls ; gate false ; une graine, génération d'un token. | EMPIRIQUE négatif, diagnostic seulement. |
| [COUPLAGE-QWEN-02](https://github.com/Abrasax63/Omega-pub/blob/experiment/couplage-neuronal-qwen-2026-12-01/experiments/couplage_neuronal/output02/summary.json) | Chat natif : base 8/128 ; géométrie ciblée 9/128 ; A+B 3/64 puis 1/64. | EMPIRIQUE ; pas de gain global robuste, régression sur les tâches entraînées. |
| [COUPLAGE-QWEN-03](https://github.com/Abrasax63/Omega-pub/blob/experiment/couplage-neuronal-qwen-2026-12-01/experiments/couplage_neuronal/output03/summary.json) | Gate false. Base copie 8/16 (seuil 12/16 non franchi). Géométrie couche 11 : A 1→4/16, addition 11→6/16 ; couche 23 seule : exactitude inchangée. Couplage des deux couches : aucune interaction positive sur l'exactitude. | EMPIRIQUE négatif ; échec du contrôle positif, aucune attribution de compétence nouvelle. Ne pas promouvoir les checkpoints. |

Les trois rapports Qwen ont été lus directement dans le dépôt. Empreintes Git des blobs : QWEN-01 `f34cbee8cfd3a08554b327ffdfca38c6c74ad818` ; QWEN-02 `d0e44551682eb3f07f248139cb7647bbe30c4115` ; QWEN-03 `563d5279dd500320368ee991b1948854393ae28d`. Les résultats de PR sont des déclarations documentaires, pas des CI réexécutées lors de cette consolidation.

### Point de reprise

Le [protocole QWEN-03](https://github.com/Abrasax63/Omega-pub/blob/experiment/couplage-neuronal-qwen-2026-12-01/experiments/couplage_neuronal/PROTOCOL03.md) impose en cas d'échec de cesser les répétitions sur ces checkpoints et de vérifier d'abord un contrôle positif élémentaire avec format natif, calibration séparée et perte supervisée sur les tokens assistant. Avant toute nouvelle expérience, confronter cette direction aux travaux ultérieurs disponibles ; ne pas supposer qu'elle reste inexplorée.

La [seconde tranche documentaire Work](OMEGA_WORK_2026-12-02.md) indexe désormais ARE jusqu'à C62, REORG-27D, PLASTICITÉ-05–08, COUPLAGE-05, ÉMERGENCE-02, BOUSSOLE-01/02 et LOCAL-14/15. Les originaux des archives, les autres cycles et les rapports CONSOLIDATION-DYNAMIC restent à transférer ou à vérifier ; aucune promotion de poids ni de code.

## Historique

- 0.1 — Création de l'index ; aucun résultat scientifique n'était déclaré.
- 0.2 — Ajout de deux fiches source BR-R90-01 et BR-R90-02, publiées à titre expérimental faute de transfert de leurs audits détaillés.
- 0.3 — Ajout du registre de reprise Omega et des références expérimentales publiques, sans promotion scientifique ni fusion de code.
- 0.4 — Consolidation documentaire des résultats Work récents jusqu'à ARE-C62 ; ajout du registre de non-répétition et des empreintes d'archives.
