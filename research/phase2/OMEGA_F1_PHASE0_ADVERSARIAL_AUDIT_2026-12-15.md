# Omega F1 — audit adversarial du générateur Phase 0
Date : 2026-12-15
Périmètre : lecture du code publié sur la branche `research/phase2-recovery-recombination-20261215` et diagnostic statistique exploratoire indépendant. Aucun entraînement de modèle Omega, aucune mise à jour de poids, aucun accès au holdout pour sélectionner une méthode.

## Verdict synthétique

**Phase 0 : fixtures logicielles utilisables comme prototype, benchmark F1 non validé.**
Les contrôles existants vérifient quelques propriétés de structure et de déterminisme, mais ils ne démontrent ni l'étanchéité temporelle du protocole, ni la difficulté réelle du transfert, ni l'absence de raccourcis statistiques. Plusieurs points doivent être corrigés avant d'implémenter le runner F1.

## Constats bloquants

### A1 — L'isolation temporelle est conventionnelle, pas imposée par l'API

`Episode` contient simultanément toutes les covariables, toutes les cibles et les métadonnées. `model_input(index)` renvoie bien le vecteur courant, mais rien n'empêche un runner de transmettre l'objet `Episode` entier ou d'accéder à `features[index+1:]`, aux cibles futures ou aux métadonnées. `reveal_target(index)` n'impose pas non plus que la prédiction ait été produite avant la révélation.

Conséquence : INT-04 vérifie le type et la dimension du vecteur retourné, pas l'absence effective de fuite dans le protocole d'exécution.

**Correction requise :** séparer physiquement l'objet évaluateur (flux complet, cibles, métadonnées) de l'objet modèle (observation courante seulement). Faire transiter la révélation de la cible par un évaluateur qui vérifie qu'une prédiction a été enregistrée pour le même pas. Ajouter un test négatif démontrant que le modèle ne peut pas introspecter les pas futurs, les labels ou les métadonnées.

### A2 — Les profils sont reconnaissables à partir des covariables

Diagnostic exploratoire indépendant : reconstruction des épisodes selon les formules du générateur, extraction de statistiques des seules covariables, puis classification du profil par ExtraTrees avec validation croisée stratifiée à 5 plis (300 épisodes, 7 profils). Ce n'est pas un test de capacité Omega et cela ne mesure pas un gain F1 ; c'est un test de raccourci potentiel du benchmark.

Exactitude de classification des profils à partir des seules covariables :
- préfixe de 8 pas : 56,7 % ;
- préfixe de 16 pas : 70,0 % ;
- préfixe de 32 pas : 76,7 % ;
- épisode complet de 64 pas : 79,3 %.

Le hasard uniforme sur sept profils serait 14,3 %. Les profils peuvent donc être partiellement identifiés à partir de la distribution des entrées. Ce signal n'est pas nécessairement une fuite — détecter un régime peut être une compétence légitime — mais il crée un risque de confondre apprentissage d'une règle transférable et reconnaissance d'un profil fixe.

**Correction requise :** ajouter des familles de transfert dont les facteurs générateurs et les plages de paramètres ne sont pas simplement des signatures de profils fixes ; évaluer sur plusieurs réalisations indépendantes et comparer explicitement un détecteur de régime sans apprentissage de règle. Le benchmark doit distinguer « identifier le régime » de « acquérir une meilleure règle d'update ».

### A3 — La rotation de transfert préserve exactement la fonction cible

Le générateur applique la même rotation orthogonale aux deux premières coordonnées de `x` et de `w`. Par construction, le produit scalaire `w·x` reste inchangé. Le test actuel vérifie précisément cette invariance.

Cela constitue un changement de représentation des coordonnées, mais pas un changement indépendant de la relation entrée-cible. Il peut être utile comme test de robustesse à une transformation de base, mais ne doit pas être présenté comme preuve d'une nouvelle composition de compétences.

**Correction requise :** conserver cette condition comme contrôle distinct « changement de base à fonction préservée », et ajouter des transferts où la relation entrée-cible change selon une composition annoncée à l'avance, sans être déductible d'une simple rotation conjointe.

### A4 — Le « slow drift » est un changement unique et synchronisé

Les coefficients `w0` et `w1` sont déterminés avant l'épisode, puis le générateur utilise `w0` avant `steps//2` et `w1` ensuite. Ainsi, `source_slow_drift` ne décrit pas une dérive lente au fil du temps : c'est un changement unique à mi-épisode, comme les autres profils à dérive non nulle.

En outre, le point de changement est toujours connu par sa position relative dans l'épisode.

**Correction requise :** soit renommer le profil en « changement faible à mi-épisode », soit implémenter une dérive réellement progressive et tester séparément les changements abrupts, graduels et non stationnaires.

## Constats de robustesse supplémentaires

### A5 — Flux pseudo-aléatoire partagé

Un seul générateur pseudo-aléatoire sert à créer les poids de tâche, les covariables et le bruit des cibles. Cela rend la génération déterministe, mais ne garantit pas une indépendance expérimentale claire entre ces sources d'aléa.

**Correction recommandée :** dériver des graines indépendantes et documentées pour paramètres latents, covariables et bruit d'observation, puis tester leur indépendance empirique.

### A6 — INT-05 ne teste que la séparation nominale

Le contrôle vérifie que les intervalles de graines et les noms de profils sont disjoints. Il ne vérifie pas que les distributions se recouvrent comme prévu, que les transferts sont réellement hors distribution, ou qu'un classifieur simple ne peut pas exploiter une signature de profil.

**Correction requise :** ajouter un audit des distributions et des détecteurs de raccourcis ; publier les métriques par famille, pas seulement une réussite globale.

### A7 — Les tests de garde d'état ne testent pas encore une exécution F1

Les tests sur `theta`, `phi` et `omega` utilisent des objets synthétiques et les fonctions d'assertion. Ils ne testent pas un runner qui mettrait à jour `phi` tout en conservant réellement `theta` et `omega`, car ce runner n'existe pas encore. Le statut Phase 0 doit rester « contrôles de fixtures réussis », pas « isolation F1 démontrée ».

## Décision et suite proposée

1. **Ne pas implémenter le runner d'apprentissage maintenant.**
2. Corriger d'abord l'API d'isolation temporelle et le protocole de révélation des labels.
3. Corriger la sémantique du profil de dérive et séparer le test de rotation du vrai transfert compositionnel.
4. Ajouter des contrôles statistiques contre la reconnaissance de profils et les raccourcis.
5. Rejouer les tests logiciels, puis faire relire le protocole et les résultats avant toute autorisation distincte d'entraînement.

## Statut RAVI-2

- **DÉMONTRÉ (inspection du code)** : l'objet Episode contient les séquences complètes et les labels ; la garde temporelle n'est pas imposée par l'API.
- **CALCUL EXACT** : la rotation conjointe de `x` et `w` conserve le produit scalaire.
- **SIMULÉ (diagnostic exploratoire indépendant)** : classification des profils depuis les covariables, résultats ci-dessus. Ce diagnostic ne constitue pas une évaluation Omega.
- **RÉFUTÉ** : l'interprétation de `source_slow_drift` comme dérive progressive n'est pas conforme au code actuel.
- **INDÉTERMINÉ** : capacité F1, acquisition d'une règle, transfert causal, rétention et coût.
- **NON EFFECTUÉ** : entraînement, mise à jour de poids, test d'apprentissage ou consommation d'un holdout par un système F1.

Aucun résultat scientifique F1 n'est revendiqué par cet audit.


## Addendum — corrections Phase 0 v2 et nouveau diagnostic (15 décembre 2026)

### Corrections effectivement implémentées
- Remplacement du payload learner par `ModelObservation(index, covariates)`, distinct de l'objet évaluateur `Episode`.
- Ajout de `EvaluatorSession` : une cible ne peut être révélée qu'après soumission d'une prédiction correspondant au même index ; double révélation interdite.
- Limite explicitée : c'est une frontière d'API, pas une sandbox Python. Un runner sûr devra isoler le modèle dans un processus qui ne possède aucune référence vers l'évaluateur.
- Flux pseudo-aléatoires séparés par dérivation SHA-256 pour poids, covariables et bruit cible.
- Paramètres de corrélation et conditionnement tirés de plages communes aux splits, au lieu de valeurs propres à chaque profil.
- `source_gradual_drift` interpole les poids sur l'ensemble de l'épisode ; `dev_abrupt_drift` conserve un changement à mi-épisode.
- Le transfert comprend un terme d'interaction cible bilinéaire ; la rotation orthogonale préservant la fonction est conservée comme contrôle unitaire, pas comme preuve de transfert compositionnel.

### Tests logiciels v2 exécutés localement
- `python -m unittest -v` : **15 tests, 15 réussis**.
- `python omega_f1_phase0.py` : **9 contrôles exercés réussis, 0 échec**, aucun apprentissage.
- Ces tests portent sur les interfaces et le générateur ; ils ne prouvent pas la sécurité contre un code malveillant, ni la capacité F1.

### Diagnostic statistique covariables seules — v2
Protocole exploratoire reproductible : 300 épisodes (100 par split), statistiques descriptives par coordonnée sur les préfixes de 8/16/32/64 pas, ExtraTrees (80 arbres, min_samples_leaf=2, max_features=sqrt), validation croisée stratifiée répétée (5 plis × 3 répétitions, random_state=20261215). Comparateur : DummyClassifier prior. Ce diagnostic n'utilise ni cibles ni poids latents comme caractéristiques ; les étiquettes sont utilisées uniquement pour évaluer la prédiction du profil/split.

Classification des 7 profils :
- 8 pas : 17,3 % (baseline 16,7 %)
- 16 pas : 14,9 % (baseline 16,7 %)
- 32 pas : 15,6 % (baseline 16,7 %)
- 64 pas : 20,2 % (baseline 16,7 %)

Classification du split (3 classes) :
- 8 pas : 31,1 % (baseline 33,3 %)
- 16 pas : 27,3 % (baseline 33,3 %)
- 32 pas : 31,1 % (baseline 33,3 %)
- 64 pas : 37,4 % (baseline 33,3 %)

**Interprétation limitée :** avec ce détecteur et ces caractéristiques, le fort raccourci de classification observé en v1 n'est pas reproduit en v2 ; les scores restent proches du hasard et le split n'est que faiblement détectable sur 64 pas. Cela ne démontre pas l'absence de tout raccourci : l'audit doit être complété par d'autres détecteurs, des intervalles de confiance et une analyse des distributions. Le résultat v1 (56,7–79,3 %) ne doit pas être transposé à v2.

### État révisé
- **DÉMONTRÉ (tests logiciels locaux)** : API de révélation après prédiction et contrôles déterministes couverts par les tests.
- **SIMULÉ (diagnostic exploratoire)** : scores de détectabilité ci-dessus.
- **INDÉTERMINÉ** : sécurité d'isolation au niveau processus, absence générale de raccourcis, difficulté effective du transfert bilinéaire, acquisition/rétention F1.
- **NON EFFECTUÉ** : runner F1, entraînement, mise à jour de poids, évaluation de transfert.
- **Décision maintenue :** ne pas implémenter le runner ni entraîner avant audit indépendant complémentaire et validation du benchmark.
