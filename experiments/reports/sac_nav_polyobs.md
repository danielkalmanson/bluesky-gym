# sac_nav_polyobs — 1M-step SAC retrain with the polygon obstacle observation

Full report with charts: https://claude.ai/code/artifact/ef25eef6-d1f9-420d-a062-37191f2ba9a7

**Verdict.** The two fixes prescribed at the end of `sac_nav_1M.md` both worked, and both
are confirmed by direct measurement: goal-through-restricted-area fell **28.6% → 9.7%**
and the clearance term stopped being drag (**−12.24 → −0.14** reward per clean episode).
But the run also revealed that the previous report never measured the trivial baseline —
and **the trained policy loses to "hold course" on two of the three scored metric groups**:
hold-course reaches the goal 100% of the time in 848 s, this policy 86–90% in 1309–1358 s.
It wins only on restricted airspace (17–20 s vs 131 s, an 85% reduction). **Ship
`ckpt_800000_steps.zip`** (+3.8 pp goal rate over `model.zip`, p=0.008). Training was over
at ~130k steps; the remaining 870k bought nothing. The binding constraint is no longer the
observation — it is **control precision**: the policy chatters its heading (sign flips on
71% of consecutive decisions, 12.3°/step) and on 13.6% of episodes loses goal-seeking
entirely and wanders until the clock runs out.

## Conclusions

- **The polygon observation fixed the failure mode it was built for.** Goal-via-violation
  **28.6% → 11.2%** in the training logs (whole run), **9.7%** measured over 1000 seed-42
  episodes with `model.zip`. Restricted-area time per episode **54.2 s → 21.0 s** in the
  last 100k block. The share is stable at 10.3–12.3% from block 1 onward — a new floor, not
  a shrinking one.
- **The residual violations are not aliasing — they are grazes.** Over 500 traced episodes
  containing 144 restricted-area entries, the observation reported the polygon edge at a mean
  **0.29 km** one decision step (10 s = 1.5 km of track) before entry; **99%** of entries were
  already inside 1.5 km, **100%** inside 3.0 km. Incursions are short (median **40 s**, mean
  54 s) and the policy escapes with saturated actions on **21.4%** of inside-steps vs 3.4%
  overall. The obs works; the 10 s / 45° control granularity cannot hold a 0.3 km margin.
- **The clearance term is no longer constant drag.** Band coverage of the sector
  **70.8% → 25.1%** (my own measurement over 400 scenarios, matching the prior report's
  71.5% → 25.4%). Per clean-goal episode the clearance reward is now **−0.14** against
  **+6.40** of progress — progress is 46× larger. In the baseline it was −12.24 against
  +6.77, i.e. clearance was 1.8× progress. `clearance_sum` is exactly **0 in 84.9%** of
  clean-goal episodes.
- **The policy loses to hold-course on goal rate and flight time.** The generator spawns
  the agent pointed exactly at the goal (`core/scenario.py:375`, `heading=_bearing_nm(start,
  goal)`), so zero-action *is* straight-to-goal: **100.0% goal, 848 s, 0 sector exits**. The
  net trade this policy makes is **−9.8 pp goal rate and +460 s flight time** for **−111 s
  restricted time and −0.489 restricted events**. Intrusions get **worse** (+0.476 events,
  +45 s) purely from longer exposure — this MDP is traffic-blind.
- **13.6% of episodes are a wandering local minimum, and it is not a time-budget problem.**
  In timeout episodes **47.3%** of decision steps *increase* distance to goal (vs 5.1% in
  successful ones) — a random walk relative to the goal. **0 of 136** timeouts ever came
  within the 5 km capture radius; only 5 came within 20 km. The 3000 s budget allows a
  **237%** detour at the median 133 km trip; the policy needs 17%. It is losing the goal,
  not running out of clock.
- **Converged at ~130k steps; 870k wasted.** Rolling-median return reaches its plateau
  (+14.8) at step **131,144**; goal rate reaches within 2 pp of plateau at 265k. After 200k
  the return slope is **−0.063 per 100k (p=0.85)** and the violation-rate slope is
  **−0.001 pp per 100k (p=0.99)**.
- **No critic instability this time.** |TD| against a fixed 4,096-transition batch peaks at
  2.90 (100k), settles to 1.06–1.62, ends at **0.73**; twin-critic spread 0.71–1.86; mean Q
  stays in [−4.6, +0.3]; auto-entropy coefficient **0.052 → 0.029** (monotone-ish, no
  re-randomization). The baseline run's blow-up (|TD| 2.37→3.19, spread 4.6→6.4, Q −24→−40,
  ent 0.045→0.077) did not recur. The only wobble is at 900k (|TD| 1.62), which matches a
  one-block eval dip (restricted time 42.2 s) that recovers by 1M.
- **No reward hacking.** Reconstructing the return from logged metrics and the `W_*` weights
  matches `total_reward` exactly in 999 of 1000 episodes (mean |residual| 0.005). Reward
  correlates most with progress (Spearman **+0.691**) and goal (+0.517) and negatively with
  restricted time (−0.533) — all aligned with the objective. Entering a restricted area costs
  ≈ **−32** reward against ≈ **+0.15** of progress saved by a corner cut, so the grazes are
  not deliberate.

## Reproduction

**Command.**

```bash
python -m experiments.train --config sac_nav --name sac_nav_polyobs
```

Single continuous segment — one `logs/sac_nav_polyobs/training.csv`, episodes 1→6,875,
timesteps 300→999,985, no `training_from_*.csv`, no resume boundaries. (The baseline run
was 3 segments; this one is not, which removes that caveat.)

**Env** — `CompetitionEnv` defaults, single-agent: `n_intruders=10, n_obstacles=5,
d_heading=45.0, d_speed=20/3, action_frequency=10, episode_time_limit=3000.0,
intrusion_distance=5.0, distance_margin=5.0, ac_spd=150.0 (m/s), altitude=350,
center=(52.0, 4.0)`. Episode = max 300 decisions. Scenario distribution: `core/scenario.py`
defaults (`sector_area_range=(15_000,23_000)` NM², `obstacle_area_range=(500,1500)` NM²,
`goal_distance_range=(100,170)` km).

Measured over 400 generated scenarios: sector 16,551 NM² mean; obstacle polygon 646 NM²
mean; five obstacles cover ≈19.5% of the sector.

**MDP** — `experiments/envs/mdps/nav_heading.py::NavHeadingEnv`, unchanged since the run
(file mtime Aug 17 00:13, run started 00:23). Action `Box(-1,1,(1,), float64)` = heading
only. Observation `Dict` of 12 keys, static geometry only, no intruder information:

`cos_drift, sin_drift, waypoint_distance, airspeed, obstacle_signed_distance,
obstacle_cos_bearing, obstacle_sin_bearing, obstacle_inside, sector_point_distance,
sector_point_cos_bearing, sector_point_sin_bearing, inside_sector`

The checkpoint's stored `observation_space` matches the current MDP exactly, so every
checkpoint loads and was evaluated against today's code.

**Reward** — metric deltas per env step (unchanged weights; only `CLEARANCE_BAND_KM`
changed, 15.0 → 5.0, and it is now measured from the true polygon edge):

| term | weight | metric |
|---|---|---|
| `W_REACH` | `+10.0` | Δ`waypoint_reached` |
| `W_PROGRESS` | `+0.05` | km closed toward goal this step |
| `W_RESTRICTED_TIME` | `−0.5` | Δ`time_in_restricted_area` |
| `W_RESTRICTED_EVENT` | `−5.0` | Δ`restricted_area_events` |
| `W_SECTOR_TIME` | `−0.5` | Δ`time_outside_sector` |
| `W_SECTOR_EVENT` | `−5.0` | Δ`sector_exit_events` |
| `W_CLEARANCE` | `−0.2` | `clearance_cost()`, `CLEARANCE_BAND_KM=5.0` |
| `W_TIME` | `−0.001` | Δ`flight_time` |

**SAC** (read from `model.zip`, not the config): `MultiInputPolicy`, `net_arch` default
`[256,256]`, 2 critics; `learning_rate=3e-4` (constant), `buffer_size=100_000`,
`batch_size=256`, `gamma=0.99`, `tau=0.005`, `learning_starts=100`, `train_freq=1 step`,
`gradient_steps=1`, `target_update_interval=1`, `ent_coef="auto"` (target entropy −1.0,
final 0.0287), `use_sde=False`, `seed=0`. 1,000,000 steps / 999,900 gradient updates /
6,875 episodes. SB3 2.9.0, torch 2.13.0, gymnasium 1.3.0, numpy 2.3.5, Python 3.13.4, CPU.
Checkpoints every 100,000 steps (10 total).

## Results

### Scored metrics, 1000 episodes of seed 42 (official protocol)

| Metric | **ckpt_800000** | model.zip (1M) | hold-course (n=300) |
|---|---:|---:|---:|
| Goal completion rate [%] | **90.2** ± 29.7 | 86.4 ± 34.3 | **100.0** ± 0.0 |
| Flight time [s] | **1309** ± 700 | 1358 ± 771 | **848** ± 137 |
| Intrusion events | 1.579 ± 1.324 | 1.558 ± 1.360 | **1.103** ± 1.085 |
| Intrusion time [s] | 135.4 ± 183.8 | 130.8 ± 174.4 | **90.0** ± 143.4 |
| Restricted-area events | 0.338 ± 1.210 | **0.242** ± 0.854 | 0.827 ± 0.852 |
| Restricted-area time [s] | 19.94 ± 76.43 | **17.18** ± 80.78 | 131.35 ± 155.48 |
| Sector-exit events | 0.079 ± 0.375 | 0.097 ± 0.558 | **0.000** |
| Time outside sector [s] | 6.57 ± 34.24 | 6.89 ± 46.75 | **0.00** |
| _total_reward (not comparable)_ | −2.70 ± 53.62 | −1.61 ± 58.01 | −57.89 ± 84.77 |

Episodes with **zero** restricted-area time: hold-course 41.0%, ckpt_800000 85.1%,
model.zip 88.1%. Episodes with **all** safety metrics at zero: 8.7% / 15.9% / 19.3%.

**Ship decision.** `ckpt_800000` beats `model.zip` on goal rate by **+3.8 pp (p=0.008)** and
flight time by −49 s (p=0.13), and loses on restricted-area events by +0.096 (p=0.041) and
restricted-area time by +2.76 s (p=0.43, not significant). Note the honest nuance: their
**clean-goal shares are statistically identical** (77.3% vs 76.7%, p=0.75) — 800k does not
produce more clean flights, it converts ~3.8 pp of timeouts into violating goals. Since a
timeout costs both the goal *and* the worst possible flight time (3000 s) while a violating
goal costs ~70 s of restricted time, 800k is the better trade under the stated judging
criteria ("goal-completion rate high … flight time low"). If restricted-area safety is
weighted above goal rate, ship `model.zip` instead.

### Outcome classes, `model.zip`, 1000 seed-42 episodes

| outcome | episodes | share | mean return | flight time | restricted t | sector t | clearance cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Goal, clean | 767 | **76.7%** | **+15.23** | 1,035 s | 0 s | 0 s | 0.68 |
| Goal, via violation | 97 | **9.7%** | −49.94 | 1,606 s | 69.9 s | 37.1 s | 16.84 |
| Timeout, clean drift | 78 | 7.8% | −2.60 | 3,000 s | 0 s | 0 s | 4.39 |
| Timeout, obstacle-trapped | 45 | 4.5% | −130.36 | 3,000 s | 213.0 s | 0 s | 45.05 |
| Timeout, left sector | 13 | 1.3% | −182.76 | 3,000 s | 62.8 s | 253.0 s | 16.13 |

Compared class-by-class against the `sac_nav` baseline (its own 7,004 training episodes,
same taxonomy — the old checkpoints cannot be re-evaluated, see Provenance):

| outcome | sac_nav (baseline) | sac_nav_polyobs (training log) | Δ |
|---|---:|---:|---:|
| Goal, clean | 57.7% (+3.95) | **72.3%** (+15.17) | **+14.6 pp** |
| Goal, via violation | **28.6%** (−101.06) | **11.2%** (−58.09) | **−17.4 pp** |
| Timeout, clean drift | 5.5% (−28.09) | 8.6% (−1.72) | +3.1 pp |
| Timeout, obstacle-trapped | 3.5% (−247.95) | 5.3% (−156.87) | +1.8 pp |
| Timeout, left sector | 4.7% (−224.90) | 2.6% (−181.43) | −2.1 pp |
| overall goal rate | 86.4% | 83.5% | −2.9 pp |
| overall mean return | −47.29 | **−8.73** | +38.6 |
| overall median return | −6.13 | **+14.64** | +20.8 |

84% of the eliminated violating-goals became clean goals; the rest became timeouts.

### Training progression (100k blocks, `logs/sac_nav_polyobs/training.csv`)

| block | 0 | 100k | 200k | 300k | 400k | 500k | 600k | 700k | 800k | 900k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| mean return | −82.5 | −15.1 | −4.5 | −0.2 | −3.5 | −0.4 | −3.4 | −5.5 | −0.6 | −3.5 |
| median return | −3.4 | 14.4 | 14.6 | 14.7 | 14.7 | 14.9 | 14.7 | 14.8 | 14.9 | 14.8 |
| goal rate % | 41.2 | 74.4 | 84.4 | 86.1 | 86.6 | 89.6 | 88.7 | 88.0 | 89.2 | 87.4 |
| violation rate % | 32.3 | 18.7 | 12.2 | 11.5 | 15.1 | 13.1 | 14.3 | 14.1 | 13.0 | 13.1 |
| restricted time s | 102.9 | 38.1 | 21.8 | 15.9 | 20.2 | 18.8 | 20.3 | 23.2 | 16.9 | 21.0 |
| flight time s | 2337 | 1682 | 1425 | 1390 | 1397 | 1333 | 1345 | 1357 | 1332 | 1329 |
| goal-via-violation share % | 14.1 | 12.3 | 11.6 | 9.2 | 12.3 | 11.2 | 10.8 | 10.7 | 10.6 | 10.3 |

The baseline's equivalent violation-rate row never went below 24.3%; this run is below
15.1% from block 2 onward.

### Checkpoint sweep (200 episodes each, seed 42, deterministic)

| step | goal % | flight t | RA events | RA time | sector t | intr t | reward |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100k | 61.5 | 1999 | 0.325 | 56.5 | 30.3 | 119.8 | −39.40 |
| 200k | 74.5 | 1619 | 0.430 | 44.5 | 7.4 | 150.6 | −19.13 |
| 300k | 86.0 | 1440 | 0.255 | 17.9 | 6.3 | 117.5 | −1.77 |
| 400k | 85.0 | 1459 | 0.280 | 15.8 | 5.2 | 119.3 | −0.44 |
| 500k | 85.0 | 1466 | 0.315 | 28.2 | 5.6 | 134.4 | −7.44 |
| 600k | 86.5 | 1424 | 0.235 | 19.1 | 8.1 | 124.9 | −3.11 |
| 700k | 81.0 | 1482 | 0.200 | 11.9 | 6.4 | 117.4 | +0.88 |
| **800k** | **89.0** | **1331** | 0.275 | 13.9 | 6.4 | 120.2 | +0.73 |
| 900k | 83.5 | 1454 | 0.545 | 42.2 | 5.7 | 113.5 | −16.19 |
| 1000k | 85.5 | 1401 | 0.200 | 12.1 | 3.4 | 115.2 | +3.12 |

### Optimizer diagnostics

| step | ent coef | \|TD\| | mean Q | twin spread | last-100-ep return | last-100-ep length |
|---:|---:|---:|---:|---:|---:|---:|
| 100k | 0.0519 | 2.903 | −17.77 | 3.027 | −20.79 | 189.0 |
| 200k | 0.0263 | 1.431 | −2.62 | 1.434 | −3.77 | 156.8 |
| 300k | 0.0227 | 1.258 | −1.99 | 1.413 | −8.95 | 138.7 |
| 400k | 0.0214 | 1.062 | −0.18 | 1.179 | +1.43 | 138.9 |
| 500k | 0.0270 | 1.213 | −0.84 | 1.351 | −7.04 | 142.3 |
| 600k | 0.0213 | 1.110 | +0.27 | 1.200 | −6.42 | 141.6 |
| 700k | 0.0268 | 1.384 | −2.32 | 1.449 | −7.67 | 140.7 |
| 800k | 0.0297 | 1.520 | −3.69 | 1.765 | −9.16 | 130.3 |
| 900k | 0.0321 | 1.620 | −3.14 | 1.855 | +7.22 | 126.8 |
| 1000k | 0.0287 | 0.729 | −4.64 | 0.710 | +7.19 | 122.3 |

### Control quality

| quantity | successful episodes | timeout episodes |
|---|---:|---:|
| steps that increase distance to goal | 5.1% | **47.3%** |
| mean \|action\| | 0.380 | 0.452 |
| action sign flips per consecutive decision | 0.744 | 0.487 |
| fraction of steps inside a restricted area | 0.5% | 2.1% |

Overall sign-flip rate **0.712** per decision — *higher* than the 0.500 a coin flip would
give, i.e. the actor systematically alternates left/right rather than holding a heading.
Mean absolute heading change **12.34°/step**. Path cost: clean-goal flights fly a
**16.9%** detour (155.3 km of path for a 132.9 km trip); violating flights **71.7%**
(240.9 km for 140.3 km); hold-course flies −5.2% (it stops 5 km short, at the capture radius).

Timeout rate rises with trip length: 9.2% (95–110 km), 6.7% (110–125), 13.2% (125–140),
19.9% (140–155), 18.2% (155–175).

## Recommendations

**Verified by this run (keep):**

1. **Keep `PolygonObstacleObservation`.** It removed 17.4 pp of violating goals and lifted
   median return from −6.13 to +14.64. Do not revert.
2. **Keep `CLEARANCE_BAND_KM=5.0` measured from the polygon edge.** Coverage 25.1% of the
   sector, clearance reward −0.14 vs progress +6.40 on clean flights. It is now a local
   gradient. Independently re-measured, not carried over.

**Proposals (not yet tested):**

3. **Fix the control chatter first — it is now the largest single cost.** A 0.712 sign-flip
   rate and 12.34°/step of heading change buy nothing and cost a 16.9% detour on *successful*
   flights. Three cheap, orthogonal options, in order: (a) add an action-rate penalty
   (`−w·|aₜ − aₜ₋₁|`) to the reward; (b) reduce `d_heading` from 45° so a saturated action
   is a smaller mistake; (c) reduce `action_frequency` from 10 to 5 so the policy can hold a
   0.3 km margin — this also directly targets the grazing entries, where the obs was correct
   and only the 1.5 km-per-decision granularity was not.
4. **Attack the 13.6% wandering minimum with a shaped goal-seeking term or a curriculum.**
   In these episodes 47.3% of steps move away from the goal and none ever reach 20 km. The
   time budget is not the constraint (237% detour available). A per-step drift penalty (the
   base env already exposes `drift_penalty`) or a distance-based curriculum starting under
   125 km, where the timeout rate is 6.7–9.2%, are the obvious first tries.
5. **Cap runs at 300k and add an `EvalCallback` that saves the best model.** Convergence is
   at 131k; the plateau is reached by 265k. This run spent 870k steps to move the goal rate
   by ~1 pp. With 10 checkpoints on a 100k grid the true best may sit between two of them.
6. **Report the hold-course baseline in the submission.** It reaches 100% of goals in 848 s.
   Any submitted heading policy has to be argued against it explicitly: this one buys an 85%
   cut in restricted-area time for 9.8 pp of goal rate and 460 s of flight time, and makes
   the intrusion metrics worse. That argument is much easier to win once (3) and (4) land.
7. **Do not blame the observation again.** The grazing measurement (0.29 km reported margin
   one step before entry, 99% of entries within 1.5 km) rules out an encoding fix as the next
   lever. The next lever is control.

## Still open

- **I could not re-evaluate the `sac_nav` baseline checkpoints** — the observation space
  changed, so all class-by-class baseline numbers come from its *training* logs, which are
  stochastic-policy rollouts, while this run's headline numbers are deterministic seed-42
  rollouts. The two are not perfectly comparable; the training-log-vs-training-log comparison
  in the Results section is the like-for-like one.
- **Why the actor chatters.** `ent_coef` ends at 0.029 with target entropy −1.0 on a 1-D
  action, which keeps a wide policy; I did not isolate whether the chatter is entropy-driven,
  a critic-smoothness artifact, or genuine bang-bang optimality under a 10 s cadence.
  A run with `ent_coef` fixed low would separate these.
- **What the wandering policy thinks it is doing.** I established *that* it walks away from
  the goal on 47% of steps, not *why* — I did not record `cos_drift`/`sin_drift` in the
  traces, so I cannot say whether it has lost the goal bearing or is deliberately orbiting.
- **Whether an intermediate checkpoint between 700k and 900k beats 800k.** The grid is 100k.
- **Multi-agent transfer.** `multi_policy.py` installs the same encoding but was not
  exercised here.

## Provenance

**Logs.** `logs/sac_nav_polyobs/training.csv` — 6,875 episodes, one continuous segment,
timesteps 300→999,985. No `artifacts/logs/sac_nav_polyobs/` exists (checked). Baseline
comparison from `logs/sac_nav/{training,training_from_200000,training_from_400000}.csv`
(7,004 episodes, stitched).

**Checkpoints.** `artifacts/sac_nav_polyobs/checkpoints/` — 10 files, `ckpt_100000` …
`ckpt_1000000`, plus `model.zip`. All swept at **200 episodes** each; `model.zip` and
`ckpt_800000` re-run at **1000 episodes** each. All rollouts: one BlueSky process per model,
`deterministic=True`, `SDL_VIDEODRIVER=dummy`, `render_mode=None`, seed 42 on the first reset
only (the official protocol), on the unmodified `core/scenario.py` generator through
`NavHeadingEnv`. No env, MDP, trainer or config source was modified.

**Baselines.** Hold-course (zero action) and straight-to-goal (action = −drift/`d_heading`),
300 episodes each, same protocol. They produce identical metrics to 3 decimal places because
the generator spawns the agent on the goal bearing, so zero action already flies the direct
route.

**Recomputed offline.** SAC losses were never logged (`build_callbacks` sets no
`tensorboard_log` and no `Monitor`). Critic error was recomputed against **one fixed
4,096-transition batch** sampled from `model_replay_buffer.pkl`; that buffer holds only the
**last 100,000 transitions** (steps 900k–1M), so early-checkpoint TD numbers are
shape-valid, not absolutely valid. Entropy coefficients read from `pytorch_variables.pth`
(`log_ent_coef.exp()`) in each zip.

**Geometry.** Clearance-band coverage, obstacle polygon vs enclosing-disc area, and sector
area measured over **400 freshly generated scenarios** at `n_obstacles=5, n_intruders=10`,
seeded `default_rng(42)`, in pure shapely with no BlueSky involved.

**Traces.** Per-step traces (position, heading, action, distance-to-goal, clearance cost,
observed signed distance, and every scored metric) for **500 episodes** (250 each from
`model.zip` and `ckpt_800000`), containing 144 restricted-area entries and 63 timeouts.
An earlier trace pass captured only 2 episodes due to a bug in the throwaway harness; it was
fixed and re-run, and none of its numbers are used here.

**Reward decomposition.** Reconstructed from logged metrics × the `W_*` weights, with
`clearance_cost` and per-step progress instrumented directly during the rollouts rather than
inferred from a residual. The reconstruction matches `total_reward` to <0.01 in 999/1000
episodes (the one exception differs by exactly 5.0 — a restricted-area event registered on
the terminal step).

**Caveats on specific numbers.** All 200-episode sweep figures carry roughly ±3 pp of
goal-rate noise; the 800k-vs-1M decision rests on the 1000-episode runs, not the sweep.
Restricted-area time has a very heavy tail (std 76–81 against a mean of 17–20), so its
differences are the least reliable in this report — which is exactly why the ship decision
is argued on goal rate, where p=0.008, rather than on restricted-area time, where p=0.43.
