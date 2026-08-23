# sac_nav — 1M-step SAC run on the heading-only MDP

Full report with charts: https://claude.ai/code/artifact/64e6abe2-e997-4cf4-8d39-dac023f79990

**Verdict.** Training was effectively over at 150k steps; the remaining 850k produced
nothing and the last 350k actively cost performance. The final `model.zip` is worse than
the 400k–500k checkpoints — **ship `ckpt_460000_steps.zip`**. The binding constraint is not
the reward, it is the obstacle observation.

## Conclusions

- **Converged at ~150k.** Goal rate 35% → ~90%; after 150k the return trend is
  `r = −0.030` vs step count (flat/slightly down). Rolling-median return −10.7 @150k,
  −3.8 @200k, no improvement after.
- **Outcomes are bimodal, not noisy.** Reach the goal clean (+4.0) or reach it through a
  restricted area (−101.1). Nothing in between. The violating group is a stable **28.6%**
  of all episodes and never shrinks.
- **Root cause is state aliasing, not undertraining.** `ObstacleObservation` encodes each
  restricted area as **centroid + enclosing radius** (a disc); `restricted_area_events` is
  scored against the **true polygon** inside it. Over 1,500 generated obstacles: disc mean
  3,060 NM² vs polygon 659 NM² → **77% of the observed "obstacle" is legal airspace**
  (area ratio 0.231). A policy cutting discs indiscriminately violates ~23% of the time;
  observed rate is 24–33%. Identical observations, different legality ⇒ no amount of
  training separates them.
- **Violations are a routing failure, not a shortcut.** Violating flights take **29%
  longer** (1,397 s vs 1,083 s). `time_in_restricted_area` vs return: `r = −0.903`.
- **`W_CLEARANCE` shaping did not work as a local gradient.** The 15 km band sits outside
  an already 29.5 NM enclosing radius and covers **71.2% of the sector** (p10 56%, p90 86%),
  so it acts as constant drag. Per episode: progress **+6.77** vs clearance **−12.24**
  (clean) / **−31.33** (violating) — roughly 2× the entire progress signal.
- **Critic instability at 640k–880k.** |TD| 2.37→3.19, twin-critic spread 4.6→6.4,
  mean Q −24→−40, auto entropy coef 0.045→0.077. Matches the behavioural regression
  (700k block: return −57.7, violation rate 36.0%). Only partial recovery.
- **Intrusion metrics are meaningless here** — 1.6–1.8 events / 137–143 s, flat throughout.
  This MDP is traffic-blind by design (no intruder obs, no intrusion penalty).

## Reproduction

**Env** — `CompetitionEnv` defaults, single-agent: `n_intruders=10, n_obstacles=5,
d_heading=45.0, d_speed=20/3, action_frequency=10, episode_time_limit=3000.0,
intrusion_distance=5.0, distance_margin=5.0, ac_spd=150.0, altitude=350,
center=(52.0, 4.0)`. Episode = max 300 decisions (3000 s ÷ 10 s). Scenario distribution:
`core/scenario.py` defaults (`sector_area_range=(15_000,23_000)`,
`obstacle_area_range=(500,1500)`, `goal_distance_range=(100,170)` NM → mean trip 135.4 km).

**MDP** — `experiments/envs/mdps/nav_heading.py::NavHeadingEnv`. Action
`Box(-1,1,(1,), float64)` = heading only, no SPD command (holds scenario cruise speed).
Observation `Dict` of 12 keys, static geometry only, **no intruder information**:
`cos_drift, sin_drift, waypoint_distance, airspeed, obstacle_{distance,cos_bearing,
sin_bearing,radius}, sector_point_{distance,cos_bearing,sin_bearing}, inside_sector`.

> **The MDP has changed since this run — see "Changes applied" below.** The obstacle keys
> and `CLEARANCE_BAND_KM` above describe the *old* encoding. Reproducing these exact
> numbers requires reverting both; the current code is expected to behave differently,
> which is the point.

**Reward** — metric *deltas* per env step (so it is `action_frequency`-invariant), summing
over an episode to the final metric values:

| term | weight | metric |
|---|---|---|
| `W_REACH` | `+10.0` | Δ`waypoint_reached` |
| `W_PROGRESS` | `+0.05` | km closed toward goal this step |
| `W_RESTRICTED_TIME` | `−0.5` | Δ`time_in_restricted_area` |
| `W_RESTRICTED_EVENT` | `−5.0` | Δ`restricted_area_events` |
| `W_SECTOR_TIME` | `−0.5` | Δ`time_outside_sector` |
| `W_SECTOR_EVENT` | `−5.0` | Δ`sector_exit_events` |
| `W_CLEARANCE` | `−0.2` | `clearance_cost()`, `CLEARANCE_BAND_KM=15.0` |
| `W_TIME` | `−0.001` | Δ`flight_time` |

> **`W_CLEARANCE` was ACTIVE for this run**, and is active in the current source
> (`nav_heading.py:107`). It was briefly commented out after this run; if you comment it
> out again, the results below no longer apply — see conclusion 5 and next action 2.

**SAC** (read from `model.zip`, not the config — these are what actually ran):
`MultiInputPolicy`, `net_arch=[256,256]`, ReLU, 2 critics, actor 82,178 params;
`learning_rate=3e-4` (constant), `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`,
`tau=0.005`, `learning_starts=100` (SB3 default), `train_freq=1 step`, `gradient_steps=1`,
`target_update_interval=1`, `ent_coef="auto"` (target entropy −1.0, final 0.0803),
`use_sde=False`, `seed=0`. Total 1,000,000 steps / 999,900 gradient updates / 7,004 episodes.
SB3 2.9.0, torch 2.13.0, Python 3.13.4, CPU (MPS is ~4.5× slower at this net size).

```bash
python -m experiments.train --config sac_nav --timesteps 1000000
```

**Caveat:** the original run was executed in 3 segments with resumes at 200k and 400k.
Boundary effects were inconsistent (200k: −26.4→−51.8; 400k: −41.5→−25.4), so there is no
systematic resume penalty, but a single continuous run may not reproduce it exactly.

## Results

| outcome | episodes | share | mean return | flight time | time in restricted |
|---|---:|---:|---:|---:|---:|
| Goal, clean | 4,042 | 57.7% | **+4.0** | 1,052 s | 0 s |
| Goal, via restricted area | 2,006 | 28.6% | **−101.1** | 1,420 s | 133 s |
| Timeout, clean drift | 387 | 5.5% | −28.1 | 3,000 s | 0 s |
| Timeout, left sector | 326 | 4.7% | −224.9 | 3,000 s | 104 s |
| Timeout, obstacle-trapped | 243 | 3.5% | −248.0 | 3,000 s | 340 s |

| 100k block | 0 | 100k | 200k | 300k | **400k** | 500k | 600k | 700k | 800k | 900k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| mean return | −161.6 | −42.0 | −45.6 | −37.1 | **−27.8** | −31.9 | −36.4 | −57.7 | −39.0 | −45.4 |
| violation rate | 43.6% | 29.9% | 31.2% | 28.9% | **24.3%** | 24.8% | 28.6% | 36.0% | 31.3% | 33.0% |
| goal rate | 35.0% | 82.9% | 88.2% | 90.8% | 90.9% | 90.6% | 89.1% | 88.7% | 92.0% | 91.5% |

## Changes applied (done)

1. **Obstacle encoding is now polygon-aware.** `PolygonObstacleObservation` in
   `nav_heading.py` replaces the disc: per obstacle, nearest first —
   `obstacle_signed_distance` (km to the true polygon edge, **negative inside**),
   `obstacle_cos/sin_bearing` (to the closest point on that edge, so when inside it points
   at the shortest way out), `obstacle_inside`. Still 12 obs keys. Polygons are built in
   the flat NM frame and cached per episode, so the cost is nil (4.32 ms/step).
   *Verified:* over 272 steps inside a restricted area, `obstacle_inside` agrees with the
   env's scored metric 97.4% of the time; all 7 disagreements are within 1.33 km of the
   edge, i.e. mid-step crossings (150 kt × 10 s ≈ 770 m), not encoding errors.
2. **`CLEARANCE_BAND_KM` 15.0 → 5.0, measured from the polygon edge** rather than outside
   the enclosing radius. Sector coverage drops **71.5% → 25.4%** (p10 18%, p90 33%), so it
   is a local gradient again instead of constant drag. The term is kept, not deleted.
3. `multi_policy.py` installs the same encoding, so both heads stay consistent.

**This invalidates the old checkpoints** — the observation space changed, so
`artifacts/sac_nav/*.zip` cannot be loaded against the new MDP. Retrain from scratch under
a fresh name: `python -m experiments.train --config sac_nav --name sac_nav_polyobs`.

## Still open

- **Cap runs at ~500k** and add an eval callback that saves the *best* model, not the last.
- **Investigate the sector-boundary observation** — "left sector" (−224.9) and
  "obstacle-trapped" (−248.0) are the most expensive outcomes and both are absorbing.

**Provenance.** `logs/sac_nav/{training,training_from_200000,training_from_400000}.csv`
(7,004 episodes); `artifacts/sac_nav/checkpoints/` (30); `model_replay_buffer.pkl` (100k
transitions, last 100k steps only — critic curve is shape-valid after 200k, not absolutely).
SAC losses were never logged (no `tensorboard_log`, no `Monitor`); critic error was
recomputed offline against one fixed 4,096-transition batch. Geometry stats from 300
scenarios at `n_obstacles=5, n_intruders=10`. Reward terms reconstructed from logged
metrics; residual vs logged `total_reward` isolates progress + clearance shaping.
