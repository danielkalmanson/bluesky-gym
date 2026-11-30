# sac_ma_af20_ft_dh10: multi-agent fine-tune of af20ft 400k at d_heading 10°

Full report with charts: https://claude.ai/artifact/BK2PxNQY5G4u88T3Yq66fy

2026-11-30. 400k transitions of shared-policy SAC on `JointCpaMissZooEnv` (10 agents, 5 obstacles),
started from `artifacts/sac_ma_af20_ft/checkpoints/ckpt_400000_steps.zip` ("af20ft 400k"), with the
turn per 20 s decision cut from 40° to 10°. Seed-42 data, the launcher (`launch.sh dh10`) and the
scripts are in `experiments/reports/data/gate2_seed42/` (gitignored). Trace aggregates from this
analysis are in `experiments/reports/data/gate2_seed42/dh10_analysis/`.

**Verdict.** The fine-tune failed, and nothing from it should ship. It removed the
zig-zag only partly: reversal 77% → 42%, lag-1 −0.61 → +0.27, so some alternation came back
relative to its own step 0. Its seed-42 traffic numbers are worse than the parent's: intrusions
+0.155 [+0.125, +0.186], RA time +22 s, clean −10 pp. In exchange it flies 108 s shorter and
reaches the goal 1.4 pp more often. The training did not improve its own reward either. Its
seed-42 return is −2.7 ± 2.1 below the untrained parent flown at 10°, and on seed 43 it never
beat step 0. **Ship af20ft 400k unchanged, flown at d_heading 20°.** Against 40° it ties on
traffic (intrusions −0.018 [−0.038, +0.002]), reaches the goal 0.6 pp more often and flies 27 s
shorter, and the zig-zag is gone (lag-1 −0.01). The cost is +4.9 s RA time and −1.4 pp clean.
The binding constraint is turn authority: at 10° every escape from a restricted area or the
sector edge takes longer. RA stays grow 70 → 107 s per entry, sector-outside stays 69 → 241 s per
exit.

## Conclusions

- **The fine-tune lost on traffic, and that loss came from training, not from the smaller
  turn.** Flown at 10° without training, the parent ties itself at 40° on traffic: intrusions
  +0.004 [−0.018, +0.025]. Training at 10° then added intrusions +0.152 [+0.124, +0.180],
  intrusion time +7.0 s and any-LoS +7.7 pp.
- **The RA loss is mostly the turn size.** Of the +22.1 s RA time, +17.1 s is the untrained
  parent at 10° and +5.0 s [+3.1, +6.9] is what training added.
- **Shorter flights come from straighter paths, not from flying faster.** Over 50 traced seed-42
  episodes, the path/initial-distance ratio fell from 1.266 to 1.118 (170.0 → 150.7 km). Mean
  ground speed did not rise (160.5 → 159.8 m/s), and the mean speed action dropped
  (0.521 → 0.463). Net heading change per agent-episode fell from 39° to 28° with the same gross
  turning (232° vs 225°). Decisions with a conflict in view rose from 14.9% to 19.4%. The policy
  deviates less and flies into more conflicts.
- **This is not reward exploitation: the reward says the fine-tune got worse.**
  - Seed-42 deterministic return, fine-tune minus parent at 10°: 400k −2.7 ± 2.1, 300k
    −2.3 ± 2.0.
  - Seed 43, by checkpoint: −2.5 at step 0, then −8.8, −8.3, −2.6, −4.2.
  - Progress shaping does not depend on path. It is +6.44 to +6.49 per agent-episode for every
    variant, so it cannot pay for a shorter path.
  - The only thing in the reward that pays for a shorter flight is the discount on the +50 reach
    bonus. That is about +0.37 discounted per 20 s decision saved (γ = 0.9801), +1.4 measured.
    The extra intrusions cost −3.4 discounted.
  - So the optimizer moved to a trade its own objective scores as a small net loss.
- **Training was disrupted as soon as updates began, then only partly recovered.**
  - Updates start at 10k transitions with an empty buffer. Training return fell to −37 / −47 at
    10–30k transitions, with flight 1380–1520 s and goal 81–88%.
  - Goal rate and flight recovered by ~75k. RA time improved slowly after that (52 → 35 s).
    Intrusions never improved: 0.71–0.79 in every window from 30k on, 0.91 in the 10–30k dip.
  - After 200k the return trend is flat: +1.8 per 100k, r = 0.02.
  - The 40° control continuation of the same parent (`sac_ma_af20_ft_cont`) reached +7.7 to
    +13.6 over 200–400k. This run ended at −0.3.
  - Critic loss ran at 43–54 here against 26–30 in the control, and actor loss at 22–30 against
    10–14.
- **It did learn one thing: avoid the cases that 10° makes nearly inescapable.** Sector exits
  fell 0.077 → 0.032 and timeouts fell 286 → 66 of 10,000 agent-episodes (fine-tune vs parent,
  both at 10°). That is where its +2.2 pp goal rate comes from. Each remaining exit lasts longer
  (175 → 241 s), and the remaining timeouts are worse (return −161 → −288).
- **d_heading 20 holds up outside the episodes it was picked on.** On seed-42 episodes 100–999,
  which were not used to choose it, 20° vs 40° gives intrusions −0.015 [−0.035, +0.005], RA time
  +5.2 s, clean −1.5 pp, goal +0.6 pp and flight −28 s. That matches the 1000-episode result. It
  has not been checked on seed 43.

## Reproduction

- **Env.** `experiments.envs.mdps.joint_cpa_ma.JointCpaMissZooEnv`, read from
  `artifacts/sac_ma_af20_ft_dh10/config.json`. Settings: `n_agents=10`, `action_frequency=20`,
  **`d_heading=10`**, `d_speed=38`, `spd_band_kt=(−25, +25)`, `cpa_sort_by="tcpa"`,
  `miss_side_encoding="tanh"` (5 NM), `tangent_buffer_km=0`. Competition defaults otherwise (5
  obstacles, 3000 s, 5 NM).
- **Observation and action.** 22 observation keys: own state, sector, the obstacle arcs, and
  intruder bearing / CPA / TCPA / miss side. Action `Box(−1, 1, (2,))` for heading and speed.
- **Reward.** Per agent, metric deltas plus shaping (`nav_heading.reward` plus
  `joint_cpa.intrusion_reward`):

| term | weight |
|---|---:|
| reach | +50 |
| progress (per km closed) | +0.05 |
| intrusion event / per s | −5 / −0.5 |
| RA event / per s | −5 / −0.5 |
| sector exit / per s outside | −5 / −0.5 |
| clearance (5 km band, per decision) | −0.2 |
| time (per s) | −0.001 |
| CPA shaping, reversal, path-blocked | 0 |

- **SAC.** These are the values that actually ran. They come from the trainer
  (`experiments/trainers/sac_ma.py`) and the run config, and agree with the checkpoint's update
  counter.
  - Replay: its own `DictReplayBuffer`, 200k, starting empty. `learning_starts` is 10k, and there
    is one gradient step per agent-transition.
  - Optimizer: batch 256, γ 0.9801 (inherited from the parent), τ 0.005, learning rate 3e-4
    (constant).
  - Entropy: `ent_coef` auto with target entropy −2. It was 0.049 in the parent and 0.122,
    0.091, 0.066 and 0.073 at 100k to 400k.
  - Seed 2. 400,003 transitions, 781 episodes (7,810 agent-episodes), 390,013 gradient updates.
  - The checkpoint zip's own `buffer_size=100000`, `learning_starts=100` and `seed=0` are stale
    attributes inherited from the loaded model. The custom loop does not use them. The 90,016
    updates in the first 100,006 transitions confirm a 10k start.
  - SB3 2.9.0, PyTorch 2.13.0, Python 3.13.4, CPU. About 92 min wall clock.
- **Command.** `python -m experiments.train --config sac_ma_af20_ft_dh10`.
  - The config file and its registration in `experiments/configs/__init__.py` are uncommitted.
  - `config.json` records commit `f56cb96` with a dirty tree.
  - `model.zip` is byte-identical to `ckpt_400000_steps.zip`.

## Training progression

Seed 43, multi-agent (100 episodes, 1000 agent-episodes each). Step 0 is the parent flown at 10°.

| | parent @40 | step 0 (@10) | 100k | 200k | 300k | 400k |
|---|---:|---:|---:|---:|---:|---:|
| goal % | 98.1 | 97.3 | 99.2 | 99.0 | **99.5** | 99.4 |
| clean % | **84.1** | 75.5 | 68.7 | 70.6 | 70.5 | 73.4 |
| flight s | 1115 | 1108 | 1027 | 1004 | 991 | **988** |
| intrusions | 0.704 | **0.702** | 0.826 | 0.804 | 0.764 | 0.800 |
| intrusion time s | 58.1 | 57.1 | 58.3 | 58.1 | **56.7** | 57.6 |
| any LoS % | 49.4 | **48.9** | 56.3 | 54.1 | 52.7 | 52.7 |
| RA time s | **10.8** | 25.5 | 46.0 | 39.4 | 37.5 | 36.0 |
| outside sector s | **7.0** | 18.8 | 9.3 | 15.5 | 8.3 | 12.1 |
| return | **11.5** | −2.5 | −8.8 | −8.3 | −2.6 | −4.2 |

Paired against the parent at 40° (n = 100 episodes, ±95%):

- **400k:** intrusions +0.096 ± 0.101, RA time +25.3 ± 7.5 s, clean −10.7 ± 3.2 pp, flight
  −127 ± 28 s.
- **When it happened.** The whole move happened by 100k: flight −88 s, RA time +35 s, clean
  −15 pp. After that, RA time partly recovered and intrusions stayed flat.

Seed 43, single-agent (`sac_joint_cpa_band25_tanh_af20_dh10`, 100 episodes):

| | parent @40 | step 0 (@10) | 100k | 200k | 300k | 400k |
|---|---:|---:|---:|---:|---:|---:|
| goal % | 94 | 90 | 89 | 96 | **98** | 97 |
| clean % | 74 | 58 | 57 | 69 | **77** | 75 |
| flight s | 1279 | 1378 | 1324 | 1159 | **1063** | 1106 |
| intrusions | **1.22** | 1.32 | 1.42 | 1.17 | 1.39 | 1.45 |
| RA time s | **4.2** | 40.6 | 45.7 | 40.4 | 21.3 | 37.0 |

The parent @40 column is `artifacts/sac_ma_af20_ft/evals/sa_eval_log.csv`, row 400k. The
single-agent track moves the same way: flight and goal rate improve while intrusions and RA time
get worse.

Training log (`logs/sac_ma_af20_ft_dh10/training.csv`, stochastic policy, per episode, mean over
10 agents):

| transitions | episodes | return | goal % | clean % | intrusions | RA time s | outside s | flight s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0–10k (no updates) | 20 | **17.1** | 99.0 | **85.5** | 0.720 | **11.4** | 9.0 | **979** |
| 10–30k | 27 | −41.9 | 84.4 | 58.5 | 0.911 | 48.5 | 32.9 | 1449 |
| 30–100k | 133 | −15.3 | 97.7 | 67.5 | 0.741 | 51.8 | 14.7 | 1047 |
| 100–200k | 199 | −5.6 | 99.5 | 71.3 | 0.767 | 42.0 | 10.3 | 996 |
| 200–300k | 201 | −3.4 | 99.5 | 73.0 | 0.761 | 38.0 | 6.5 | 983 |
| 300–400k | 201 | −0.3 | 99.3 | 74.2 | 0.759 | 34.8 | 8.7 | 987 |

The 10–30k row merges the 10–20k window (n = 13, return −36.5) and the 20–30k window (n = 14,
return −46.9). The 0–10k row comes before any gradient update, and its RA time (11.4 s) is about
what the parent scores at 40°. It covers only 20 training scenarios, though. A 50-episode
seed-42 rollout of the stochastic parent at 10° scored return 6.3 and RA time 24.5 s, the same
as the deterministic parent at 10°. So that first window is most likely an easy set of scenarios,
not evidence that the stochastic policy copes with 10°.

## Seed-42 final metrics (1000 episodes, 10,000 agent-episodes each)

| | hold | parent @40 | **parent @20** | parent @10 | ft 300k @10 | ft 400k @10 | af20ft 1M @40 | maft 1.6M |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| goal % | **100.0** | 97.9 | 98.5 | 97.1 | 99.5 | 99.3 | 98.5 | 98.4 |
| clean % | 46.2 | **86.0** | 84.6 | 77.4 | 74.4 | 75.9 | 85.4 | 81.7 |
| flight s | **848** | 1064 | 1036 | 1063 | 962 | 955 | 1026 | 1029 |
| intrusions | 0.877 | 0.659 | **0.641** | 0.663 | 0.759 | 0.814 | 0.696 | 0.856 |
| intrusion time s | 64.7 | 52.1 | 50.3 | 52.4 | 56.3 | 59.4 | **50.0** | 61.0 |
| any LoS % | 58.0 | 47.1 | **45.8** | 47.3 | 52.0 | 55.1 | 48.9 | 56.3 |
| RA time s | 121.7 | **8.4** | 13.3 | 25.5 | 34.1 | 30.5 | 11.8 | 16.7 |
| outside sector s | **0** | 5.1 | 5.7 | 13.5 | 6.6 | 7.8 | 3.8 | 8.8 |
| return | −188.1 | 16.8 | 15.3 | 2.8 | 0.5 | 0.05 | **16.9** | 4.7 |

Paired by episode (mean over agents, n = 1000, 95% CI):

- **Parent @20 − parent @40:**
  - intrusions −0.018 [−0.038, +0.002]
  - any-LoS −1.3 pp [−2.3, −0.2]
  - intrusion time −1.8 s (n.s.)
  - goal +0.6 pp [+0.3, +0.8]
  - flight −27 s [−33, −22]
  - RA time **+4.9 s** [+3.7, +6.0]
  - clean −1.4 pp [−2.0, −0.8]
  - outside sector +0.6 s (n.s.)
- **Parent @20 − hold:**
  - intrusions **−0.236** [−0.267, −0.205]
  - RA time −108 s
  - goal −1.5 pp
  - flight +189 s
- **Parent @10 − parent @40:**
  - intrusions +0.004 [−0.018, +0.025]
  - RA time +17.1 s [+15.5, +18.7]
  - outside sector +8.4 s [+7.1, +9.7]
  - clean −8.6 pp
  - goal −0.7 pp
  - flight −0.5 s (n.s.)
- **ft 300k − parent @40:**
  - intrusions +0.100 [+0.070, +0.130]
  - intrusion time +4.2 s
  - RA time +25.7 s [+23.6, +27.8]
  - clean −11.6 pp
  - goal +1.6 pp
  - flight −101 s [−111, −92]
- **ft 400k − parent @40:**
  - intrusions **+0.155** [+0.125, +0.186]
  - intrusion time +7.3 s [+3.3, +11.2]
  - any-LoS +8.0 pp
  - RA time +22.1 s [+20.1, +24.0]
  - outside sector +2.6 s
  - clean −10.1 pp
  - goal +1.4 pp [+1.1, +1.8]
  - flight −108 s [−118, −99]
- **ft 400k − parent @10** (what training did, with the action held fixed):
  - intrusions +0.152 [+0.124, +0.180]
  - intrusion time +7.0 s
  - RA time +5.0 s [+3.1, +6.9]
  - outside sector −5.8 s [−7.4, −4.1]
  - goal +2.2 pp [+1.8, +2.6]
  - flight −108 s [−117, −98]
  - return −2.7 ± 2.1
  - ft 300k against the same reference: intrusions +0.096, RA time +8.6 s, return −2.3 ± 2.0.
- **ft 400k − hold:** intrusions −0.062 [−0.091, −0.033]. It still beats hold, but by less than
  a third of the parent's margin.
- **af20ft 1M @40 − parent @20:**
  - intrusions +0.055 [+0.028, +0.082]
  - RA time −1.5 s [−2.9, −0.1]
  - outside sector −1.9 s
  - flight −11 s

## Swing analysis

From `scripts/wiggle_stats.py` (per agent-episode heading-action sequences; recomputed for this
report):

| | eps | decisions / agent-ep | reversal | in conflict | free | lag-1 | commanded °/decision | gross ° | net ° |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| parent @40 | 100 | 52.5 | 77.4% | 75.7% | 77.7% | −0.61 | 22.6 | 1102 | 38 |
| parent @20 | 1000 | 52.3 | 51.6% | 53.7% | 51.3% | −0.01 | 8.0 | 407 | 36 |
| parent @10 | 1000 | 53.6 | 26.6% | 30.5% | 25.9% | +0.63 | 4.4 | 232 | 39 |
| ft 300k @10 | 1000 | 48.6 | 41.8% | 45.0% | 41.1% | +0.27 | 4.9 | 233 | 30 |
| ft 400k @10 | 1000 | 48.2 | 41.8% | 45.5% | 40.9% | +0.27 | 4.8 | 225 | 28 |

- **@20 is the uncorrelated point.** Lag-1 is −0.01 and reversal is 51.6%, which is chance for a
  sign. On the first 100 episodes alone the values are 52.6% and −0.04, so 100 episodes were
  enough to place it. Gross turning drops from 1102° to 407° for the same net 36–38°.
- **@10 over-damps.** Lag-1 is +0.63: the parent keeps turning the same way for several
  decisions.
- **The fine-tune moved back toward alternation.** Reversal rose from 26.6% to 41.8% and lag-1
  fell from +0.63 to +0.27. The rise is the same in free flight (+15 pp) as in conflict (+15 pp),
  so it is not avoidance.
- **It turns more and gets less out of it.**
  - Mean |heading action| rose from 0.442 to 0.477.
  - Saturation (|a| > 0.95) stayed at about 11–12%.
  - Gross turning is unchanged, but net turning fell from 39° to 28°.
- **ft 300k and ft 400k are identical** on every swing statistic. The pattern is stable, not a
  transient.

## Failure taxonomy (seed 42, share of 10,000 agent-episodes)

| outcome | hold | parent @40 | parent @20 | parent @10 | ft 300k | ft 400k |
|---|---:|---:|---:|---:|---:|---:|
| goal, clean, no LoS | 17.5 | 44.8 | **45.0** | 39.1 | 33.9 | 31.3 |
| goal, clean, with LoS | 27.4 | 41.2 | 39.7 | 38.3 | 40.5 | 44.6 |
| goal via RA | 55.1 | **7.9** | 9.8 | 14.4 | 22.6 | 21.0 |
| goal, left sector | 0.0 | 3.3 | 3.3 | 3.7 | 1.7 | 1.8 |
| goal, RA and left sector | 0.0 | 0.7 | 0.7 | 1.7 | 0.8 | 0.7 |
| no goal (timeout) | 0.0 | 2.1 | 1.6 | 2.9 | **0.5** | 0.7 |

Per-event cost (seed 42, all agent-episodes):

| | hold | parent @40 | parent @20 | parent @10 | ft 300k | ft 400k |
|---|---:|---:|---:|---:|---:|---:|
| RA s per entry | 153 | **70** | 90 | 110 | 109 | 107 |
| outside-sector s per exit | — | **69** | 88 | 175 | 221 | 241 |
| LoS s per event | 74 | 79 | 79 | 79 | 74 | 73 |
| timeouts (of 10,000) | 0 | 211 | 155 | 286 | **55** | 66 |

- **Turn authority sets the cost of every escape.**
  - At 0.5°/s a 90° turn takes 180 s and a reversal takes 360 s, against 45 s and 90 s at 40°.
  - Each RA entry therefore lasts 50% longer at 10°, and each sector exit 2.5 to 3.5 times as
    long.
  - LoS duration does not change: ~75 s per event, because both aircraft separate.
- **The fine-tune shifted episodes between classes; it did not remove a failure mode.** Measured
  against the parent at 10°:
  - Its "via RA" share grew from 14.4% to 21.0%, while the mean RA stay in that class stayed the
    same (137 vs 136 s). It cuts through obstacles more often.
  - It turned clean, LoS-free flights into clean flights with LoS (39.1/38.3 → 31.3/44.6).
  - Even its LoS-free clean flights are shorter: 874 s against 919 s for the parent at 10° and
    976 s at 40°. The straight-line bias shows up in every class.
- **Local minimum: straight-ish, mildly alternating flight that pre-empts conflicts less.**
  - Conflict-in-view decisions rose from 14.9% to 19.4%, and net heading change fell.
  - The 300k and 400k checkpoints are indistinguishable, both on seed 42 and in the swing
    statistics.
  - The training return has been flat since 200k.

## Reward: does progress outweigh the penalties?

No. Per-term reconstruction over 50 traced seed-42 episodes (500 agent-episodes). Every term
except progress is rebuilt from the logged metric deltas and the weights. Clearance comes from
`clearance_cost()` and progress is the residual. "Disc." is discounted from t = 0 with
γ = 0.9801 per decision.

| term (per agent-episode) | parent @40 | parent @20 | parent @10 | ft 400k @10 | disc. parent @10 | disc. ft 400k |
|---|---:|---:|---:|---:|---:|---:|
| reach | +49.5 | +49.8 | +48.5 | +49.9 | +19.0 | +20.5 |
| progress | +6.46 | +6.49 | +6.44 | +6.49 | +4.03 | +4.15 |
| intrusion | −28.0 | −25.1 | −29.8 | −33.5 | −17.5 | −20.9 |
| restricted area | −4.9 | −6.9 | −14.9 | −13.5 | −8.1 | −7.4 |
| sector | −1.6 | −1.2 | −3.3 | −1.8 | −1.4 | −0.9 |
| clearance | −0.35 | −0.41 | −0.59 | −0.54 | −0.33 | −0.30 |
| time | −1.02 | −1.01 | −1.05 | −0.93 | −0.63 | −0.60 |
| **return** | 20.2 | 21.7 | 5.3 | 6.1 | −4.9 | −5.6 |

- **Progress is path-independent** (≈ 0.05 × the distance closed), so it is the same for every
  variant and cannot pay for a shorter path.
- **`w_time` is negligible.** The fine-tune's 108 s saving is worth 0.11.
- **The only real pull toward shorter flights is the discount on the +50 reach.**
  - Saving one 20 s decision near arrival (decision ~50) is worth 50 · γ^50 · (1/γ − 1) ≈ 0.37.
  - An intrusion costs −5 − 0.5 × 74 s ≈ −42 undiscounted.
  - The fine-tune traded +0.15 intrusions (≈ −3.4 discounted) for about 5 decisions saved
    (≈ +1.4). The reward ranks that trade below the parent at 10°.
- **Reward and the scored metrics agree in sign.** Across the fine-tune's 10,000 seed-42
  agent-episodes, Spearman correlations of return with intrusion time, intrusion events and RA
  time are −0.69, −0.63 and −0.47. There is no term that pays while a metric worsens.
- **Noise caveat.** On these 50 episodes the RA term happens to favour the fine-tune
  (24.4 vs 27.2 s RA). Over 1000 episodes it goes the other way (+5.0 s). The traffic and reach
  terms point the same way in both samples.
- **Conclusion.** The fine-tune is an optimization that failed to find a better policy for the
  10° action within 400k transitions. It did not exploit the reward.
  - Updates on an empty buffer hit a critic trained for 40° actions, and the policy fell to −42
    training return (10–30k).
  - It recovered through the cheapest lever available: fewer sector exits and timeouts, and
    straighter paths.
  - It never rebuilt the avoidance that each turn now buys less of.
  - The mechanism is inferred. No replay buffer was saved, so TD error and critic spread could
    not be measured.

## Recommendations

1. **Multi-agent pick: af20ft 400k (`artifacts/sac_ma_af20_ft/checkpoints/ckpt_400000_steps.zip`)
   flown at `d_heading = 20`.** Verified on seed 42 (1000 episodes, and on the 900 not used to
   pick 20).
   - Traffic ties 40°, goal +0.6 pp, flight −27 s.
   - The zig-zag is gone, and the deliverables include a video.
   - It costs +4.9 s RA time and −1.4 pp clean.
   - If RA time is weighted above smoothness, 40° remains the alternative. It is the best on RA
     time (8.4 s) and clean (86.0%).
   - Not af20ft 1M: against @20 it has +0.055 intrusions.
2. **Confirm 20° on seed 43 before final submission.** 20 was chosen on seed 42's first 100
   episodes. The 900-episode hold-out removes most of that bias, but model selection is meant to
   happen on seed 43.
   - Run 100 seed-43 episodes at 20° (and at 25° and 30°, whose step-0 raw files were not kept),
     paired against `artifacts/sac_ma_af20_ft/evals/ma_s43_400000.csv`.
   - `scripts/step0.py` hard-codes seed 42, so it needs a seed argument, or use `eval_ma` with a
     d_heading-20 config.
3. **Wire the official harness to 20°.** `scripts/evaluate_competition.py` (uncommitted edits)
   builds the env from `COMPETITION_CONFIG`'s env_kwargs. `sac_ma_af20_ft` carries
   `d_heading = 40`, and there is no override.
   - Register an eval-only config, e.g. `sac_ma_af20_ft_dh20` = `sac_ma_af20_ft` with
     `env_kwargs["d_heading"] = 20`.
   - Then run
     `COMPETITION_CONFIG=sac_ma_af20_ft_dh20 python -m scripts.evaluate_competition --env ma --model artifacts/sac_ma_af20_ft/checkpoints/ckpt_400000_steps.zip`.
   - Check that it reproduces `ma/af20ft_400k_dh20_0.csv` (intrusions 0.641, RA time 13.3 s).
4. **Drop `sac_ma_af20_ft_dh10`. Do not continue it.** Its 300k and 400k checkpoints are level,
   and both lose to their own step 0 on reward and on traffic.
5. **If a smaller turn is fine-tuned again (proposal, unverified):**
   - Use 20°, not 10°. At 20° the untrained policy has no alternation left to remove, and avoidance
     still has the authority it needs.
   - Protect the start: a longer `learning_starts`, a lower learning rate, or seeding the buffer
     with on-policy transitions at the new d_heading. Every fine-tune from this parent dipped once
     updates began on an empty buffer: this run to −42, the 40° continuation to −5.
6. **Single-agent: unchanged.** At 10° the single-agent track also loses RA time (4.2 → 37.0 s on
   seed 43). The single-agent pick stays af20 / af30 500k.

## Still open

- **Seed-43 numbers for @20, @25 and @30.** A launch of these evaluations was not permitted in
  this session.
- **Why updates at 10k collapse the policy.** It could be critic re-fitting to the new action
  scale or overfitting on a 10k buffer. No buffer was saved and only four SB3 log rows exist, so
  TD error and critic spread could not be measured.
- **The 0–10k training window.** Before any update, return was 17.1 and RA time 11.4 s. A
  seed-42 stochastic rollout of the same policy did not reproduce that, but 20 scenarios cannot
  settle it.
- **Whether a fine-tune at 20° would gain anything over the untrained @20.** Not run.

**Provenance.**
- **Training data:** `logs/sac_ma_af20_ft_dh10/{training.csv, sb3/progress.csv, train_stdout.log}`
  (781 episodes, 4 SB3 rows).
- **Checkpoints:** `artifacts/sac_ma_af20_ft_dh10/checkpoints/ckpt_{1,2,3,4}00000_steps.zip`, read
  with `load_from_zip_file`.
- **Seed 43:** `artifacts/sac_ma_af20_ft_dh10/evals/ma_s43_*.csv` and `sa_eval_log.csv` (100
  episodes each), plus `artifacts/sac_ma_af20_ft/evals/{ma_s43_400000.csv, sa_eval_log.csv}`.
- **Seed 42:** `experiments/reports/data/gate2_seed42/ma/*_0.{csv,npz}` (1000 episodes each,
  except the 100-episode parent @40 npz). Paired CIs were recomputed with `scripts/compare.py`.
  `ma_compare_dh10.txt` matches.
- **Swing table:** recomputed with `scripts/wiggle_stats.py`. The step-0 rows for 25° and 30° are
  quoted from the run config's docstring. Their raw files were not kept.
- **Traces:**
  - New in this report: per-decision traces of 50 seed-42 episodes for the parent at 40°, 20° and
    10° and ft 400k at 10°, deterministic and stochastic (scratch scripts).
  - The deterministic traces reproduce the 1000-episode CSVs exactly on episodes 0–49.
  - Path length is ground speed × 20 s × decisions, an approximation that ignores turn geometry
    within a decision.
  - Saved as `dh10_analysis/trace50_*.csv` and `trace50_summary.csv`.
- **Controls:** the `sac_ma_af20_ft_cont` and `sac_ma_af20_ft` logs were used as 40° controls for
  the training curve. They use different training seeds, so their returns compare as trends, not
  per scenario.
- **Logs:** one HDG-formatting traceback in `logs/ma_af20ft_400k_dh20.log` (one dropped command).
  None in the three 10° logs.
- **Harness:** all seed-42 numbers come from `experiments.eval_ma` / `step0.py`, which follow the
  official protocol but are not `scripts/evaluate_competition.py`.

## Addendum: seed-43 check of 20° (selection-bias control)

af20ft 400k flown with `sac_ma_af20_ft_dh20` vs `sac_ma_af20_ft` (40°). First 300 seed-43 episodes, 3000
agent-episodes each, paired by episode (`launch_s43.sh`, `ma_s43_compare_dh20.txt`). Shard 0 at 40° reproduces the
training-time seed-43 eval exactly.

| | 40° | 20° | 20° − 40° (95% CI) |
|---|---:|---:|---|
| intrusions | 0.667 | 0.655 | −0.012 [−0.047, +0.023] |
| intrusion time s | 51.1 | 52.3 | +1.2 [−3.8, +6.2] |
| RA time s | 10.6 | 13.2 | +2.5 [+0.2, +4.8] |
| clean % | 86.0 | 84.7 | −1.3 [−2.4, −0.1] |
| goal % | 97.9 | 98.1 | +0.2 (n.s.) |
| flight s | 1089 | 1062 | −27.7 [−38, −17] |

The seed-42 picture holds on held-out scenarios: traffic tie, about 28 s shorter flights, about 2.5 s more RA time.
20° is confirmed as the multi-agent deployment setting.
