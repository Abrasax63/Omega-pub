# Reprise de recherche — état vérifiable

- Entrée principale : `README.md`. Résultats négatifs conservés ; objectif global non atteint.
- Expérience nouvelle : `PREREG.md`, `run_factorial.py`, `factorial_results.json.gz`, `factorial_summary.json`, `competence_longitudinal.csv`.
- Reprise sans reconstruction : `checkpoint_archives/*.pt.gz`, `checkpoint_manifest.json`, `hydrate.py`. Poids, Adam initial, SGD sans état, RNG, lots et audits conservés.
- Audit des poids : `analyze_factorial.py`, `verify_saved_weights.py`, `saved_weight_audit.json`.
- Intervention causale : `JACOBIAN_PREREG.md`, `diagnose_jacobian.py`, `jacobian_results.json` ; gate échoué.
- Sources LOCAL04–06 : `audit_local_sources.py`, `local_reaudit.json` ; sources exactes dans la branche privée de préservation.
- Intégrité : `manifest_checks.json`, `precommit.json`, `artifact_manifest.json` ; horodatage indépendant pré-calcul absent.
- Qwen entier gelé : branche privée `experiment/omega-research-preservation-2026-12-01`, audits `mq_reaudit.json`, `probe_results.json`, scripts, préinscription de sonde et archives exactes. Pas de poids privés publiés ici.
- Trois pistes, prochain verrou et protocole non exécuté : `NEXT_EXPERIMENT.md`.
- Statuts : EMPIRIQUE pour observations ; RÉFUTÉ seulement pour les seuils testés ; INDÉTERMINÉ pour transfert, généralisation et objectif global. Pas de théorème nouveau ni de certificat universel.
