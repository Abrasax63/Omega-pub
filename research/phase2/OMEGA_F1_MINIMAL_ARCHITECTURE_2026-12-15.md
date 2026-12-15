# Omega — architecture minimale F1, spécification avant implémentation

Date : 2026-12-15  
Statut : conception technique ; non implémentée ; non entraînée ; non validée.

## 1. Décision

Construire, si le protocole est ultérieurement autorisé, un banc F1 séparé du noyau 649 paramètres. Conserver le noyau 649 comme baseline A gelée. Ne pas modifier le noyau existant et ne pas commencer par F2.

Cette spécification définit un minimum testable : un système qui adapte en ligne un état représentant sa politique de mise à jour, puis réutilise cet état sur une tâche nouvelle. Elle ne prétend pas démontrer une intelligence générale, une auto-amélioration ouverte, ni une amélioration arbitraire de l'algorithme d'apprentissage.

## 2. Définition opérationnelle de F1

Trois objets doivent être distincts et inspectables :

- **État rapide de tâche** \(\theta_t\) : paramètres qui portent la compétence sur la tâche courante.
- **État lent de règle** \(\phi_t\) : petit état persistant qui détermine comment les mises à jour de \(\theta\) sont calculées.
- **Mécanisme de modification fixe** \(G_\omega\) : transformation interne à paramètres gelés \(\omega\), qui lit des signaux d'apprentissage et propose une modification bornée de \(\phi\).

Une étape minimale s'écrit :

\[
g_t = \nabla_{\theta} L_t(\theta_t), \qquad
z_t = Z(g_t, e_t, c_t, a_t)
\]

\[
\phi_{t+1} = \operatorname{Proj}_{\Phi}
\left(\phi_t + G_\omega(z_t,\phi_t)\right)
\]

\[
\theta_{t+1} = \theta_t +
U(\theta_t,g_t,\phi_{t+1})
\]

où \(e_t\) représente un signal d'erreur observable, \(c_t\) un indicateur local de conflit/interférence et \(a_t\) un signal d'activité ou de variation locale. \(Z\) est une extraction bornée et documentée de signaux disponibles au système ; elle ne reçoit ni identifiant de tâche ni réponse de transfert cachée. \(U\) est une famille restreinte et pré-définie d'opérateurs de mise à jour paramétrés par \(\phi\).

Dans F1, \(G_\omega\) reste fixe : le système ne modifie pas encore le mécanisme qui modifie \(\phi\). C'est précisément la frontière avec F2.

## 3. Représentation minimale de la règle

Pour éviter une architecture surdimensionnée ou un « méta-optimiseur » opaque, \(\phi\) doit être de faible dimension et sa signification doit être inspectable.

Première option recommandée : coefficients bornés d'une petite base d'opérateurs de mise à jour pré-déclarés (par exemple composante gradient courant, inertie locale et limitation de norme). Le vecteur exact, les bornes et la dimension seront fixés avant l'expérience et identiques entre graines.

Cette base est un espace de recherche imposé. Par conséquent, une réussite démontrerait seulement l'acquisition en ligne et le transfert d'une politique dans cet espace restreint — pas la découverte libre d'un nouvel algorithme d'optimisation.

Ne pas ajouter au premier prototype : génération libre de code, recherche d'architecture, mémoire externe, routeur de compétences, accès à un optimiseur externe pendant l'acquisition, ni mise à jour de \(\omega\).

## 4. Persistance et frontière mémoire

\(\phi\) est un état interne persistant du modèle, séparé de \(\theta\), et non un fichier de connaissances consulté comme RAG. Le protocole doit néanmoins préciser où il réside dans l'état expérimental et comment il est sérialisé pour audit.

Au changement de tâche :
- réinitialiser ou remplacer \(\theta\) selon une règle identique dans tous les bras ;
- conserver \(\phi\) dans les bras qui testent le transfert de règle ;
- interdire à \(\phi\) de coder les réponses ou identifiants des tâches ;
- journaliser chaque transition \(\phi_t \rightarrow \phi_{t+1}\).

Un contrôle négatif permute les signaux ou leur association aux mises à jour, à norme et budget comparables. Un placebo ne doit pas recevoir un accès privilégié aux données.

## 5. Ablation et restauration causales

Chaque essai doit conserver un checkpoint atomique contenant au minimum \(\theta\), \(\phi\), \(\omega\), état de l'optimiseur, graine, données/provenance et configuration.

Sur le même checkpoint acquis :
1. mesurer le transfert avec \(\phi=\phi^*\) ;
2. ablater uniquement \(\phi\), en le remplaçant par son état initial \(\phi_0\) ou par une valeur neutre pré-définie ;
3. répéter le transfert sans réentraîner ;
4. restaurer bit-à-bit \(\phi^*\) ;
5. répéter exactement le même transfert.

L'ablation ne doit pas modifier \(\theta\), \(\omega\), les données, la graine, l'état du contrôleur ou les budgets. Si l'isolation exacte est impossible, le test causal est invalide et le verdict doit être INDÉTERMINÉ.

Le motif attendu est : gain avec \(\phi^*\), perte après ablation, récupération après restauration. Ce motif est nécessaire mais pas suffisant : il faut aussi exclure la fuite de tâche et comparer aux contrôles appariés.

## 6. Bras minimaux à implémenter ultérieurement

- **A — règle fixe** : même réseau de tâche, \(\phi\) gelé à sa valeur initiale.
- **C — F1** : \(G_\omega\) interne fixe ; \(\phi\) évolue en ligne et persiste entre tâches.
- **E — placebo** : mêmes dimensions et coûts, mais association signaux/mises à jour permutée ou signal non pertinent.
- **B — contrôle externe** : méta-optimiseur externe avec budget total égal ; il ne compte jamais comme preuve d'autonomie intrinsèque.
- **F — oracle diagnostique** : borne externe, jamais comptée comme réussite F1.

F2 est explicitement exclu du premier prototype. Il ne sera étudié qu'après une réussite F1 répliquée.

## 7. Conditions de validité

Avant tout entraînement :
- définir des familles source, développement et transfert réellement disjointes ;
- générer les tâches de transfert après gel des règles et seuils, ou les garder sous scellé ;
- fixer dimensions, opérateurs, bornes de \(\phi\), signaux, normalisation et initialisation ;
- égaliser et comptabiliser paramètres entraînables, état persistant, exemples, mises à jour, FLOPs/proxy, temps, mémoire et recherche d'hyperparamètres ;
- effectuer une analyse de puissance/variance sur développement uniquement ;
- fixer le critère primaire et le seuil de réussite avant ouverture du transfert ;
- enregistrer hashes des sources, données, scripts, checkpoints et graines ;
- vérifier qu'aucun identifiant, score de transfert ou réponse cachée ne peut influencer \(G_\omega\).

Si B n'est pas comparable au budget total, aucune supériorité de C ne pourra être revendiquée.

## 8. Critère de réussite limité

Un résultat F1 ne serait recevable que si, à budget total apparié :
- C dépasse A et E sur plusieurs familles de transfert inédites et plusieurs graines ;
- l'avantage persiste après changement de tâche sans réinitialiser \(\phi\) ;
- l'ablation de \(\phi^*\) supprime l'avantage et sa restauration exacte le rétablit ;
- les compétences antérieures ne régressent pas au-delà du seuil pré-enregistré ;
- l'effet n'est pas expliqué par un accès supplémentaire aux données, une recherche plus longue, plus de paramètres ou un état mémoire plus grand.

Même en cas de réussite, la conclusion serait : « acquisition en ligne d'une politique de mise à jour dans une famille bornée, avec transfert causal démontré dans le banc testé ». Pas « auto-amélioration générale ».

## 9. Risques et tests de réfutation

- **Confusion hyperparamètre/compétence** : si \(\phi\) ne fait que sélectionner un taux d'apprentissage, le résultat est une adaptation d'hyperparamètre ; le rapport doit le dire.
- **Fuite de tâche** : si les signaux permettent d'identifier la tâche ou sa réponse, le transfert n'est pas probant.
- **Capacité supplémentaire** : si C dispose d'un état ou calcul supérieur non compensé, le gain n'est pas attribuable à l'endogénéité.
- **Contrôle externe faible** : si B est mal réglé ou sous-doté, C ne peut être déclaré supérieur.
- **Ablation non sélective** : si retirer \(\phi\) perturbe aussi les poids de tâche ou l'état du contrôleur, l'inférence causale échoue.
- **Absence de transfert** : un gain limité aux tâches source réfute la prétention de transfert.
- **Placebo équivalent** : si E obtient le même gain, l'hypothèse d'un apprentissage de règle pertinent n'est pas soutenue.

## 10. Séquence de réalisation — non exécutée

1. Spécifier le benchmark synthétique et ses familles disjointes.
2. Implémenter uniquement l'instrumentation et les tests d'intégrité/checkpoint, sans apprentissage.
3. Vérifier l'ablation/restauration bit-à-bit sur états synthétiques contrôlés.
4. Faire auditer les budgets et le protocole.
5. Obtenir une autorisation explicite avant tout entraînement ou consommation de cohorte réservée.
6. Pré-enregistrer les seuils et lancer ensuite seulement les bras A/C/E, puis B/F si les contrôles sont valides.

## 11. Verdict

- **Architecture F1 minimale : SPÉCIFIÉE, non implémentée.**
- **F1 testable après instrumentation et construction d'un benchmark disjoint : OUI, sous conditions.**
- **F2 : NON SPÉCIFIÉE et hors périmètre du premier prototype.**
- **Expérience : NON EFFECTUÉE.**
- **Résultat scientifique : INDÉTERMINÉ.**

Cette note ne modifie ni le noyau 649 paramètres, ni ses poids, ni la branche principale. Elle ne vaut pas pré-enregistrement expérimental et n'autorise aucun entraînement.
