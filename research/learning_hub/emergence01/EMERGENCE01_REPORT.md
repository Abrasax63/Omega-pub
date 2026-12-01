# EMERGENCE-01 — functional emergence CPU pilot (2026-12-01)
Status: executed synthetic neural pilot; PRIMARY GATE FAIL (0/3 seeds). No Qwen training, no promotion, no main modification, no recurring task.
Base: 6fdd50b04d363b20fe2c6f06454045c8ef6cf2e0 (FOUNDATIONS-01).
Historical sources: CORPUS_GATE.md, ATOMIC_SFT_PILOT01_RESULTS.md, MEMBERSHIP_SFT01_RESULTS.md, COMPOSITION01_RESULTS.md, COMPOSE_LEARN01_RESULTS.md, TRANSFER_REUSE01_RESULTS.md. Prior atomics collapse to constant responses; modular composition positive but supplied decomposition; macro search cost negative. The historical corpus gate is not proof of representation-family or pretraining isolation. PR-head CI 45491683546 only certifies offline Learning Hub check.

## Protocol executed locally
Torch 2.10.0+cpu, 1507 parameters; learned attention over raw padded adjacency, GRU over query readings, final logit. No external edge lookup at inference. Architecture supplies intermediate read channel. Directed loopless random graphs; train 192 n5, dev 48 n5, test 96 n5, OOD 96 n6. Exact graph canonicalization over all vertex permutations, transpose and off-diagonal complement. 432 unique canonical classes. No cross-split graph overlap under that equivalence. Same generator/author, no independent curator, no guarantee against every graph transformation. Two oracle implementations (set membership and array product) cross-checked before training. Balanced labels; paths of length 1, 2, 3 with distinct vertices. Train only depths 1,2. 2048 candidate examples per train depth, 384 per eval depth. Three seeds 11,22,33; 64 updates per arm, batch 32; same initialization per seed. Curriculum and mixed have identical batch multisets. Direct 64 depth2 batches, mixed/curriculum 32 depth1+32 depth2; auxiliary adds 2048 intermediate bit labels per seed. 48 checkpoints (16,32,48,64). Exact pass criterion fixed in script before execution: depth1/2 >=75%, depth3 >=65%, per-class >=65%, curriculum depth2 >=10pp over each direct and mixed, dev depth1 loss from 32 to 64 <=5pp, all seeds. Gate failed mixed superiority in all 3; no retuning.

## Results (means in percent)
| arm | test d1 | test d2 | test d3 | OOD d1 | OOD d2 | OOD d3 |
|---|---:|---:|---:|---:|---:|---:|
| direct | 92.274 | 80.556 | 81.597 | 81.858 | 74.653 | 73.264 |
| mixed | 98.524 | 98.958 | 95.573 | 86.545 | 83.160 | 83.420 |
| curriculum | 100 | 100 | 100 | 86.979 | 81.424 | 79.948 |
| auxiliary | 100 | 100 | 100 | 86.719 | 81.076 | 77.431 |

768 total updates, 24576 example exposures. Direct 1311–1319 distinct examples per seed vs 1601–1627 mixed/curriculum, so direct contrast confounded by diversity. Total measured training CPU including dev and checkpoint writing 0.977943s, excluding initial generation, final evaluation and intervention; not end-to-end cost. n6 adds a position absent from training; depth and node-distribution shift not isolated. Auxiliary has twice the label exposure, no added final accuracy and worse OOD than mixed. Stronger supervision not promoted.

## Exploratory causal intervention (consumed test set)
Replace first intermediate activation with donor from distinct graph (same or opposite bit), suffix bits true. 214 receivers per seed, 642 interventions per arm, repeated across seeds, not independent samples. Opposite-bit counterfactual accuracy direct 64.486%, mixed 83.801%, curriculum 100%, auxiliary 100%. Same-bit control accuracy 91.900%, 97.352%, 100%, 100%. Supports functional role of imposed channel; does not establish spontaneous representation formation. Post-hoc, not a confirmatory gate.

## Local bundle provenance
Source SHA256 df93c75a119f2152f07b81d19db6ea17ba49736d767b07422ed9926851ae3bc2
Report SHA256 173e2a1d5d3e4a366507b479e4acba2d720c860e8ce667a2a196377bf4867f3a
Manifest SHA256 1e23ac73d1e319bc571ae796df73b3cd2e2470c4466b8938c6c4f7f96ec4d53b
Probe source SHA256 2d81e0505556775937a348cb7f0a89cfbd6062ad229653280f05dd15f6979885
Probe result SHA256 e188d1fcd765eb33c70edaadeb87f7ca665a00f51fcd247291e6ea1b1a7a5d86
The full files and checkpoints are in the downloadable conversation archive, not uploaded with this report.

## Next discriminant
Match unique examples and exposure counts; use fresh graphs and randomized positional labels with no unseen index confound; compare mixed and progressive at 16/32/48/64 with fixed independent targets. Test unconstrained latent architecture vs same-budget structured attention; causal interventions preregistered on a new split. No Qwen campaign until elementary qualification and clean checkpoint proven. Literature: Lake & Baroni 2018 SCAN https://proceedings.mlr.press/v80/lake18a.html ; Lake & Baroni 2023 MLC https://doi.org/10.1038/s41586-023-06668-3 ; Geiger et al. 2022 IIT https://proceedings.mlr.press/v162/geiger22a.html ; abstract representations and primitive pretraining https://papers.neurips.cc/paper_files/paper/2022/hash/d0241a0fb1fc9be477bdfde5e0da276a-Abstract-Conference.html .
