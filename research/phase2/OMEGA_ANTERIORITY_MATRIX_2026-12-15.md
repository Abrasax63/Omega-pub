# Omega — Matrice d’antériorité des mécanismes neuronaux
**État au 15 décembre 2026 — audit documentaire, sans nouvelle exécution**

## 1. Objet et règle de lecture

Cette matrice vise à empêcher la répétition d’expériences déjà réalisées et à distinguer :
1. un mécanisme effectivement intégré au noyau ;
2. une intervention externe qui rend une compétence accessible ;
3. une preuve analytique sur un modèle construit ;
4. un résultat empirique limité à une architecture synthétique ;
5. une capacité encore non démontrée.

Les verdicts ci-dessous reprennent les rapports archivés. Ils ne constituent pas une réexécution ni une certification RAVI-2 nouvelle. « Non démontré » ne signifie pas « impossible ».

## 2. Matrice d’antériorité

| Axe / mécanisme | Antériorités retrouvées | Ce qui a été observé | Limite décisive | État pour l’objectif Omega |
|---|---|---|---|---|
| Acquisition incrémentale et rétention | REORG-01–03 ; campagnes replay ; expériences 9e/11e/13e opération ; ELASTICITY-08 | Plusieurs variantes d’acquisition, replay et rétention ont été mesurées. ELASTICITY-08 rapporte 9 récupérations parmi 12 compétences perdues sur le réseau 649 paramètres, avec 30/33 présentes à la fin ; contrôle indépendant 0/33. | Les résultats ne démontrent ni acquisition cumulative illimitée ni mécanisme intrinsèque général. Les expériences de replay et d’interférence ont déjà exploré la conservation sous ajout de tâches. | **Déjà exploré**. Ne pas refaire une simple comparaison récupération/replay. |
| Récupération d’une compétence devenue inaccessible | ELASTICITY-08 ; REORG-15b ; REORG-17/17b | Une compétence ancienne peut redevenir fonctionnellement accessible après certaines interventions ou mises à jour. REORG-15b et REORG-17/17b montrent qu’une lecture ou réparation d’interface peut restaurer une partie de l’accès. | Certaines procédures utilisent une tête initiale sauvegardée, des ancres, du transport ou une réparation post-apprentissage. Elles ne démontrent pas une récupération spontanée par le noyau. | **Effet empirique circonscrit**, autonomie non démontrée. |
| Préservation des représentations / interfaces | REORG-15 ; REORG-15b ; REORG-17 ; REORG-17b | L’alignement et le transport d’interfaces peuvent réduire une partie de l’erreur ancienne ; REORG-17b confirme un effet local sur graines inédites. | Les seuils globaux simultanés de rétention/acquisition ont échoué pour les candidats évalués ; coût total et ressources auxiliaires non appariés ; stabilité multi-tâches et transfert Qwen indéterminés. | **Mécanisme partiel étudié**, pas de solution générale. |
| Plasticité structurelle / réallocation de capacité | PLASTICITÉ-05–08 ; ARE-C34–36 ; C67b ; C70 ; REORG-04 | Réemploi de sous-espaces et réallocation de canaux étudiés ; certains résultats positifs dans des cadres contraints. | La transposition en remplacement de canaux actifs échoue à la préservation dans C67b ; libération approchée de canaux échoue à la rétention ; C70 : 0/8 au transfert principal dans les bras rapportés. | **Déjà largement exploré**. Ne pas présenter le réemploi contraint comme plasticité autonome. |
| Composition / recombinaison de compétences | ARE-C28/C29 ; COUPLAGE-05 ; ÉMERGENCE-02 ; SUPERVISION-04 | Composition fournie extérieurement réussie dans certains modèles construits ; calcul exact d’identifiabilité dans des hypothèses de fermeture ; réutilisation de sous-espaces avec têtes dédiées dans des cadres circonscrits. | La composition dépend souvent d’une structure, d’une décomposition, d’un pont ou d’un routage fourni. Les essais d’injection interne sur huit checkpoints C70 ont échoué deux fois ; les cas construits ne démontrent pas l’émergence autonome des structures. | **Recombinaison sous structure connue démontrée localement ; recombinaison autonome non démontrée.** |
| Sélection des compétences / routage | REORG-07/08b ; CONSOLIDATION-18 ; C34–36 ; expériences de sélection de la 11e opération | Des routeurs ou sélections externes améliorent certains scores ; le changement externe du régime d’observation peut résoudre un blocage synthétique ; la sélection externe du code a donné de meilleurs résultats que le code fixe dans l’expérience rapportée sur la 11e opération. | Les décisions dépendent d’un routeur, d’un oracle, d’un régime d’observation ou d’un code choisi hors du noyau. Les routeurs observables restent inférieurs au patch oracle dans CONSOLIDATION-18. | **Compétence de sélection interne non établie.** |
| Observabilité / boussole | omega_observable_extension ; cumulative observability ; operational/structural memory ; REORG-08b | Certaines stratégies de sondage améliorent la couverture ou le rang dans des conditions synthétiques. | Les gates globaux de mémoire/observabilité ont échoué ou ne sont pas robustes ; l’allocation oracle rétrospective n’est pas utilisable en ligne ; les changements de régime sont externes. | **Outils diagnostiques prometteurs, boussole autonome non certifiée.** |
| Consolidation durable | CONSOLIDATION-01–18 | Nombreuses variantes de consolidation, de mémoire structurelle, de routage et d’alternance ont été testées. | Les résultats restent circonscrits à des micro-modèles/systèmes synthétiques ; CONSOLIDATION-18 dépend d’un routeur externe ou d’un oracle ; consolidation cumulative sur Qwen non certifiée. | **Déjà exploré**, transfert au noyau réel non démontré. |
| Auto-modification du mécanisme d’apprentissage (« apprendre à mieux apprendre ») | SUPERVISION-01–04 ; REORG ; PLASTICITÉ ; CONSOLIDATION ; SELF-TEACH-04/05 | Des contrôles logiciels et des interventions supervisées ont été réalisés. SELF-TEACH-04/05 n’ont pas montré de gain d’apprentissage autonome sur les évaluations rapportées. SUPERVISION-04 établit certains résultats analytiques/construits, pas une amélioration autonome du noyau. | Aucune preuve retrouvée qu’un noyau modifie lui-même, à partir de son expérience, une règle ou procédure d’apprentissage, puis réutilise cette modification sur des tâches nouvelles non vues, à budget apparié et sans contrôleur externe. | **Verrou central encore ouvert.** |

## 3. Résultats négatifs à conserver comme contraintes

- REORG-15 : la correction cumulative améliore certains indicateurs de dérive, mais les critères simultanés de rétention et d’acquisition ne sont pas atteints.
- REORG-17 : le critère principal préfixé sur l’interface 2→3 échoue. REORG-17b confirme un effet local 1→2, mais l’objectif global 50 % de réduction d’oubli / 90 % d’acquisition par rapport à SGD est réfuté pour le candidat.
- REORG-08 : la sélection des observations ne résout pas la corrélation des traces ; REORG-08b montre qu’un changement externe de régime peut aider, pas que le modèle le conçoit lui-même.
- C67b / C70 : les résultats bornent les prétentions de réallocation et de méta-préparation ; ne pas réutiliser les résultats positifs de sous-espace comme preuve de remplacement sûr ou de transfert.
- SUPERVISION-04 : la composition exacte dans un modèle construit et l’échec d’injection interne sur checkpoints sont deux résultats distincts ; ne pas fusionner leurs portées.
- ELASTICITY-08 : la récupération 9/12 est un signal empirique intéressant, pas une preuve de mémoire intrinsèque, de récupération spontanée ou de consolidation générale.

## 4. Ce qui reste réellement indéterminé

Le manque principal n’est plus simplement de récupérer une compétence ou de préserver un score. C’est la chaîne causale complète suivante :

1. Le noyau détecte, à partir de ses propres erreurs et états internes, qu’une stratégie d’apprentissage actuelle est insuffisante.
2. Il construit ou sélectionne une modification de son mécanisme d’apprentissage/organisation sans recevoir de solution, de règle, de routeur ou de structure cible d’un contrôleur externe.
3. Cette modification est conservée comme changement fonctionnel du mécanisme, et non comme simple mémorisation de la tâche.
4. Le noyau réutilise ce mécanisme sur une tâche nouvelle, non utilisée pour produire la modification.
5. Le gain est reproduit face à un témoin inchangé et à des contrôles de fuite/oracle, à budget de données, mises à jour, paramètres, mémoire et calcul comparable.
6. La modification ne provoque pas de régression disproportionnée sur les compétences antérieures.

Aucun rapport retrouvé ne démontre actuellement cette chaîne complète. Les étapes 1–6 sont une décomposition du verrou, pas des résultats expérimentaux.

## 5. Hypothèses concurrentes à départager — pas encore un protocole

- **H-A — adaptation du mécanisme :** l’expérience permet au noyau de construire une modification réutilisable de sa propre dynamique d’apprentissage ; le bénéfice doit apparaître sur des tâches nouvelles.
- **H-B — optimisation locale / fuite :** les gains observés viennent d’un meilleur réglage pour la tâche courante, d’une information externe, d’un oracle, d’une sélection de données ou d’un budget implicite supérieur ; aucun transfert robuste ne subsiste sur tâches inédites.
- **H-C — réorganisation d’état sans apprentissage de règle :** le noyau exploite autrement ses paramètres/représentations existants, mais n’apprend pas un mécanisme général d’apprentissage.

Ces hypothèses ne sont pas encore opérationnalisées. Il serait prématuré de choisir un nouvel essai avant de définir des observables qui les distinguent réellement.

## 6. Porte d’entrée obligatoire avant toute nouvelle expérience

Une nouvelle expérience ne sera admissible que si :
- elle ne reproduit pas une comparaison déjà faite (replay, récupération, transport d’interface, sélection externe, composition fournie, routeur/oracle) ;
- elle vise une étape non démontrée de la chaîne causale de la section 4 ;
- elle distingue au moins deux hypothèses concurrentes de la section 5 ;
- elle a un témoin inchangé, des contrôles d’oracle/fuite et un budget apparié ;
- elle teste un transfert sur tâches inédites et un contrôle de non-régression ;
- les sources, checkpoints, scripts, données et graines sont identifiés et hachés avant exécution ;
- elle dispose de critères d’arrêt et de verdict fixés avant le calcul.

Si l’un de ces points ne peut pas être satisfait, le statut reste **INDÉTERMINÉ / BLOQUÉ** et aucun entraînement n’est lancé.

## 7. Limites de cet audit

Audit documentaire fondé sur les rapports et synthèses actuellement retrouvés dans la bibliothèque et les éléments de continuité disponibles. Il ne constitue pas un examen exhaustif de tous les dépôts privés, toutes les branches Git, tous les checkpoints ni toutes les archives brutes. SUPERVISION-04 indique explicitement que certains dossiers bruts (notamment C15–17 séparés et C68–69) n’ont pas été confirmés comme consultables. L’intégrité d’une archive récupérée ne prouve pas l’authenticité historique du checkpoint ni la validité d’un résultat.

Les sources principales consultées :
- `Omega_Apprentissage_autonome_reconstruction.md` — synthèse REORG-01–08 et limites de récupération.
- `README(20261201-113839).md` — REORG-15/15b.
- `README(20261201-120252).md` — REORG-17/17b.
- `OMEGA_SUPERVISION04_2026-12-03.md` — antériorités ARE, PLASTICITÉ, composition, consolidation et limites d’archives.
- `OMEGA_SUPERVISION03.md` — audit antérieur, périmètre et limites de couverture.
- Rapports ELASTICITY-08, replay et interférence déjà référencés dans le dossier de Phase 2 ; leurs données primaires et checkpoints ne sont pas tous revalidés dans cet audit documentaire.

**Verdict de synthèse :** les axes récupération, rétention, transport/réparation d’interfaces, sélection externe, composition structurée et consolidation synthétique ont déjà fait l’objet de nombreuses expériences. La question la moins couverte et la plus directement alignée sur le cahier des charges directeur est l’acquisition autonome d’une amélioration du mécanisme d’apprentissage, suivie d’un transfert causal à des tâches nouvelles sous ressources contrôlées. C’est une direction de recherche à instruire, pas une découverte ni un protocole déjà validé.
