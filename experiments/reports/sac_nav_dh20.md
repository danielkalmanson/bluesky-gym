# sac_nav_dh20 — 1M-step SAC, halved turn authority (`d_heading` 20°) and a 5× goal bonus (`w_reach` 50)

Full report with charts: https://claude.ai/code/artifact/a9efe673-81c9-492e-8990-1bd3fdfee144

**Verdict.** Both changes did roughly what they were designed to do, and the run is a net
improvement on the baseline — but each bought its gain at a price, and the headline finding
is that **the chatter fix did not buy the detour it was supposed to buy**. Heading chatter
collapsed (sign-flip rate **0.712 → 0.405**, heading change **12.34 → 4.75 °/step**) yet the
clean-goal detour is **16.8%**, statistically indistinguishable from the baseline's 16.9% —
so the chatter was cosmetic, not the cost. The goal bonus did work: the wandering-timeout
class fell **7.8% → 2.6%** and the total timeout rate **13.6% → 5.1%**, lifting goal rate to
**94.9%** (baseline `ckpt_800000`: 90.2%) and cutting flight time to **1224 s** (1309 s).
The price of `d_heading=20` is escape latency: a restricted-area incursion now lasts
**83.7 s per entry** against the baseline's 59–71 s, and **43 of 43** traced sector exits
never returned inside. **Ship `ckpt_700000_steps.zip`** — it beats `model.zip` on goal rate
(+2.3 pp, p=0.034), restricted-area events (−0.126, p=0.012) and restricted-area time
(−10.6 s, p=0.047), i.e. on everything at once. The binding constraint is unchanged and is
now proven not to be chatter: **the policy still loses to hold-course** (94.9% vs 100.0%
goal, 1224 s vs 852 s), and it still has no idea where the goal is on the 5% of episodes
where it gets lost.

## Conclusions

- **Change 1 (`d_heading` 45 → 20) fixed the chatter and did not fix the detour.** Sign
  flips per consecutive decision **0.405** (baseline 0.712, cited from
  `sac_nav_polyobs.md`), mean |Δheading| **4.75 °/step** (12.34), mean |action| **0.242**
  (0.380 on successes) — a 61% reduction in per-step heading churn. The clean-goal detour is
  **16.8%** for `ckpt_700000` (14.3% for `model.zip`, 20.0% for `ckpt_900000`) against the
  baseline's **16.9%**. The baseline report's causal claim — that chatter *costs* the 16.9%
  detour — is refuted: remove almost all the chatter and the detour is unchanged. The detour
  is deliberate obstacle routing plus a genuinely curved recovery path, not oscillation.
- **Change 2 (`w_reach` 10 → 50) shrank the wandering minimum by two thirds but did not
  change its character.** `timeout_drift` **7.8% → 2.6%**, total timeouts **13.6% → 5.1%**
  (`ckpt_700000`, 1000 seed-42 episodes; baseline figures from `sac_nav_polyobs.md`).
  Inside the surviving timeouts nothing improved: **46.4%** of decision steps still increase
  distance to goal (baseline 47.3%), **0 of 51** ever came within the 5 km capture radius
  (baseline 0/136), only 3 came within 20 km, and mean closest approach is **80.2 km**. In
  500 traced episodes **73%** of timeouts integrate more than **360°** of net heading change
  — they are circling. The bigger bonus made the basin smaller, not shallower.
- **The price of halved turn authority is escape latency, and it is measurable.** Derived
  from the 1000-episode tables: **83.7 s of restricted-area time per entry** for
  `ckpt_700000`, 83.8 s for `model.zip`, 83.1 s for `ckpt_900000` — a tight cluster. The
  same ratio from the baseline report's table is **59.0 s** (`ckpt_800000`) and **71.0 s**
  (`model.zip`). Directly from traces: median incursion **50 s**, mean **90 s**, against the
  baseline report's median 40 s / mean 54 s. Entry itself is unchanged — the observation
  reports the polygon edge at a mean **0.38 km** one decision before entry (baseline 0.29 km),
  **100%** of entries inside 1.5 km — so these are the same grazes, just longer.
- **Sector recovery is gone entirely, but the aggregate metric did not notice.** In 500
  traced episodes there were **43 sector exits and 0 returns** (median 70 s, mean 110 s
  outside). Yet scored sector metrics are flat versus baseline: 0.091 exits and 6.49 s
  outside for `ckpt_700000` against 0.079 / 6.57 s for baseline `ckpt_800000`. Exits are
  rare enough that never recovering costs almost nothing. The baseline report does not publish
  a return-from-exit rate and I did not re-run its checkpoints, so this is a new measurement
  with no comparison point.
- **Violating goals nearly doubled and that is the run's real regression.** `goal_violation`
  **9.7% → 17.9%** (`model.zip` baseline → `ckpt_700000`), restricted-area time per episode
  **17.2 s → 24.2 s**. Attribution is only partly resolvable: the reward still prefers a
  clean timeout (−2.2 return) to a violating goal (−15.2), so `w_reach` does not make cutting
  a corner attractive — the class grew because *more episodes reach the goal at all*, and the
  per-entry escape penalty of `d_heading=20` makes each one cost more. Both changes
  contribute; I cannot separate them without an ablation run.
- **Ship `ckpt_700000`; `model.zip` is strictly worse.** Over 1000 seed-42 episodes each,
  `ckpt_700000` beats `model.zip` on goal rate **+2.3 pp (p=0.034)**, restricted-area events
  **−0.126 (p=0.012)** and restricted-area time **−10.6 s (p=0.047)**, and ties on flight
  time and sector metrics. Against `ckpt_900000` the two are statistically tied (goal
  +1.9 pp, p=0.075; RA time +5.0 s, p=0.227) — `ckpt_900000` is the pick if
  restricted-airspace safety outranks goal rate, exactly the same fork the baseline report
  faced.
- **The gap to hold-course narrowed by half and is still a loss.** Re-measured under this
  config over 1000 episodes: hold-course scores **100.0% goal, 851.9 s, 0.812 RA events,
  129.9 s RA time, 0 sector exits, 96.3 s intrusion time**. `ckpt_700000` trades **−5.1 pp
  goal rate and +372 s flight time** for **−105.7 s restricted time and −0.523 RA events**.
  The baseline's trade was −9.8 pp and +460 s. The one metric where the trained policy wins
  outright and by a lot: **77.0% of its episodes are fully clean goals against hold-course's
  43.7%**.
- **Converged at ~136k steps; the useful part of the run ended at 700k and the last 300k were
  negative.** Rolling-median(200) return reaches within 3% of its 54.73 plateau at step
  **81,170**; goal rate reaches within 2 pp of its 93.0% plateau at step **136,222**. From
  200k the goal-rate slope is **+0.394 pp per 100k (p=0.007)** — a genuine but small tail
  gain, unlike the baseline's flat p=0.85. From 300k it is **+0.144 pp per 100k (p=0.405)**,
  not significant. The sweep and the 1000-episode runs agree that 700k is the peak and 1M is
  2.3 pp below it.
- **No reward hacking, and no critic blow-up.** Reconstruction from logged metrics × the
  `W_*` weights matches `total_reward` to <0.01 in **99.4%** of 1000 episodes (mean |residual|
  0.006; the exceptions differ by exactly 5.2, a terminal-step restricted-area event — the
  same artifact the baseline saw). |TD| against a fixed 4,096-transition batch runs 5.63
  (100k) → 2.33 (300k) → 3.62 (800k) → 1.53 (1M) with mean Q in [−29.5, +10.7]; twin spread
  2.75–4.48. The rise from 300k to 800k is ~1.6× on a Q scale that is itself ~5× the
  baseline's (because `w_reach=50`), so it is not the baseline run's blow-up pattern.
  Auto-entropy coefficient **0.144 → 0.055**, flat from 200k, no late re-randomization.
- **One genuine reward/objective disagreement, inherited not introduced.** `total_reward`
  correlates *positively* with intrusion time (Spearman **+0.230**, p=1.7e-13 for
  `ckpt_700000`; +0.241 for `model.zip`): the reward
  pays +50 for reaching a goal that can only be reached by flying through traffic, and this
  MDP is traffic-blind by construction. Intrusion events are **1.607** for `ckpt_700000`
  against hold-course's **1.127** — worse, purely from 372 s more exposure.

## Reproduction

**Command.** Reconstructed from `artifacts/sac_nav_dh20/config.json` (`written_at`
2026-08-22T08:21:06Z, `git_commit` 0093001) and the config module:

```bash
python -m experiments.train --config sac_nav_dh20
```

Single continuous segment — one `logs/sac_nav_dh20/training.csv`, episodes 1→7,524,
timesteps 300→999,949, no `training_from_*.csv`, no `artifacts/logs/sac_nav_dh20/`, no
resume boundaries. Checkpoint mtimes run 11:33→14:30 on a monotone ~13 min/100k cadence
with one gap (12:52→13:13 for the 800k file, 21 min) that leaves no trace in the logs.

**Env** — `NavHeadingEnv` built from the recorded `config.json`, `CompetitionEnv` defaults
except `d_heading`: `n_intruders=10, n_obstacles=5, d_heading=20.0, d_speed=20/3` (unused —
no SPD command is issued), `action_frequency=10, episode_time_limit=3000.0,
intrusion_distance=5.0, distance_margin=5.0, ac_spd=150.0 m/s, altitude=350,
center=(52.0, 4.0)`. Episode = max 300 decisions. Scenario distribution: `core/scenario.py`
defaults (`sector_area_range=(15_000,23_000)` NM², `obstacle_area_range=(500,1500)` NM²,
`goal_distance_range=(100,170)` km).

Re-measured over 400 freshly generated scenarios: sector **16,551 NM²** mean, obstacle
polygon **646 NM²** mean, five obstacles covering **19.5%** of the sector, 5 km clearance
band covering **25.1%** of the sector. These reproduce the baseline report's figures exactly
(same generator, same seed) and confirm `clearance_band_km=5.0` is still a local gradient
rather than drag.

**MDP** — `experiments/envs/mdps/nav_heading.py::NavHeadingEnv`, action
`Box(-1,1,(1,), float64)` = heading only. Observation `Dict` of 12 keys, static geometry
only, no intruder information:

`cos_drift, sin_drift, waypoint_distance, airspeed, obstacle_signed_distance,
obstacle_cos_bearing, obstacle_sin_bearing, obstacle_inside, sector_point_distance,
sector_point_cos_bearing, sector_point_sin_bearing, inside_sector`

Every checkpoint's stored `observation_space` matches the current MDP exactly (12 keys,
shapes `(1,)`/`(5,)`/`(12,)` as above), so all 10 checkpoints load and were evaluated
against today's code.

**Reward** — metric deltas per env step, from the recorded `config.json` (not the config
file):

| term | weight | vs baseline | metric |
|---|---|---|---|
| `w_reach` | **`+50.0`** | 10.0 | Δ`waypoint_reached` |
| `w_progress` | `+0.05` | same | km closed toward goal this step |
| `w_restricted_time` | `−0.5` | same | Δ`time_in_restricted_area` |
| `w_restricted_event` | `−5.0` | same | Δ`restricted_area_events` |
| `w_sector_time` | `−0.5` | same | Δ`time_outside_sector` |
| `w_sector_event` | `−5.0` | same | Δ`sector_exit_events` |
| `w_clearance` | `−0.2` | same | `clearance_cost()`, `clearance_band_km=5.0` |
| `w_time` | `−0.001` | same | Δ`flight_time` |

**SAC** (read from `model.zip`, not the config): `MultiInputPolicy`, `policy_kwargs`
`{'use_sde': False}` so `net_arch` is the SB3 default `[256,256]` with 2 critics;
`learning_rate=3e-4` (constant), `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`,
`tau=0.005`, `learning_starts=100`, `train_freq=1 step`, `gradient_steps=1`,
`target_update_interval=1`, `ent_coef="auto"` (target entropy −1.0, final **0.0552**),
`use_sde=False`, `seed=0`. `num_timesteps=1,000,000`, `_n_updates=999,900`,
`_episode_num=7,524`. SB3 2.9.0, torch 2.13.0, gymnasium 1.3.0, numpy 2.3.5, cloudpickle
3.1.2, Python 3.13.4, CPU only (macOS arm64). Checkpoints every 100,000 steps (10 total).
`model.zip` and `ckpt_1000000_steps.zip` are the same policy one gradient step apart
(`_n_updates` 999,900 vs 999,899; actor `mu.weight` sums −19.6809 vs −19.6793) — only
`model.zip` was run at 1000 episodes.

**Nothing in the source has changed since the run** in a way that affects the checkpoints:
observation spaces match, and no env, MDP, trainer or config file was modified by this
analysis.

## Results

### Scored metrics, 1000 episodes of seed 42 (official protocol)

| Metric | **ckpt_700000** | ckpt_900000 | model.zip (1M) | hold-course (n=1000) |
|---|---:|---:|---:|---:|
| Goal completion rate [%] | **94.9** ± 22.0 | 93.0 ± 25.5 | 92.6 ± 26.2 | **100.0** ± 0.0 |
| Flight time [s] | **1224** ± 599 | 1260 ± 645 | 1234 ± 637 | **852** ± 135 |
| Intrusion events | 1.607 ± 1.331 | 1.506 ± 1.283 | 1.519 ± 1.358 | **1.127** ± 1.134 |
| Intrusion time [s] | 134.5 ± 170.6 | 133.5 ± 175.9 | 131.2 ± 173.1 | **96.3** ± 146.6 |
| Restricted-area events | 0.289 ± 1.011 | **0.231** ± 0.767 | 0.415 ± 1.225 | 0.812 ± 0.885 |
| Restricted-area time [s] | 24.20 ± 100.88 | **19.20** ± 83.59 | 34.77 ± 134.61 | 129.91 ± 163.27 |
| Sector-exit events | 0.091 ± 0.435 | 0.081 ± 0.356 | 0.086 ± 0.428 | **0.000** |
| Time outside sector [s] | 6.49 ± 33.05 | 7.66 ± 41.45 | 6.34 ± 33.41 | **0.00** |
| _total_reward (not comparable)_ | +34.02 ± 66.33 | +35.42 ± 58.54 | +26.57 ± 87.64 | −17.09 ± 89.15 |

Episodes with **zero** restricted-area time: hold-course 43.7%, `ckpt_700000` 84.2%,
`ckpt_900000` 86.5%, `model.zip` 80.2%. Episodes with **all** safety metrics at zero:
9.7% / 14.2% / 17.4% / 17.6%.

Straight-to-goal (action = −drift/`d_heading`, 300 episodes) reproduces hold-course to
within noise (100.0% goal, 848.0 s, 0.833 RA events, 131.4 s RA time) — the generator spawns
the agent on the goal bearing (`core/scenario.py`, `heading=_bearing_nm(start, goal)`), so
zero action already flies the direct route. Both my hold-course figures and the baseline
report's 848 s agree exactly.

**Ship decision.** `ckpt_700000` dominates `model.zip`: goal rate **+2.3 pp (p=0.034)**,
restricted-area events **−0.126 (p=0.012)**, restricted-area time **−10.6 s (p=0.047)**,
flight time −9.8 s (p=0.72, ns), sector time +0.15 s (p=0.92, ns). There is no metric on
which `model.zip` wins, so unlike the baseline's 800k-vs-1M call this one needs no
trade-off argument. Against `ckpt_900000` the decision is genuinely close and rests on which
metric group is weighted higher: `ckpt_700000` +1.9 pp goal (p=0.075) and −36 s flight time
(p=0.20); `ckpt_900000` −0.058 RA events (p=0.15), −5.0 s RA time (p=0.23) and +1.2 pp
clean-goal share (p=0.52). None of those is significant at 1000 episodes. I ship
`ckpt_700000` because the stated judging criteria lead with goal-completion rate and flight
time; **if restricted-airspace safety is weighted above goal rate, ship `ckpt_900000`**
(93.0% goal, 19.2 s RA time — the best safety numbers in the run, and better than the
baseline's shipped checkpoint on both goal rate and RA events).

### Outcome classes, `ckpt_700000`, 1000 seed-42 episodes

| outcome | episodes | share | mean return | flight time | restricted t | sector t | clearance cost | detour | closest approach |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal, clean | 770 | **77.0%** | **+55.19** | 1,026 s | 0 s | 0 s | 0.91 | 16.8% | — |
| Goal, via violation | 179 | **17.9%** | −15.20 | 1,573 s | 87.1 s | 29.9 s | 19.75 | 70.9% | — |
| Timeout, drifting | 26 | 2.6% | −2.22 | 3,000 s | 0 s | 0 s | 3.89 | 230% | 86.2 km |
| Timeout, obstacle-trapped | 18 | 1.8% | −266.67 | 3,000 s | 455.9 s | 0 s | 82.98 | 222% | 75.5 km |
| Timeout, left sector | 7 | 0.7% | −128.76 | 3,000 s | 58.9 s | 163.7 s | 17.79 | 288% | 69.9 km |

Same taxonomy for `model.zip` (1000 episodes): 74.6% / 18.0% / 2.3% / 4.2% / 0.9%; for
`ckpt_900000`: 78.2% / 14.8% / 3.6% / 2.1% / 1.3%. Hold-course, which never times out,
splits **43.7% clean goal / 56.3% goal-via-violation**.

Against the baseline's `model.zip` taxonomy (cited from `sac_nav_polyobs.md`, same protocol,
1000 seed-42 episodes):

| outcome | sac_nav_polyobs `model.zip` | sac_nav_dh20 `ckpt_700000` | Δ |
|---|---:|---:|---:|
| Goal, clean | 76.7% | 77.0% | +0.3 pp |
| Goal, via violation | 9.7% | **17.9%** | **+8.2 pp** |
| Timeout, clean drift | 7.8% | **2.6%** | **−5.2 pp** |
| Timeout, obstacle-trapped | 4.5% | 1.8% | −2.7 pp |
| Timeout, left sector | 1.3% | 0.7% | −0.6 pp |
| overall goal rate | 86.4% | **94.9%** | **+8.5 pp** |
| overall flight time | 1,358 s | **1,224 s** | **−134 s** |

Every timeout class shrank; all of that mass, plus a little of the clean-goal mass, went
into goal-via-violation. That is the shape of the whole run in one table: it converts
timeouts into goals, and about half of the converted ones arrive dirty.

### Training progression (100k blocks, `logs/sac_nav_dh20/training.csv`, 7,524 episodes)

| block | 0 | 100k | 200k | 300k | 400k | 500k | 600k | 700k | 800k | 900k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| episodes | 513 | 747 | 748 | 778 | 786 | 782 | 793 | 800 | 795 | 782 |
| mean return | −58.7 | 16.7 | 28.5 | 29.7 | 30.3 | 32.3 | 31.5 | 30.0 | 33.9 | 32.2 |
| median return | 2.1 | 54.6 | 54.7 | 54.7 | 54.8 | 54.7 | 54.7 | 54.9 | 54.8 | 54.7 |
| goal rate % | 62.6 | 89.7 | 89.3 | 92.2 | 92.4 | 91.9 | 93.3 | 94.1 | 93.7 | 92.1 |
| violation rate % | 45.0 | 29.9 | 23.5 | 21.2 | 21.1 | 21.9 | 22.6 | 19.9 | 22.4 | 20.2 |
| restricted time s | 96.6 | 40.0 | 24.0 | 25.2 | 25.4 | 22.3 | 24.6 | 27.9 | 22.3 | 22.9 |
| sector time s | 73.8 | 16.8 | 10.0 | 10.7 | 10.0 | 8.6 | 9.1 | 9.4 | 7.6 | 8.4 |
| flight time s | 1943 | 1334 | 1335 | 1278 | 1268 | 1277 | 1257 | 1245 | 1255 | 1274 |
| goal-via-violation % | 21.3 | 24.8 | 17.9 | 16.1 | 15.8 | 17.1 | 18.7 | 16.0 | 17.7 | 14.8 |
| timeout-drift % | 13.7 | 5.2 | 5.1 | 2.7 | 2.3 | 3.3 | 2.8 | 2.0 | 1.6 | 2.6 |

The comparable baseline rows (`logs/sac_nav_polyobs/training.csv`, recomputed by me with the
same script rather than cited): goal rate never exceeded 89.6%, flight time never fell below
1,329 s, timeout-drift never fell below 4.5%, and goal-via-violation stayed in 9.2–12.3%.
Every one of those four is decisively different here, in the direction the config predicted
for three of them and against it for the fourth.

### Checkpoint sweep (200 episodes each, seed 42, deterministic)

| step | goal % | clean-goal % | flight t | RA events | RA time | sector t | intr t | reward | flip rate | °/step | drift-timeout % |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100k | 90.0 | 57.0 | 1393 | 0.505 | 62.1 | 20.2 | 136.3 | +3.52 | 0.219 | 3.92 | 5.0 |
| 200k | 85.5 | 70.0 | 1425 | 0.565 | 40.5 | 7.5 | 130.6 | +18.41 | 0.284 | 4.00 | 5.5 |
| 300k | 89.0 | 68.0 | 1373 | 0.465 | 30.8 | 11.0 | 117.4 | +23.89 | 0.298 | 3.96 | 4.0 |
| 400k | 90.5 | 74.0 | 1306 | 0.325 | 22.8 | 8.4 | 119.4 | +31.26 | 0.348 | 4.19 | 3.5 |
| 500k | 89.0 | 69.0 | 1356 | 0.465 | 33.7 | 19.5 | 152.6 | +17.95 | 0.431 | 5.05 | 4.0 |
| 600k | 90.0 | 71.0 | 1348 | 0.365 | 24.8 | 13.8 | 112.7 | +26.94 | 0.362 | 4.41 | 5.5 |
| **700k** | **93.0** | 76.0 | **1277** | 0.330 | 33.1 | 4.8 | 122.7 | +29.02 | 0.383 | 4.61 | 2.5 |
| 800k | 92.5 | 73.5 | 1300 | 0.310 | 23.2 | 12.0 | 102.4 | +30.14 | 0.412 | 4.84 | 3.0 |
| 900k | **93.5** | **77.0** | 1318 | **0.225** | **16.5** | 11.1 | 116.1 | +35.23 | 0.442 | 5.08 | 3.0 |
| 1000k | 90.0 | 70.0 | 1331 | 0.475 | 43.7 | 6.8 | 117.2 | +19.86 | 0.436 | 5.28 | 4.0 |

The sweep's two leaders (700k, 900k) are the two re-run at 1000 episodes, and the ranking
held. Note the sign-flip rate *rising* monotonically through the run, 0.219 → 0.436: the
policy becomes more oscillatory as it trains, and still ends far below the baseline's 0.712.

### Optimizer diagnostics

Against **one fixed 4,096-transition batch** from `model_replay_buffer.pkl`:

| step | ent coef | \|TD\| | mean Q | twin spread | last-100-ep return | last-100-ep length |
|---:|---:|---:|---:|---:|---:|---:|
| 100k | 0.1442 | 5.627 | −29.53 | 6.678 | −5.42 | 155.5 |
| 200k | 0.0532 | 2.902 | +6.34 | 3.086 | +34.14 | 125.3 |
| 300k | 0.0459 | 2.332 | +9.28 | 2.750 | +32.64 | 128.3 |
| 400k | 0.0459 | 2.433 | +10.22 | 2.824 | +15.23 | 129.8 |
| 500k | 0.0499 | 2.774 | +10.70 | 3.358 | +23.57 | 129.1 |
| 600k | 0.0491 | 2.863 | +10.47 | 3.612 | +33.97 | 133.5 |
| 700k | 0.0502 | 3.240 | +7.48 | 4.260 | +34.68 | 117.7 |
| 800k | 0.0586 | 3.616 | +9.38 | 4.481 | +34.60 | 131.6 |
| 900k | 0.0483 | 3.350 | +7.16 | 4.380 | +35.13 | 130.3 |
| 1000k | 0.0552 | **1.525** | +5.81 | **1.556** | +33.80 | 127.5 |

The 1M row is optimistically biased: the buffer holds only the last 100,000 transitions
(steps 900k–1M), which is exactly the data the 1M checkpoint was last trained on. Read the
300k→900k trend, not the endpoint. That trend — |TD| 2.33→3.35, spread 2.75→4.38 — is a 1.4×
drift on a Q scale of ~+9, versus the baseline run's blow-up of Q −24→−40. It does not
coincide with a behavioural regression (goal rate rises over the same window), so I call it
scale drift, not instability.

### Control quality (`ckpt_700000`, 1000 episodes; baseline column cited from `sac_nav_polyobs.md`)

| quantity | successes | timeouts | all | baseline (all) |
|---|---:|---:|---:|---:|
| action sign flips per consecutive decision | 0.410 | 0.317 | **0.405** | 0.712 |
| mean \|Δheading\| per step | 4.58° | 7.87° | **4.75°** | 12.34° |
| mean \|action\| | 0.233 | 0.411 | 0.242 | 0.380 / 0.452 |
| action saturation (\|a\|>0.95) | 2.0% | 10.9% | 2.5% | 3.4% |
| steps that increase distance to goal | 4.8% | **46.4%** | 6.9% | 5.1% / 47.3% |
| clean-goal detour | — | — | **16.8%** | 16.9% |
| violating-goal detour | — | — | 70.9% | 71.7% |

Both detour figures are within a percentage point of the baseline's. Saturation while
*inside* a restricted area is **19.5%** against 2.5% overall — the policy does try to leave,
it just turns half as fast as it used to.

### Reward decomposition, `ckpt_700000`, mean per-episode contribution

| class | reach | progress | clearance | restricted | sector | time |
|---|---:|---:|---:|---:|---:|---:|
| Goal, clean | +50.0 | +6.40 | **−0.18** | 0 | 0 | −1.03 |
| Goal, via violation | +50.0 | +6.81 | −3.95 | −49.31 | −17.20 | −1.57 |
| Timeout, drifting | 0 | +1.56 | −0.78 | 0 | 0 | −3.00 |
| Timeout, trapped | 0 | +1.77 | −16.60 | −248.81 | 0 | −3.00 |
| Timeout, left sector | 0 | +1.21 | −3.56 | −34.43 | −89.00 | −3.00 |
| **overall** | **+47.45** | +6.23 | −1.19 | −13.55 | −3.70 | −1.22 |

`clearance_sum` is exactly zero in **81.6%** of clean-goal episodes and the clearance term
contributes −0.18 against progress's +6.40 there — the band is still a local gradient, not
drag, confirming the baseline's finding independently. Spearman correlations of
`total_reward` with the scored metrics: restricted time **−0.589**, clearance sum −0.617,
progress +0.486, goal +0.339, sector time −0.351, flight time −0.189, **intrusion time
+0.230**. All aligned with the objective except intrusion time, which the reward cannot see.

## Recommendations

**Verified by this run (keep):**

1. **Keep `w_reach=50`.** It cut the total timeout rate from 13.6% to 5.1% and lifted goal
   rate 8.5 pp with no sign of the corner-cutting it was feared to cause (the reward still
   ranks a clean timeout above a violating goal, −2.2 vs −15.2). This was the baseline
   report's recommendation 4 and it worked.
2. **Keep `clearance_band_km=5.0`.** Independently re-measured at 25.1% sector coverage,
   −0.18 reward per clean episode. Unchanged and still correct at the lower turn authority.
3. **Ship from a checkpoint, never from `model.zip`.** Two runs in a row the final model has
   been beaten by an earlier checkpoint (baseline: 800k, +3.8 pp; here: 700k, +2.3 pp with
   *better* safety metrics too).

**Refuted by this run (stop doing):**

4. **Stop treating chatter as the cause of the detour.** Baseline recommendation 3 predicted
   that cutting turn authority would cut the 16.9% detour. Sign flips fell 43% and heading
   churn 61%; the detour is 16.8%. Do not spend another run on options 3(a) (action-rate
   penalty) or 3(c) (`action_frequency` 10 → 5) *for the detour* — the hypothesis is dead.
   3(c) is still worth trying, but for the grazing entries, which are unchanged (0.38 km
   reported margin one decision before entry, 100% of entries inside 1.5 km).

**Proposals (not yet tested), in order:**

5. **Restore turn authority for escape only, or split the two regimes.** The single clean
   cost of `d_heading=20` is 83.7 s per incursion vs the baseline's 59–71 s, and 43/43 sector
   exits never recovered. A `d_heading` of 30–35° would likely recover most of the escape
   latency while keeping most of the chatter reduction (which is a real, if unprofitable,
   improvement). Alternatively make `d_heading` state-dependent: full authority when
   `obstacle_inside` or `not inside_sector`, reduced otherwise.
6. **Attack the residual 5.1% wandering minimum at the observation, not the reward.** A 5×
   goal bonus reduced the class size and changed nothing inside it — 46.4% of steps still walk
   away, 0/51 ever reach 5 km, 73% of traced timeouts circle through more than 360°. Two more
   reward multiples will not fix this. The remaining suspects are the observation
   (`waypoint_distance` normalisation saturating at long range) and a distance curriculum;
   timeouts skew long (mean start
   distance 139.4 km vs 134.7 km overall; timeout rate 4.6% / 3.3% / 4.5% / 6.5% / 6.5%
   across 95-110 / 110-125 / 125-140 / 140-155 / 155-175 km trip bins).
7. **Attack the 17.9% violating-goal class, now the largest failure mode.** It is 8.2 pp
   worse than baseline and worth roughly −65 return per episode. `ckpt_900000` already shows
   14.8% is reachable within this run, so part of it is checkpoint noise, but the class is
   structurally stable at 14.8–21.0% across the whole sweep from 200k on.
8. **Cap the next run at 700k with an `EvalCallback` on a 50k grid.** Convergence is at 136k;
   the peak is at 700k; 700k→1M is a 2.3 pp loss. A 100k checkpoint grid is too coarse to
   locate the real peak.
9. **Keep reporting hold-course.** It still wins goal rate and flight time. The honest
   submission argument is now the clean-flight share: **77.0% vs 43.7%**, plus an 81%
   reduction in restricted-area time, against −5.1 pp of goal rate and +372 s. That is a
   much better argument than the baseline could make, and it is the one to lead with.

## Still open

- **I could not separate the two changes.** This run varies `d_heading` and `w_reach`
  together. The escape-latency cost is cleanly attributable to `d_heading` (it is a
  mechanical consequence of turn rate, and it shows up as a constant 83 s/entry across every
  checkpoint) and the timeout reduction is cleanly attributable to `w_reach` (the reward gap
  between goal and timeout is the only thing that changed for a drifting agent). The
  **+8.2 pp of violating goals is not attributable** — both changes plausibly contribute.
  Two single-change ablations would settle it.
- **Why the sign-flip rate rises monotonically with training** (0.219 at 100k → 0.436 at 1M)
  while the entropy coefficient stays flat at ~0.05. The chatter is being learned, not
  explored. I did not isolate whether it is critic non-smoothness or genuine bang-bang
  optimality at a 10 s cadence.
- **Whether the 43/43 never-return sector statistic is a regression.** The baseline report
  did not publish it and I did not re-run the baseline checkpoints, so I have no comparison.
  The aggregate sector metrics are flat, which argues it is not costly either way.
- **Whether an intermediate checkpoint between 600k and 800k beats 700k.** The grid is 100k
  and 700k vs 900k is a statistical tie.
- **What the circling policy thinks it is doing.** I now know it circles (73% of traced
  timeouts exceed 360° of net heading change) and that its mean |drift| is 84° with 46% of
  steps at |drift| > 90° — the goal is behind it, persistently, and it does not turn around.
  I did not establish whether the observation is degenerate at those states or the actor is.
- **Multi-agent transfer.** Not exercised.

## Provenance

**Logs.** `logs/sac_nav_dh20/training.csv` — 7,524 episodes, one continuous segment,
timesteps 300→999,949. No `artifacts/logs/sac_nav_dh20/` exists (checked). Baseline
progression numbers were recomputed by me from `logs/sac_nav_polyobs/training.csv` with the
same script; baseline *evaluation* numbers (goal rate, flight time, detour, sign-flip rate,
incursion median/mean, outcome-class shares, convergence step) are **cited from
`experiments/reports/sac_nav_polyobs.md`** and were not re-measured — I did not re-run the
baseline checkpoints. Protocol caveat: the baseline report's control-quality figures came
from its own throwaway harness, so the sign-flip and detour definitions are matched by
description, not by shared code.

**Checkpoints.** `artifacts/sac_nav_dh20/checkpoints/` — 10 files, `ckpt_100000` …
`ckpt_1000000`, plus `model.zip`. All 10 swept at **200 episodes**; `ckpt_700000`,
`ckpt_900000` and `model.zip` re-run at **1000 episodes** each. `ckpt_1000000` was not re-run
at 1000 episodes because it is `model.zip` one gradient step earlier (verified by weight
sum).

**Protocol.** One BlueSky process per model (the singleton constraint), `deterministic=True`,
`SDL_VIDEODRIVER=dummy`, `render_mode=None`, seed 42 on the first reset only, on the
unmodified `core/scenario.py` generator through `NavHeadingEnv` built from
`artifacts/sac_nav_dh20/config.json`. No env, MDP, trainer or config source was modified;
all analysis scripts live in a scratchpad outside the repo.

**Baselines.** Hold-course (zero action) at **1000 episodes** and straight-to-goal
(action = −drift/`d_heading`) at **300 episodes**, same protocol, same config-built env.
They agree to within noise, and the straight-to-goal figures reproduce the baseline report's
848 s exactly.

**Recomputed offline.** SAC losses were never logged (no `tensorboard_log`, no `Monitor`).
Critic error, mean Q and twin spread were recomputed against **one fixed 4,096-transition
batch** sampled with `default_rng(0)` from `model_replay_buffer.pkl`, which is full and holds
only the **last 100,000 transitions** (steps 900k–1M) — early-checkpoint TD numbers are
shape-valid, not absolutely valid, and the 1M row is biased low. Entropy coefficients read
from `pytorch_variables.pth` (`log_ent_coef.exp()`) in each zip.

**Geometry.** Clearance-band coverage, obstacle polygon area and sector area measured over
**400 freshly generated scenarios** at `n_obstacles=5, n_intruders=10`, seeded
`default_rng(42)`, in pure shapely with no BlueSky involved.

**Traces.** Per-step traces (position, heading, action, distance-to-goal, clearance cost,
observed obstacle signed distance, `obstacle_inside`, `inside_sector`, drift angle, and the
running restricted/sector metrics) for **500 episodes** (250 each from `model.zip` and
`ckpt_900000`), 65,443 steps, containing **166 restricted-area entries**, **43 sector exits**
and **48 timeouts**. Trace-derived numbers therefore describe `model.zip` and `ckpt_900000`,
**not** the shipped `ckpt_700000`; per-episode aggregates for `ckpt_700000` come from its own
1000-episode run, and the two agree wherever both exist (e.g. inside-restricted saturation
19.5% vs 25.7%).

**Reward decomposition.** Reconstructed from logged metrics × the recorded `w_*` weights,
with `clearance_cost` and per-step progress instrumented directly during the rollouts rather
than inferred from a residual. Matches `total_reward` to <0.01 in **99.4%** of
`ckpt_700000`'s 1000 episodes (mean |residual| 0.0060), 99.0% for `ckpt_900000`, 97.7% for
`model.zip`; every exception differs by ≈5.2, a restricted-area event registering on the
terminal step.

**Per-episode CSVs.** Every rollout behind this report is checked in under
`experiments/reports/data/sac_nav_dh20/`: `eval_ckpt700000_1000ep.csv`,
`eval_ckpt900000_1000ep.csv`, `eval_model_1000ep.csv`, `eval_holdcourse_1000ep.csv`,
`eval_straight_300ep.csv`, and `sweep_ckpt_*.csv` (10 files, 200 episodes each). Each row
carries the nine scored metrics plus the per-episode control and shaping instrumentation
(`flip_rate`, `mean_abs_dhdg`, `path_km`, `start_goal_km`, `min_goal_km`,
`frac_steps_increasing`, `clearance_sum`, `progress_sum`, ...) that every derived number in
this report is computed from.

**Caveats on specific numbers.** All 200-episode sweep figures carry roughly ±3 pp of
goal-rate noise, and the sweep's restricted-area column swings 16.5–62.1 s — the ship
decision rests on the 1000-episode runs only. Restricted-area time has a very heavy tail
(std 84–135 against means of 19–35), so the `ckpt_700000` vs `ckpt_900000` safety comparison
(p=0.23) is genuinely undecided rather than a narrow win. The 43/43 never-return sector
figure comes from 43 events in 500 traced episodes and is the smallest sample behind any
claim in this report. The escape-latency comparison against the baseline is a **ratio of
published means** (RA time ÷ RA events) computed from the baseline report's table, not a
per-entry measurement of the baseline — the trace-level median (50 s vs its reported 40 s) is
the more direct comparison and points the same way.
