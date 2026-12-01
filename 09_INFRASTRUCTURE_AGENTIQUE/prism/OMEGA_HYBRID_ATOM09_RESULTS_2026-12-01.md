# ATOM-09 — negative diagnostic, 2026-12-01
Run: https://github.com/Abrasax63/Omega-pub/actions/runs/46642029004
Frozen code/workflow commit: 799a9f37ec5e9db69c07f29629ec1fa61d257f46
Artifact: https://github.com/Abrasax63/Omega-pub/actions/runs/46642029004/artifacts/15486240680
ZIP SHA256: 6f36d952ebed6351de191126273c67d6dcb966c65198fab45e936de4932e8927 (downloaded and checked)
Inputs SHA256: 3f56852cc05137508d55867600800b3e9fc1550298bb5a39a539f694fb6ba624
Oracle SHA256: beb1f1040f598e0ace4560ec12c2a2c175251946a7c46769c5f01f2a73b3c6ba
Prompts SHA256: 4c7e925b1d1cdbe847f6be9e241fe9e676430da9b435855fb48aa561fc7c4b0d
Both jobs successful; 24 generations, no weights updated, no paid inference, no new skill certified. Registered verdict ATOMIC_GATE_NOT_PASSED. Independent in-run audit exact scores A=1 B=1 C=5; external ZIP re-read verified raw hashes and independently computed all eight oracle values from edge lists.

| Arm | Strict format /8 | All bits /8 | Bits /24 | Logic conditional on emitted bits /8 | Exact /8 | Input tokens | Output tokens | Inference wall s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A graph | 8 | 1 | 12 | 8 | 1 | 1384 | 152 | 26.161 |
| B exact bits | 1 | 1 | 3 | 1 | 1 | 1352 | 68 | 17.366 |
| C supplied result | 8 | 8 | 24 | 5 | 5 | 1352 | 152 | 26.222 |

Post-hoc descriptive raw verdicts (not registered score, no repairs): A 1/8, B 4/8, C 5/8. A produces exactly the same JSON (110,true) on all eight cases. B omits bits in seven responses, but correctly identifies 110 in a nonconforming response. C copies all bits but overwrites the supplied false verdict with true for 111, 011, 010. All generations stop normally. Raw verdict table ordered by input bits:
| bits | truth | A verdict | B verdict | C verdict |
|---|---:|---:|---:|---:|
|000|0|1|0|0|
|001|0|1|0|0|
|010|0|1|1|1|
|011|0|1|1|1|
|100|0|1|0|0|
|101|0|1|1|0|
|110|1|1|1|1|
|111|0|1|1|1|
B full JSON only on 100; A always 110; C bits always exact.

Costs: 4088 prompt + 372 completion = 4460 tokens. Prompt counts matched; cached prompt tokens A/B/C 464/455/452, so no claim of equal physical compute. Sum inference wall 69.749 s; Python run 70.365 s; setup start to ready 47 s; setup start to end 120 s, excluding runner allocation/checkouts/upload. Python RSS 34504 KiB excludes separate model server. Independent audit process 0.02 s elapsed; offline process 0.87 s. No measured energy or full server peak RSS. No additional inference.

Limitations: 8 graph-level new cases only against reconstructible corpora (26 graphs, 23 orbits); Boolean truth table already exposed. Neutral padding differs by arm. C prompt still includes shared logical rule, thus is not a pure copy-only control: cannot distinguish copy failure from task/format interference. B instruction emphasizes computing verdict; missing bits may reflect task instruction conflict. No causal generalization or evidence about internal weights. No new run on this cohort, no training or main modification. The branch report does not change the registered outcome.
