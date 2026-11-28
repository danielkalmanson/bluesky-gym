# sac_joint_cpa_miss — 1M-step SAC on the joint [heading, speed] traffic MDP plus the miss-side key

Full report with charts: https://claude.ai/artifact/RgjieyXQkEW1pvTg6SJ7jU

**Verdict.** The miss-side key did not fix turn direction. The heading turns the CPA-opening way on
**49.4%** of the 1M policy's 19,749 conflict decisions, against **49.85%** for `sac_joint_cpa`
`model.zip` re-run under today's code, and within 46.3–51.6% at every one of this run's 21
checkpoints (pooled 49.1%). The network does read the key: flipping its sign moves the heading
action by **0.61** on average. But it reads it as far-field traffic position. On conflict states,
flipping slot 0's sign moves the heading by **0.021** and flips the turn in **0.5%** of states.
The reason is the encoding. The miss offsets that matter (median **1.5 NM**, 0.03 key units) sit
under a key whose per-slot spread is **0.73–1.88 units**, set by diverging aircraft tens of NM
away. Navigation is worse than run 1 on seed 42, though by less than seed 43 suggested. Paired on
the first 1000 episodes, `ckpt_1000000` has **83.0% vs 89.3%** goal (p<1e-4), **1874 vs 1550 s**
flight, and **1.343 vs 1.209** intrusion events (+0.134, p=0.004). It flies slow: **43%** of
decisions at the 130 kt vmin vs 30%, and it slows down near traffic where run 1 sped up. **Ship
nothing from this run; keep `sac_nav_arcs` `ckpt_400000`.** If a checkpoint of this run is
carried forward, take **`ckpt_1000000`**: it beats 950k on clean share (+4.3 pp, p=0.005) and
sector time (−19.6 s), and every candidate ties on intrusions. The binding constraint is
unchanged: the observation, now through scale rather than missing information.

## Conclusions

- **Turn direction did not move.** These numbers use the first report's definition: predicted
  conflict = some intruder converging with CPA < 5 NM within 300 s, none in loss of separation;
  only |a_heading| > 0.1 counts; the opening direction comes from ±10° counterfactual turns.
  - Over 1000 seed-42 episodes, heading agrees with the CPA-opening turn on **49.4%** of conflict
    states at 1M (n=19,749). The other candidates: 500k **49.8%**, 700k **49.8%**, 950k
    **48.6%**. `sac_joint_cpa` `model.zip`, re-run under current code, gets **49.85%**
    (n=17,354).
  - Across all 21 checkpoints (first 200 episodes each, SE ≈ 0.9–1.2 pp), agreement is
    **46.3–51.6%**, pooled **49.1%** over 57,710 decisions. The extremes (750k at −4.2 SE, 250k
    at +1.6 SE) do not trend.
  - Speed agrees with the CPA-opening change 50.0% of the time (run 1: 48.8%).
  - The information is in the observation and still correct. Turning away from the
    reconstructed miss side opens the CPA in **98.9%** of the 1M policy's conflict states. The
    policy's heading agrees with that rule **49.3%** of the time, and with the sign of the
    observed slot-0 key **47.3%** (n=2,043, open-loop states).
- **The policy reads the key, but not as a steering signal.** Open-loop probe on 38,226 states
  from `ckpt_1000000`'s first 200 seed-42 episodes, mean |Δa_heading|:
  - All slots' miss side sign-flipped: **0.611**. Zeroed: 0.463. Shuffled across states: 0.572.
    For scale, the whole traffic block shuffled gives 0.731 and the goal bearing shuffled 0.656.
  - Slot 0 only, sign-flipped, on the 2,817 slot-0 conflict states: **0.021**. The heading sign
    flips on **0.47%** of them. Mirroring the bearings flips it on **41.5%**.
  - Gradient: mean |∂a_heading/∂miss_side₀| on conflict states is **0.0060 per NM**. That is
    0.30 per key unit, about the same per unit as slot-0 `sin_bearing` (0.27). Its mean sign is
    ≈0 (−0.0004 per NM), and 48.7% of states have a negative gradient: there is no
    "turn away" sign.
  - Mean heading action binned by slot-0 miss side (−5…+5 NM) wanders between −0.05 and +0.07
    with no monotone trend.
  - 500k is the same: slot-0 flip 0.019, sign flips 0.14%, all-slot flip 0.641.
- **Root cause: the key's scale buries the part that matters** (measured on `ckpt_1000000`'s
  states; the training effect of a rescale is not tested).
  - `intruder_miss_side` is NM/50 clipped at ±5, and it carries the *current* cross-track
    position for diverging slots.
  - On conflict slots, |side| is median **1.53 NM** (p10 0.21, p90 3.78), i.e. 0.03 key units.
  - Over all slots it is median 31 NM (diverging slots 44 NM, p90 128 NM). Per-slot standard
    deviation is **0.73 (slot 0) to 1.88 (slot 9)** key units.
  - So the variation the network fitted is far-field geometry, 25–60× larger than the
    conflict-relevant signal. With a per-unit sensitivity like the bearing's, a correct miss-side
    flip moves the input by ~0.06 and the action by ~0.02.
  - Closed-loop confirmation, 500 episodes of `ckpt_1000000` with every slot's miss side
    sign-flipped:
    - Intrusions barely move: **+0.072 (p=0.073)**. Turn agreement stays at 49.6% (live 49.2%).
    - Navigation breaks: clean share **−10.8 pp (p<1e-4)**, RA time **+45.6 s (p<1e-4)**,
      sector time **+39.1 s (p=0.008)**.
  - The key is wired into the policy as context. A flipped key is an inconsistent state, so the
    nav damage partly reflects out-of-distribution input, not nav use per se.
- **The nav and intrusion regression against run 1 is real on seed 42, but smaller than seed 43
  showed.** Paired, seed-42 first-1000, `ckpt_1000000` vs `sac_joint_cpa/model.zip` (both
  under current code):
  - goal **83.0% vs 89.3%** (−6.3 pp; 48 gained / 111 lost, p<1e-4)
  - flight **1874 vs 1550 s** (+325 s, p<1e-4)
  - timeouts **17.0% vs 10.7%**
  - intrusion events **1.343 vs 1.209** (+0.134, p=0.004) and intrusion time **125.1 vs
    102.6 s** (+22.5 s, p<1e-4)
  - RA time 63.4 vs 51.8 s (+11.7 s, p=0.026)
  - It wins on sector exits: −0.064 events (p=0.036), −5.3 s (p=0.037).
  - Clean share is tied (56.7% vs 55.9%, p=0.69), and so is intrusion-free share (30.0% vs
    33.2%, p=0.066).
  - For comparison, seed 43 showed 84 vs 97% goal and 1856 vs 1421 s. Its 97% was the
    one-update-chaos outlier the 2M report identified, so the gap there is inflated by about half.
- **Per flight-hour this run intrudes less; per km and per episode it intrudes more.** Exposure
  normalisation, seed-42 first-1000:
  - events per flight-hour **2.58 vs 2.81** (paired-bootstrap Δ −0.23, 95% CI [−0.42, −0.04])
  - events per 100 km flown **0.743 vs 0.683**
  - path length 181 vs 177 km
  - Training log, 550k–1M: **1.410 vs 1.260 per episode** (Mann-Whitney p=6e-5), **2.38 vs
    2.77 per flight-hour**.
  - Per hour is not an avoidance measure here: a slow aircraft meets fewer intruders per hour and
    each intrusion lasts longer. Hold-course, at 291 kt with no avoidance, scores 4.76 per hour.
  - The scored metric is per episode, and on it this run is worse. Its extra events come with the
    slower flight, not with a longer path:
    - overtaking 0.275 vs 0.228 per episode, with 85.5% of them the intruder overtaking the
      ownship (run 1: 62.3%)
    - crossing 0.523 vs 0.460, lasting 85 vs 77 s
    - head-on 0.545 vs 0.521
    - median own CAS at intrusion onset **143 vs 290 kt**
- **Why it is slower: the speed policy collapsed further onto vmin.** Here are the 1M speed
  numbers, 1000 episodes each, with run 1 in brackets:
  - CAS median **147 kt** (211), mean 184 (219)
  - **43.2%** of decisions within 2 kt of vmin (30.2%); 8.1% at vmax (24.5%); 1.3% at cruise
    (1.6%)
  - The first action is a hard brake: mean speed action **−0.55** (−0.07). By 2–5 minutes,
    **51%** of decisions are at vmin (20%).
  - Near traffic it **slows**: mean CAS 186 kt clear, 178 predicted-conflict, 175 in intrusion.
    Run 1 sped up, 208 → 244 → 241. The traffic-induced speed-up was the one traffic behaviour
    the first report's blinding test credited to the traffic keys, and this run lost it.
  - Mean CAS explains goal-episode flight time less tightly than in run 1 (Spearman −0.51 vs
    −0.82), because most episodes now sit near vmin.
  - Timeouts are vmin loiters, as before: 170 episodes, 62% of their steps at vmin, median heading
    integral 2,600°.
  - 500k is worse still: 49.4% at vmin, vmax 1.3%, CAS median 133 kt.
- **What caused the slowdown cannot be pinned down with one seed per arm.** What I could rule out
  and what I could not:
  - **Knots fix: ruled out, measured.** Re-running `sac_joint_cpa/model.zip` under the current
    `core/actions.py` against its old-code CSV (2M report) gives 603/1000 episodes bit-identical
    and 993/1000 with the same goal outcome. Every scored delta is within noise: goal −0.1 pp,
    intrusions −0.002, flight +0.8 s, all p≥0.13. Hold-course: 762/1000 identical, flight within
    1 s on all 1000.
  - **The extra key versus initialisation/seed variance: not separable.** Both runs use
    `seed=0`, but the input width changed from 126 to 136 floats. That changes the first-layer
    shapes, hence every subsequent random draw and the whole trajectory from the first update.
    The two runs are effectively two independent seeds. The 2M report measured that one gradient
    update rewrites 192 of 200 seed-42 trajectories. A 6 pp goal gap between two seeds of the
    same SAC setup is within what single-seed RL routinely shows, so I cannot claim the key caused
    it.
  - Symptoms that differ between the runs (consistent with, not proof of, a harder input): α
    **0.10–0.11 vs 0.065–0.087** from 400k on; SB3 critic loss median **36–49 vs 22–27**;
    held-out |TD| 15–16 vs 10; mean Q −74 to −90 vs −51. A more negative value would strengthen
    the discount incentive to slow down that the first report suspected, but that link is
    correlational there and untested here.
  - **Reading the key at test time does not cause the slow flight.** I re-ran `ckpt_1000000` for
    500 episodes with the miss side zeroed every decision. vmin occupancy fell only 43.2% →
    39.9%, far above run 1's 30.2%, and flight got 65 s shorter (p=0.001). Goal (+1.2 pp,
    p=0.53) and clean share (−2.2 pp, p=0.30) did not move. Intrusions rose +0.068 (p=0.069)
    and turn agreement went to 50.4%. The slow-speed profile is part of what this policy
    learned; it is not a live reaction to the key. Whether training *with* the key produced it
    is the confounded question above.
- **Learning was 2–3.5× slower and had not plateaued at 1M.** Stochastic training log, 4,208
  episodes (run 1: 5,246):
  - Rolling-200 goal rate reaches 50% / 70% / 80% at **454k / 545k / 962k** steps (run 1:
    187k / 251k / 278k).
  - Over 500k–1M goal is still rising **+2.7 pp/100k (p=2e-5)** and flight falling **−75 s/100k
    (p=1e-14)**. Run 1 was flat on goal over the same span (+0.1 pp/100k, p=0.80).
  - Deterministic seed-42, from the candidate runs: goal 54.1% (500k) → 67.5% (700k) → 80.4%
    (950k) → 83.0% (1M).
  - The steps were not wasted, but the run stopped before the plateau. Intrusions per episode
    never fell: 1.29–1.53 in every 100k block. Intrusion time per 1,000 s flown rose from 41 to
    60–65 s, as in run 1.
- **No critic divergence, but a noisier critic than run 1's.**
  - SB3's own `critic_loss` (1,052 records): maximum 112 (at 963k), 0.1% of records above 100.
  - The 20-record rolling median peaked at **1.45×** its 300–500k level, under the 2× warning
    threshold the 2M report proposed. It did rise in the last block (100k medians 40.6 → 48.7).
  - Held-out 4,096 transitions from the 1M policy's seed-42 rollouts:
    - |TD| **14.7–16.3** from 400k on (run 1's 1M on its own states: 10.2)
    - twin spread 21–24 (14.3)
    - corr(min-Q, discounted return) **0.51–0.59**, flat (0.54)
  - Mean Q drifted from −60 (250k) to −90 (1M) as the policy slowed.
- **Checkpoint selection.**
  - Across this run's checkpoints, seed-42 (first 200) and seed-43 (100) rankings agree on goal
    (Spearman +0.92), clean (+0.89) and flight (+0.99). They disagree on intrusions (−0.08,
    p=0.76), as in both earlier reports.
  - The three nav-and-intrusion candidates picked from the seed-43 CSV (700k, 950k, 1M, plus
    500k for the band comparison) are **statistically tied on intrusions** at n=1000: 1.289–1.366,
    every pairwise p ≥ 0.19.
  - They differ only on nav: 1M vs 950k +2.6 pp goal (p=0.067), +4.3 pp clean (p=0.005), −52 s
    (p=0.002), −19.6 s sector (p=2e-5).
  - `best_model.zip` is `ckpt_800000` (sha256 `4549ed94b091`, identical), picked on seed-43
    clean-goal rate (59%). Its seed-42 first-200 is 72.5% goal / 52.0% clean, below 1M's 84.5% /
    57.5%. Do not use it.
- **Every candidate still loses to hold-course on intrusions and to arcs on everything else.**
  - vs hold-course: 1M +0.216 events (p<1e-4), 950k +0.191, 700k +0.239, 500k +0.162.
  - vs arcs `ckpt_400000`, 1M:
    - intrusions **−0.250** (p<1e-4)
    - goal **−14.2 pp**, clean **−29.6 pp**, flight **+716 s**, RA time **+50.2 s** (all p<1e-4)

## Reproduction

**Command.** From `artifacts/sac_joint_cpa_miss/config.json` (`written_at` 2026-11-16T16:49:38Z
= 18:49:38 local, `git_commit` `9963002`, `source_key` `sac_joint_cpa_miss`, no resume, no
init):

```bash
python -m experiments.train --config sac_joint_cpa_miss
```

There is one continuous segment. `logs/sac_joint_cpa_miss/training.csv` holds episodes 1→4,208
and timesteps 300→999,873, both monotone, with no `training_from_*.csv` and no
`artifacts/logs/sac_joint_cpa_miss/`. The stdout (`logs/sac_joint_cpa_miss_train.out`) has 1,052
SB3 loss records, 20 `SubprocessEvalCallback` launches and the pick "best on seed 43: step 800000
(clean 59.0%, goal 77.0%)". It ends with "Saved model to artifacts/sac_joint_cpa_miss/model.zip".
Checkpoint mtimes run 19:03 → 21:56. The first 150k took 56 min (14, 14 and 28 min per 50k);
every later 50k took 7–8 min, and nothing is missing. One stray traceback in the stdout comes from the
400k eval subprocess. BlueSky's stack rejected a malformed `HDG` argument ("txt2hdg needs either a
float"). That eval still completed (`eval_400000.log`: 53% goal) and the training process was
unaffected. I did not trace which command produced it.

**Source state, and what changed since.**
- `experiments/envs/mdps/joint_cpa.py` was modified at **18:51:46, two minutes after the run
  started** (the `spd_band_kt` addition for the band sweep). The run had already imported the
  module. With `spd_band_kt=None` (this config) the new `_get_action` calls
  `speed_action.execute` exactly as before, so the measured MDP is unchanged.
- The stored `observation_space` (22 keys, 136 floats) equals today's `JointCpaMissEnv`'s
  exactly, and all 20 checkpoints load and run.
- `core/actions.py` (mtime Nov 10 08:04) carries the knot fix (`MpS2Kt = 1/0.514444`, was
  1.94384) and a rewritten `SpeedAction.execute`. `sac_joint_cpa` trained before it, this run
  after it. Its effect on a fixed policy's evaluation is measured above: none.
- `configs/sac_joint_cpa_miss.py` (18:49:16) and `rewards.py` predate the run. All are
  uncommitted, so `9963002` alone does not reproduce the run; the working tree does.
- Nothing under `experiments/envs`, `configs`, `trainers`, `core` or `bluesky_gym` was modified
  by this analysis.

**Env** — `JointCpaMissEnv`. Recorded kwargs: `d_heading=20.0, d_speed=19.0` kt/decision,
`action_frequency=10, cpa_sort_by="tcpa", tangent_buffer_km=0.0`. `CompetitionEnv` defaults
otherwise: `n_intruders=10, n_obstacles=5, episode_time_limit=3000, intrusion_distance=5.0`,
cruise 291.6 kt CAS. `spd_band_kt=None`, so the full OpenAP envelope applies (130.2–316.8 kt,
both reached). The scenario distribution is the official `core/scenario.py` generator.

**MDP** — action `Box(-1,1,(2,))` = [heading ±20°, CAS ±19 kt] per 10 s decision. Observation:
the 21 `sac_joint_cpa` keys (126 floats) plus **`intruder_miss_side` (10)**. That key is the
other aircraft's position at CPA projected on own heading's right axis, NM/50, clipped ±5, > 0 =
passes right. For diverging slots it is the current position, and absent slots get 0. Slots are
sorted by TCPA (converging first), then range.

**Reward** — identical to `sac_joint_cpa`: `w_reach +50, w_progress +0.05/km,
w_restricted_time/event −0.5/−5, w_sector_time/event −0.5/−5, w_clearance −0.2 (5 km band),
w_time −0.001, w_intrusion_time −0.5/s, w_intrusion_event −5`. Reconstructed from the scored
metrics plus the logged progress and clearance terms, the return matches `total_reward` except
for spawn-time events (residual exactly 5.0 per event), as documented in the first report. At 1M
the mean per-episode terms are:

| term | per-episode mean |
|---|---:|
| intrusion | −69.3 |
| reach | +41.5 |
| progress | +5.7 |
| restricted | −34.2 |
| sector | −7.4 |
| clearance | −2.7 |
| time | −1.9 |
| total | −67.7 |

Run 1 under current code: −57.3 / +44.7 / +5.9 / −28.4 / −10.4 / −2.7 / −1.6, total −49.3.

**SAC** (from the zips):
- `MultiInputPolicy`, `policy_kwargs {'use_sde': False}`, `net_arch` [256,256], 2 critics,
  actor **101,892** parameters (run 1: 99,332)
- `learning_rate=3e-4` constant, `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`,
  `tau=0.005`, `learning_starts=100`, `train_freq=1`, `gradient_steps=1`,
  `target_update_interval=1`
- `ent_coef="auto"`, target entropy −2.0, final α **0.1121** (run 1 0.0761)
- `use_sde=False`, `seed=0`
- `num_timesteps` 1,000,000, `_n_updates` 999,900 (`ckpt_1000000`: 999,899), `_episode_num`
  4,208; `ep_info_buffer` mean return −78.9, length 193.2 decisions
- SB3 2.9.0, torch 2.13.0, gymnasium 1.3.0, numpy 2.3.5, Python 3.13.4, CPU, macOS arm64

## Results

### Scored metrics, official protocol (seed 42, first 1000 episodes, deterministic)

Same table shape as `scripts/evaluate_competition.py::summarize`, plus derived shares. All
columns except arcs are new runs under current code. Arcs is heading-only and issues no SPD
command, so the knot fix cannot touch it; its column is the checked-in
`data/sac_nav_arcs/eval_ckpt400000_1000ep.csv`.

| metric | `ckpt_500000` | `ckpt_700000` | `ckpt_950000` | **`ckpt_1000000`** | run 1 `model.zip` (1M) | arcs `ckpt_400000` (submission) | hold-course |
|---|---:|---:|---:|---:|---:|---:|---:|
| Goal completion rate [%] | 54.1 | 67.5 | 80.4 | **83.0** | 89.3 | 97.2 | 100.0 |
| Flight time [s] | 2394 | 2273 | 1926 | **1874** | 1550 | 1158 | 852 |
| Intrusion events | 1.289 | 1.366 | 1.318 | 1.343 | 1.209 | 1.593 | 1.127 |
| Intrusion time [s] | 120.5 | 128.4 | 123.3 | 125.1 | 102.6 | 140.6 | 96.3 |
| Restricted-area events | 0.406 | 0.467 | 0.476 | 0.487 | 0.510 | 0.142 | 0.812 |
| Restricted-area time [s] | 62.39 | 56.53 | 62.25 | 63.42 | 51.76 | 13.22 | 129.91 |
| Sector-exit events | 0.267 | 0.210 | 0.135 | **0.074** | 0.138 | 0.078 | 0.000 |
| Time outside sector [s] | 44.52 | 41.19 | 33.73 | **14.14** | 19.42 | 7.87 | 0.00 |
| Clean-goal share [%] | 36.3 | 46.7 | 52.4 | **56.7** | 55.9 | 86.3 | 43.7 |
| Intrusion-free episodes [%] | 30.9 | 30.9 | 30.9 | 30.0 | 33.2 | 21.3 | 37.4 |
| All-zero (clean and intrusion-free) [%] | 8.0 | 11.3 | 12.2 | 14.2 | 12.9 | 16.4 | 9.7 |
| Timeouts [%] | 45.9 | 32.5 | 19.6 | 17.0 | 10.7 | 2.8 | 0.0 |
| Intrusion events per flight-hour | 1.94 | 2.16 | 2.46 | 2.58 | 2.81 | 4.95 | 4.76 |
| Intrusion events per 100 km flown | 0.630 | 0.697 | 0.715 | 0.743 | 0.683 | — | 0.868 |

The candidates were chosen from the training-time seed-43 eval CSV. 1M ranks first and 950k
second on the mean rank of all eight scored metrics over ≥450k; 700k ranks first on the two
intrusion metrics among those with goal ≥ 75%; 500k is the band-sweep baseline. None was
selected on seed 42, so there is no selection bias in this table.

**Paired tests** (Δ, p: two-sided binomial on discordant episodes for shares, Wilcoxon signed-rank
for continuous metrics; "<1e-4" where the test underflows):

| Δ (a − b) | goal [pp] | clean [pp] | flight [s] | intr. events | intr. time [s] | RA time [s] | sector time [s] |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1M vs run 1 1M | **−6.3 (<1e-4)** | +0.8 (0.69) | **+325 (<1e-4)** | **+0.134 (0.004)** | **+22.5 (<1e-4)** | **+11.7 (0.026)** | **−5.3 (0.037)** |
| 950k vs run 1 1M | **−8.9 (<1e-4)** | **−3.5 (0.048)** | **+376 (<1e-4)** | **+0.109 (0.018)** | **+20.8 (<1e-4)** | **+10.5 (0.013)** | **+14.3 (0.040)** |
| 700k vs run 1 1M | **−21.8 (<1e-4)** | **−9.2 (<1e-4)** | **+723 (<1e-4)** | **+0.157 (0.002)** | **+25.8 (<1e-4)** | +4.8 (0.49) | **+21.8 (5e-5)** |
| 500k vs run 1 1M | **−35.2 (<1e-4)** | **−19.6 (<1e-4)** | **+844 (<1e-4)** | +0.080 (0.074) | **+18.0 (2e-4)** | +10.6 (0.45) | **+25.1 (<1e-4)** |
| 1M vs 950k | +2.6 (0.067) | **+4.3 (0.005)** | **−52 (0.002)** | +0.025 (0.47) | +1.7 (0.46) | +1.2 (0.79) | **−19.6 (2e-5)** |
| 1M vs 700k | **+15.5 (<1e-4)** | **+10.0 (<1e-4)** | **−398 (<1e-4)** | −0.023 (0.99) | −3.3 (0.96) | +6.9 (0.13) | **−27.0 (<1e-4)** |
| 1M vs 500k | **+28.9 (<1e-4)** | **+20.4 (<1e-4)** | **−520 (<1e-4)** | +0.054 (0.21) | +4.5 (0.29) | +1.0 (0.33) | **−30.4 (<1e-4)** |
| 1M vs hold-course | **−17.0 (<1e-4)** | **+13.0 (<1e-4)** | **+1023 (<1e-4)** | **+0.216 (<1e-4)** | **+28.8 (<1e-4)** | **−66.5 (<1e-4)** | **+14.1 (<1e-4)** |
| 1M vs arcs `ckpt_400000` | **−14.2 (<1e-4)** | **−29.6 (<1e-4)** | **+716 (<1e-4)** | **−0.250 (<1e-4)** | −15.6 (0.17) | **+50.2 (<1e-4)** | **+6.3 (0.033)** |
| run 1 1M vs hold-course | **−10.7 (<1e-4)** | **+12.2 (<1e-4)** | **+698 (<1e-4)** | **+0.082 (0.041)** | **+6.3 (0.047)** | **−78.2 (<1e-4)** | **+19.4 (<1e-4)** |
| run 1 1M, current vs old code | −0.1 (1.0) | +0.1 (1.0) | +0.8 (0.69) | −0.002 (0.81) | −0.4 (0.13) | −1.3 (0.55) | −0.1 (0.18) |

Full table with every metric: `data/sac_joint_cpa_miss/summary_paired_seed42.csv`.

### Turn direction and miss-key sensitivity

| | hold | arcs 400k | run 1 1M (current code) | miss 500k | miss 700k | miss 950k | **miss 1M** |
|---|---:|---:|---:|---:|---:|---:|---:|
| conflict states (1000 eps) | 16,939 | — | 17,354 | 18,657 | 19,142 | 18,730 | 19,749 |
| heading agrees with CPA-opening turn | — | 48.8%¹ | 49.85% | 49.8% | 49.8% | 48.6% | **49.4%** |
| speed agrees with CPA-opening change | — | — | 48.8% | 48.1% | 50.4% | 50.3% | 50.0% |
| CPA-opening dir = away from miss side | 99.3%¹ | 99.1%¹ | 99.1% | — | — | — | 98.9% |
| … = away from current bearing / binned lookup on (tcpa, cpa, bearing, spd) | — | — | 60.0% / 55.4% | — | — | — | 60.0% / 57.3% |
| median CPA gain: ±10° turn / ±19 kt | 2.31 / 0.54 NM | — | 1.80 / 0.53 | 1.36 / 0.64 | 1.32 / 0.64 | 1.39 / 0.65 | 1.41 / 0.62 |

¹ first report, old code.

Open-loop probe, mean |Δa| (heading / speed), states from each model's own first 200 seed-42
episodes:

| perturbation | run 1 1M | miss 500k | **miss 1M** |
|---|---:|---:|---:|
| goal bearing shuffled | 0.652 / 0.389 | 0.593 / 0.314 | 0.656 / 0.348 |
| traffic block shuffled (all intruder keys) | 0.706 / 0.694 | 0.735 / 0.679 | 0.731 / 0.696 |
| bearings mirrored: heading sign flips on conflict states | 39.6% | 37.6% | 41.5% |
| miss side, all slots, sign-flipped | — | 0.641 / 0.574 | **0.611 / 0.565** |
| miss side, all slots, zeroed | — | 0.494 / 0.419 | 0.463 / 0.403 |
| miss side, slot 0 sign-flipped, **conflict states** | — | 0.019 / 0.015 | **0.021 / 0.011** |
| … heading sign flips on conflict states | — | 0.14% | **0.47%** |
| all-slot flip + bearing mirror (the true mirror image): sign flips | — | 39.4% | 41.8% |
| mean \|∂a_heading/∂miss_side₀\|, conflict states | — | 0.0052 / NM | 0.0060 / NM |
| heading agrees with −sign(observed miss_side₀), conflict | — | 48.6% | 47.3% |

Closed loop, `ckpt_1000000`, first 500 seed-42 episodes, miss side sign-flipped every decision,
paired against the live policy: goal 81.6 vs 85.6% (p=0.059), **clean 47.0 vs 57.8% (p<1e-4)**,
intrusion events 1.366 vs 1.294 (p=0.073), intrusion time +1.2 s (p=0.70), **RA time 111.8 vs
66.1 s (p<1e-4)**, sector time 53.8 vs 14.7 s (p=0.008), flight −8 s (p=0.63). Heading agreement
is 49.6% flipped vs 49.2% live, and vmin share 38.6% vs 43.2%. Feeding the opposite miss side
costs navigation and buys or costs nothing on traffic.

Closed loop, same 500 episodes, miss side **zeroed** every decision (in-distribution for absent
slots, so a cleaner test than the flip): goal 86.8 vs 85.6% (p=0.53), clean 55.6 vs 57.8%
(p=0.30), **flight 1802 vs 1866 s (p=0.001)**, intrusion events **1.362 vs 1.294 (+0.068,
p=0.069)**, intrusion time −0.2 s (p=0.83), RA time −3.2 s (p=0.80), sector time +7.9 s
(p=0.49). Heading agreement is 50.4%, vmin share 39.9%, mean CAS 191 vs 185 kt. The whole
traffic value of the key is therefore at most **~0.07 events per episode at p≈0.07**, and it
carries no navigation. The flip's nav damage above comes from the inconsistent states the
flip creates, not from navigation reading the key. Even zeroed, the policy stays 0.21 events
and 205 s worse than run 1 on these 500 episodes (p=3e-4, p<1e-4).

### Checkpoint sweep (first 200 seed-42 episodes; seed-43 columns are the training-time eval)

| ckpt | goal | clean | flight | intr. ev | Δ vs hold (p) | intr. s | RA s | sector s | timeouts | turn agree | vmin / vmax | α | seed-43 goal / clean / intr. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50k | 16.0% | 6.5% | 2776 | 1.265 | +0.140 (0.20) | 106.5 | 165.6 | 302.2 | 84.0% | 48.5% | 25.7 / 12.3% | 0.151 | 14 / 7 / 1.34 |
| 100k | 9.0% | 5.5% | 2877 | 1.320 | +0.195 (0.07) | 116.9 | 105.0 | 847.2 | 91.0% | 47.7% | 30.1 / 11.9% | 0.109 | 12 / 7 / 1.18 |
| 150k | 21.5% | 9.5% | 2749 | 1.310 | +0.185 (0.12) | 113.4 | 85.2 | 115.1 | 78.5% | 47.8% | 37.7 / 6.6% | 0.105 | 15 / 8 / 1.09 |
| 200k | 16.5% | 9.0% | 2797 | 1.250 | +0.125 (0.36) | 110.2 | 90.2 | 76.9 | 83.5% | 49.1% | 39.5 / 4.8% | 0.086 | 24 / 14 / 1.34 |
| 250k | 30.5% | 19.0% | 2629 | 1.135 | +0.010 (0.89) | 96.3 | 80.6 | 75.6 | 69.5% | 51.6% | 33.2 / 4.0% | 0.081 | 33 / 20 / 1.40 |
| 300k | 32.0% | 20.5% | 2666 | 1.250 | +0.125 (0.35) | 107.2 | 53.2 | 67.5 | 68.0% | 50.7% | 37.3 / 2.7% | 0.078 | 34 / 22 / 1.28 |
| 350k | 42.0% | 28.5% | 2578 | 1.340 | +0.215 (0.06) | 113.8 | 58.9 | 57.8 | 58.0% | 50.0% | 43.7 / 1.2% | 0.086 | 46 / 29 / 1.28 |
| 400k | 43.5% | 25.5% | 2595 | 1.230 | +0.105 (0.35) | 108.9 | 70.9 | 113.4 | 56.5% | 49.0% | 47.5 / 1.7% | 0.096 | 53 / 25 / 1.39 |
| 450k | 60.5% | 41.0% | 2399 | 1.450 | **+0.325 (0.001)** | 123.4 | 63.2 | 41.4 | 39.5% | 50.2% | 49.0 / 1.7% | 0.108 | 54 / 38 / 1.49 |
| 500k | 51.0% | 34.0% | 2419 | 1.380 | **+0.255 (0.019)** | 126.0 | 62.9 | 32.7 | 49.0% | 49.2% | 50.2 / 1.1% | 0.104 | 62 / 36 / 1.27 |
| 550k | 60.0% | 37.0% | 2387 | 1.315 | +0.190 (0.10) | 114.5 | 57.6 | 41.4 | 40.0% | 48.8% | 48.7 / 1.3% | 0.104 | 67 / 46 / 1.51 |
| 600k | 65.5% | 45.5% | 2250 | 1.325 | +0.200 (0.08) | 128.3 | 61.4 | 26.7 | 34.5% | 50.5% | 48.7 / 1.9% | 0.100 | 75 / 52 / 1.37 |
| 650k | 60.5% | 46.0% | 2341 | 1.255 | +0.130 (0.36) | 119.1 | 57.9 | 27.2 | 39.5% | 49.4% | 50.1 / 1.7% | 0.097 | 71 / 48 / 1.55 |
| 700k | 65.0% | 38.5% | 2291 | 1.390 | **+0.265 (0.036)** | 123.9 | 64.9 | 40.9 | 35.0% | 50.2% | 50.5 / 2.4% | 0.101 | 75 / 47 / 1.32 |
| 750k | 76.5% | 46.5% | 2173 | 1.435 | **+0.310 (0.001)** | 133.2 | 90.2 | 36.3 | 23.5% | 46.3% | 44.2 / 3.6% | 0.091 | 74 / 48 / 1.44 |
| 800k (= best_model) | 72.5% | 52.0% | 2171 | 1.260 | +0.135 (0.23) | 111.5 | 56.9 | 45.1 | 27.5% | 50.1% | 52.6 / 2.9% | 0.097 | 77 / 59 / 1.48 |
| 850k | 76.5% | 50.5% | 2164 | 1.345 | **+0.220 (0.024)** | 119.1 | 75.6 | 53.7 | 23.5% | 47.2% | 47.0 / 4.3% | 0.101 | 75 / 43 / 1.60 |
| 900k | 72.0% | 48.0% | 2147 | 1.185 | +0.060 (0.60) | 110.5 | 72.9 | 44.0 | 28.0% | 50.6% | 45.5 / 6.9% | 0.097 | 83 / 50 / 1.52 |
| 950k | 78.5% | 53.0% | 1953 | 1.370 | **+0.245 (0.007)** | 125.5 | 61.0 | 50.3 | 21.5% | 49.5% | 44.9 / 6.9% | 0.115 | 87 / 55 / 1.45 |
| 1000k | 84.5% | 57.5% | 1907 | 1.220 | +0.095 (0.32) | 111.1 | 76.2 | 15.7 | 15.5% | 48.0% | 43.5 / 7.5% | 0.112 | 84 / 53 / 1.40 |
| 1000k+1 (model.zip) | 85.5% | 57.0% | 1904 | 1.245 | +0.120 (0.22) | 108.9 | 69.3 | 15.3 | 14.5% | 47.3% | 42.5 / 7.6% | — | — |
| _hold-course_ | 100% | 41.5% | 854 | 1.125 | — | 87.9 | 129.1 | 0 | 0% | — | 0 / 0 | — | — |

Six of 21 checkpoints are worse than hold-course on intrusions at p<0.05 (n=200), and none is
better. Run 1's sweep (first report, old code) at the same steps had goal 84–89.5% from 500k on.
This run reaches 84.5% only at 1M. Across checkpoints ≥250k, intrusions are uncorrelated with
flight time (ρ=0.01) and goal (ρ=0.12).

### Outcome classes (seed-42 first 1000, share of episodes)

| outcome | miss 500k | miss 700k | miss 950k | **miss 1M** | run 1 1M | arcs | hold |
|---|---:|---:|---:|---:|---:|---:|---:|
| goal, clean, no intrusion | 8.0% | 11.3% | 12.2% | 14.2% | 12.9% | 16.4% | 9.7% |
| goal, clean, ≥1 intrusion | 28.3% | 35.4% | 40.2% | 42.5% | 43.0% | 69.9% | 34.0% |
| goal via RA or sector exit | 17.8% | 20.8% | 28.0% | 26.3% | 33.4% | 10.9% | 56.3% |
| timeout, left sector | 10.9% | 6.7% | 6.3% | 3.6% | 2.5% | 0.5% | 0 |
| timeout, RA-trapped | 11.6% | 10.3% | 5.0% | 5.3% | 3.3% | 0.8% | 0 |
| timeout, drifting (vmin loiter) | 23.4% | 15.5% | 8.3% | **8.1%** | 4.9% | 1.5% | 0 |

Per class at 1M:
- **Clean goals.** The intrusion-free ones fly 1,599 s and the ones with an intrusion 1,559 s
  (run 1: 1,387 / 1,240 s). An intrusion in a clean goal lasts 186 s of LoS per episode against
  154 s in run 1.
- **Violating goals** fly 1,805 s with 180 s of RA time.
- **Timeouts** (170) start a median 149 km from the goal, get within 80 km, and end at 95 km.
  Their mean CAS is 157 kt, 62% of steps are at vmin, and only 31% end with the goal distance
  rising over the second half. These are slow approaches that run out of clock, not give-ups.

A traced drift episode (ep 183) shows the shape. The first speed action is −1.0. The aircraft
flies away from the goal for 1,000 s (121 → 130 km) at 130–167 kt, turns back, and spends the
remaining 1,800 s at 130 kt closing to 31 km before the 3,000 s limit.

Across training (stochastic, 100k blocks):
- Timeouts fell from 91% to 22%; drift timeouts were 23–31% of episodes at 200–400k (run 1:
  11–14%).
- The violating-goal share rose 5% → 26% as goals came in. It stayed below run 1's 25–31%
  throughout, so this run trades violating goals for timeouts.

### Training progression (100k blocks, `logs/sac_joint_cpa_miss/training.csv`, stochastic, 4,208 episodes)

| block | 0 | 100k | 200k | 300k | 400k | 500k | 600k | 700k | 800k | 900k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| episodes | 348 | 364 | 382 | 388 | 404 | 439 | 448 | 453 | 477 | 505 |
| mean return | −393.7 | −212.2 | −127.5 | −122.2 | −111.7 | −89.8 | −90.5 | −97.8 | −88.6 | −77.5 |
| goal rate | 9.2% | 19.8% | 33.5% | 35.6% | 48.8% | 67.9% | 69.0% | 70.2% | 74.6% | 78.2% |
| run 1 goal rate | 7.6% | 42.4% | 74.3% | 79.8% | 79.7% | 85.9% | 86.7% | 89.3% | 85.8% | 86.4% |
| clean-goal share | 3.7% | 10.7% | 22.5% | 24.7% | 35.4% | 45.1% | 45.3% | 50.1% | 52.4% | 52.5% |
| timeout share | 90.8% | 80.2% | 66.5% | 64.4% | 51.2% | 32.1% | 31.0% | 29.8% | 25.4% | 21.8% |
| flight time | 2,868 s | 2,747 s | 2,613 s | 2,577 s | 2,475 s | 2,276 s | 2,229 s | 2,201 s | 2,093 s | 1,979 s |
| intrusion events | 1.36 | 1.45 | 1.34 | 1.40 | 1.53 | 1.45 | 1.48 | 1.48 | 1.34 | 1.29 |
| run 1 intrusion events | 1.31 | 1.42 | 1.33 | 1.34 | 1.30 | 1.32 | 1.33 | 1.21 | 1.20 | 1.31 |
| intrusion events per flight-hour | 1.71 | 1.90 | 1.84 | 1.95 | 2.22 | 2.29 | 2.38 | 2.42 | 2.30 | 2.34 |
| run 1 per flight-hour | 1.62 | 2.00 | 2.18 | 2.40 | 2.49 | 2.74 | 2.84 | 2.68 | 2.68 | 3.00 |
| RA time | 181.3 s | 95.6 s | 77.5 s | 66.7 s | 64.7 s | 60.7 s | 71.8 s | 72.4 s | 75.7 s | 68.4 s |
| goal-via-violation share | 5.5% | 9.1% | 11.0% | 10.8% | 13.4% | 22.8% | 23.7% | 20.1% | 22.2% | 25.7% |
| SB3 critic loss (median) | 51.6 | 42.1 | 30.3 | 30.0 | 40.7 | 40.9 | 38.1 | 35.8 | 40.6 | 48.7 |
| run 1 critic loss (median) | 55.0 | 34.2 | 25.2 | 22.1 | 21.4 | 26.0 | 27.3 | 24.7 | 24.1 | 24.5 |
| α (median of SB3 records) | 0.150 | 0.102 | 0.084 | 0.086 | 0.106 | 0.102 | 0.101 | 0.095 | 0.099 | 0.111 |

Slopes per 100k, 500k–1M, this run vs run 1:

| metric | this run | run 1 |
|---|---:|---:|
| goal | +2.73 pp (p=2e-5) | +0.11 pp (p=0.80) |
| clean | +2.25 pp (p=0.002) | −0.13 pp (p=0.83) |
| flight | −75 s (p=1e-14) | −40 s (p=2e-5) |
| intrusion events | −0.04 (p=0.015) | −0.02 (p=0.30) |
| RA time | +1.3 s (p=0.60) | −5.1 s (p=0.002) |

### Optimizer diagnostics (held-out seed-42 batch from `ckpt_1000000`'s own rollouts)

| ckpt | 50k | 100k | 200k | 300k | 400k | 500k | 600k | 700k | 800k | 900k | 950k | 1000k | run 1 1M² |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| α | 0.151 | 0.109 | 0.086 | 0.078 | 0.096 | 0.104 | 0.100 | 0.101 | 0.097 | 0.097 | 0.115 | 0.112 | 0.076 |
| held-out \|TD\| | 17.2 | 13.0 | 11.6 | 12.0 | 15.1 | 15.7 | 15.8 | 15.2 | 14.7 | 15.3 | 16.3 | 15.8 | 10.2 |
| twin spread | 21.3 | 16.6 | 15.8 | 16.7 | 21.4 | 22.1 | 21.9 | 22.0 | 21.0 | 21.9 | 22.9 | 23.6 | 14.3 |
| mean Q | −51.9 | −100.8 | −66.3 | −64.4 | −76.8 | −77.1 | −69.7 | −74.4 | −75.9 | −84.0 | −84.5 | −89.9 | −51.1 |
| corr(min-Q, discounted return) | 0.36 | 0.44 | 0.51 | 0.54 | 0.51 | 0.58 | 0.56 | 0.55 | 0.57 | 0.54 | 0.54 | 0.55 | 0.54 |

² `sac_joint_cpa/model.zip` scored on a batch from its own current-code seed-42 rollouts, i.e.
the same construction. This batch is a different one from the first report's 750k batch, so
those 9–11 |TD| figures are not directly comparable. The 1M column here is in-distribution for
1M and mildly flattered. The full table is in `summary_critic_heldout_miss.csv`.

## Recommendations

1. **Keep `artifacts/sac_nav_arcs/checkpoints/ckpt_400000_steps.zip` as the single-agent
   submission** (re-verified on its checked-in CSV). It beats this run's best checkpoint by
   14.2 pp goal, 29.6 pp clean share, 716 s flight and 50 s RA time. It concedes 0.25 intrusion
   events, and hold-course beats both on intrusions.
2. **Do not carry this run forward in place of `sac_joint_cpa_2m` `ckpt_1950000`.** That
   checkpoint's first-report numbers (94.2% goal, 1416 s, 1.266 events) were measured under the
   old knot constant. The knot fix is measured here to leave a fixed policy's evaluation unchanged
   (all |Δ| within noise), so those numbers stand. If a checkpoint of *this* run is needed (e.g.
   as the miss-key baseline), use **`checkpoints/ckpt_1000000_steps.zip`**, not `best_model.zip`
   (800k) and not 950k.
3. **Keep the miss-side information, re-encode it before the next traffic run** (proposal; the
   scale defect is measured, the training effect of a fix is not). The key as built mixes two
   quantities with 25–60× different scales: the predicted miss offset of converging traffic
   (conflict median 1.5 NM) and the current cross-track position of diverging traffic (median
   44 NM). The network fits the second and ignores the first. Options, cheapest first:
   - set diverging and absent slots to 0, so only converging slots carry a miss side;
   - normalise by the separation scale instead of 50 NM, e.g. `clip(side / 5 NM, −2, 2)` or
     `tanh(side / 5 NM)`;
   - give the direction its own channel: `sign(side)` times a closeness weight such as
     `exp(−cpa / 5 NM)`.

   Before spending 1M steps, check after 100–200k that `miss_flip_slot0` on conflict states
   moves the heading by ≫0.02 and flips its sign well above 0.5% (`scripts/probe_miss.py`).
4. **The speed band sweep is the right next test for the flight-time and intrusion excess, but it
   cannot answer the miss-side question.** The 500k baseline, item 5 below, matters for reading
   it. The slow flight is the measured mechanism behind this run's extra intrusions (overtaken
   while at vmin) and its timeouts (vmin loiters, 62% of timeout steps). A band that removes vmin
   should cut both if that mechanism is causal (prediction, not verified). All three band runs
   inherit the mis-scaled key, so their turn agreement should stay at ~50%. Measure it anyway with
   `turnagree.py`.
5. **Is `ckpt_500000` a fair baseline for the band sweep? It is the correct step-matched control,
   but a weak and noisy one; do not let it be the only comparison.**
   - It is the same MDP minus the band at the same budget, which is what a controlled 500k
     comparison needs.
   - But this run was mid-learning at 500k: 54.1% goal, 45.9% timeouts (23.4% vmin drift), 49.4%
     of decisions at vmin, goal still rising 2.7 pp/100k through 1M. Any band run will likely beat
     it on goal and timeouts by removing exactly the loiter mode that dominates its failures, and
     that says little about plateau quality.
   - It is one seed, and this run alone sits 6.3 pp of goal and 0.13 intrusion events away from a
     run that differs only by one observation key and a new initialisation.
   - Report each band run against three references at n=1000 paired seed-42:
     - this run's `ckpt_500000` (step-matched): goal 54.1%, 2394 s, 1.289 events
     - this run's `ckpt_1000000` (2× the steps): 83.0%, 1874 s, 1.343
     - run 1 `ckpt_500000` (another seed, no miss key, old code): 87.9%, 1680 s, 1.282 per the
       first report
   - Treat band-vs-baseline gaps smaller than this run's 6 pp / 0.13-event seed-level gap as not
     attributable without a second seed. On intrusions, judge only against hold-course
     (1.127), which no joint checkpoint has yet beaten.
6. **Budget and selection for the next traffic run.** This MDP + reward needs more than 1M from
   scratch with this seed (nav still improving at 1M), or a warm start. Keep ranking checkpoints
   on navigation only at 100–200 episodes: seed-42/seed-43 agreement on intrusions was −0.08
   here, after −0.31 and +0.21 in the two earlier runs.

## Still open

- **Why this run learned navigation so much more slowly.** The knot fix is ruled out. The extra
  key and the changed initialisation are confounded (n=1 each). The higher α and noisier critic
  are symptoms. A second seed of each config, or this config with the key present but held at 0
  during training, would separate them; neither was run.
- **Whether a re-scaled miss side produces directional avoidance once trained.** The information
  is measured correct (98.9%) and the scale defect is measured; the learned behaviour is not.
- **Why the policy brakes at t=0.** The first speed action averages −0.55 (run 1 −0.07), and by
  2–5 minutes half of all decisions are at vmin. The first report's discount-procrastination
  hypothesis (a net-negative return makes later look better) fits a more negative Q here (−90 vs
  −51), but I did not test it causally.
- **The 400k eval-subprocess traceback** (`txt2hdg needs either a float`): a malformed HDG
  command reached BlueSky's stack once. I could not reproduce or trace it from the logs. It did
  not affect training or that eval's completion.

## Provenance

**Logs.**
- `logs/sac_joint_cpa_miss/training.csv`: 4,208 episodes, single segment, used for all training
  numbers.
- `logs/sac_joint_cpa_miss_train.out`: 1,052 SB3 loss records, 20 eval launches, best-model
  pick.
- `artifacts/sac_joint_cpa_miss/eval_log.csv` + `eval_<step>.log`: seed 43, 100 episodes per
  checkpoint, used for candidate selection and the seed-43 columns.
- All 20 checkpoints, `model.zip` and `best_model.zip`: hyperparameters, α, `system_info.txt`,
  sha256.
- For run 1: `logs/sac_joint_cpa/training.csv` (5,246 episodes), its stdout (1,311 records),
  `eval_log.csv`, and the first and 2M reports' checked-in CSVs.
- `model_replay_buffer.pkl` (900k–1M) was not used; the critic numbers are held-out.

**New rollouts.** All deterministic, seed 42, one env and one model per process, at most three at
a time alongside the three band trainings. The recorder is copied from the 2M report with two
additions, a 1-thread torch limit and a `--miss live|flip|zero` closed-loop edit.
- 1000 episodes each: `ckpt_500000`, `ckpt_700000`, `ckpt_950000`, `ckpt_1000000`,
  `sac_joint_cpa/model.zip` (under `JointCpaEnv`) and hold-course (under `JointCpaMissEnv`).
- 200 episodes for each of the other 16 checkpoints and for `model.zip`. The candidates'
  sweep rows are the first 200 of their 1000.
- 500 episodes each of `ckpt_1000000` with the miss side flipped and with it zeroed.
- Per-decision traces were recorded everywhere. Full observations were recorded for the first 200
  episodes of 500k, 700k, 950k, 1M and run 1 (probe, held-out critic).
- Intrusions were logged per event by wrapping `_update_metrics` in the analysis process; the
  env source is untouched.

The arcs column is the checked-in `data/sac_nav_arcs/eval_ckpt400000_1000ep.csv`, not re-run.
It is heading-only, so the knot fix does not apply. Run 1's old-code comparison is
`data/sac_joint_cpa_2m/eval_1000001_1000ep.csv` (`model.zip` = `ckpt_1000001`).

**Caveats.**
1. Turn agreement uses the first report's reconstructed geometry: 10 s finite-difference
   intruder velocity and straight-line CPA. The reconstruction-based miss-side rule (98.9%) and
   the observed key are independent computations and agree in sign with the pre-training 99.1%
   check.
2. The probe states are each model's own first 200 episodes. Flipping or zeroing the key creates
   states the policy never saw, so the closed-loop flip result bounds sensitivity; it does not
   show what the key is used for.
3. Per-flight-hour and per-km intrusion rates are exposure normalisations, not avoidance
   measures. Only per-episode events are scored.
4. One training seed per arm. Every "this run vs run 1" difference confounds the key with
   initialisation.
5. The held-out critic batch comes from the 1M policy, so it favours late checkpoints. Run 1's
   column uses the same construction on its own states.
6. Sweep rows are n=200. Intrusion differences between checkpoints there are within noise.
7. The analysis scripts are in `experiments/reports/data/sac_joint_cpa_miss/scripts/`. They read
   and write a scratch `runs/` directory; edit `R` to reproduce. Per-episode CSVs, sweep files
   and JSON summaries sit next to them. `experiments/reports/data/` is gitignored, so those files
   exist on this machine only.
