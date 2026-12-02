# EMERGENCE-02 — 2026-12-02
Status: executed synthetic CPU pilot; latent and dense primary gates failed. No Qwen, no paid API, no recurring task, no main change.
EMERGENCE-01 archive integrity verified. 560 fresh canonical graph classes, disjoint under relabeling, transpose, complement from prior and current splits. New six-node graphs exclude induced five-node subgraphs matching old/new five-node classes; reverse cross-size relation not fully checked. Independent curation absent. Random physical position assignments per graph and depth. 5 seeds, 3 architectures, 2 curricula, 128 updates/run (3840 total), 4096 unique examples each; same exact batch multiset between orders. 240 checkpoints include optimizer and RNG. CPU main run 9.7469s excludes imports, later probes and packaging. Equal updates and parameter counts are not equal FLOPs.
| Architecture/order | params | test d3 | size OOD d3 | density OOD d3 | full gate |
|---|---:|---:|---:|---:|---:|
| scalar mixed |1505|100%|100%|100%|5/5|
| scalar curriculum |1505|100%|100%|100%|5/5|
| latent mixed |1479|69.17%|68.23%|70.62%|0/5|
| latent curriculum |1479|79.53%|80.52%|73.80%|0/5|
| dense mixed |1531|52.86%|49.74%|53.91%|0/5|
| dense curriculum |1531|51.20%|50.57%|53.54%|0/5|
Curriculum superiority threshold met in 3/5 latent seeds; not established across all. No promotion.
## Causal geometry
Primary ridge direction intervention failed. Initial diagnostic subset imbalanced 192 vs 27. Follow-up 64 paired graph cases (192 fresh classes), both flip directions balanced; irrelevant edge control no-op for half. Replication 64 fresh pairs (256 new classes), irrelevant edge control in both directions. No retraining. On latent curriculum: mean-difference direction vs ridge vs matched-norm random mean direction = 77.34/21.72/37.63% first and 77.03/21.72/37.43% replicate. Whole first-slot interchange 77.34/77.03%. Two perfect latent runs give mean direction and whole 100%, ridge 0%, across both cohorts. In replicate, mean difference retains 99.52% of actual squared activation displacement vs ridge 1.06% (averaged across five curriculum seeds). Direction of decodability is not necessarily a causal edit vector. Diagnostic uses fixed models, not independent model seeds. Architecture supplies query decomposition and edge-aligned value channel, so no spontaneous general structure discovery established.
## Artifacts
Full local bundle OMEGA_EMERGENCE02_2026-12-02.zip SHA256 dd007461b6714616c9e9b91f8dbf8d9e8d8f1963e26b1a03196a788cd7be60cb. Contains sources, reports, manifests, checkpoint files and previous archive. Bundle is not uploaded to GitHub by this commit.
Next: preregister reparameterization invariance of causal directions, then remove explicit edge-aligned value channel under matched budgets. New seeds and independent graph cohorts, no Qwen campaign until robust qualification. No scientific promotion.