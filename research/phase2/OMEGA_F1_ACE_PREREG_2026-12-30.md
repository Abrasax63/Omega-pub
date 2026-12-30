# F1 A/C/E — protocole causal Phase 0 v1

**Statut : préenregistré et implémenté comme fixture synthétique; aucune exécution confirmatoire ni conclusion scientifique n'est incluse dans cette PR.** Le test transfert reste fermé jusqu'à la revue du protocole et de son code.

## Question

À budget égal, l'adaptation en ligne de la règle F1 (\`phi\`) sur des tâches sources améliore-t-elle l'adaptation à des tâches synthétiques tenues à l'écart, par rapport à la même famille de mises à jour avec règle fixe? Le placebo causal E vérifie si l'alignement temporel entre feedback récent et signaux F1 est nécessaire.

Cette expérience porte uniquement sur le générateur synthétique Phase 0. Un résultat positif ne démontrerait pas un gain sur Omega réel, ni une généralisation à des données ou tâches externes.

## Bras

- **A — règle fixe** : même learner linéaire et même famille de mise à jour; \`phi\` reste à sa valeur initiale, car toutes les matrices et biais de transition de phi sont nuls.
- **C — règle adaptative** : transition F1 actuelle et \`phi\` conservé entre épisodes; \`theta\` et le momentum sont remis à zéro au début de chaque épisode.
- **E — placebo causal à retard d'un pas** : même transition F1, mais à l'étape \`t\`, E reçoit le vecteur de signaux que C a produit après le feedback à \`t-1\`. À \`t=0\`, E reçoit le vecteur neutre constant \`(0, 0.5, 0, 0)\`. Ce choix évite de donner à E un signal calculé à partir d'un feedback futur. Il remplace la permutation aléatoire proposée dans la note préparatoire : une permutation arbitraire intra-épisode pourrait réintroduire du look-ahead.

Les bras prédisent tous avant que l'évaluateur ne révèle la cible de l'étape. Chaque bras reçoit ensuite le même feedback de cette étape. Les gradients sont calculés séparément à partir de la prédiction propre à chaque bras; ils ne sont donc pas identiques après divergence des états. Les trois bras ont les mêmes épisodes, ordre, cibles, observations et nombre d'updates.

## Splits et budget verrouillés

- Source : seeds \`1000–1099\`, 100 épisodes, 64 étapes par épisode.
- Développement : seeds \`2000–2099\`, 100 épisodes, 64 étapes par épisode. Diagnostic seulement; aucune sélection ni retouche d'hyperparamètre.
- Transfert : seeds \`9000–9099\`, 100 épisodes, 64 étapes par épisode.
- \`omega\`, hyperparamètres F1, perte quadratique, normalisation et ordre de seeds sont ceux du code à la tête de cette PR.
- Chaque bras reçoit un feedback après chaque prédiction, y compris au transfert. Aucun accès oracle, méta-feedback entre tâches de transfert, recherche d'hyperparamètres ou choix postérieur aux résultats de transfert.
- Pas de nouvel essai, graine, bras, métrique primaire ou seuil après ouverture des résultats de transfert.

## Mesure et décision

Métrique primaire : erreur quadratique moyenne préquentielle par épisode de transfert, calculée sur les 64 prédictions avant leur feedback respectif. Comparaisons appariées par seed :

1. gain C contre A;
2. gain C contre E.

Publier les valeurs par épisode et les différences appariées. L'hypothèse F1 ne serait soutenue sur ce fixture que si le gain moyen relatif de C contre A atteint au moins 5 %, et si l'intervalle bootstrap apparié à 95 % de \`MSE_A - MSE_C\` exclut zéro du côté positif. C doit aussi battre E avec un intervalle bootstrap apparié à 95 % de \`MSE_E - MSE_C\` excluant zéro du côté positif. Bootstrap percentile, 10 000 réplications, graine \`20261230\`. Toute autre issue est « non démontré »; un échec ou une absence de gain doit être rapporté tel quel.

Les résultats source et développement sont descriptifs. Ils ne servent pas à changer le modèle, le budget ou les seuils confirmatoires.

## Contrôles de fuite et reproductibilité

- Le runner n'envoie au learner que le vecteur d'observation; les objets Episode et EvaluatorSession restent côté évaluateur.
- Pour chaque étape, les trois prédictions sont soumises avant la première révélation de la cible.
- E n'utilise que le signal C de l'étape précédente. Aucune permutation ou référence future n'est lue.
- Les seeds sont disjoints et validés contre les plages préenregistrées.
- Le résultat sérialisé contient les seeds, profils, MSE et budgets d'updates par épisode, ainsi qu'un SHA-256 déterministe du rapport.
- Les tests unitaires vérifient le replay déterministe, l'égalité des budgets, l'invariance de phi pour A, le retard causal d'E et les bornes de seeds.

## Limites et statut

Cette PR rend le fixture Phase 0 exécutable et teste ses contrats mécaniques. Elle ne contient pas les résultats de l'appel par défaut, ne prétend pas mesurer une capacité réelle d'Omega et ne certifie aucune conclusion scientifique. Le worker Docker/IPC reste distinct; l'appel confirmatoire doit être réalisé dans le chemin sandboxé prévu par le dépôt après validation de cette PR.