# sac_nav_clearpath — 1M-step SAC, quadratic clearance ramp (`w_clearance` −1.0, `exp` 2.0) plus a `path_to_goal_clear` observation and `w_path_blocked` −0.15

Full report with charts: https://claude.ai/artifact/WJzz8YkKLgXdHPVarXEJ4N

**Verdict.** Both changes missed their stated targets and the run is a lateral move: on
the official seed-42 1000-episode protocol the shipped checkpoint scores **94.2% goal,
1224 s, 0.270 restricted-area events, 26.43 s restricted time** against `sac_nav_dh20`'s
shipped `ckpt_700000` at **94.9% / 1224 s / 0.289 / 24.20 s** — not one of the nine scored
metrics moves significantly, and the clean-flight share *falls* 77.0% → 74.4%. On the run's
primary question the result is split and mostly negative: excess detour over the geometric
floor on **clear-line** clean flights improved **+7.67 → +5.80 pp** (median 3.50 → 2.95),
but on **blocked-line** flights — the entire point of `path_to_goal_clear` — it did not
move, **+25.40 → +28.14 pp** mean (median 14.28 → 14.61). The quadratic clearance ramp was
not the reshape it was designed to be: measured on bit-identical hold-course trajectories it
is a **4.62× strengthening** of the old profile with a rank correlation of **0.9995**, and
the grazing entries it was aimed at are untouched (observed margin one decision before entry
**0.41 km** vs dh20's 0.38 km, **100%** of entries inside 1.5 km, goal-via-violation
**19.8%** vs 17.9%). **Ship `ckpt_500000_steps.zip`** — selected by a pre-declared rule on
seed 43 and reported on disjoint seed-42 data — but the honest statement is that **no
checkpoint after 200k is distinguishable from any other** (every pairwise goal-rate test
p ≥ 0.13 except 200k vs 400k). The binding constraint is unchanged and now quantified
against an optimum rather than against itself: **the policy still loses to hold-course**
(94.2% vs 100.0% goal, 1224 s vs 852 s) and **routes 4–5× wider than the shortest
obstacle-free path whenever it actually has to route**.

## Conclusions

- **The primary metric: the clear-path signal did not buy routing.** Joining every clean-goal
  episode to its own scenario's visibility-graph shortest path (recomputed here and persisted
  to `experiments/reports/data/geometric_floors_seed42.csv`), `ckpt_500000` excess over floor
  is **+5.80 pp** mean / **+2.95 pp** median on the 411 clear-line flights and **+28.14 pp**
  mean / **+14.61 pp** median on the 333 blocked-line flights. The same join on dh20's
  shipped checkpoint — re-measured from its own CSV, not cited — gives **+7.67 / +3.50** and
  **+25.40 / +14.28**. So the class the observation key was added for is flat-to-worse at the
  median and worse at the mean, while the class it was *not* aimed at improved by 2 pp. Broken
  down by geometric difficulty the two runs are indistinguishable bin by bin (median excess
  9.6 / 11.9 / 14.2 / 19.5 / 22.5 / 31.2 pp across floor bins <0 / 0–2 / 2–5 / 5–10 / 10–25 /
  >25%, against dh20's 10.7 / 15.2 / 13.8 / 15.1 / 22.5 / 28.4).
- **The policy does read the channel — it is one of the most influential inputs it has — and
  it still does not route.** Flipping `path_to_goal_clear` alone on a fixed 4,096-state batch
  moves the deterministic action by mean **|Δa| = 0.607** for `ckpt_500000` (0.707 for
  `model.zip`); rotating the goal bearing by a full 10° moves it by **0.192**. The flip
  changes the action's *sign* on 39% of states, and the mean signed effect is ≈0
  (−0.046 for `ckpt_500000`), i.e. the policy learned two separate control modes keyed on one
  bit rather than a routing rule. Behaviourally it does act: mean |a| is **0.294 while
  blocked vs 0.229 while clear** (traces, 400 episodes). What it does not do is resolve the
  blockage faster — of the 566 blocked-start scenarios it spends a **median 68 blocked
  decisions** (mean 90.3) against hold-course's **median 58**, and **40 of 566 (7.1%)** never
  clear the line at all.
- **`w_path_blocked = −0.15` is a large tax that bought one thing: a 5 pp cut in the blocked
  fraction of decisions.** Per-episode contribution is **−8.01** overall, **−3.83** on clean
  goals (against progress's +6.38, so over half the shaping signal) and **−42 to −44 on every
  timeout class**, which deepens a wandering timeout's return from dh20's −2.22 to
  **−47.17**. A 20× deepening of the timeout penalty changed the wandering-timeout share by
  0.1 pp (dh20 2.6% → 2.7%). The blocked decision fraction fell from hold-course's 36.2% to
  **31.1%**; absolute blocked time rose, because the policy flies 372 s longer.
- **The quadratic clearance ramp is a 4.6× strengthening, not a reshape, and it made the
  policy avoid *more*, not graze less.** Hold-course under this config produces
  bit-identical trajectories to hold-course under dh20 (max per-episode difference **0.000000**
  on every scored metric and on `path_km`), so the two cost profiles can be compared on the
  same paths: mean penalty per episode **−3.72 (dh20 linear) → −17.18 (quadratic)**, a
  **4.62×** increase (2.70× on clean flights, 4.64× on violating ones), with Spearman
  **0.9995** between the two profiles. The policy responded by flying further out: the
  linear-equivalent clearance cost on clean goals, recomputed from traces on dh20's own
  scale, is **0.50–0.57 against dh20's 0.91**, and clean flights now spend only **1.88%** of
  decisions inside the 5 km band (0.26% inside 2 km, 0.05% inside 1 km, median
  nearest-obstacle distance **26.6 km**). The intended trade — tighter berth far out, fewer
  clips at the edge — came out backwards on both halves.
- **The edge-clipping target is completely untouched.** Traced restricted-area entries
  (114 for `ckpt_500000`, 109 for `model.zip`) report an observed polygon margin of
  **0.41 km mean / 0.33 km median** one decision before entry, with **100%** of entries inside
  1.5 km — statistically the same grazes dh20 reported at 0.38 km. Incursion duration is
  **median 50 s / mean 110 s** against dh20's median 50 s / mean 90 s. Goal-via-violation is
  **18.2–20.7%** across the four 1000-episode checkpoints against dh20's 17.9%. A 4.6× steeper
  penalty at the edge produced no measurable change in behaviour at the edge.
- **One unambiguous improvement, and it is not one either change was designed for: sector
  recovery.** In 400 traced episodes per model there were **55 sector exits and 55 returns**
  (`ckpt_500000`) and **75 exits / 74 returns** (`model.zip`) — 99–100% recovery, median 70–90 s
  outside. dh20's report records **43 exits and 0 returns**. Caveat: that figure came from
  dh20's own throwaway harness and my first implementation of the same statistic had an
  end-of-episode counting bug that I found and fixed; I cannot audit dh20's. The aggregate
  scored sector metrics are worse here, not better (0.142 exits / 21.5 s for `ckpt_500000`
  against dh20's 0.091 / 6.49 s), so recovery is not buying anything at the metric level.
- **Ship `ckpt_500000`, and the selection has no measurable value.** Protocol: the sweep ran
  all 10 checkpoints at 200 episodes on **seed 43**, ranked by goal rate with clean-goal share
  as tie-break; that rule picked `ckpt_500000` (97.0% goal, 78.5% clean, best flight time
  1161 s, best return) over `ckpt_200000` (97.0% / 77.0%). The top candidates were then run on
  the **disjoint** official seed-42 first-1000. Selection and reporting share no episodes —
  this fixes the +1.6 to +2.6 pp bias the dh20 report carried. The seed-42 confirmation says
  the checkpoints are tied: goal rate 93.3–95.5%, clean share 74.4–75.8%, and every pairwise
  t-test is non-significant except `ckpt_200000` > `ckpt_400000` on goal rate (+2.2 pp,
  p=0.032). Unlike dh20, where 700k dominated 1M on three metrics at once, **there is no
  checkpoint here worth hunting for**.
- **Converged at ~97–141k; the last 500k were measurably negative.** Rolling-median(200)
  return reaches within 3% of its 51.6 plateau at step **97,432**; rolling-mean goal rate
  reaches within 2 pp of its 94.5% plateau at **141,152**. From 200k the per-episode return
  slope is **+0.32 per 100k (p=0.485)** and goal rate **−0.04 pp per 100k (p=0.728)**. From
  500k the return slope turns **−1.82 per 100k (p=0.037)** and restricted-area time rises
  **+2.07 s per 100k (p=0.029)**. **Roughly 860k of the 1M steps bought nothing measurable,
  and the last 500k were actively harmful.**
- **Held-out critic diagnostics confirm the late-training damage, and they invert the
  replay-buffer story.** Scored against a **fresh** 4,096-transition batch (never in any
  checkpoint's buffer), mean |TD| rises monotonically **2.75 (300k) → 5.01 (1M)**,
  ρ=**0.976**, p=3.3e-5; twin-critic spread **3.24 → 6.58**; mean Q collapses **+7.53 →
  +0.37**. On a policy-neutral uniform-random batch the same pattern is larger: |TD| **9.8 →
  17.0**, Q **−43.7 → −98.2**, spread **11.5 → 23.7**. Actor weight norm grows essentially
  linearly through the whole run, **46.8 → 118.0**, with no plateau, and policy churn (mean
  |Δa| between consecutive checkpoints on a fixed batch) is flat at **0.447–0.540** and never
  converges — the same non-convergence dh20 showed at 0.45–0.55.
- **No reward hacking; the reconstruction is exact.** Rebuilding the return from logged
  metrics × the recorded weights, including the two new terms, matches `total_reward` to
  <0.01 in **99.9%** of 1000 episodes for all four checkpoints (mean |residual| **0.0050**);
  every exception differs by ≈5.2, a restricted-area event registering on the terminal step —
  the same artifact dh20 and the baseline saw. Spearman correlations of `total_reward` against
  the scored metrics are all aligned with the objective except **intrusion time (+0.233,
  p=8e-14)**, the inherited traffic-blindness of this MDP, unchanged from dh20's +0.230.
- **The gap to hold-course is the same gap, and the clean-flight argument got weaker.**
  Hold-course re-measured here over 1000 episodes: **100.0% goal, 851.9 s, 0.812 RA events,
  129.91 s RA time, 0 sector exits, 96.3 s intrusion time, 43.7% clean, detour −3.73%**.
  `ckpt_500000` trades **−5.8 pp goal rate and +372 s flight time** for **−103.5 s restricted
  time and −0.542 RA events**, and wins clean-flight share **74.4% vs 43.7%** — against
  dh20's 77.0%. The geometric ceiling on clean goals is **99.8%** (998/1000; two scenarios,
  episode indices 269 and 391, have no obstacle-free path at all).

## Reproduction

**Command.** Reconstructed from `artifacts/sac_nav_clearpath/config.json`
(`written_at` 2026-08-29T20:21:42Z, `git_commit` 55c636b) and the config module:

```bash
python -m experiments.train --config sac_nav_clearpath
```

Single continuous segment — one `logs/sac_nav_clearpath/training.csv`, episodes 1→7,844,
timesteps 300→999,948, monotone, no `training_from_*.csv`, no
`artifacts/logs/sac_nav_clearpath/` (checked), no resume boundaries. Checkpoint mtimes run
23:34 → 02:22 on a ~13–16 min/100k cadence with two gaps that leave no trace in the logs
(300k→400k 30 min, 700k→800k 32 min).

**Env** — `NavHeadingEnv` built from the recorded `config.json`, `CompetitionEnv` defaults
except `d_heading`: `n_intruders=10, n_obstacles=5, d_heading=20.0, d_speed=20/3` (unused — no
SPD command is issued), `action_frequency=10, episode_time_limit=3000.0,
intrusion_distance=5.0, distance_margin=5.0, ac_spd=150.0 m/s, altitude=350,
center=(52.0, 4.0)`. Episode = max 300 decisions. Scenario distribution: `core/scenario.py`
defaults (`sector_area_range=(15_000,23_000)` NM², `obstacle_area_range=(500,1500)` NM²,
`goal_distance_range=(100,170)` km).

Re-measured over 400 freshly generated scenarios: sector **16,551 NM²** mean, obstacle polygon
**646 NM²** mean, five obstacles covering **17.3%** of the sector, 5 km clearance band covering
**25.1%**. These reproduce dh20's figures exactly (same generator, same seed), confirming the
band is still a local gradient rather than drag.

**MDP** — `experiments/envs/mdps/nav_heading.py::NavHeadingEnv`, action `Box(-1,1,(1,),
float64)` = heading only. Observation `Dict` of **13** keys (dh20 had 12), static geometry
only, no intruder information:

`cos_drift, sin_drift, waypoint_distance, airspeed, obstacle_signed_distance,
obstacle_cos_bearing, obstacle_sin_bearing, obstacle_inside, sector_point_distance,
sector_point_cos_bearing, sector_point_sin_bearing, inside_sector, path_to_goal_clear`

Every checkpoint's stored `observation_space` matches the current MDP exactly (13 keys, shapes
`(1,)`/`(5,)`/`(12,)`), so all 10 checkpoints load and were evaluated against today's code.
**`sac_nav_dh20` checkpoints cannot be loaded against this config** (12 vs 13 keys), so every
dh20 number in this report is either cited from `experiments/reports/sac_nav_dh20.md` or
recomputed by me from `experiments/reports/data/sac_nav_dh20/*.csv` — never re-run.
`total_reward` is **not comparable** across the two runs; the nine scored metrics are.

**Reward** — metric deltas per env step, from the recorded `config.json` (not the config file):

| term | weight | vs dh20 | metric |
|---|---|---|---|
| `w_reach` | `+50.0` | same | Δ`waypoint_reached` |
| `w_progress` | `+0.05` | same | km closed toward goal this step |
| `w_restricted_time` | `−0.5` | same | Δ`time_in_restricted_area` |
| `w_restricted_event` | `−5.0` | same | Δ`restricted_area_events` |
| `w_sector_time` | `−0.5` | same | Δ`time_outside_sector` |
| `w_sector_event` | `−5.0` | same | Δ`sector_exit_events` |
| `w_clearance` | **`−1.0`** | −0.2 | `clearance_cost()`, `clearance_band_km=5.0` |
| `clearance_exponent` | **`2.0`** | 1.0 | `cost = Σ_obstacles (1 − d/band)^exp` |
| `w_path_blocked` | **`−0.15`** | 0.0 (absent) | per decision with `path_to_goal_clear == 0` |
| `w_time` | `−0.001` | same | Δ`flight_time` |

Pointwise the new ramp is as the config claims — −0.010 vs −0.020 at 4.5 km, equal at
4.0 km, −0.846 vs −0.184 (4.6×) at 0.4 km — but integrated over real trajectories it is a
4.62× strengthening (see Results).

**SAC** (read from `model.zip`, not the config): `MultiInputPolicy`, `policy_kwargs`
`{'use_sde': False}` so `net_arch` is the SB3 default `[256,256]` with 2 critics;
`learning_rate=3e-4` (constant), `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`,
`tau=0.005`, `learning_starts=100`, `train_freq=1 step`, `gradient_steps=1`,
`target_update_interval=1`, `ent_coef="auto"` (target entropy −1.0, final **0.0547**),
`use_sde=False`, `action_noise=None`, `seed=0`. `num_timesteps=1,000,000`,
`_n_updates=999,900`, `_episode_num=7,844`. SB3 2.9.0, torch 2.13.0, gymnasium 1.3.0,
numpy 2.3.5, cloudpickle 3.1.2, Python 3.13.4, CPU only (macOS arm64). Checkpoints every
100,000 steps (10 total). `model.zip` and `ckpt_1000000_steps.zip` are the same policy one
gradient step apart (`_n_updates` 999,900 vs 999,899; actor `mu.weight` sums −1.1831 vs
−1.1842); both were measured and agree to within noise at 200 episodes (95.0% vs 95.0% goal),
so only `model.zip` was run at 1000 episodes.

**Nothing in the source was changed by this analysis.** Observation spaces match the
checkpoints; no env, MDP, trainer or config file was modified. Note that
`experiments/configs/rewards.py`, `experiments/configs/__init__.py` and
`experiments/envs/mdps/nav_heading.py` are uncommitted at the time of writing (they carry the
`clearance_exponent` / `w_path_blocked` / `path_to_goal_clear` additions this run was trained
with) — the run's `git_commit` field reads `55c636b`, which predates them, so the config.json
weights rather than the commit are the authority for what was trained.

## Results

### Scored metrics, 1000 episodes of seed 42 (official protocol)

| Metric | **ckpt_500000** | ckpt_200000 | ckpt_700000 | model.zip (1M) | hold-course | dh20 ckpt_700000 |
|---|---:|---:|---:|---:|---:|---:|
| Goal completion rate [%] | 94.2 ± 23.4 | **95.5** ± 20.7 | 94.0 ± 23.8 | 94.3 ± 23.2 | **100.0** ± 0.0 | 94.9 ± 22.0 |
| Flight time [s] | 1224 ± 609 | 1211 ± 573 | 1239 ± 627 | 1223 ± 602 | **852** ± 135 | 1224 ± 599 |
| Intrusion events | 1.597 ± 1.363 | 1.598 ± 1.354 | 1.548 ± 1.295 | 1.589 ± 1.330 | **1.127** ± 1.134 | 1.607 ± 1.331 |
| Intrusion time [s] | 134.2 ± 179.2 | 144.6 ± 193.6 | 139.2 ± 188.2 | 129.8 ± 170.7 | **96.3** ± 146.6 | 134.5 ± 170.6 |
| Restricted-area events | 0.270 ± 0.786 | **0.231** ± 0.610 | 0.314 ± 0.929 | 0.268 ± 0.953 | 0.812 ± 0.885 | 0.289 ± 1.011 |
| Restricted-area time [s] | 26.43 ± 104.31 | 30.84 ± 102.81 | **24.28** ± 88.94 | 30.21 ± 124.63 | 129.91 ± 163.27 | 24.20 ± 100.88 |
| Sector-exit events | 0.142 ± 0.537 | 0.121 ± 0.524 | 0.117 ± 0.502 | 0.185 ± 0.753 | **0.000** | 0.091 ± 0.435 |
| Time outside sector [s] | 21.51 ± 102.22 | 13.09 ± 59.91 | 11.44 ± 53.91 | 24.59 ± 118.06 | **0.00** | 6.49 ± 33.05 |
| _total_reward (not comparable)_ | +13.32 ± 100.10 | +17.09 ± 82.81 | +19.32 ± 83.35 | +9.75 ± 117.65 | −35.47 ± 109.67 | _+34.02_ |
| clean-goal share [%] | 74.4 | 74.8 | **75.8** | 75.1 | 43.7 | **77.0** |

The dh20 column is **re-measured by me** from
`experiments/reports/data/sac_nav_dh20/eval_ckpt700000_1000ep.csv` (identical protocol, same
seed-42 episode stream), not copied from its report; it reproduces that report's table exactly.
Its `total_reward` is italicised because the reward function changed.

Episodes with **zero** restricted-area time: hold-course 43.7%, `ckpt_500000` 84.2%,
`ckpt_200000` 83.3%, `ckpt_700000` 83.4%, `model.zip` 85.3%. Episodes with **all** safety
metrics at zero (including intrusions, which this MDP cannot see): 9.7% / 14.7% / 14.9% /
14.7% / 15.5%.

### The primary question — excess over the geometric floor (clean goals only)

Floor = (optimal-obstacle-free-path-to-the-5-km-capture-disc / straight-line distance − 1) × 100,
computed per scenario by a visibility graph over the **union** of the five obstacles.
Detour = (`path_km` / `start_goal_km` − 1) × 100 on the same scale. Calibration: hold-course
sits at **−3.73%** detour against a **−4.00%** clear-line floor, i.e. **+0.07 pp** excess, mean
*and* median — the two scales agree to 0.07 pp.

| clean-goal flights | n | detour mean | detour med | floor mean | floor med | **excess mean** | **excess med** | excess p99 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **ckpt_500000** clear line | 411 | 1.80 | −1.02 | −4.00 | −4.04 | **+5.80** | **+2.95** | 64.1 |
| **ckpt_500000** blocked line | 333 | 34.37 | 19.12 | 6.23 | 0.38 | **+28.14** | **+14.61** | 183.4 |
| **ckpt_500000** all clean | 744 | 16.38 | 2.44 | 0.58 | −3.40 | **+15.80** | **+5.72** | 159.0 |
| ckpt_700000 clear line | 418 | 1.40 | −0.99 | −4.00 | −4.03 | +5.40 | +3.13 | 60.3 |
| ckpt_700000 blocked line | 340 | 33.39 | 17.88 | 6.66 | 0.39 | +26.73 | +13.52 | 150.0 |
| ckpt_700000 all clean | 758 | 15.75 | 2.13 | 0.78 | −3.41 | +14.97 | +5.60 | 126.4 |
| model.zip all clean | 751 | 15.36 | 3.22 | 0.25 | −3.41 | +15.11 | +6.43 | 134.0 |
| ckpt_200000 all clean | 748 | 17.59 | 4.47 | 0.96 | −3.41 | +16.62 | +7.83 | 128.3 |
| _dh20 ckpt_700000_ clear line | 421 | 3.66 | −0.54 | −4.01 | −4.04 | _+7.67_ | _+3.50_ | 119.7 |
| _dh20 ckpt_700000_ blocked line | 349 | 32.54 | 18.22 | 7.15 | 1.07 | _+25.40_ | _+14.28_ | 157.2 |
| _dh20 ckpt_700000_ all clean | 770 | 16.75 | 3.61 | 1.05 | −3.39 | _+15.71_ | _+6.93_ | 153.8 |
| hold-course all clean | 437 | −3.92 | −3.95 | −3.89 | −4.03 | −0.03 | +0.07 | 0.2 |

The distribution is as heavy-tailed as the brief warned: `ckpt_500000`'s all-clean mean excess
is 15.80 pp against a **5.72 pp median** and a 159 pp p99. Read the medians. On the medians:
clear-line excess improved (3.50 → 2.95 pp, −0.55 pp), blocked-line excess did not
(14.28 → 14.61 pp). On the means: clear-line −1.87 pp, blocked-line **+2.74 pp worse**.

Excess by geometric difficulty (blocked-line clean goals, median excess, pp):

| floor bin | <0 | 0–2 | 2–5 | 5–10 | 10–25 | >25 |
|---|---:|---:|---:|---:|---:|---:|
| ckpt_500000 (n) | 160 | 33 | 31 | 35 | 40 | 34 |
| ckpt_500000 | 9.6 | 11.9 | 14.2 | 19.5 | 22.5 | 31.2 |
| dh20 ckpt_700000 | 10.7 | 15.2 | 13.8 | 15.1 | 22.5 | 28.4 |

No systematic improvement, and on the hardest scenarios (floor >25%) the run is slightly
worse: goal rate **74.1% vs 78.7%**, clean share **31.5% vs 35.2%** over those 108 episodes.
That is also the answer to "does the steeper edge penalty make it refuse legitimate gaps?" —
marginally yes, within noise at n=108.

### Outcome classes, `ckpt_500000`, 1000 seed-42 episodes

| outcome | episodes | share | mean return | flight time | restricted t | sector t | clearance cost | detour mean | detour med | blocked decisions | min clearance (med) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal, clean | 744 | **74.4%** | **+51.22** | 1,016 s | 0 s | 0 s | 0.32 | 16.4% | 2.4% | 25.5 | 12.78 km |
| Goal, via violation | 198 | **19.8%** | −73.52 | 1,485 s | 90.9 s | 92.0 s | 15.98 | 59.5% | 46.0% | 90.2 | −0.52 km |
| Timeout, drifting | 27 | 2.7% | −47.17 | 3,000 s | 0 s | 0 s | 1.79 | 239% | 225% | 288.3 | 7.57 km |
| Timeout, obstacle-trapped | 19 | 1.9% | −315.24 | 3,000 s | 397.5 s | 0 s | 57.59 | 246% | 237% | 283.9 | −3.50 km |
| Timeout, left sector | 12 | 1.2% | −247.19 | 3,000 s | 73.3 s | 275.3 s | 13.61 | 251% | 239% | 283.3 | 0.04 km |

Shares for the other models (1000 episodes each): `ckpt_200000` 74.8 / 20.7 / 3.0 / 0.5 / 1.0;
`ckpt_400000` 75.4 / 17.9 / 3.9 / 1.8 / 1.0; `ckpt_700000` 75.8 / 18.2 / 2.1 / 2.4 / 1.5;
`model.zip` 75.1 / 19.2 / 2.6 / 1.0 / 2.1. dh20 `ckpt_700000` (re-measured): 77.0 / 17.9 /
2.6 / 1.8 / 0.7. Hold-course: 43.7 / 56.3 / 0 / 0 / 0.

The violating share is **structurally stable at 17.9–20.7%** across every checkpoint from
200k on and across both runs — it is not shrinking with training, so it is a defect of the
MDP, not undertraining. It is also not reward-driven: the reward still ranks a clean timeout
(−47.17) above a violating goal (−73.52), so nothing in the reward makes cutting a corner
attractive.

Timeouts remain the same absorbing state dh20 described, now with the blockage instrumented:
**93.7%** of a timeout's decisions have the line blocked, **66–80%** of traced timeouts
integrate more than 360° of net heading change (median |net heading| 1,644° for
`timeout_drift`), mean closest approach to the goal is **83.2 km**, and only **4.8%** ever get
within 20 km. 47.2% of timeout decisions increase distance to goal, and the second-half goal
delta is **+2.7 km (median)** for drifting timeouts with **55.6%** of them ending farther from
the goal than at halfway — give-up behaviour, unchanged from dh20's description.

### Clearance behaviour — was the intended trade made?

On **bit-identical** hold-course trajectories (max per-episode difference 0.000000 on every
scored metric and on `path_km` between this run's and dh20's hold-course CSVs):

| cost profile on the same 1000 paths | all | clean | violating |
|---|---:|---:|---:|
| dh20 linear, `−0.2 × Σ(1−d/5)` | −3.72 | −0.089 | −6.54 |
| this run quadratic, `−1.0 × Σ(1−d/5)²` | −17.18 | −0.241 | −30.33 |
| ratio | **4.62×** | 2.70× | 4.64× |

Spearman between the two profiles across episodes: **0.9995**. It is a rescaling, not a
reshaping.

The policy's response, with the clearance cost recomputed from traces on **dh20's linear
scale** so the two runs are comparable:

| quantity | ckpt_500000 | model.zip | dh20 ckpt_700000 |
|---|---:|---:|---:|
| linear-equivalent clearance cost, clean goals | **0.566** | 0.498 | **0.91** |
| clean-goal decisions inside the 5 km band | 1.88% | 1.84% | not measured |
| clean-goal decisions inside 2 km / 1 km | 0.26% / 0.05% | 0.18% / 0.06% | not measured |
| median nearest-obstacle distance, clean flights | 26.6 km | 27.4 km | not measured |
| clean goals with min clearance < 1 km | 3.4% | 2.7% | not measured |
| observed margin one decision before an entry | **0.41 km** | 0.42 km | **0.38 km** |
| entries within 1.5 km of the reported edge | **100%** | 100% | **100%** |
| incursion duration, median / mean | 50 s / 110 s | 50 s / 111 s | 50 s / 90 s |
| `clearance_sum` clean vs failed (own scale) | 0.32 vs 17.46 | 0.31 vs 18.52 | 0.91 vs 22.85 |
| Spearman `clearance_sum` vs restricted time | 0.739 | 0.736 | 0.732 |

Clean flights fly **38–45% further from obstacles** than dh20's on the same cost scale, and
the entries are the **same grazes at the same margin for the same duration**. The intended
trade was the other way round. dh20's CSV schema has no min-clearance or band-occupancy
column, so the four "not measured" rows cannot be filled without re-running dh20, which the
observation change forbids.

### Clear-path channel — does the policy use it?

| probe (fixed 4,096-state held-out batch; 39.3% of states blocked) | ckpt_500000 | ckpt_700000 | model.zip |
|---|---:|---:|---:|
| mean \|Δa\| from flipping `path_to_goal_clear` alone | **0.607** | 0.572 | **0.707** |
| mean \|Δa\| from rotating the goal bearing 10° | 0.192 | 0.207 | 0.281 |
| mean *signed* Δa (blocked − clear) | −0.046 | +0.030 | +0.157 |
| fraction of states where the flip preserves the action's sign | 0.607 | 0.658 | 0.546 |

Behaviour (400 traced episodes each): mean |a| **0.294 blocked / 0.229 clear**
(`ckpt_500000`), **0.349 / 0.217** (`model.zip`); the channel toggles a **median 1 time per
episode** (mean 0.83), so it is not a chatter source, and |Δa| at a toggle (0.287) is no
larger than elsewhere (0.301). Blockage resolution, 1000 seed-42 episodes:

| | hold-course | ckpt_200000 | ckpt_500000 | ckpt_700000 | model.zip |
|---|---:|---:|---:|---:|---:|
| blocked fraction of decisions | 36.2% | 29.7% | 31.1% | 31.3% | 30.7% |
| blocked decisions, blocked-start scenarios (median) | 58 | 66 | 68 | 70 | 68 |
| blocked-start scenarios never cleared (of 566) | 0 | 32 | 40 | 40 | 38 |
| clear-start scenarios that become blocked | — | 5.1% | 7.4% | 8.8% | 5.8% |

### Reward decomposition, `ckpt_500000`, mean per-episode contribution

| class | reach | progress | clearance | restricted | sector | **path_blocked** | time | total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal, clean | +50.0 | +6.38 | −0.32 | 0 | 0 | **−3.83** | −1.02 | +51.22 |
| Goal, via violation | +50.0 | +6.89 | −15.98 | −50.47 | −48.96 | **−13.53** | −1.49 | −73.52 |
| Timeout, drifting | 0 | +0.86 | −1.79 | 0 | 0 | **−43.24** | −3.00 | −47.17 |
| Timeout, trapped | 0 | +2.20 | −57.59 | −214.26 | 0 | **−42.58** | −3.00 | −315.24 |
| Timeout, left sector | 0 | +1.20 | −13.61 | −41.62 | −147.67 | **−42.49** | −3.00 | −247.19 |
| **overall** | **+47.10** | +6.19 | −4.71 | −14.56 | −11.47 | **−8.01** | −1.22 | +13.32 |

Reconstruction matches `total_reward` to <0.01 in **99.9%** of episodes (mean |residual|
0.0050). The clearance term is still a local gradient on clean flights (−0.32 against
progress's +6.38, and `clearance_sum` is exactly 0 on the majority of clean goals), but
`w_path_blocked` is now the **third-largest term overall** and the **dominant** term for every
timeout class.

Spearman of `total_reward` against the scored metrics (`ckpt_500000`): blocked steps
**−0.890**, detour −0.796, clearance sum −0.668, flight time −0.647, restricted time −0.563,
sector time −0.438, goal +0.356, progress +0.039 (ns, p=0.22), **intrusion time +0.233**
(p=8e-14). Everything is aligned with the objective except intrusion time, which this MDP
cannot see.

### Checkpoint sweep — selection, seed 43, 200 episodes each

| step | goal % | clean % | goal-viol % | flight t | RA events | RA time | sector t | intr t | reward | clean detour mean/med | flip rate | °/step |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100k | 91.0 | 65.5 | 25.5 | 1351 | 0.445 | 51.9 | 45.5 | 144.9 | −17.90 | 20.62 / 9.92 | 0.245 | 3.67 |
| 200k | **97.0** | 77.0 | 20.0 | 1194 | **0.155** | **15.3** | 17.9 | 144.0 | +26.02 | 19.19 / 4.18 | 0.322 | 3.76 |
| 300k | 96.0 | 74.5 | 21.5 | 1197 | 0.335 | 28.1 | 13.6 | 135.0 | +17.77 | 15.25 / 3.94 | 0.320 | 3.86 |
| 400k | 95.0 | **79.0** | **16.0** | 1173 | 0.255 | 35.9 | 7.9 | 149.3 | +16.23 | 14.38 / 3.87 | 0.332 | 3.99 |
| **500k** | **97.0** | 78.5 | 18.5 | **1161** | 0.225 | 17.5 | 8.2 | 141.9 | **+28.81** | 15.21 / 2.17 | 0.425 | 4.33 |
| 600k | 96.0 | 78.5 | 17.5 | 1182 | 0.210 | 18.6 | **7.2** | 138.4 | +27.41 | 14.73 / 2.46 | 0.448 | 4.99 |
| 700k | 96.5 | 76.5 | 20.0 | 1169 | 0.225 | 21.3 | 16.7 | **129.4** | +22.08 | 12.17 / **1.96** | 0.473 | 5.31 |
| 800k | 93.5 | 75.0 | 18.5 | 1197 | 0.355 | 32.1 | 8.1 | 131.0 | +15.73 | 14.60 / 2.78 | 0.464 | 5.48 |
| 900k | 95.5 | 77.5 | 18.0 | 1183 | 0.260 | 28.9 | 14.2 | 144.2 | +17.27 | 15.63 / 3.72 | 0.483 | 5.43 |
| 1000k | 95.0 | 75.0 | 20.0 | 1189 | 0.280 | 16.9 | 22.6 | 137.2 | +19.46 | 14.70 / 2.86 | 0.451 | 5.22 |

`model.zip` at the same 200 episodes: 95.0 / 76.0 / 19.0 / 1189 / 0.255 / 16.6 / 22.9 / 137.8
/ +20.00 — indistinguishable from `ckpt_1000000`, as expected from the weight check.

All ten pairwise goal-rate t-tests on the 1000-episode seed-42 runs: 200k vs 400k **p=0.032**,
200k vs 700k p=0.133, 200k vs 500k p=0.189, 200k vs 1M p=0.223, 400k vs 1M p=0.354, 400k vs 500k
p=0.406, 400k vs 700k p=0.521, 700k vs 1M p=0.775, 500k vs 700k p=0.850, 500k vs 1M p=0.924. One
of ten is significant, at the 5% level, out of ten tests.

The pre-declared rule (goal rate, tie-break clean-goal share) selects **`ckpt_500000`**.
Every figure in this table is from seed 43; every figure in the headline table is from seed
42; the two share no episodes. Note the sign-flip rate rising monotonically with training
again (0.245 → 0.483), exactly as dh20 found, and ending *above* dh20's 0.405.

### Training progression (100k blocks, `logs/sac_nav_clearpath/training.csv`, 7,844 episodes)

| block | 0 | 100k | 200k | 300k | 400k | 500k | 600k | 700k | 800k | 900k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| episodes | 523 | 788 | 821 | 798 | 825 | 829 | 822 | 807 | 805 | 826 |
| mean return | −86.3 | 9.0 | 17.4 | 10.2 | 22.7 | 21.6 | 25.2 | 24.7 | 16.2 | 15.2 |
| median return | −2.2 | 51.6 | 52.1 | 51.1 | 52.0 | 51.8 | 51.5 | 51.2 | 51.3 | 51.0 |
| goal rate % | 63.1 | 92.8 | 95.7 | 93.5 | 95.4 | 94.7 | 95.4 | 94.5 | 93.4 | 95.4 |
| clean-goal % | 40.3 | 69.0 | 74.9 | 73.6 | 76.0 | 76.0 | 76.6 | **78.4** | 76.0 | 77.0 |
| goal-via-violation % | 22.8 | 23.7 | 20.8 | 19.9 | 19.4 | 18.7 | 18.7 | **16.1** | 17.4 | 18.4 |
| restricted time s | 86.8 | 33.7 | 31.4 | 35.1 | 24.8 | 23.8 | 19.9 | **17.1** | 27.2 | 31.9 |
| sector time s | 94.0 | 19.3 | 11.2 | 15.0 | 7.4 | 10.2 | 9.2 | 12.1 | 14.2 | 13.4 |
| flight time s | 1904 | 1267 | 1214 | 1247 | 1210 | 1201 | 1212 | 1235 | 1238 | 1206 |

Goal-via-violation falls from 23.7% to a 16.1% minimum at the 700k block and then **rises
again** to 18.4%, and restricted-area time retraces from 17.1 s to 31.9 s over the same
window. From 200k the clean-goal slope is +0.46 pp/100k (p=0.045) and the goal-via-violation
slope −0.50 pp/100k (p=0.017) — a real but tiny tail gain that reverses in the last two
blocks. From 500k the return slope is **−1.82/100k (p=0.037)** and restricted-area time
**+2.07 s/100k (p=0.029)**.

### Optimizer diagnostics — held-out, not replay buffer

Scored against **two fixed 4,096-transition batches collected after training from fresh
rollouts** (seed 101): one policy-generated (`model.zip`, stochastic), one uniform-random.
Neither batch was ever in any checkpoint's replay buffer.

| step | ent coef | policy \|TD\| | policy Q | policy spread | random \|TD\| | random Q | random spread | churn \|Δa\| | actor ‖W‖ |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100k | 0.1736 | 6.582 | −39.45 | 7.847 | 10.141 | −143.85 | 13.174 | — | 46.78 |
| 200k | 0.0640 | 3.233 | −1.26 | 3.787 | 8.583 | −62.69 | 11.377 | 0.540 | 60.43 |
| 300k | 0.0465 | **2.751** | +6.21 | **3.241** | 10.995 | −70.67 | 16.172 | 0.457 | 70.10 |
| 400k | 0.0516 | 2.844 | +6.63 | 3.396 | 9.434 | −54.60 | 12.091 | 0.469 | 78.18 |
| 500k | 0.0464 | 2.777 | +7.53 | 3.566 | 9.799 | −43.70 | 11.546 | 0.447 | 85.73 |
| 600k | 0.0447 | 3.151 | +8.56 | 4.341 | 10.492 | −47.46 | 14.140 | 0.448 | 92.77 |
| 700k | 0.0449 | 3.377 | +6.63 | 4.846 | 11.914 | −47.94 | 15.257 | 0.447 | 99.27 |
| 800k | 0.0445 | 3.624 | +4.14 | 4.986 | 15.515 | −57.55 | 23.196 | 0.452 | 105.66 |
| 900k | 0.0596 | 3.945 | +2.85 | 5.192 | 15.340 | −69.63 | 21.660 | 0.475 | 112.00 |
| 1000k | 0.0547 | **5.006** | **+0.37** | **6.582** | **16.980** | **−98.19** | **23.658** | 0.536 | 118.04 |

Spearman of |TD| against step over 300k–1M: **0.976 (p=3.3e-5)** on the policy batch,
**0.833 (p=0.010)** on the random batch. This is the opposite of what the saved replay buffer
would say — the buffer holds only the last 100,000 transitions, which is exactly the data the
1M checkpoint was last trained on, and dh20's in-sample measurement showed |TD| *falling* to
1.53 at 1M. Measured out of sample, the critic gets steadily worse from 300k onward while the
behaviour plateaus. The entropy coefficient is flat at ~0.045–0.060 from 300k with no late
re-randomisation, so this is not an exploration restart; the actor weight norm grows linearly
with no plateau and policy churn never falls, so the optimizer simply never converges.

### Control quality (`ckpt_500000`, 1000 episodes; dh20 column re-measured from its CSV)

| quantity | ckpt_500000 | ckpt_700000 | model.zip | dh20 ckpt_700000 |
|---|---:|---:|---:|---:|
| action sign flips per consecutive decision | 0.421 | 0.481 | 0.446 | 0.405 |
| mean \|Δheading\| per step | 4.78° | 5.68° | 5.03° | 4.75° |
| mean \|action\| | 0.244 | 0.290 | 0.257 | 0.242 |
| action saturation (\|a\|>0.95) | 2.4% | 3.1% | 3.0% | 2.5% |
| saturation while inside a restricted area | 17.4% | 25.2% | 15.5% | — |
| steps that increase distance to goal | 6.9% | 7.0% | 6.8% | 6.9% |

Control statistics are within noise of dh20's on every row — the two policies fly with the
same character; only their distance from obstacles differs.

## Recommendations

**Refuted by this run (stop doing):**

1. **Stop adding a binary passability bit and expecting a route.** `path_to_goal_clear` is
   demonstrably read (|Δa| 0.61 from one bit vs 0.19 from a 10° bearing change) and
   demonstrably useless for the thing it was added for (blocked-line excess 25.40 → 28.14 pp
   mean, 14.28 → 14.61 pp median). The bit tells the policy *that* it is blocked, never
   *which way around*. If the routing defect is to be attacked through the observation, it
   needs a direction: the bearing to the first vertex of the shortest obstacle-free path, or
   the two tangent bearings of the blocking blob. That is a planner output, which is a
   different design, not a weight change.
2. **Stop reshaping `clearance_cost` without integrating it over real trajectories first.**
   The config's pointwise argument ("cheaper beyond 4 km") was correct and irrelevant: on
   identical paths the new profile costs 4.62× more overall and ranks episodes identically
   (ρ=0.9995). The next clearance change should be validated by replaying an existing
   1000-episode trajectory set through the candidate profile — two minutes of work from the
   checked-in CSVs — before a 3-hour training run.
3. **Stop raising `w_path_blocked`-style timeout pressure to fix the wandering minimum.** The
   term deepened a drifting timeout from −2.22 to −47.17, a 20× increase, and the class moved
   from 2.6% to 2.7%. This is the third reward multiple in three runs that failed to move this
   class (dh20's `w_reach` 10→50 shrank it; nothing has changed its character).

**Keep:**

4. **Keep `clearance_band_km=5.0`.** Independently re-measured at 25.1% sector coverage and
   −0.32 reward per clean episode. Still a local gradient.
5. **Keep the disjoint selection protocol.** It cost one extra 200-episode sweep and it
   immediately paid: the seed-43 ranking put 500k first with 97.0% goal, and seed 42 says
   94.2% — a 2.8 pp optimism that the dh20 protocol would have reported as a real gain.
6. **Keep reporting hold-course.** It still wins goal rate (100.0% vs 94.2%) and flight time
   (852 s vs 1224 s). The submission argument remains clean-flight share, **74.4% vs 43.7%**,
   plus an 80% cut in restricted-area time — but note it is **2.6 pp weaker than dh20's**, so
   this run is not the one to submit.

**Proposals (not tested here), in order:**

7. **Submit `sac_nav_dh20`'s `ckpt_700000`, not this run.** It is ahead or tied on goal rate
   (94.9 vs 94.2), clean share (77.0 vs 74.4), restricted-area time (24.20 vs 26.43) and
   sector time (6.49 vs 21.51), and behind on nothing. This run's only advantage is a 1.9 pp
   smaller clear-line detour excess, which is not scored.
8. **Cap the next run at 200k steps and spend the saved compute on seeds.** Convergence is at
   97k–141k; 500k–1M is measurably negative on return (−1.82/100k, p=0.037) and on
   restricted-area time (+2.07 s/100k, p=0.029); held-out |TD| rises monotonically from 300k
   (ρ=0.976). Three 250k-step seeds would resolve far more than one 1M-step run, and the
   checkpoint-to-checkpoint differences this report could not separate are exactly the noise
   that extra seeds would quantify.
9. **Attack the 18–21% violating-goal class at the action, not the reward.** Three reward
   designs have now left the entry margin at 0.38–0.42 km with 100% of entries inside 1.5 km.
   At `action_frequency=10` the aircraft closes 1.5 km per decision, so an entry is decided
   one step before it is observable at any useful margin. `action_frequency=5` (0.75 km per
   decision) is the untested change that addresses the mechanism rather than the incentive; it
   was dh20's recommendation 4(c) and is still untried.
10. **Add a held-out-batch critic probe to the training loop.** The single most informative
    number in this report — |TD| rising 2.75 → 5.01 out of sample while the in-sample buffer
    says it falls — costs one fresh 4k-transition rollout per checkpoint and would have
    stopped this run at 300k.

## Still open

- **Whether the two changes interfere.** This run varies `w_clearance`/`clearance_exponent`
  and `w_path_blocked`/`path_to_goal_clear` together, as dh20 varied two things together. The
  wider berth (linear-equivalent clean cost 0.91 → 0.57) is cleanly attributable to the 4.6×
  clearance strengthening. The clear-line detour improvement is **not** attributable: a wider
  berth should *increase* open-field detour, not decrease it, so something in the clear-path
  signal is probably responsible — but I cannot separate them without ablations.
- **Why a bit the policy weights this heavily changes nothing useful.** |Δa| = 0.61 from one
  binary flip, with a near-zero mean signed effect and a sign change on 39% of states. I did
  not establish whether the two modes are both competent-but-different or whether one of them
  is simply a learned "turn harder" reflex. A mode-conditioned trace study would settle it.
- **Whether sector recovery genuinely improved.** 55/55 and 74/75 returns here against dh20's
  reported 0/43. My first implementation of that statistic had an end-of-episode counting bug
  which I found and fixed; dh20's came from its own throwaway harness and I cannot audit it.
  The scored sector metrics are *worse* here, so this may be a measurement difference rather
  than a behavioural one.
- **Whether `w_path_blocked` is net-negative.** It is a −8.01 per-episode tax that bought a
  5 pp reduction in blocked decisions and no metric improvement. Setting it to 0.0 while
  keeping the observation key is a one-line ablation I did not run.
- **What the two geometrically impossible scenarios cost.** Episode indices 269 and 391 have
  no obstacle-free path (goal enclosed by an obstacle blob). They cap clean goals at 99.8%,
  and I excluded them from every floor statistic, but I did not check what the policy does in
  them.
- **Multi-agent transfer.** Not exercised.

## Provenance

**Logs.** `logs/sac_nav_clearpath/training.csv` — 7,844 episodes, one continuous segment,
timesteps 300→999,948, monotone, no episode-counter restarts. `logs/sac_nav_clearpath/train_stdout.log`
(1.1 MB) read for the final SB3 dump only. No `artifacts/logs/sac_nav_clearpath/` exists
(checked). All dh20 *progression* comparisons in this report are either cited from
`experiments/reports/sac_nav_dh20.md` (flagged inline) or recomputed by me from
`experiments/reports/data/sac_nav_dh20/*.csv`; dh20's checkpoints were **not** re-run, because
the 12→13 observation-key change makes them unloadable against this config.

**Checkpoints.** `artifacts/sac_nav_clearpath/checkpoints/` — 10 files, `ckpt_100000` …
`ckpt_1000000`, plus `model.zip`. All 10 plus `model.zip` swept at **200 episodes on seed 43**
(11 processes, 5-way parallel). `ckpt_200000`, `ckpt_400000`, `ckpt_500000`, `ckpt_700000` and
`model.zip` re-run at **1000 episodes on seed 42**. `ckpt_1000000` was not re-run at 1000
episodes because it is `model.zip` one gradient step earlier (verified by actor weight sum and
by agreeing to 0.0 pp at 200 episodes).

**Selection vs reporting are disjoint.** The checkpoint ranking used **seed 43 only**
(`sweep43_*.csv`); the headline table and every outcome, floor, reward and trace figure used
the official **seed 42 first-1000** (`eval_*_1000ep.csv`). The selection rule — rank by goal
rate, tie-break on clean-goal share — was fixed and applied before any seed-42 model rollout
was started. `ckpt_200000` is the highest-scoring checkpoint *on seed 42* but is not the
shipped pick, because selecting on the reporting set is the bias this protocol exists to
remove.

**Protocol.** One BlueSky process per model (the singleton constraint), `deterministic=True`,
`SDL_VIDEODRIVER=dummy`, `render_mode=None`, seed set on the first reset only, on the
unmodified `core/scenario.py` generator through `NavHeadingEnv` built from
`artifacts/sac_nav_clearpath/config.json`. No env, MDP, trainer or config source was modified;
all analysis scripts live in a scratchpad outside the repo.

**Baselines.** Hold-course (zero action) at **1000 episodes**, seed 42, same config-built env.
It reproduces the dh20-era hold-course reference **bit for bit** — 100.0% goal, 851.9 s, 0.812
RA events, 129.91 s RA time, 0.00 s sector time, 96.3 s intrusion time, 43.7% clean, −3.73%
detour, with maximum per-episode difference 0.000000 against
`experiments/reports/data/sac_nav_dh20/eval_holdcourse_1000ep.csv` on every scored metric and
on `path_km`. That is the control proving the observation change perturbed neither the
scenario distribution nor the scoring, and it is what licenses comparing the two runs'
clearance profiles on identical paths. Straight-to-goal was **not** re-run: dh20 established
it reproduces hold-course to within noise, because the generator spawns the agent on the goal
bearing.

**Geometric floors.** `experiments/reports/data/geometric_floors_seed42.csv`, 1000 rows, one
per seed-42 evaluation episode, computed in pure shapely/numpy with no BlueSky: the eval
stream was reproduced as `ScenarioGenerator(n_obstacles=5, n_intruders=10)` driven by
`numpy.random.default_rng(42)` in sequence, projected into the flat NM frame around
`scenario.center`, and a visibility graph built over the **union** of the five obstacles
(they merge into 2+ blobs on ~30% of scenarios) with the sector as a containment constraint.
`floor = (L_cap/d_nm − 1) × 100` where `L_cap` is the optimal path length less the 5 km capture
radius. Validation: straight line blocked on **56.6%** of scenarios (gate 56.6%), clear-line
floor **−4.00%** (gate −4.01%), mean trip **134.6 km**, ideal straight-line flight time
**864 s** (gate ~850 s). The visibility-graph lengths were checked against an independent
8-connected grid Dijkstra on a 5-scenario sample: the grid is 2.5–8.6% *longer* in every case,
inside the known ≈7.6% direction-quantisation bias of 8-connectivity, and never shorter.
**Two rows (episode indices 269 and 391) have non-finite `floor_pct`** — no obstacle-free path
exists — and are excluded from every floor mean, median and percentile in this report. The
end-to-end calibration check is hold-course: **+0.07 pp** excess over its own clear-line floor,
mean and median, so the policy detour and the floor are on the same scale to within 0.07 pp.

**Recomputed offline.** SAC losses were never logged (no `tensorboard_log`, no `Monitor`);
the stdout dump carries only the last few `actor_loss`/`critic_loss` values. Critic error,
mean Q, twin spread, entropy coefficient, actor weight norm and policy churn were all
recomputed by me from the zips. Critically, the critic numbers use **held-out fresh rollouts,
not `model_replay_buffer.pkl`** — two 4,096-transition batches collected after training
(seed 101), one from `model.zip` acting stochastically and one from uniform-random actions.
The saved buffer (100 MB, full, holding only steps ~900k–1M) was deliberately not used,
because it is in-sample for the final checkpoint and that is what inverted the previous
report's conclusion. The policy batch is still mildly favourable to late checkpoints (it was
generated by `model.zip`), which is why the uniform-random batch is reported alongside; both
show the same monotone rise.

**Traces.** Per-step traces (position, heading, action, reward, distance-to-goal, clearance
cost, `path_to_goal_clear`, observed obstacle signed distance, `obstacle_inside`,
`inside_sector`, drift angle, and the running restricted/sector metrics and event counters)
for the **first 400 seed-42 episodes** of `ckpt_500000` and of `model.zip` — 49,775 and 49,804
decisions, containing 114 and 109 restricted-area entries, 55 and 75 sector exits, and 21 and
24 timeouts. Trace-derived numbers therefore describe those two models at that episode subset;
every per-episode aggregate in the tables comes from the full 1000-episode CSVs, and the two
agree wherever both exist.

**A bug in my own harness, found and corrected.** The first version of the rollout script
seeded one accumulator list with the start-of-episode goal distance by a tuple-unpacking
mistake. This made `progress_sum` understate by one decision step (a constant −0.0762 in the
reward reconstruction, which is how I found it) and put a spurious leading element in the
`path_to_goal_clear` series, corrupting `blocked_frac`'s denominator and making the
`clear_at_start` / `first_clear_step` columns meaningless. The script was fixed and verified
on a fresh 25-episode run (reward reconstruction then matches to **3e-14 in 100%** of
episodes). The already-completed CSVs were post-corrected exactly — `progress_sum =
start_goal_km − final_goal_km` and `blocked_frac = blocked_steps / n_steps`, both provably
identical to what the fixed script emits — and the two unrecoverable columns were **dropped**
from the published CSVs. `blocked_steps`, `longest_blocked_run` and `n_blocked_runs` were
unaffected (the spurious element never equals 0.0, so it was always counted as "clear"). The
"starts blocked" split in this report therefore comes from `line_blocked` in
`geometric_floors_seed42.csv`, which is the same geometry computed independently. One residual
caveat: `second_half_goal_delta` in the published CSVs is computed at a midpoint index shifted
by one decision (≈1.5 km); the second-half figures quoted in the text are taken from the
traces, not that column.

**Reward decomposition.** Reconstructed from logged metrics × the recorded `w_*` weights, with
`clearance_cost`, per-step progress and `path_to_goal_clear` instrumented directly during the
rollouts rather than inferred from a residual. Matches `total_reward` to <0.01 in 99.9% of
each checkpoint's 1000 episodes (mean |residual| 0.0050); every exception differs by ≈5.2, a
restricted-area event registering on the terminal step.

**Linear-equivalent clearance.** The 0.50–0.57 figures compared against dh20's 0.91 are
recomputed from the traces as `Σ max(0, 1 − d/5)` over the **nearest** obstacle only, whereas
`clearance_cost` sums over all five. Validation: the nearest-only *quadratic* sum correlates
0.987–0.991 with the logged five-obstacle `clearance_sum` and is 6% lower in the mean, so the
comparison is accurate to within a few percent, not exact.

**Per-episode CSVs.** Every rollout behind this report is checked in under
`experiments/reports/data/sac_nav_clearpath/`: `eval_ckpt200000_1000ep.csv`,
`eval_ckpt400000_1000ep.csv`, `eval_ckpt500000_1000ep.csv`, `eval_ckpt700000_1000ep.csv`,
`eval_model_1000ep.csv`, `eval_holdcourse_1000ep.csv` (1000 episodes, seed 42 each) and
`sweep43_ckpt_*.csv` + `sweep43_model.csv` (11 files, 200 episodes, seed 43 each). The column
directory is covered by `.gitignore:10` (`experiments/reports/data/`), the same as dh20's, so the
files live on disk at those paths rather than in the commit. The column schema is a **strict superset** of
`experiments/reports/data/sac_nav_dh20/eval_ckpt700000_1000ep.csv` — every dh20 column present
with the same name and meaning, plus `blocked_steps`, `blocked_frac`, `path_blocked_sum`,
`longest_blocked_run`, `n_blocked_runs`, `min_clearance_km`, `mean_clearance_km`,
`steps_within_1km`, `steps_within_2km` — so the two runs join on `episode_index` directly.

**Caveats on specific numbers.** All 200-episode sweep figures carry roughly ±3 pp of
goal-rate noise and the sweep's restricted-area column swings 15.3–51.9 s; the ship decision
rests on the sweep's ranking only, and the 1000-episode table shows that ranking does not
survive. Restricted-area time has a very heavy tail (std 89–155 against means of 24–35), so
none of the safety comparisons between checkpoints is decided. The excess-over-floor
distribution is extremely heavy-tailed (p99 of 126–183 pp against medians of 5.6–7.8 pp);
every detour claim is given as mean *and* median for that reason, and the mean-based
conclusions are the fragile ones. Sector-return rates come from 55 and 75 events in 400 traced
episodes each and are the smallest samples behind any claim here. The dh20 comparison columns
come from its checked-in per-episode CSVs on the identical seed-42 episode stream, which makes
them paired and strong; its trace-level figures (entry margin 0.38 km, incursion median 50 s,
43/0 sector returns) are **cited from its report** and were produced by a different harness,
so they are matched by description, not by shared code.
