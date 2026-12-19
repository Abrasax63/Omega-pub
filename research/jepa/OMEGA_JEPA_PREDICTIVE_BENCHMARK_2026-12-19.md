# Omega × JEPA — banc prédictif compact et protocole discriminant

**Date : 19 décembre 2026**  
**Statut : générateur synthétique et tests d'intégrité implémentés ; aucun modèle JEPA ni expérience d'apprentissage exécuté.**  
**Branche isolée : `research/jepa-omega-benchmark-20261219`, créée depuis le head de la PR #255.**  
**Aucun changement de `main`, aucun poids Omega modifié.**

## 1. Décision issue de l'audit

Ne pas lancer directement l'A/C/E F1 existant comme preuve d'apprentissage autonome.

Le code F1 actuel a les propriétés suivantes :

- `phi` est persistant entre tâches et modifie le gain de gradient, le momentum et le clipping ;
- les quatre signaux sont calculés après feedback ;
- la transition de `phi` est produite par une fonction `G_omega` dont les matrices et biais sont fixés avant l'expérience ;
- le learner connecté est un prédicteur linéaire en ligne à quatre entrées.

Cela teste une adaptation de paramètres de règle par un contrôleur préconçu. Cela ne teste pas l'acquisition autonome d'une nouvelle stratégie, car la famille de modifications accessibles est déterminée par `G_omega`. L'A/C/E existant peut rester un contrôle mécanique, mais ne doit pas être présenté comme test décisif de la capacité Omega visée.

Autre correction méthodologique : le transfert strictement sans feedback ne peut pas mesurer l'utilité d'une règle de mise à jour. Le test principal doit donc comporter un budget de feedback intra-tâche identique et limité pour tous les bras. Un test zéro-shot sans feedback peut être conservé comme mesure secondaire distincte.

## 2. Question scientifique

Un système qui apprend un modèle prédictif latent du monde peut-il, à partir des erreurs de prédiction et des conséquences observées de ses actions :

1. découvrir qu'une procédure d'apprentissage existante est inadéquate ;
2. acquérir une modification fonctionnelle de cette procédure, non prescrite par un contrôleur fixe ;
3. conserver cette modification après réinitialisation de l'état rapide propre à la tâche ;
4. l'utiliser pour apprendre plus efficacement une dynamique appartenant à une famille jamais rencontrée ;
5. préserver les compétences déjà acquises, à coût total comparable ?

Le test porte sur l'acquisition et le transfert d'une **stratégie d'apprentissage**, et non sur la seule baisse de l'erreur prédictive d'une tâche source.

## 3. Banc prédictif minimal de type JEPA

### 3.1 Générateur synthétique implémenté

Fichier : `research/jepa/benchmark.py`.

Le générateur produit un état latent de dimension `obs_dim + 2`, projeté vers une observation de dimension `obs_dim` : les observations sont donc réellement partielles. Les quatre familles de dynamique sont :

- `linear` : transition linéaire stable ;
- `switching` : transition dont le régime dépend de l'état ;
- `delayed` : transition avec dépendance à l'état latent précédent ;
- `state_action` : effet de l'action modulé par l'état.

Les flux aléatoires de la dynamique et des actions sont séparés. Les épisodes exposent observations, actions, cibles futures et identifiant opaque ; ils n'exposent ni famille, ni matrices de transition, ni état latent. Les clés de tâche qui portent le nom de famille restent des métadonnées d'orchestration et ne doivent jamais être transmises à un apprenant.

Le manifeste sépare les familles de développement et de transfert, refuse tout chevauchement et possède une empreinte SHA-256. Le contrôle `enforce_feedback_budget` refuse les demandes dépassant le budget autorisé.

**Limite actuelle :** ce composant est un générateur de données et un garde-fou de protocole. Il n'implémente pas encore d'encodeur JEPA, de prédicteur latent, de régularisation anti-effondrement, de contrôleur d'action ou d'apprenant de stratégie.

### 3.2 Prédicteur latent compact — implémentation initiale

Fichier : `research/jepa/jepa_model.py`.

Le prototype comprend :

- un encodeur en ligne MLP qui projette l'observation courante ;
- un encodeur cible EMA, initialisé par copie et mis à jour après chaque pas d'optimisation ;
- un prédicteur MLP conditionné par la représentation courante et l'action ;
- une cible stop-gradient : l'embedding de l'observation suivante fourni par l'encodeur cible ;
- une perte de prédiction MSE dans l'espace latent ;
- une pénalité de variance minimale et une pénalité de covariance hors diagonale sur les embeddings en ligne, pour empêcher la solution constante.

La régularisation est de type VICReg (variance/covariance), pas une implémentation de SIGReg ni une reproduction complète d'I-JEPA/LeJEPA. Le modèle ne possède pas encore de masquage de blocs, de contexte multi-échelle ou de planificateur. Il s'agit d'un prédicteur latent JEPA-inspiré, volontairement réduit au problème de prédire l'effet futur d'une action.

**Correction du générateur :** un argument facultatif `dynamics_seed` permet de maintenir les matrices de dynamique et la projection d'observation fixes entre épisodes, tout en variant l'état initial et les actions. Sans ce contrôle, les matrices changent d'une graine à l'autre et le test confondait apprentissage prédictif et généralisation à de nouvelles dynamiques. Le comportement historique est inchangé lorsque cet argument est omis.

### 3.3 Objectif prédictif latent — spécification

L'encodeur (`e_theta`) transforme les observations de contexte en représentation (`h_t=e_theta(x_{<=t},a_{<t}))). Un prédicteur (`p_psi`) estime la représentation cible future :

```text
h_hat_(t+k) = p_psi(h_t, a_(t:t+k-1), k)
L_pred = d(h_hat_(t+k), stop_gradient(e_target(x_(t+k))))
```

Le modèle ne reconstruit pas les observations brutes comme objectif principal : il prédit une représentation de l'état futur, dans l'esprit JEPA.

Le futur modèle devra inclure un contrôle anti-effondrement et vérifier que les représentations conservent les distinctions nécessaires aux prédictions et aux choix d'action. La qualité prédictive seule ne suffit pas : mesurer également la capacité à distinguer les états qui conduisent à des conséquences différentes.

### 3.4 Séparation des états

Séparer explicitement :

- état rapide : paramètres nécessaires à l'adaptation à la tâche courante ;
- état prédictif : encodeur et prédicteur ;
- état de stratégie : procédure ou opérateur qui transforme expérience et erreurs en mises à jour ;
- état d'expérience conservé : modification candidate de stratégie, avec provenance et coût.

Une simple persistance de paramètres `phi` n'est pas une stratégie acquise si la règle qui les modifie reste fixée et si aucune alternative fonctionnelle ne peut être découverte.

## 4. Bras expérimentaux

Tous les bras reçoivent les mêmes observations, actions, feedbacks autorisés, tâches et budgets.

| Bras | Modèle prédictif | Procédure d'apprentissage | Rôle |
|---|---|---|---|
| A — fixe | JEPA compact | Règle fixe, état rapide réinitialisé par tâche | Baseline |
| B — F1 actuel | Même JEPA | `G_omega` fixe, `phi` adaptatif | Contrôle d'adaptation paramétrique préconçue |
| C — méta-optimiseur | Même JEPA | Règle apprise hors ligne sur tâches de développement | Contrôle fort de méta-apprentissage externe |
| D — stratégie acquise | Même JEPA | Le système construit et conserve une modification de sa procédure à partir des seules expériences source | Bras Omega candidat |
| E — placebo | Même JEPA | Modification de même taille/coût, mais permutée ou désalignée temporellement | Contrôle de spécificité |

L'oracle de meilleure règle peut être calculé hors compétition pour diagnostiquer la marge atteignable, sans être compté comme capacité du système.

Le bras D n'est admissible que si le code expose une modification identifiable, issue du flux d'expérience, et si le générateur de cette modification n'est pas un contrôleur fixe fournissant implicitement la stratégie à sélectionner. Si D est optimisé par un méta-optimiseur extérieur, il doit être reclassé comme C/F3, pas comme autonomie intrinsèque.

## 5. Séquence

1. **Développement** : valider générateurs, séparation des familles, stabilité des représentations, anti-fuite et fonctionnement des témoins. Aucun résultat de cette phase ne compte comme preuve.
2. **Acquisition source** : exposer A–E aux mêmes familles sources et au même budget. Seul le bras D peut produire une modification de stratégie à partir de son expérience.
3. **Gel** : figer et hacher le modèle, la stratégie acquise, les états persistants, le code et les données de source.
4. **Transfert** : présenter les familles réservées avec un nombre fixe et identique de feedbacks intra-tâche. Aucun méta-feedback, réglage externe, recherche d'hyperparamètres ou accès aux scores de transfert.
5. **Intervention** : sur D, évaluer la stratégie intacte, ablater uniquement la modification acquise, puis restaurer exactement le delta haché. Les autres paramètres et l'état rapide initial doivent être appariés.
6. **Rétention** : réévaluer les tâches sources antérieures et les compétences déjà acquises après transfert.
7. **Réplication** : reproduire sur graines et familles réservées indépendantes.

Un transfert zéro-shot sans aucune révélation de cible peut être ajouté, mais ne doit jamais remplacer le transfert avec feedback limité pour évaluer une règle d'apprentissage.

## 6. Mesures et contrôles

Critères principaux :

- aire sous la courbe de perte prédictive en fonction du nombre de feedbacks ;
- nombre de feedbacks nécessaire pour atteindre un seuil de prédiction fixé sur développement ;
- transfert agrégé par famille structurelle et par graine ;
- différence intact – ablation – restauration ;
- rétention des tâches antérieures ;
- coût total : paramètres, état persistant, données, mises à jour, opérations, mémoire et temps.

Contrôles obligatoires :

- split par famille structurelle, pas simple split aléatoire ;
- même budget d'observations et de feedbacks ;
- mêmes dimensions et budget de calcul autant que possible ;
- témoins de permutation et modification nulle/de même norme ;
- contrôle de fuite par identifiants, ordre, graines et covariables ;
- comptabilité de l'intégralité du coût du méta-apprentissage ;
- journal des prédictions avant révélation des cibles ;
- vérification indépendante des métriques et du générateur.

L'amélioration de la perte source n'est pas un critère suffisant. Un gain sans transfert, sans ablation/restauration ou à budget supérieur est classé comme local ou indéterminé.

## 7. Critère de succès pré-enregistré

Ne pas fixer un seuil arbitraire avant d'avoir validé le banc sur les seules tâches de développement. Avant l'ouverture du transfert confirmatoire, publier :

- marge minimale d'amélioration de l'AUC ;
- marge de non-infériorité de rétention ;
- nombre de graines et familles ;
- règle statistique et intervalle d'incertitude ;
- seuil d'équivalence du placebo ;
- budgets exacts et règle de calcul du coût.

Succès du bras D uniquement si :

1. il dépasse A, B et C sur le transfert structurel à coût total comparable ;
2. l'effet apparaît sur plusieurs familles réservées ;
3. l'ablation supprime le gain et la restauration le rétablit ;
4. la rétention reste dans la marge préenregistrée ;
5. le placebo ne reproduit pas l'effet ;
6. la provenance et l'isolation sont complètes.

Sinon : réfuté pour le candidat testé, ou indéterminé si la validité du banc, la puissance ou l'identifiabilité est insuffisante.

## 8. Réutilisation des travaux Omega

- CL-DYN / CL-OBSINF : spécifier ce que les observations partielles permettent réellement d'identifier ; vérifier la préservation des distinctions latentes.
- REORG : ne pas refaire les tests génériques de réorganisation ; réutiliser les contrôles d'intervention et les cas de saturation comme tests adversariaux de représentation.
- CONSOLIDATION : réutiliser les mesures d'interférence, de rétention et de récupération, sans relancer les campagnes déjà couvertes.
- BOUSSOLE : réutiliser les diagnostics d'observabilité et de changement de régime comme métriques/contrôles, pas comme oracle de sélection.
- PLASTICITÉ / ARE-C : ne pas présenter la réallocation de sous-espaces comme preuve d'une stratégie acquise ; garder les échecs C67b/C70 comme garde-fous.
- F1 : conserver B comme contrôle d'adaptation de paramètres par contrôleur fixe ; ne pas le requalifier en acquisition autonome.
- SUPERVISION-04 : conserver la distinction entre composition sous structure fournie et découverte autonome de structure.

## 9. Conditions de non-lancement

Ne pas exécuter le test confirmatoire tant que :

- le code du bras D ne distingue pas modification acquise et contrôleur prédéfini ;
- les familles de transfert ne sont pas gelées et hachées ;
- le contrôle C n'est pas opérationnel ou son absence explicitement justifiée ;
- le budget total n'est pas apparié ;
- l'ablation/restauration ne peut pas isoler la modification ;
- l'interface d'évaluation permet une fuite de cibles ou de métadonnées.

## 10. État de réalisation

- Audit statique du noyau F1 et du learner connecté : **effectué**.
- Constat que `G_omega` est fixe et que F1 ne démontre pas l'acquisition autonome d'une stratégie : **établi par inspection du code**.
- Récupération des rapports d'antériorité et du protocole A/C/E : **effectuée pour les fichiers identifiés dans la PR #255**.
- Spécification du banc JEPA compact et du protocole comparatif : **rédigée**.
- Générateur synthétique à état latent partiellement observé : **implémenté** dans `research/jepa/benchmark.py`.
- Tests du générateur, séparation des familles, reproductibilité, validation des entrées et budget de feedback : **9 tests réussis en local** dans `research/jepa/test_benchmark.py`.
- CI GitHub sur le commit des tests : **aucun statut de vérification retourné à cette vérification** ; ne pas assimiler cela à une CI verte.
- Prédicteur latent JEPA-inspiré (encodeur en ligne, encodeur cible EMA, prédicteur conditionné par action) : **implémenté** dans `research/jepa/jepa_model.py`.
- Anti-effondrement variance/covariance de type VICReg : **implémenté**, sans prétendre reproduire SIGReg.
- Tests locaux du générateur et du modèle : **12/12 réussis** avec Python 3.13.5, NumPy 2.3.5, PyTorch 2.10.0 CPU et pytest 9.0.0.
- Test de généralisation contrôlée sur une dynamique linéaire fixe, 5 initialisations indépendantes : réduction relative de perte de validation comprise entre **94,3 % et 98,7 %** ; moyenne **97,0 %**. Ces chiffres sont des mesures locales sur le banc synthétique, pas une validation externe.
- Écart de perte lorsque l'action est neutralisée : positif sur les 5 initialisations, moyenne **0,244** en MSE latente. Cela indique que le prédicteur exploite l'entrée action dans ce test, sans démontrer encore une compréhension causale générale.
- Écart-type latent minimal par dimension : environ **0,48 à 0,55** sur ces 5 essais ; pas d'effondrement constant détecté selon ce diagnostic.
- CI GitHub : **réussie** sur le commit `40a70571f438333c754723ab382374667cf5b21b` (workflow `JEPA predictive benchmark`, run #1, job `predictive-prototype`, conclusion `success`). Ce commit contient le générateur, le prédicteur et les 12 tests ; les commits documentaires et d'optimisation du workflow sont postérieurs.
- Bras A–E, stratégie D et contrôles d'apprentissage : **non implémentés**.
- Transfert entre familles structurelles, rétention, ablation/restauration de stratégie : **non exécutés**.
- Expérience confirmatoire : **non lancée**.
- `main` : **inchangée**.

## 11. Sources et antériorités

- I-JEPA : https://arxiv.org/abs/2301.08243
- V-JEPA 2 : https://ai.meta.com/vjepa/
- LeJEPA : https://arxiv.org/abs/2511.08544
- LeWorldModel (LeWM) : https://arxiv.org/abs/2603.19312
- AdaJEPA : https://arxiv.org/abs/2606.32026
- A²-JEPA : https://arxiv.org/abs/2612.28528
- H-JEPA : https://arxiv.org/abs/2610.06805
- ALeWM : https://arxiv.org/abs/2609.32921
- PhyLatent : https://arxiv.org/abs/2608.05720
- F1 Omega : `research/phase2/phase0/omega_f1_kernel.py`, `omega_f1_trainable_learner.py`
- Protocole F1 antérieur : `research/phase2/OMEGA_F1_ACE_PREPARATION_2026-12-17.md`
- Audit architectural : `research/phase2/OMEGA_ARCHITECTURE_AUDIT_2026-12-15.md`

**Verdict RAVI-2 provisoire :** REFORMULATION du verrou ; inspection F1 EMPIRIQUE/STATIQUE ; générateur SIMULÉ/TESTÉ au niveau logiciel ; aucun résultat d'apprentissage JEPA/Omega ; aucune capacité nouvelle démontrée.
