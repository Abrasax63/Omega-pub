# Protocole Omega de continuité scientifique v1

## Ouverture
Lire RESEARCH_STATE.md, le dernier registre Work, le registre transversal, les résultats négatifs, la file de récupération et les sources accessibles. Identifier le dernier commit et les versions de données. Rechercher les expériences similaires par mécanisme et non uniquement par nom. En cas de chevauchement, documenter la différence causale ou la réplication indépendante avant de lancer un essai.

## Écriture
Pour chaque expérience : ID stable, hypothèse, antécédents, protocole gelé et empreinte, environnement, scripts, données et séparation, graines, témoins, budgets, mesures complètes, résultats négatifs, critères préinscrits, verdict, limites, checkpoints (si pertinents), prochain test. Conserver les originaux ; corrections append-only ou nouvelles versions. Séparer preuves, calculs, observations, conjectures et réfutations.

## Clôture
1. Créer un manifeste de fichiers avec taille et SHA-256 ; éviter secrets et données privées dans le public.
2. Enregistrer les fichiers sur une branche durable autorisée. Pour les gros fichiers utiliser un stockage autorisé adapté, référencé avec empreinte ; ne pas confondre référence et sauvegarde des octets.
3. Relire le contenu distant et vérifier empreintes, présence, accès et commit ; pour un ZIP vérifier CRC et SHA-256 après récupération si possible.
4. Mettre à jour le point de reprise et les résultats négatifs ; conserver les sources précédentes.
5. Marquer SAUVEGARDE_VERIFIEE uniquement si tous les éléments nécessaires à la reproduction sont distants et contrôlés. Sinon PARTIEL ou BLOQUE_TRANSFERT, avec inventaire des manquants et provenance. Le statut de sauvegarde est indépendant du statut scientifique.

Un résumé conversationnel, une empreinte seule, une CI verte ou un ZIP local ne constituent pas une sauvegarde distante complète. En cas d'échec, préserver les fichiers existants, ne pas annoncer une clôture réussie et prioriser la récupération. Aucun entraînement, tâche récurrente ou fusion automatique n'est autorisé par ce protocole.

## Admission technique
Code candidat sur develop ou branche dédiée, tests et dépendances contrôlés. Admission main uniquement après audit et non-régression. Les résultats négatifs sont archivés sans promouvoir le code. Respecter les périmètres public/privé.
