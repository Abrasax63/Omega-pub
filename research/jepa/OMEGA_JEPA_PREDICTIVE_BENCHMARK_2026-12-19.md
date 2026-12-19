# Omega × JEPA — banc prédictif compact et protocole discriminant

**Date : 19 décembre 2026**  
**Statut : protocole et spécification de banc ; aucune expérience ni aucun entraînement exécuté.**  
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

### 3.1 Environnement

Utiliser des systèmes dynamiques synthétiques à état latent (z_t), action (a_t), observation partielle (x_t) et transition :

[
z_{t+1}=F_f(z_t,a_t)+epsilon_t,qquad x_t=G_f(z_t)+eta_t.
]

L'indice (f) désigne une famille structurelle de dynamique. Les familles doivent différer par la structure de transition ou d'observation, et pas seulement par la graine ou les coefficients d'une même tâche.

Exemples de familles possibles :
- dynamique linéaire stable avec couplages latents ;
- dynamique à changement de régime ;
- dynamique avec variables latentes retardées ;
- dynamique composée où l'effet d'une action dépend de l'état ;
- observation partielle avec changement de projection.

Les familles précises, les plages de paramètres et les graines doivent être figées avant tout essai confirmatoire. Le transfert doit réserver au moins une famille structurelle entière, jamais utilisée pour le développement ou l'acquisition de la stratégie.

### 3.2 Objectif prédictif latent

L'encodeur (e_	heta) transforme les observations de contexte en représentation (h_t=e_	heta(x_{leq t},a_{<t})). Un prédicteur (p_psi) estime la représentation cible future :

[
hat h_{t+k}=p_psi(h_t,a_{t:t+k-1},k),
qquad
mathcal L_{mathrm{pred}}=d(hat h_{t+k},operatorname{sg}(e_{ar	heta}(x_{t+k}))),
]

où (operatorname{sg}) désigne l'arrêt du gradient sur la cible et (d) une distance latente définie à l'avance. Le modèle ne reconstruit pas les observations brutes comme objectif principal : il prédit une représentation de l'état futur, dans l'esprit JEPA.

Le banc doit inclure un contrôle anti-effondrement et vérifier que les représentations conservent les distinctions nécessaires aux prédictions et aux choix d'action. La qualité prédictive seule ne suffit pas : mesurer également la capacité à distinguer les états qui conduisent à des conséquences différentes.

### 3.3 Séparation des états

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
- Code du banc : **non implémenté**.
- Tests du banc : **non exécutés**.
- Entraînement, transfert, modification de poids : **non exécutés**.
- Expérience confirmatoire : **non autorisée par ce document**.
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

**Verdict RAVI-2 provisoire :** REFORMULATION du verrou ; inspection F1 EMPIRIQUE/STATIQUE ; banc PROPOSÉ ; résultats JEPA/Omega combinés INDÉTERMINÉS ; aucune capacité nouvelle démontrée.
