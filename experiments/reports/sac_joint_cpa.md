# sac_joint_cpa — 1M-step SAC, first joint [heading, speed] policy with a traffic observation

Full report with charts: https://claude.ai/artifact/U3xN7GeH5oudpxJ5Cf7Dxq

**Verdict.** The traffic terms bought a small intrusion cut against the traffic-blind
submission and paid for it with most of the navigation. On the seed-42 first-1000,
`ckpt_1000000` flies **1.251 intrusion events / 104.7 s** against `sac_nav_arcs`
`ckpt_400000`'s **1.593 / 140.6 s** (p<1e-4), but it **still loses to hold-course** (1.127 /
96.3 s; +0.124 events, p=0.005) and gives up **8.9 pp of goal rate, 30.9 pp of clean-goal share
(86.3% → 55.4%), +393 s of flight time and +38.9 s of restricted-area time**; blinding its
traffic keys in closed loop keeps two thirds of the intrusion cut, so most of it comes from a
different path, not from avoidance. **Do not ship any `sac_joint_cpa` checkpoint; keep
`artifacts/sac_nav_arcs/checkpoints/ckpt_400000_steps.zip`.** If a joint checkpoint must be
carried forward (warm start, first MA baseline), take **`ckpt_1000000`**: the four checkpoints
run at n=1000 are statistically tied on intrusions (1.206–1.282 events; 400k vs 1M −0.045,
p=0.27) and 1M is best on goal (88.3%) and flight time (1552 s), at −3.9 pp clean vs 750k
(p=0.018); `best_model.zip` (750k) was picked on a metric that ignores intrusions. The binding
constraint is the observation: the policy reads the traffic keys hard (|Δa| **0.706** when they
are shuffled, more than the goal bearing's 0.659) yet turns the CPA-opening way **49.9%** of the
time, the same as the traffic-blind arcs policy (48.8%), because the four keys cannot say which
way to turn — the **side of the predicted miss vector**, which is not observed, gives that
direction in **99.1%** of conflict states against 55–61% for anything that is. On trends,
nav converged at **~380–390k** steps (2.2× later than arcs), speed collapsed into bang-bang at
the envelope edges (**30.2%** of decisions at 130 kt vmin), and intrusions **never moved** at any
point of training.

## Conclusions

- **Against the traffic-blind submission, intrusions fell by a fifth; against doing nothing, they
  rose.** Seed-42 first-1000, deterministic, paired on identical scenarios. `ckpt_1000000` vs
  arcs `ckpt_400000`: intrusion events **1.251 vs 1.593** (−0.342, 408 episodes better / 232
  worse, p<1e-4), intrusion time **104.7 vs 140.6 s** (−35.9 s, p<1e-4), intrusion-free episodes
  **31.6% vs 21.3%** (p<1e-4). Against hold-course: **+0.124 events (p=0.005), +8.4 s
  (p=0.013)**, intrusion-free 31.6% vs 37.4% (p=0.001). `ckpt_750000` is the same picture
  (1.229 / 104.6 s; +0.102 / +8.3 s vs hold, p=0.021 / 0.007). The arcs policy's detours add
  +0.466 events over hold-course; this run takes back 73% of that excess and no more.
- **Two thirds of that cut is not traffic awareness.** Re-running `ckpt_1000000` with every
  traffic slot rewritten to "diverging at its true range and bearing" (no conflict information,
  in-distribution) on the first 500 seed-42 episodes: intrusions rise only **1.172 → 1.302
  (+0.130, p=0.016)**, still well below arcs' 1.580 on those episodes. Of the 0.408 gain over
  arcs, 0.278 (68%) survives blinding and comes from the joint policy's own path and speed
  profile (head-on intrusions 0.548 vs arcs 0.898 per episode). Blinding also **raises** clean
  share 53.2% → 59.0% (p=0.013): reading the traffic keys costs nav.
- **The nav side regressed on every metric, by more than any run in the lineage has moved it.**
  `ckpt_1000000` vs arcs `ckpt_400000`: goal **88.3% vs 97.2%** (17 gained / 106 lost,
  p<1e-4), clean **55.4% vs 86.3%** (31 / 340, p<1e-4), flight **1552 vs 1158 s**, RA events
  **0.499 vs 0.142**, RA time **52.1 vs 13.2 s**, sector time **17.4 vs 7.9 s** (all p≤3e-4).
  Timeouts **11.7% vs 2.8%**. Clean share is still above hold-course's 43.7% — it does avoid
  obstacles — but it is back near the original disc-obstacle `sac_nav` run's 57.7% (training
  logs, per the MDP README), i.e. the whole lineage's nav gain is gone.
- **No learned directional avoidance.** On 17,549 predicted-conflict states (some intruder
  converging with CPA < 5 NM within 300 s, none yet in loss of separation), the heading action
  agrees with the turn that opens the CPA **49.9%** of the time; speed agrees **49.0%**. Flat
  across urgency: 49.2% (TCPA 0–60 s), 50.4% (60–120 s), 49.8% (120–300 s). The traffic-blind
  arcs policy scores **48.8%**. The measure has bite: steps where the heading agreed opened the
  predicted miss distance by **+1.57 NM** over the next decision, steps where it disagreed closed
  it by **−0.68 NM**. The policy does *manoeuvre more* near traffic — per-step turns >5° on
  68.8% of conflict steps vs 57.4% clear, |ΔCAS| >5 kt on 38.8% vs 30.5%, and it flies faster
  (243 vs 208 kt mean CAS) — it just does so in a random direction.
- **Root cause: the turn direction is aliased in the observation.** `intruder_tcpa`,
  `intruder_cpa` and the current relative bearing do not determine which side the intruder will
  pass on: for a given bearing and miss distance, a miss vector to the left and its mirror to the
  right produce the same three numbers. What breaks the tie is the direction of the relative
  velocity, which is not observed (nor is range, for converging slots). Measured on the 1M
  policy's own conflict states: turning away from the **miss-vector side** opens the CPA in
  **99.1%** of states (750k 99.0%, hold 99.3%, arcs 99.1%); turning away from the **current
  bearing** — the best directional cue the obs carries — in **60.1%**; a binned lookup over
  (TCPA, CPA, bearing, own speed), trained on even episodes and tested on odd, gets **55.7%**
  (750k 55.1%, hold-course trajectories 57.1%, arcs 60.5%), and adding the unobserved range only
  lifts it to 59–65%. The policy is at 50.0% against the miss-side rule and turns away from the
  bearing on only 47.9%. The joint_cpa docstring anticipates this ("the CPA's own direction still
  has to be inferred from the bearing plus the closing geometry"), but the closing geometry is not
  in the observation. Same failure shape as the original disc obstacles: identical observations,
  opposite correct actions.
- **The policy reads the traffic keys as context, not as a steering signal.** Perturbation probe,
  32,654 states from 200 seed-42 episodes of `ckpt_1000000`, mean |Δa| (heading, speed): traffic
  block replaced by another state's **0.706 / 0.691**; goal bearing replaced **0.659 / 0.393**;
  obstacle block replaced **0.753 / 0.685**; goal bearing rotated ±10° **0.247 / 0.090**; slot-0
  bearing rotated 10° **0.043 / 0.030**. The traffic effect is as large in clear states
  (0.702) as in conflict states (0.727). Mirroring every intruder bearing left↔right flips the
  heading sign on **41.4%** of conflict states vs 35.6% of clear ones, and the heading change
  traffic induces points away from the slot-0 intruder **52.6%** of the time (n=2,101). The
  network spends a lot of capacity on the 40 traffic floats and gets no direction out of them.
- **Speed is bang-bang at the envelope edges, and it is the flight-time story, not the
  avoidance story.** `ckpt_1000000`, 155,573 decisions: CAS median **210.5 kt**, p25 =
  **130.2 kt** (OpenAP vmin), **30.2%** of decisions within 2 kt of vmin, **24.2%** within 2 kt
  of vmax (316.8 kt), **1.6%** within 2 kt of the 291.6 kt cruise. `ckpt_750000` is slower:
  median 180.6 kt, 36.0% at vmin. Across goal episodes, mean CAS explains flight time
  (Spearman **−0.82**) and not intrusions (ρ=+0.05). CAS decays through the episode (268.7 kt in
  the first 2 min, 220.6 kt at 300–600 s, 201.0 kt at 1200–1800 s). Timeouts are vmin loiters:
  117 episodes, mean CAS 162 kt, **59%** of their steps at vmin, median heading integral
  **2,233°**, ending a median 104 km from the goal.
- **The reward is net negative and dominated by an unavoidable traffic cost.** Mean
  per-episode contribution at 1M: intrusion **−58.6** against reach **+44.2**, progress +5.9,
  restricted −28.6, sector −9.4, clearance −2.7, time −1.6; total −50.2. Hold-course under the
  same reward collects −53.8 of intrusion penalty doing nothing. The ranking it induces is wrong
  for the competition: a drifting timeout (**−45.7**) scores above a goal through a restricted
  area (**−90.2**) and close to a clean goal with an intrusion (**−30.2**). 83% of states have a
  negative min-Q; across Q quintiles the speed action falls from **+0.31** (top) to **−0.23 to
  −0.27** (bottom three) and vmin occupancy rises from 13% to 36–43% — consistent with a
  discounting incentive to postpone a net-negative future, though this is correlational.
- **Learning curve: nav converged at ~380–390k, intrusions never moved.** Stitched training log
  (5,246 stochastic episodes, one segment): rolling-200 goal rate within 2 pp of its 800k–1M
  plateau (86.3%) at **390,374** steps, clean share (58.5%) at **379,637** — against
  `sac_nav_arcs`'s **176,807** and the lineage's 100–175k. After 500k, goal and clean are flat
  (+0.1 pp/100k, p=0.80; −0.1 pp/100k, p=0.83) while flight time (**−40 s/100k, p=2e-5**) and RA
  time (**−5.1 s/100k, p=0.002**) are still falling at 1M. Intrusion time per episode is
  106–119 s in **every** 100k block from the first; per 1,000 s flown it *rose* 38 → 71 s
  because flights got shorter and the traffic did not get avoided.
- **The checkpoint sweep is a nav plateau with intrusion noise on top.** 20 checkpoints × first
  200 seed-42 episodes: from 500k on, goal 84–89.5%, clean 51–60.5%, intrusions **1.090–1.295**
  (hold-course 1.125 on the same 200). No checkpoint differs from hold-course on intrusion events
  at p<0.05 except 750k, which is *worse* (+0.170, p=0.05). Intrusion rankings on seed 42 and
  on the training-time seed-43 eval are **anti-correlated** (Spearman −0.31, p=0.24) — there is
  no intrusion signal between checkpoints to select on. The two sweep leaders confirm it: 400k
  (1.040) and 500k (1.105) regress to **1.206 and 1.282** at n=1000 and to 1.248 / 1.326 on the
  800 episodes they were not selected on. Across checkpoints ≥250k, intrusions
  trade weakly against nav: ρ(intrusions, flight time) = −0.50 (p=0.05), ρ(intrusions, goal) =
  +0.41 (p=0.12).
- **The critic is ~5× noisier than the nav runs'.** Held-out seed-42 transitions (4,096 from
  `ckpt_750000`'s rollouts, never in any buffer): |TD| **9.2–11.1** from 200k on (arcs:
  1.8–2.2), twin-critic spread **11.9–14.7** (arcs ~2.5), mean Q −43 to −53 (arcs +14 to +19).
  Mild re-randomisation at 550–700k (auto-entropy 0.065 → **0.087**, |TD| 9.18 → 11.14, spread
  11.9 → 14.7) with partial recovery after; it coincides with no behavioural regression large
  enough to see in the sweep.

## Reproduction

**Command.** From `artifacts/sac_joint_cpa/config.json` (`written_at` 2026-11-09T20:18:50Z,
`git_commit` `9963002`) and `experiments/configs/sac_joint_cpa.py`:

```bash
python -m experiments.train --config sac_joint_cpa
```

Single continuous segment: one `logs/sac_joint_cpa/training.csv`, episodes 1→5,246, timesteps
300→999,902, monotone in both, no `training_from_*.csv`, no `artifacts/logs/sac_joint_cpa/`.
`logs/sac_joint_cpa_train.out` reports `time_elapsed 8658` s, `fps` 114–120, and 20
`SubprocessEvalCallback` launches. Checkpoint mtimes run 22:25 → 00:43 on a ~7.3 min/50k cadence
with no gaps.

**Source state.** `joint_cpa.py` (mtime 22:12:31) and `configs/sac_joint_cpa.py` (22:18:42) are
**untracked** and predate the run's start (22:18:50 local), so `git_commit 9963002` alone does
not reproduce the run — the working tree does. `configs/rewards.py` (the new
`JointRewardConfig`) and `core/actions.py` are modified-uncommitted from Nov 8, also before the
run; the `core/actions.py` diff is a docstring fix only (`d_speed` is in knots, as it always
was). Nothing was modified by this analysis.

**Env** — `JointCpaEnv` from the recorded `config.json`; `CompetitionEnv` defaults otherwise:
`n_intruders=10, n_obstacles=5, d_heading=20.0, d_speed=19.0` kt/decision,
`action_frequency=10, episode_time_limit=3000.0, intrusion_distance=5.0, distance_margin=5.0,
ac_spd=150.0 m/s (291.6 kt CAS), altitude=350, center=(52.0, 4.0)`; `tangent_buffer_km=0.0`,
`cpa_sort_by="tcpa"`, `tcpa_norm_s=600, tcpa_clip_s=3000, cpa_norm_nm=50, cpa_clip_nm=250`.
Episode = max 300 decisions. Scenario distribution: `core/scenario.py` defaults; intruder speeds
120–180 m/s, routes biased toward the agent's start→goal line, intruders never deleted (they fly
on past their last waypoint; max observed range 316 NM, no absent slot ever occurred).

**MDP** — action `Box(-1,1,(2,), float64)` = [heading ±20°, CAS ±19 kt] per decision, both
relative to the current state; BlueSky clips SPD at OpenAP vmin/vmax (130.2 / 316.8 kt, both
reached in the data). Observation `Dict` of **21 keys / 126 floats**, read from every zip's
stored `observation_space` and identical to the current MDP: the 17 `nav_arcs` keys (86 floats)
plus `intruder_tcpa(10), intruder_cpa(10), intruder_cos_bearing(10), intruder_sin_bearing(10)`.
All 20 checkpoints loaded and ran against today's code.

**Reward** — `nav_heading.reward` with the `sac_nav_arcs` weights plus two intrusion terms:

| term | weight | metric |
|---|---|---|
| `w_reach` | `+50.0` | Δ`waypoint_reached` |
| `w_progress` | `+0.05` | km closed toward the goal this step |
| `w_restricted_time` / `_event` | `−0.5` / `−5.0` | Δ`time_in_restricted_area` / Δ`restricted_area_events` |
| `w_sector_time` / `_event` | `−0.5` / `−5.0` | Δ`time_outside_sector` / Δ`sector_exit_events` |
| `w_clearance` | `−0.2` | `clearance_cost()`, `clearance_band_km=5.0`, exponent 1.0 |
| `w_path_blocked` | `0.0` | disabled |
| `w_time` | `−0.001` | Δ`flight_time` |
| **`w_intrusion_time`** | **`−0.5`** | Δ`intrusion_time` (aircraft-seconds within 5 NM) |
| **`w_intrusion_event`** | **`−5.0`** | Δ`intrusion_events` |

Reconstructed from the scored metrics plus the logged progress and clearance terms, the return
matches `total_reward` exactly except for events that already exist at `reset()` — the reset-time
`_update_metrics(dt=0)` counts spawn-time intrusions (and one spawn inside a restricted area,
episode 391) before the reward baseline, so their −5 is never charged (95 of 1,000 episodes at 1M:
94 with a spawn-time intrusion plus episode 391; exactly 5.0 per event). Harmless to learning; noted so the reconstruction is auditable.

**SAC** (from the zips): `MultiInputPolicy`, `policy_kwargs {'use_sde': False}` → `net_arch`
SB3 default `[256,256]`, 2 critics, actor **99,332** parameters; `learning_rate=3e-4`
(constant), `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`, `tau=0.005`,
`learning_starts=100`, `train_freq=1 step`, `gradient_steps=1`, `target_update_interval=1`,
`ent_coef="auto"` (**target entropy −2.0**, for the 2-D action; final **0.0761**),
`use_sde=False`, `seed=0`. `num_timesteps=1,000,000`, `_n_updates=999,900`,
`_episode_num=5,246`; `ep_info_buffer` mean return −54.5, mean length 154.2 decisions. SB3
2.9.0, torch 2.13.0, gymnasium 1.3.0, numpy 2.3.5, Python 3.13.4, CPU, macOS arm64.
`best_model.zip` is byte-identical to `ckpt_750000_steps.zip` (sha256 `3669d8fec552…`),
picked on seed-43 clean-goal rate (65.0%), which ignores intrusions.

## Results

### Scored metrics, official protocol (seed 42, first 1000 episodes, deterministic)

Same table shape as `scripts/evaluate_competition.py::summarize`, plus derived shares.
`total_reward` is omitted across MDPs: the joint reward has two extra terms, so it is not
comparable to arcs'.

| metric | joint `ckpt_400000` | joint `ckpt_500000` | joint `ckpt_750000` (= best_model) | joint `ckpt_1000000` | arcs `ckpt_400000` (submission) | hold-course |
|---|---:|---:|---:|---:|---:|---:|
| Goal completion rate [%] | 81.4 | 87.9 | 86.2 | 88.3 | 97.2 | 100.0 |
| Flight time [s] | 1916 | 1680 | 1635 | 1552 | 1158 | 852 |
| Intrusion events | 1.206 | 1.282 | 1.229 | 1.251 | 1.593 | 1.127 |
| Intrusion time [s] | 104.3 | 110.5 | 104.6 | 104.7 | 140.6 | 96.3 |
| Restricted-area events | 0.367 | 0.350 | 0.399 | 0.499 | 0.142 | 0.813 |
| Restricted-area time [s] | 51.93 | 58.36 | 58.40 | 52.14 | 13.22 | 129.93 |
| Sector-exit events | 0.144 | 0.129 | 0.132 | 0.138 | 0.078 | 0.000 |
| Time outside sector [s] | 29.14 | 24.11 | 25.56 | 17.42 | 7.87 | 0.00 |
| Clean-goal share [%] | 56.1 | 58.9 | 59.3 | 55.4 | 86.3 | 43.7 |
| Intrusion-free episodes [%] | 32.9 | 31.8 | 33.5 | 31.6 | 21.3 | 37.4 |
| All-zero (clean and intrusion-free) [%] | 15.0 | 14.6 | 14.6 | 11.8 | 16.4 | 9.7 |
| Timeouts [%] | 18.6 | 12.1 | 13.8 | 11.7 | 2.8 | 0.0 |

400k and 500k were picked for the 1000-episode re-run *from* the first 200 of these same
episodes, where they looked best on intrusions (1.040 and 1.105). At n=1000 they regress to
1.206 and 1.282, and on the 800-episode hold-out (episodes 200–999) to **1.248** and **1.326**
(vs hold-course 1.128, p=0.015 and p=3e-4). Paired at n=1000, 400k vs 1M: intrusion events
−0.045 (p=0.27), intrusion time −0.4 s (p=0.84), goal −6.9 pp (p<1e-4), flight +364 s; 750k vs
1M: intrusions +0.022 (p=0.56), clean +3.9 pp (p=0.018), flight +84 s (p<1e-4), goal −2.1 pp
(p=0.085). The four joint candidates are statistically tied on intrusions; they differ only on
nav.

Pairing is valid: the hold-course re-run under `JointCpaEnv` reproduces the checked-in
`sac_nav_arcs/eval_holdcourse_1000ep.csv` goal and intrusion-event columns on 1000/1000
episodes (flight time differs by ≤1 s on 137, because a zero action still re-issues HDG/SPD
commands). The arcs `ckpt_400000` re-run reproduces its CSV on 976/1000 episodes (97.2% goal
both; 24 chaotic divergences move RA time 13.22 → 10.76 s); arcs figures in the tables are the
checked-in ones.

### Checkpoint sweep (first 200 seed-42 episodes; seed-43 columns are the training-time eval)

| ckpt | goal | clean | flight | intr. events | Δ vs hold (p) | intr. time | RA time | sector time | timeouts | seed-43 goal / clean / intr. events |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50k | 6.5% | 4.0% | 2945 s | 1.275 | +0.150 (0.21) | 106.7 s | 123.2 s | 148.7 s | 93.5% | 9% / 3% / 1.42 |
| 100k | 14.5% | 8.5% | 2860 s | 1.275 | +0.150 (0.14) | 112.1 s | 94.9 s | 61.2 s | 85.5% | 20% / 13% / 1.56 |
| 150k | 39.0% | 23.0% | 2630 s | 1.125 | +0.000 (0.87) | 88.6 s | 81.4 s | 61.8 s | 61.0% | 51% / 23% / 1.21 |
| 200k | 60.5% | 34.5% | 2404 s | 1.120 | -0.005 (0.92) | 84.7 s | 88.2 s | 49.6 s | 39.5% | 69% / 43% / 1.09 |
| 250k | 75.0% | 44.5% | 2167 s | 1.065 | -0.060 (0.37) | 90.6 s | 85.4 s | 24.5 s | 25.0% | 81% / 42% / 1.30 |
| 300k | 59.0% | 38.0% | 2422 s | 1.130 | +0.005 (0.91) | 101.5 s | 58.0 s | 81.1 s | 41.0% | 70% / 46% / 1.13 |
| 350k | 75.5% | 50.5% | 2148 s | 1.085 | -0.040 (0.69) | 93.6 s | 66.1 s | 24.9 s | 24.5% | 74% / 54% / 1.21 |
| 400k | 81.0% | 57.0% | 1976 s | 1.040 | -0.085 (0.40) | 82.4 s | 46.4 s | 30.7 s | 19.0% | 84% / 58% / 1.32 |
| 450k | 81.0% | 50.0% | 1875 s | 1.155 | +0.030 (0.71) | 95.7 s | 57.7 s | 42.2 s | 19.0% | 89% / 61% / 1.20 |
| 500k | 88.5% | 54.0% | 1675 s | 1.105 | -0.020 (0.83) | 90.8 s | 59.5 s | 14.2 s | 11.5% | 85% / 57% / 1.35 |
| 550k | 86.0% | 53.0% | 1713 s | 1.205 | +0.080 (0.56) | 103.6 s | 66.5 s | 13.7 s | 14.0% | 90% / 60% / 1.14 |
| 600k | 86.5% | 52.0% | 1737 s | 1.090 | -0.035 (0.61) | 94.0 s | 58.6 s | 37.1 s | 13.5% | 90% / 62% / 1.32 |
| 650k | 89.5% | 54.5% | 1677 s | 1.155 | +0.030 (0.73) | 92.6 s | 72.7 s | 22.4 s | 10.5% | 89% / 54% / 1.19 |
| 700k | 87.5% | 56.0% | 1615 s | 1.205 | +0.080 (0.33) | 101.3 s | 64.6 s | 21.7 s | 12.5% | 88% / 57% / 1.24 |
| 750k | 84.0% | 51.0% | 1748 s | 1.295 | +0.170 (0.05) | 104.9 s | 60.1 s | 32.8 s | 16.0% | 88% / 65% / 1.22 |
| 800k | 88.5% | 57.0% | 1650 s | 1.210 | +0.085 (0.35) | 103.6 s | 51.4 s | 15.8 s | 11.5% | 85% / 58% / 1.43 |
| 850k | 89.0% | 60.5% | 1599 s | 1.205 | +0.080 (0.50) | 110.6 s | 50.8 s | 11.3 s | 11.0% | 89% / 59% / 1.23 |
| 900k | 88.0% | 57.5% | 1599 s | 1.165 | +0.040 (0.81) | 97.5 s | 47.6 s | 10.9 s | 12.0% | 90% / 63% / 1.28 |
| 950k | 87.0% | 54.5% | 1562 s | 1.130 | +0.005 (0.87) | 95.6 s | 52.0 s | 5.3 s | 13.0% | 91% / 62% / 1.30 |
| 1000k | 86.5% | 53.0% | 1628 s | 1.230 | +0.105 (0.25) | 102.0 s | 48.8 s | 20.9 s | 13.5% | 97% / 56% / 1.16 |
| _hold-course_ | 100% | 41.5% | 854 s | 1.125 | — | 87.9 s | 129.2 s | 0 s | 0% | 100% / 46% / 1.06 |
| _arcs `ckpt_400000`_ | 95.0% | 85.5% | 1190 s | 1.500 | +0.375 | 122.9 s | 8.5 s | 11.7 s | 5.0% | 95% / 87% / 1.45 |

Δ vs hold is paired on the same 200 episodes (Wilcoxon). Seed-43 hold-course and arcs columns
were measured for this report (100 episodes each, same protocol as `eval_log.csv`); the
training-time eval never had a baseline to compare against. On seed 43, too, **no checkpoint
ever matched hold-course's 1.06 events / 79.5 s** (best: 200k at 1.09 / 96.9 s). The goal
column at 1M (97% on seed 43 vs 86.5–88.3% on seed 42) is the one large disagreement between
the two seeds; on seed 42 no 100-episode chunk of the 1M policy exceeds 92%.

### Outcome classes, `ckpt_1000000`, 1000 seed-42 episodes

| outcome | episodes | share | mean return | flight | intr. events | intr. time | RA time | sector time | arcs share | hold share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal, clean, no intrusion | 118 | 11.8% | +54.3 | 1,349 s | 0 | 0 s | 0 s | 0 s | 16.5% | 9.7% |
| Goal, clean, ≥1 intrusion | 436 | 43.6% | −30.2 | 1,203 s | 1.84 | 152.3 s | 0 s | 0 s | 70.0% | 34.0% |
| Goal via RA or sector exit | 329 | 32.9% | −90.2 | 1,571 s | 0.98 | 83.1 s | 137.9 s | 35.1 s | 10.7% | 56.3% |
| Timeout, left sector | 25 | 2.5% | −225.9 | 3,000 s | 1.72 | 158.2 s | 7.0 s | 234.7 s | 0.5% | 0 |
| Timeout, RA-trapped | 43 | 4.3% | −137.5 | 3,000 s | 0.86 | 76.0 s | 153.4 s | 0 s | 0.8% | 0 |
| Timeout, drifting (vmin loiter) | 49 | 4.9% | −45.7 | 3,000 s | 0.96 | 76.5 s | 0 s | 0 s | 1.5% | 0 |

Arcs and hold shares are from this report's re-runs (arcs re-run reproduces 976/1000 of its
checked-in episodes). `ckpt_750000` has the same shape: 14.6 / 44.7 / 26.9 / 3.9 / 3.3 / 6.6%. The violating-goal
class is **3.1× arcs'** and the three timeout classes together **4.2×**. During training the
violating-goal share is 28.1% of episodes after 500k and sits at 25.0–30.6% in every 100k
block from 200k on — a stable defect, not undertraining.

### Intrusion anatomy (crossing angle at onset: head-on ≥135°, crossing 45–135°, overtaking <45°)

| per episode | hold-course | arcs `ckpt_400000` | joint `ckpt_750000` | joint `ckpt_1000000` |
|---|---:|---:|---:|---:|
| intrusion events | 1.127 | 1.592 | 1.229 | 1.251 |
| head-on | 0.471 | **0.898** | 0.535 | 0.548 |
| crossing | 0.451 | 0.406 | 0.490 | 0.476 |
| overtaking / in-trail | 0.205 | 0.288 | 0.204 | 0.227 |
| at spawn (t=0, unavoidable) | 0.100 | 0.100 | 0.100 | 0.100 |
| mean duration, head-on / crossing / overtaking | 49 / 63 / 218 s | 49 / 76 / 226 s | 57 / 81 / 168 s | 54 / 78 / 167 s |
| predicted beforehand (CPA<5 NM at an earlier decision) | 91.1% | 93.7% | 91.9% | 92.0% |
| median warning | 393 s | 368 s | 359 s | 363 s |
| predicted-conflict encounters | 1.21 | 2.45 | 2.13 | 2.15 |
| … of which ended in an intrusion | 83.8% | 59.9% | 52.4% | 53.2% |
| hold-course intrusion pairs (episode, intruder) avoided | — | 35.3% | 56.7% | 57.4% |
| new pairs created | — | 833 | 727 | 764 |

All columns are this report's re-runs with per-second intrusion logging. Almost the whole gain over arcs is head-on (−0.35 per episode): arcs' obstacle detours swing it
into opposing traffic, the joint policy's paths do so less. Crossing intrusions did not improve
on either baseline. Overtaking intrusions are 18% of events but **36%** of intrusion time
(167 s each) — a slow aircraft being overtaken by faster traffic — and 60% of them at 1M are the
intruder overtaking the ownship. The policy avoids 57% of the intrusions hold-course would have
had, but its own longer, slower path creates 764 new ones; the net is +0.12 per episode. 92% of
intrusions were visible in the observation a median 6 minutes ahead — warning was never the
problem.

### Speed and heading usage

| | hold | arcs 400k | joint 750k | joint 1M |
|---|---:|---:|---:|---:|
| CAS median / mean (kt) | 291.5 / 291.5 | 291.6 / 291.6 | 180.6 / 205.4 | 210.5 / 218.0 |
| decisions at vmin (≤132.2 kt) | 0 | 0 | 36.0% | 30.2% |
| decisions at vmax (≥314.8 kt) | 0 | 0 | 16.7% | 24.2% |
| decisions below 200 kt | 0 | 0 | 54.4% | 47.8% |
| mean CAS: clear / predicted conflict / in intrusion | — | — | 195 / 230 / 228 | 208 / 243 / 240 |
| mean \|a_heading\| | 0 | 0.266 | 0.431 | 0.448 |
| heading sign flips per consecutive decision | 0 | 0.435 | 0.583 | 0.599 |
| mean \|Δheading\| per decision | 0° | 5.2° | 8.5° | 8.8° |
| heading agrees with CPA-opening turn (conflict states) | — | 48.8% | 49.9% | 49.9% |
| speed agrees with CPA-opening change | — | — | 51.0% | 49.0% |
| median CPA gain: 20° heading swing / 38 kt speed swing | 2.31 / 0.54 NM | 2.27 / 0.37 NM | 1.69 / 0.55 NM | 1.76 / 0.52 NM |

Heading is the stronger lever in **82.5%** of the 1M policy's conflict states (a ±10° turn opens
a median 1.76 NM against 0.52 NM for ±19 kt), which reproduces the action-split review's
geometry from the policy's own states. The policy nevertheless chatters more than arcs did
(sign flips 0.599 vs 0.435) without steering on traffic.

### Training progression (100k blocks, `logs/sac_joint_cpa/training.csv`, stochastic policy, 5,246 episodes)

| block | 0 | 100k | 200k | 300k | 400k | 500k | 600k | 700k | 800k | 900k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| episodes | 342 | 389 | 455 | 496 | 532 | 576 | 593 | 610 | 619 | 634 |
| mean return | −348.0 | −104.8 | −86.9 | −67.0 | −68.7 | −63.1 | −60.2 | −48.4 | −49.0 | −51.2 |
| goal rate | 7.6% | 42.4% | 74.3% | 79.8% | 79.7% | 85.9% | 86.7% | 89.3% | 85.8% | 86.4% |
| clean-goal share | 2.9% | 27.0% | 43.7% | 52.4% | 51.3% | 56.4% | 59.9% | 60.7% | 60.7% | 56.2% |
| flight time | 2,922 s | 2,564 s | 2,196 s | 2,013 s | 1,878 s | 1,732 s | 1,681 s | 1,634 s | 1,615 s | 1,573 s |
| intrusion events | 1.31 | 1.42 | 1.33 | 1.34 | 1.30 | 1.32 | 1.33 | 1.22 | 1.20 | 1.31 |
| intrusion time | 112.2 s | 118.9 s | 117.2 s | 109.8 s | 115.0 s | 115.8 s | 113.4 s | 107.7 s | 106.2 s | 111.3 s |
| intrusion s per 1,000 s flown | 38.4 | 46.4 | 53.4 | 54.6 | 61.3 | 66.8 | 67.5 | 65.9 | 65.8 | 70.8 |
| RA time | 181.0 s | 57.2 s | 80.9 s | 62.8 s | 59.9 s | 61.9 s | 51.6 s | 51.7 s | 44.2 s | 40.2 s |
| goal-via-violation share | 4.7% | 15.4% | 30.6% | 27.4% | 28.4% | 29.5% | 26.8% | 28.7% | 25.0% | 30.3% |
| timeout share | 92.4% | 57.6% | 25.7% | 20.2% | 20.3% | 14.1% | 13.3% | 10.7% | 14.2% | 13.6% |
| SB3 critic loss (median) | 55.0 | 34.2 | 25.2 | 22.1 | 21.4 | 26.0 | 27.3 | 24.7 | 24.1 | 24.5 |

### Optimizer diagnostics (held-out seed-42 transitions, plus SB3's own stdout)

| checkpoint | 50k | 100k | 200k | 300k | 400k | 450k | 500k | 550k | 650k | 700k | 750k | 850k | 900k | 950k | 1000k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| auto-entropy coef | 0.162 | 0.112 | 0.074 | 0.070 | 0.066 | 0.065 | 0.073 | 0.083 | 0.085 | 0.087 | 0.073 | 0.078 | 0.080 | 0.075 | 0.076 |
| held-out mean \|TD\| | 14.68 | 12.42 | 9.37 | 9.83 | 9.25 | 9.18 | 9.64 | 10.33 | 11.14 | 10.93 | 9.81 | 9.54 | 10.80 | 9.50 | 10.04 |
| held-out twin spread | 19.2 | 16.6 | 12.3 | 13.6 | 12.4 | 11.9 | 12.5 | 14.2 | 14.7 | 14.7 | 13.7 | 13.4 | 14.5 | 13.9 | 13.7 |
| held-out mean Q | −64.2 | −97.3 | −56.9 | −49.8 | −43.2 | −42.8 | −45.2 | −48.8 | −53.2 | −51.3 | −45.1 | −50.3 | −48.8 | −49.7 | −48.7 |
| in-buffer mean \|TD\| (900k–1M data) | 15.39 | 13.42 | 10.18 | 10.61 | 9.45 | 9.49 | 10.07 | 10.84 | 11.04 | 11.40 | 10.40 | 10.59 | 11.56 | 7.50 | 3.61 |

Held-out batch: 4,096 transitions sampled (seed 0) from `ckpt_750000`'s first 200 seed-42
episodes, next state from the following decision, terminal only on goal capture; each
checkpoint is scored with its own critic, target critic, actor and entropy coefficient. The
same batch is in-distribution for 750k, so its column is mildly flattered. For scale,
`sac_nav_arcs`'s held-out |TD| was 1.76–2.22 with spread ~2.5 and Q +14 to +19
(`data/sac_nav_arcs/summary_optimizer_diagnostics.json`). The intrusion terms add large,
poorly predictable penalties (a single intrusion costs a median 37.0, mean 46.8, in reward at 1M) on top of a
reward whose mean is negative, and the critic never gets below ~9 |TD|. SB3's own logged
`critic_loss` (it was logged here, every 4 episodes, to `logs/sac_joint_cpa_train.out`; 1,311
records) agrees: median 21–27 from 300k on.

The saved replay buffer (last 100k transitions, 900k–1M) gives the same shape with one
artefact worth knowing: scored on it, |TD| falls 11.6 (900k) → 7.5 (950k) → **3.6 (1M)** because
the 1M critic has fitted exactly those transitions; held out, the 1M critic is at 10.0 like every
other checkpoint. In-buffer critic error is not evidence of a good critic here.

### Is the traffic observation buying the intrusion cut? (closed-loop blinding)

`ckpt_1000000` re-run closed-loop on the first 500 seed-42 episodes with every traffic slot
rewritten, each decision, to "diverging at its true current range and bearing" (`tcpa=-1`,
`cpa`=range/50, true cos/sin bearing, sorted by range) — an in-distribution state that carries
no conflict information. Paired against the unblinded 1M policy on the same 500 episodes:

| | blinded 1M | live 1M | Δ (p) | arcs `ckpt_400000` | hold-course |
|---|---:|---:|---:|---:|---:|
| intrusion events | 1.302 | 1.172 | **+0.130 (p=0.016)** | 1.580 | 1.066 |
| intrusion time | 110.4 s | 97.6 s | **+12.7 s (p=0.009)** | 139.6 s | 90.7 s |
| goal rate | 88.6% | 87.8% | +0.8 pp (p=0.68) | 96.4% | 100% |
| clean-goal share | 59.0% | 53.2% | **+5.8 pp (p=0.013)** | 86.8% | 42.2% |
| flight time | 1,652 s | 1,592 s | +60 s (p=0.013) | 1,160 s | 855 s |
| RA time | 48.7 s | 49.3 s | −0.6 s (p=0.37) | 16.9 s | 132.5 s |
| mean CAS clear / conflict | 203 / 212 kt | 208 / 243 kt | | | |

So the traffic keys are worth **0.13 events and 12.7 s per episode**, about a third of the 0.408
the live policy gains over arcs on these 500 episodes; the other **0.278 (68%) survives
blinding** and comes from the joint policy's different path and speed profile (fewer arcs-style
detours into head-on traffic), not from reading traffic. The traffic keys' contribution is
non-directional (heading agreement 49.4% blinded vs 49.9% live): the measurable difference is
that the live policy speeds up when a conflict is predicted (243 vs 208 kt) and the blinded one
barely does (212 vs 203 kt). And reading traffic **costs** nav: blinding raises clean share by
5.8 pp. Even blinded, the policy still loses to hold-course on intrusions (+0.236, p=1e-4).

## Recommendations

1. **Keep `sac_nav_arcs` `ckpt_400000` as the single-agent submission** (verified here). Against
   the best joint checkpoint on the official protocol it wins on every scored metric except the
   two intrusion ones, by margins of 8–11 pp of goal and 27–31 pp of clean share, and the
   intrusion time it concedes (36 s) is smaller than the restricted-area time it gains back
   (39–45 s). No equal-weight reading of `COMPETITION.md`'s metrics favours a joint
   checkpoint. Do not use `best_model.zip` for anything: it is 750k, picked on a 100-episode
   seed-43 clean-goal rate (65.0%) that ignores intrusions and sits 5.7 pp above the same
   checkpoint's seed-42 value (59.3%).
2. **Fix the traffic observation before any further joint training** (proposal; the information
   gap is measured, the training effect is not). Per slot, add the **side of the predicted miss
   vector** relative to own track — e.g. the signed cross-track component of the CPA miss vector
   (NM/50, negative = intruder passes left), or the miss vector as cos/sin in the body frame. It
   is the one quantity the network cannot reconstruct from the current four keys and it gives the
   CPA-opening turn in **99.1%** of conflict states against **55–61%** for anything currently
   observable. This is the arcs lesson again: give the network a quantity it cannot compute.
   Cheap pre-check before a 3-hour run: a scripted "arcs heading + 20° turn away from the miss
   side when CPA<5 NM and TCPA<120 s" override on 1000 seed-42 episodes would bound what a correct
   direction buys on these scenarios — not run here.
3. **Change one thing at a time.** This run changed the observation (traffic), the action
   (speed) and the reward (intrusion terms) at once, and the nav regression cannot be attributed
   among them. The next run should pin speed (heading-only, `nav_arcs` + traffic keys with the
   miss side + intrusion terms). Evidence speed is a large part of the nav loss: timeouts are vmin
   loiters (59% of their steps at 130 kt), mean CAS explains goal-episode flight time
   (ρ=−0.82), and the policy flies cruise speed on only 1.6% of decisions. If speed comes back
   later, bound it to a band around cruise (e.g. ±25 kt) rather than the full 130–317 kt envelope,
   and keep `d_speed=19`.
4. **Re-price the intrusion terms relative to the goal** (proposal; the lineage says reward
   reweighting rarely moves scored metrics, so do this after item 2). At −0.5/s the expected
   intrusion cost (−58.6 per episode, −53.8 for hold-course doing nothing) exceeds the goal bonus
   (+50), makes the expected return negative, ranks a drifting timeout (−45.7) above a violating
   goal (−90.2), and plausibly feeds the slow-flight bias through discounting (Q-quintile
   evidence above). Options: keep `w_intrusion_event=−5` and drop `w_intrusion_time` to ~−0.1, or
   raise `w_reach` so a goal with one typical intrusion (−37) is still clearly positive. Replay
   the checked-in per-episode CSVs through the candidate weights first, as the clearance work did.
5. **Fix checkpoint selection for any traffic run.** `SubprocessEvalCallback` ranks by clean-goal
   rate only; rank on clean share *and* intrusion events, and at 100 episodes do not rank on
   intrusions at all — the 100-episode chunk-to-chunk range of the 1M policy on seed 42 is
   1.10–1.46 events, wider than every between-checkpoint difference in this run. Intrusion
   selection needs ≥500 paired episodes.
6. **Budget.** If the next joint run behaves like this one, its nav plateau is at ~400–500k, not
   the lineage's 100–175k; cap at 500k and extend only if flight time is still falling with the
   goal rate flat, as here.

## Still open

- **What caused the nav regression.** Speed freedom, traffic inputs diluting the obstacle
  features, and a net-negative reward are all present and confounded. Blinding the traffic keys at
  test time recovers +5.8 pp clean share (p=0.013), so the traffic inputs cost some nav directly,
  but that is a closed-loop test-time perturbation, not a retrain.
- **Whether slow flight is discount-driven procrastination.** The Q-quintile pattern (speed
  action +0.31 in the top quintile, −0.23 to −0.27 in the bottom three) is correlational; low-Q
  states are also harder states. A causal test would retrain with a speed band or a higher
  `w_time`.
- **Whether a miss-side observation produces directional avoidance once trained.** The
  information gap is measured; the learned behaviour is not.
- **Why seed 43 flattered the final checkpoint.** 97% goal on the training-time seed-43 eval vs
  88.3% on seed 42, where no 100-episode chunk exceeds 92%. Arcs does not show the same gap
  (95% seed 43 vs 97.2% seed 42). n=1 run at seed 0; I could not separate scenario luck from a
  policy property.
- **Multi-agent.** Untested. In the MA env every other aircraft is also manoeuvring, so the
  straight-line CPA the observation is built on will be less predictive than the 92%
  prediction rate measured here against scripted intruders.

## Provenance

`logs/sac_joint_cpa/training.csv` (5,246 episodes, single segment, used for all training-time
numbers); `logs/sac_joint_cpa_train.out` (SB3 stdout: 1,311 loss records, eval launches);
`artifacts/sac_joint_cpa/eval_log.csv` + `eval_<step>.log` (seed-43, 100 episodes per
checkpoint, written by the training run); all 20 checkpoints, `model.zip`, `best_model.zip`
(hyperparameters, entropy coefficients, `system_info.txt`); `model_replay_buffer.pkl` (100k
transitions = steps 900k–1M only, so in-buffer critic numbers are biased toward late
checkpoints, see above).

New rollouts, all deterministic, one env and one model per process: 1000 seed-42 episodes each
for `ckpt_400000`, `ckpt_500000`, `ckpt_750000`, `ckpt_1000000`, hold-course (under
`JointCpaEnv`) and arcs `ckpt_400000` (under `NavArcsEnv`); the first 200 seed-42 episodes for
the other 16 checkpoints; 500 seed-42 episodes of `ckpt_1000000` with the traffic keys blinded;
100 seed-43 episodes of hold-course and arcs to calibrate `eval_log.csv` (hold 1.06 events /
79.5 s / 100% goal / 46% clean; arcs 1.45 / 115.3 s / 95% / 87%). Per-decision traces
(position, heading, CAS, both actions, goal distance, per-intruder TCPA/CPA/range/bearing) were
recorded for every rollout; full observations for the first 200 episodes of 400k, 750k and 1M
feed the perturbation probe and the held-out critic batch. Intrusions were logged per event at
1 s resolution by wrapping `_update_metrics` in the analysis process (the env source is
untouched); the per-event count matches the scored `intrusion_events` exactly on every episode.

Caveats that limit numbers above. (1) The CPA-opening direction is computed from reconstructed
geometry: intruder velocity is a 10 s finite difference of reconstructed positions, so it smooths
waypoint turns; the reconstructed CPA matches the recorded one to median 0 / p90 0.16 NM, and the
measure is validated by the realised CPA change (+1.57 vs −0.68 NM). (2) "Predicted conflict"
uses the observation's own straight-line CPA; with a manoeuvring ownship these predictions are
optimistic about conflicts that never happen, which is why encounter outcome shares are not a
clean avoidance metric and are reported only alongside the per-pair comparison with hold-course.
(3) The binned lookup (55.7%) is coarse (10 TCPA × 10 CPA × 36 bearing × 4 speed bins, 70%
test coverage); a finer model could do somewhat better, but the mirror ambiguity bounds it.
(4) Crossing angles use ground tracks at the onset second. (5) The checkpoint sweep is 200
episodes per checkpoint: intrusion differences between checkpoints are within noise, which is
itself the finding. (6) Selecting 400k/500k for the 1000-episode re-run on the same seed-42
episodes they are then reported on biases them by roughly +1.6–2.6 pp of goal rate (the
lineage's measured selection effect); the 800-episode hold-out (episodes 200–999) is reported
alongside. (7) n=1 seed. Analysis scripts are in `experiments/reports/data/sac_joint_cpa/scripts/`
(they write to a scratch `runs/` directory; edit the `R` path to reproduce), per-episode CSVs and
JSON summaries next to them. Like every other run's data directory, `experiments/reports/data/` is
gitignored, so those files exist on this machine only.
