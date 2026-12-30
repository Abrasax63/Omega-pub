# Omega World Model audit and WM0 specification — 2026-12-30

**Status:** literature audit completed; WM0 mechanics implemented; no world-model training campaign or transfer benchmark executed.  
**Working branch:** `research/f1-cross-task-state-20261230`  
**Scope:** state-space, action-conditioned dynamics prediction. This is not a visual foundation model, JEPA reproduction, complete agent, or validated Omega capability.

## 1. Executive conclusion

World Models are not a single architecture. The literature separates at least four useful design choices:

1. **Predictive latent representation (JEPA):** encode observations and predict future representations rather than reconstructing every pixel.
2. **Latent dynamics plus imagination (Dreamer):** learn environment dynamics, imagine trajectories, and optimize behavior inside the learned model.
3. **Task-oriented latent dynamics and planning (TD-MPC2):** learn compact dynamics and plan locally in latent space.
4. **Persistent online adaptation (JEPA-TTT and continual online world models):** update dynamics from observed transitions and preserve adaptation across episodes.

The fourth family is especially relevant to Omega. The paper **JEPA-TTT** (arXiv:2610.00722, v2 dated 15 December 2026; accepted at the World Models in Physical AI Workshop, NeurIPS 2026) already demonstrates persistent test-time adaptation of a JEPA dynamics predictor. It retains predictor weights, optimizer state, and a dense replay buffer across episodes while freezing its visual encoder and reward head. The authors report eight dynamics shifts across four continuous-control environments, with an 83% average reduction in five-step latent prediction MSE and a 153% improvement in best held-out planning score relative to a frozen JEPA baseline after 500 episodes.

**Novelty consequence:** persistence of learned state, online adaptation of a world model, and replay across episodes are already established research directions. Omega must not claim novelty for those ingredients alone. Its more distinctive target remains endogenously improving the mechanisms that govern learning, then demonstrating causal transfer of that improvement to unseen tasks under matched resource budgets.

## 2. Comparative literature map

### 2.1 V-JEPA 2 — predictive representation

Meta's V-JEPA 2 uses an encoder that maps video to embeddings and a predictor that predicts target embeddings. Its training has an action-free video/image pretraining stage followed by action-conditioned adaptation using robot trajectories. Meta reports more than one million hours of video and 62 hours of robot data for the action-conditioned stage. For planning, candidate actions are rolled forward by the predictor and ranked against a goal representation; the robot replans using model-predictive control.

**Useful for Omega**
- Predict in representation space, not necessarily in pixel space.
- Separate a stable representation encoder from an action-conditioned dynamics predictor.
- Use prediction errors against subsequently observed states as a self-supervised signal.

**Not established by this result**
- Persistent self-improvement of the learning rule itself.
- General lifelong retention across an unbounded sequence of tasks.
- Low-cost training of the full 1.2B-parameter foundation model on a consumer GPU.

Sources:
- https://ai.meta.com/blog/v-jepa-2-world-model-benchmarks/
- https://ai.meta.com/research/publications/v-jepa-2-self-supervised-video-models-enable-understanding-prediction-and-planning/

### 2.2 DreamerV3 — latent imagination for behavior learning

DreamerV3 learns a recurrent state-space world model from observations and actions, predicts latent states and reward/continuation signals, then improves an actor and critic using imagined trajectories. Its paper reports results across more than 150 tasks and one fixed configuration.

**Useful for Omega**
- The world model can become an internal simulator for testing possible futures.
- Planning/behavior can be trained from imagined rollouts, reducing dependence on direct environment interaction.
- The model, actor, and critic have distinct roles and measurable objectives.

**Limit for our immediate prototype**
- A full Dreamer reproduction would add several coupled mechanisms (stochastic latent state, reward model, continuation model, actor, critic, imagination). That would make the first causal result difficult to attribute and is unnecessarily large for the first RTX 3070 experiment.

Source:
- https://arxiv.org/abs/2301.04104
- https://www.nature.com/articles/s41586-025-08744-2

### 2.3 TD-MPC2 — compact latent dynamics plus local planning

TD-MPC2 performs model-predictive control in the latent space of a learned implicit world model. Its published evaluation covers 104 continuous-control tasks. A 317M-parameter agent is reported across 80 tasks.

**Useful for Omega**
- Compact state representations can be sufficient for planning.
- A decoder is not always necessary if the model's latent state is useful for control.
- Planning quality, not only one-step prediction loss, must eventually be evaluated.

**Limit**
- The large multi-task result is not a realistic first implementation target for the local RTX 3070.

Sources:
- https://proceedings.iclr.cc/paper_files/paper/2024/hash/cf73d57b6dcda32b293df7c2d5341f49-Abstract-Conference.html
- https://github.com/nicklashansen/tdmpc2

### 2.4 JEPA-TTT — persistent test-time adaptation (closest comparator)

JEPA-TTT adapts an action-conditioned latent dynamics predictor online from observed transitions. It:
- keeps the visual encoder and reward head fixed;
- updates the predictor from self-supervised latent transition targets;
- forms dense temporal windows;
- stores and replays those windows;
- preserves predictor weights, optimizer state, and replay across episode boundaries;
- performs no more than one predictor update per replanning step when a full minibatch is available.

The study uses four continuous-control environments and eight dynamics shifts. It reports three deployment runs per shift and keeps held-out evaluation trajectories out of the adaptation buffer. Its ablations distinguish dense temporal coverage, extra optimization, and replay.

**Direct implication:** this is a much closer prior-art comparator to the persistent adaptation idea than generic JEPA or Dreamer. F1's three-coefficient `phi` persistence is substantially narrower than JEPA-TTT's persistent dynamics-predictor adaptation. F1-C1 can still test a local mechanism, but it cannot be presented as a new general principle.

Sources:
- https://arxiv.org/abs/2610.00722
- https://jepa-ttt.github.io/

### 2.5 Continual online world models — avoiding forgetting by construction

Liu et al. (ICML 2025) propose a shallow Follow-The-Leader online dynamics model and use model-predictive control to solve sequential tasks specified by reward functions. Their theoretical analysis gives a regret bound under stated assumptions; their Continual Bench results report continuous acquisition without forgetting and compare against deep world models with continual-learning methods.

This is important because it shows that a deep neural world model with replay is not the only route. An incremental shallow model can provide a strong continual-learning baseline with a clearer resource profile.

Sources:
- https://proceedings.mlr.press/v267/liu25p.html
- https://arxiv.org/abs/2401.13034

### 2.6 Lifelong visual world models

Pan et al. (ECML 2025) introduce a lifelong world model for non-stationary visual control. It uses task-specific latent dynamics represented with a mixture of Gaussians and generative experience replay to mitigate forgetting, then learns behavior with an exploratory-conservative mechanism. This is another direct prior-art warning against treating persistent dynamics and generative replay as a novel Omega contribution.

Source:
- https://arxiv.org/abs/2303.06572

### 2.7 Meta-learning of dynamics

Model-based meta-reinforcement learning has also studied learning a dynamics prior that adapts rapidly to new environments using recent data. Nagabandi et al. (ICLR 2019) is a relevant predecessor: meta-training learns a prior over dynamics, and online adaptation uses recent experience to handle new terrains, perturbations, or robot damage.

Source:
- https://arxiv.org/abs/1803.11347

## 3. What is already covered by the literature vs. what remains Omega's question

| Mechanism | Prior art status | Omega question |
|---|---|---|
| Learn state/latent dynamics | Established | Which representations are useful and compact? |
| Predict consequences of actions | Established | How does prediction support recombination and transfer? |
| Plan through imagined futures | Established | How much planning is useful under strict compute limits? |
| Online adapt dynamics from observations | Established | Can adaptation remain stable across changing task sequences? |
| Preserve predictor/optimizer/replay across episodes | Explicitly demonstrated by JEPA-TTT | Is persistence sufficient, or must the system reorganize what it learned? |
| Improve the rule/mechanism that governs learning | Not demonstrated by the above world-model results as their primary contribution | Can Omega produce and retain such a modification endogenously, then causally transfer it? |
| Recombine acquired competencies into unseen procedures | Not established by prediction/continual-dynamics results alone | Can Omega do this without an external selector/oracle? |

The table is a scoped comparison, not a claim that no other paper studies the last two rows.

## 4. Architecture decision for Omega

Do not reproduce V-JEPA 2, Genie 3, Cosmos, DreamerV3, or TD-MPC2 wholesale.

The first useful implementation should be an **action-conditioned state-space dynamics predictor**:

`(s_t, a_t) -> predicted s_{t+1}`

where:
- `s_t` is a small observed state vector (not pixels);
- `a_t` is an action vector;
- the predictor outputs a residual/state delta;
- the target is the subsequently observed next state;
- online updates use only transitions already observed;
- model weights, optimizer state, and bounded replay persist across episode boundaries.

This is deliberately not called JEPA: it has no learned visual encoder or target encoder and does not predict masked video embeddings. It is a small dynamics-model baseline inspired by the online adaptation principle, not a reproduction of JEPA-TTT.

### Why state-space first

- It tests the causal role of persistent dynamics learning without vision confounds.
- It runs on CPU for unit tests and can use CUDA automatically on the user's RTX 3070.
- It exposes all state, optimizer, replay, and update counts for audit.
- It is small enough to compare with linear/FTL baselines and reset controls.
- It keeps the world-model experiment separate from F1's current `phi` mechanics.

### Explicitly excluded from WM0

- no image/video encoder;
- no reward model;
- no actor or critic;
- no planner or CEM;
- no language model;
- no external memory service;
- no self-modification of the learning rule;
- no integration into the 649-parameter core;
- no claim of general intelligence, autonomy, or continual skill retention.

## 5. WM0 implementation record

Files:
- `research/phase2/world_model/omega_wm0.py`
- `research/phase2/world_model/test_omega_wm0.py`

Mechanics:
- PyTorch MLP: concatenated state/action input, two SiLU hidden layers, state-delta output.
- Online self-supervised target: observed next state.
- Adam optimizer.
- Bounded FIFO replay buffer.
- At most one minibatch update per observed transition after warm-up.
- Episode boundary increments a counter but does not reset weights, optimizer state, or replay.
- Device selection: CUDA automatically when available; CPU otherwise.
- Finite-value and dimension validation.

Default size: state dimension 8, action dimension 2, hidden width 64, replay capacity 4096, batch size 32. The MLP has exactly 5,384 trainable parameters at these defaults: (10×64+64) + (64×64+64) + (64×8+8). This is deliberately small; the RTX 3070 is not expected to be a limiting factor for this state-vector prototype, although actual throughput has not yet been measured.

## 6. Proposed discriminating benchmark — NOT RUN

### Environment

Use a deterministic low-dimensional nonlinear system with state `s_t` and action `a_t`. Training dynamics and deployment dynamics share a known family but differ by a hidden transformation (e.g. coupling or action rotation). The task goal is held separate from the dynamics model.

Avoid starting with pixels, reward shaping, or a complex robot simulator. First establish whether the dynamics predictor adapts to a controlled shift.

### Conditions

A. **Frozen:** model trained under source dynamics; no online updates after shift.  
B. **Reset-per-episode:** online updates occur, but model/optimizer/replay reset at each episode boundary.  
C. **Persistent, no replay:** weights and optimizer persist; no replay.  
D. **Persistent + replay (WM0):** weights, optimizer, and bounded replay persist.  
E. **Incremental linear/FTL baseline:** a low-capacity online dynamics model, included because continual online world models already provide this strong baseline.

All conditions receive identical observed transitions and matched update/compute budgets wherever possible. If exact compute matching is impossible, report both interaction count and measured wall-clock/FLOPs; do not describe the comparison as matched.

### Evaluation

Primary metric: one-step prediction MSE on a fixed held-out transition set collected under deployment dynamics.  
Secondary metrics:
- multi-step open-loop prediction error at horizons 1, 5, and 10;
- adaptation curve vs. number of observed transitions;
- performance on source dynamics after adaptation (forgetting/interference);
- replay size, optimizer state size, parameter count, updates and wall-clock;
- calibration/uncertainty only if an ensemble or probabilistic head is added later.

Evaluation transitions must never enter replay. The model must predict before receiving the corresponding next-state target.

### Seeds and controls

- At least 5 independent seeds for a first screening; increase if variance is high.
- Fix environment generation, shift magnitude, episode length, and held-out split before runs.
- Include both related and unrelated dynamics shifts.
- Include a no-shift control to detect whether online updates simply improve training fit.
- Include a shuffled-action or shuffled-transition negative control to detect spurious correlations.
- Predefine the primary metric and success threshold before examining test results.

### Decision rules

- D beats A but not C: online updating helps, but persistence has no demonstrated effect.
- D beats C but not E: replay may help, but WM0 has not beaten the strong incremental baseline.
- D beats C and E on held-out shifted dynamics without unacceptable source-task regression and within matched resources: evidence for useful persistent neural world-model adaptation in this benchmark.
- Lower training loss without held-out improvement: no positive result.
- Strong dependence on one seed or shift: robustness not established.
- No separation between conditions: no demonstrated benefit from persistence/replay under this protocol.

This benchmark would still not demonstrate Omega's meta-learning objective. It tests a prerequisite: whether the system can build and retain a useful predictive model of changing dynamics.

## 7. Relationship to F1 and next research gate

Keep F1 and WM0 separate:
- F1 currently tests whether its small `phi` state survives task boundaries and whether it can eventually have a causal effect on a learner.
- WM0 tests online adaptation of a learned action-conditioned dynamics predictor.
- Neither currently modifies its own learning algorithm in a demonstrated, transferable way.

Do not merge the two mechanisms merely to create a larger architecture. First compare them as separate components. If both show reliable effects, a later experiment can test whether a meta-controller can select or alter their update mechanisms without an external oracle.

**Next gate:** validate WM0 mechanics and the experiment harness locally/CI; then review the benchmark protocol before any multi-seed training run. No transfer split, hidden evaluation, or core 649-parameter training is authorized by this specification.

## 8. Status ledger

- Literature search and scoped comparison: **COMPLETED**.
- Prior-art risk for persistent world-model adaptation: **HIGH / DIRECT COMPARATOR FOUND**.
- WM0 source file: **IMPLEMENTED**.
- WM0 mechanics tests: **IMPLEMENTED, NOT YET EXECUTED**.
- CI workflow for WM0: **ADDED**.
- WM0 mechanics CI: **SUCCESS**, run 52846959739, commit 05c3376039929b4a62ba547846a1c5a1c44b9d7b; all six unittest cases passed on GitHub Actions CPU runner.
- Local CUDA execution: **NOT YET RUN**.
- Multi-seed benchmark: **NOT RUN**.
- Planning/agent loop: **NOT IMPLEMENTED**.
- Causal benefit of persistent replay: **INDETERMINATE**.
- Omega meta-learning / self-modification: **NOT DEMONSTRATED**.

## 9. References

1. Assran et al., *V-JEPA 2: Self-Supervised Video Models Enable Understanding, Prediction and Planning* (2025): https://arxiv.org/abs/2506.09985
2. Hafner et al., *Mastering Diverse Domains through World Models* / DreamerV3 (2023; journal publication 2025): https://arxiv.org/abs/2301.04104
3. Hansen et al., *TD-MPC2: Scalable, Robust World Models for Continuous Control* (ICLR 2024): https://arxiv.org/abs/2310.16828
4. Zhang et al., *JEPA-TTT: Persistent Test-Time Training of Latent World Models for Planning under Dynamics Shifts* (arXiv:2610.00722, v2 2026-12-15): https://arxiv.org/abs/2610.00722
5. Liu et al., *Continual Reinforcement Learning by Planning with Online World Models* (ICML 2025): https://proceedings.mlr.press/v267/liu25p.html
6. Pan et al., *Continual Visual Reinforcement Learning with A Life-Long World Model* (ECML 2025): https://arxiv.org/abs/2303.06572
7. Nagabandi et al., *Learning to Adapt in Dynamic, Real-World Environments Through Meta-Reinforcement Learning* (ICLR 2019): https://arxiv.org/abs/1803.11347
