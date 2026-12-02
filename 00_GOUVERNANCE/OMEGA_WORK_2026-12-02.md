# Omega — reprise des expériences Work au 2 décembre 2026

**Statut : inventaire scientifique empirique, non certification indépendante.** Dix archives de la bibliothèque de recherche ont été ouvertes, leurs CRC ZIP contrôlés et SHA-256 calculés sur les octets. Les conclusions ci-dessous sont tirées des rapports présents dans ces archives, sans réentraînement ni réexécution des audits. Les archives originales ne sont pas encore déposées ici ; les empreintes permettent de retrouver et vérifier les copies. Les résultats négatifs sont conservés. Aucun poids de modèle promu.

## Dernier état ARE : C62

Le réseau expérimental possède 649 paramètres ; aucun Qwen n'a été exécuté dans C56–C62. Les algorithmes et codes de tâches sont externes ; aucun apprentissage autonome de l'algorithme n'est établi.

| Cycle | Résultat et verdict |
|---|---|
| C1–C56, audit | Le rapport d'intégrité déclare 17 archives, 2529 entrées, 2511 éléments de manifeste, 0 écart de manifeste ; ce contrôle historique n'a pas été refait dans cette consolidation. |
| C56 | Famille cubique : axes/sémantique/réflexion, maîtrise absolue 3/8, 4/8, 2/8 ; stricte 0/8, 1/8, 0/8. Seconde famille : absolue 7/8, 8/8, 8/8 ; stricte 5/8, 6/8, 6/8. Deux gates composites échoués : ne pas promouvoir le codage sémantique comme universel. |
| C57 | 96 problèmes convexes sur têtes de lecture existantes ; sur représentations finales cubiques, 17/24 bornes duales >1.001, 7/24 bornes supérieures <=1. Incompatibilité numérique pour ces représentations et critères, pas impossibilité du réseau. Gate échoué. |
| C58 | 816 positions, 48 segments ; sélection par calibration 19/48 strict contre 16/48 final, descriptif. Gate cubique échoué. Audit C57–58 rapporté : 5184 NMSE, aucun verdict modifié. |
| C59 | Hypothèse d'un bloc isolé rejetée ; secondaire tous paramètres 8/8 absolu, 7/8 strict. |
| C60 | Contrôle d'apprentissage conjoint frais : 8/8 absolu, 5/8 strict relatif à l'ancienne base ; exposition inégale ; test partagé avec C59. |
| C61 | Tangente amortie conjointe : 7/8 strict contre 0/8 Adam, données anciennes ou fraîches. Gate principal franchi sur ces graines. Coût CPU anciennes données 6.0177 s vs 2.1335 s ; 16 corrections vs 128 pas Adam, pas égalité de coût. Audit C59–61 : 1632 mesures test + 1056 dev, 0 écart de gate rapporté. |
| C62 | 8 nouvelles graines, coût CPU des interventions comparable. Absolu/strict : inchangé 4/1 ; Adam 5/3 ; tangente 8/5 ; mixte 8/5 (sur 8). Gate principal échoué (strict <6 et égalité avec mixte) ; gate coût CPU franchi. Pas de promotion de la consolidation stricte. |

C62 — NMSE nouvelle tâche IID/OOD : inchangé .208876/.372928 ; Adam .031913/.311948 ; tangente .011468/.133167 ; mixte .017933/.167115. Tangente meilleure qu'Adam 8/8 sur les deux mesures. CPU intervention : 5.374620/5.382210/5.498726 s pour tangente/Adam/mixte ; 128/2709/1105 mises à jour (75 corrections tangentes dans mixte). Les expositions diffèrent, temps de préparation, warmup, évaluation, sauvegarde et audit exclus de l'appariement. Audit C62 rapporté : 544 mesures, 0 dépassement de tolérance et 0 écart de gate ; 40 checkpoints. Pas de parité FLOP/énergie, ni curateur indépendant.

**Point de reprise C63 :** proposé mais non exécuté dans la dernière archive lue. Isoler l'ordre temporel d'un multiset fixe de corrections Adam/tangente (précoce/tardif/alterné), mêmes lots et comptes, cohorte prospective, seuils stricts de rétention et acquisition. Vérifier si une session plus récente l'a déjà réalisé. Cette proposition n'autorise ni nouvelle exécution automatique ni répétition des balayages antérieurs.

## Autres programmes Work

| Programme | Résultat rapporté et portée |
|---|---|
| PLASTICITÉ-05–08 | 05 sans gate contre joint et ridge ; 06 réutilisation gelée 22/24 en compatible, 0/24 mixte et indépendant, ridge adaptatif meilleur en compatible. 08 : avec 64 exemples, 703 paramètres, 12 graines, NMSE ID .0595477 vs .0959619 (-37.95%), OOD .0966684 vs .1571612, aucune ancienne fonction dégradée de >.02 sur 72. Gate passé à 64, échoué à 16. Construction externe de sous-espace fonctionnel, pas de validation Qwen. Coûts complets non appariés. |
| REORG-27D | Alternance vs blocs : MSE macro -89.52% (distinct), -91.65% (professeur conditionné), 8/8 victoires chacun. Maîtrise simultanée distinct 0/8 à budget primaire, 7/8 en mixte prolongé ; conditionné alternance 8/8. Même multiset et pas pour comparaison primaire, accès équilibré privilégié à toutes tâches. Pas de nouveauté algorithmique ni apprentissage autonome. |
| COUPLAGE-05 | 7 critères préinscrits passent sur 24 graines ; L 174 paramètres, X 176 ; NMSE finale .036129 vs .081512 (-55.68%), 96/96 maîtrises et 69/69 acquis conservés. 140/144 milieux maîtrisés contre 12/144 dans un monde alternatif indistinguable au train ; 2 régressions >.02 pour L. Architecture et contexte affine imposés, replay étiqueté. Ne pas confondre contre-épreuve d'identifiabilité et changement arbitraire de distribution. |
| ÉMERGENCE-02 | Scalaire 1505 paramètres : 100% tous tests et deux OOD, 5/5 gates par ordre ; décomposition et alignement attentionnel imposés. Latent 1479 : profondeur 3, 69.17% mixte, 79.53% curriculum ; 0/5 gates complets pour chaque ordre. Témoin dense 1531 : 52.86%/51.20%. Diagnostic direction moyenne vs ridge 77.03%/21.72% sur réplication appariée, sur modèles fixés. Pas d'abstraction spontanée générale démontrée. |
| BOUSSOLE-01/02 | JVP prédiction de dérive, Spearman .979861 vs .336806 gradient de perte ; gates 2/12 et 4/12 (compatible seulement). Projection douce : compromis acquisition/oubli. Ne pas promouvoir en politique universelle ; invariance seulement sous permutations signées transportées, pas toute transformation. |
| LOCAL-14/15 | LOCAL-14 gate échoué. LOCAL-15 gate local réussi W=1%, V=10% : erreur logarithmique médiane -64.14% vs Gram historique, 14/16 checkpoints (8 graines, 2 niveaux de bruit) ; pas de supériorité pour W=V=1% ni V=5%. Perturbations synthétiques sur bloc extrait de Qwen, pas mises à jour d'apprentissage ni gain sémantique global. |
| CONSOLIDATION-DYNAMIC | Rapports sources récents non retrouvés sous forme exploitable lors de cette tranche ; ne pas reprendre les scores conversationnels comme résultats vérifiés. C1–62 contient néanmoins des essais de consolidation stricte, documentés ci-dessus. |

## Registre de non-répétition (synthèse du registre C1–C56, actualisée par C57–C62)

SUSPENDRE : projections dures de Jacobien et conflits de gradients (F01) ; recyclage/fusion/rewind statiques (F03) ; balayages de taille de pas et garde du pire cas (F08) ; réarrangement de curriculum sans hypothèse causale (F09) ; récurrence partagée et routage/multi-sorties (F10) ; balayages de résistance douce et ancrages (F13).
DIAGNOSTIC SEULEMENT : sondes et recombinaison externes (F04), prédiction d'interférence (F14), compression/transport de traces (H01), et faisabilité de têtes/interpolation C57–58.
CONDITIONNEL : code sémantique (F02), diversité/rang (F05), contrôle couche par couche uniquement avec hypothèse distincte (C59).
TÉMOINS DE RÉFÉRENCE : normalisation de pertes (F06), corrections tangentes (F07 ; C61/C62), Adam, mixte, alternance et replay avec comptes de coûts et expositions. Aucune supériorité générale affirmée.
INVARIANTS LOCAUX : biais clé constant annulé dans softmax standard (F11) ; nullspace de lecture linéaire immédiate (F12). Vérifier hypothèses architecturales ; pas de garantie de rétention fonctionnelle.
SOURCES BRUTES REQUISES : historique complet Qwen et autres familles non auditables à partir des résumés seuls (H02). Ne pas prétendre avoir audité exhaustivement tous les cycles.

Préflight obligatoire : famille et antécédents ; différence causale ou réplication indépendante ; critère de réfutation et arrêt ; contrôle positif de capacité ; jeux gelés et séparation ; coûts complets ; maîtrise absolue distincte de rétention stricte ; conservation de toutes les graines et résultats négatifs.

## Manifestes des 10 archives contrôlées dans cette consolidation

Les noms et SHA-256 correspondent aux archives originales retrouvées dans la bibliothèque. CRC valide pour chacune. Ces références ne sont pas des liens de téléchargement GitHub : les archives brutes et checkpoints n'ont pas été transférés. Les rapports internes sont identifiés pour une future reprise.

| Archive | SHA-256 | Rapport source |
|---|---|---|
| OMEGA_AUDIT_C1_C56_2026-12-02.zip | dd1e57375e02e4cee0714995d1426dfb0e847324a1c4230f375132e8797df2cf | are_c56/RESEARCH_STATE.md ; omega_audit_2026-12-02/NON_REPEAT_REGISTRY.json ; integrity.json |
| OMEGA_ARE_C57_C58_2026-12-02.zip | 06216742d321b698ece7e46cfb2c138ce1d8e63731fd747d5b9973a27ae5f1ab | are_c57/RESEARCH_STATE.md ; VALIDATION.json |
| OMEGA_ARE_C59_C61_2026-12-02.zip | 8d055dcd31f814603c54734560602dd0f35bc946cb61fd2335d819215185c135 | are_c59/RESEARCH_STATE.md ; VALIDATION.json |
| OMEGA_ARE_C62_2026-12-02.zip | 1bb9d0fd6d59c02d62e04ae70109fef15b3306ef211a6bf9d91f2ccbf5ce2f2c | are_c62/RESEARCH_STATE.md ; VALIDATION.json |
| omega_plasticite05_08_2026-12-02(1).zip | 34ce7eec60bfa56ec803c799bbd5e70f943ea18a3218ce0ba6f15210e7eebb56 | omega_plasticite05/README.md |
| Omega_REORG27D.zip | 25f5f77d118ce9356f50fad33f712fcbecd2a40322f3ae22f2fe800af5d99f2f | README.md |
| Omega_COUPLAGE05.zip | 5b1bd2e3d790e6204173ab3c44dc28571493b1219b13872b3971a94f2404d884 | RESULTATS.md |
| OMEGA_EMERGENCE02_2026-12-02.zip | dd007461b6714616c9e9b91f8dbf8d9e8d8f1963e26b1a03196a788cd7be60cb | README.md |
| Omega_BOUSSOLE_01_02_2026-12-01.zip | ebeb571b68d67034f7cd2a27e3376dafe48b45677b17f5a1e7626511cda102f0 | README.md |
| Omega_LOCAL14_15_2026-12-02.zip | 1a5d4ab54e2171bb22e52e44c214cee0b90ed7c5c2e0ebeaa468a6cac4e18f36 | DECISION.md ; results.json ; results15.json |

## Admission dans le socle technique

Aucun code, checkpoint, workflow ou poids n'est fusionné par cette opération documentaire. L'intégration en develop exige sources exécutables, tests reproduits, dépendances explicites et audit des coûts. Une admission dans main requiert non-régression et statut scientifique documenté. Les travaux privés ne sont pas transférés sans autorisation. Lire aussi [index global](INDEX_GLOBAL.md), notamment les résultats Qwen publics négatifs. Toute nouvelle session doit d'abord contrôler les résultats plus récents et conserver les contre-exemples.


## Transfert et contre-audit — 2 décembre 2026 (seconde tranche)

Les trois archives originales PLASTICITÉ-01 à 08 sont maintenant présentes sur la [branche d'archives](https://github.com/Abrasax63/Omega-pub/tree/archive/work-2026-12-02/08_ARCHIVES/work/2026-12-02), au commit [a64c0b7](https://github.com/Abrasax63/Omega-pub/commit/a64c0b7e3520b8716470056a8ef1bb50dbb10fd4). Les objets Git, tailles et empreintes ont été comparés aux octets originaux puis relus depuis GitHub.

| Archive | Octets | SHA-256 |
|---|---:|---|
| [PLASTICITÉ-01–03](https://github.com/Abrasax63/Omega-pub/blob/a64c0b7e3520b8716470056a8ef1bb50dbb10fd4/08_ARCHIVES/work/2026-12-02/omega_plasticite_2026-12-01.zip) | 179694 | 5e832497798772dc78268d9fda7e71967670103be7bfc8758151bd1e7c5f986d |
| [PLASTICITÉ-04](https://github.com/Abrasax63/Omega-pub/blob/a64c0b7e3520b8716470056a8ef1bb50dbb10fd4/08_ARCHIVES/work/2026-12-02/omega_plasticite04_2026-12-01.zip) | 60517 | 5fe5975b1eb0a6b56840b1b004829d9ff0a53d029b96c46a7bd5cca6d93e8112 |
| [PLASTICITÉ-05–08](https://github.com/Abrasax63/Omega-pub/blob/a64c0b7e3520b8716470056a8ef1bb50dbb10fd4/08_ARCHIVES/work/2026-12-02/omega_plasticite05_08_2026-12-02.zip) | 416709 | 34ce7eec60bfa56ec803c799bbd5e70f943ea18a3218ce0ba6f15210e7eebb56 |

Contrôles locaux exécutés sur copies (sans entraînement) : CRC ZIP valides ; compilation Python des trois séries PLASTICITÉ et de C62 réussie ; empreintes des scripts préenregistrés contrôlées ; logs PLASTICITÉ-08 initial/final identiques ; recalcul NumPy sur 144 trajectoires enregistrées : 60 comparaisons et 12 verdicts, tous concordants, seul functional à 64 exemples franchit le seuil. Il s'agit d'un recalcul des mesures enregistrées, pas d'une réplication du modèle. C62 : exécution du script d'audit d'origine sur les checkpoints conservés, 544 mesures recalculées, écart absolu maximal 9.401049623526669e-7, 0 hors tolérance, 0 divergence de verdict. Ce dernier contrôle est une réexécution de l'audit existant et non une réplication indépendante de l'entraînement. Les huit autres ZIP du manifeste initial (ARE, REORG, COUPLAGE, ÉMERGENCE, BOUSSOLE, LOCAL) restent disponibles en bibliothèque mais ne sont pas encore transférés faute de canal de transfert binaire pour leurs fichiers ; ne pas prétendre qu'ils sont présents sur GitHub. Les rapports CONSOLIDATION-DYNAMIC restent à retrouver. Pas d'intégration de code neuronal ou de poids, pas de nouveau run d'entraînement.

