# sac_nav_arcs — 1M-step SAC, obstacles encoded as angular intervals instead of nearest points

Full report with charts: https://claude.ai/artifact/Ss8sYVYPZ9TghhAs1Gg4xD

**Verdict.** The observation change worked, and it is the first change since the polygon
encoding that moved the metric the lineage cares about. Clean-goal share goes **77.0% →
86.3%** against `sac_nav_dh20`'s shipped checkpoint on the official seed-42 first-1000
(paired, 142 episodes gained vs 49 lost, p=1.1e-11), with goal rate **94.9% → 97.2%**
(p=0.008), restricted-area time **24.20 s → 13.22 s** (p=0.015), restricted-area events
**0.289 → 0.142** (p=0.0002) and flight time **1224 s → 1158 s** (p=0.009). The gain is not
luck: on a held-out 3,304-state batch, collapsing the five new channels back to what the old
point encoding could express moves the deterministic action by **|Δa| = 0.585** against
**0.253** for a 10° goal-bearing rotation and **0.061** for a 10° rotation of the old
nearest-point bearing — the policy reads the arcs harder than it reads the goal. **Ship
`artifacts/sac_nav_arcs/checkpoints/ckpt_400000_steps.zip`**, not `best_model.zip` (= 300k)
and not `model.zip`; 300k/400k/500k are a statistically tied plateau and 400k leads every
scored metric in it, while `model.zip` is 7.4 pp of clean share and 98 s of flight time
worse (p=1e-05 / p=0.0002). The binding constraint has moved but not gone: **the primary
question — excess path over the geometric floor on blocked-line flights — improved only
+25.40 → +23.15 pp mean / +14.28 → +10.08 pp median**, while a one-step tangent heuristic
implemented here sits at **+0.83 pp mean / +0.28 pp median**. The policy can now *see* the
extent and spends it on safety, not on path.

## Conclusions

- **The single-variable observation change is the first win since the polygon encoding, and
  it is decisive on the scored metrics.** `ckpt_400000` over 1000 seed-42 episodes:
  **97.2% goal / 86.3% clean / 1158 s / 0.142 RA events / 13.22 s RA time / 0.078 sector
  exits / 7.87 s outside sector / +41.30 reward**. Against dh20's shipped `ckpt_700000` on
  the identical episode stream: goal **+2.3 pp** (p=0.0083), clean **+9.3 pp** (p<1e-4,
  paired p=1.1e-11), flight **−65.9 s** (p=0.0092), RA events **−0.147** (p=0.0002), RA time
  **−10.99 s** (p=0.0149), reward **+7.28** (p=0.0141). Sector and intrusion metrics are
  flat (p=0.49 / p=0.43). There is no scored metric on which dh20 wins. This breaks the
  77.3% → 77.0% → 74.4% clean-goal stall that three reward-engineering runs produced.
- **The policy genuinely uses the new channels — it reads them harder than it reads the
  goal.** On 3,304 held-out states (seed 7, collected under the shipped policy), for
  `ckpt_300000`: collapsing both tangents onto the nearest-point bearing and zeroing the
  width — i.e. feeding exactly the information content of dh20's encoding — moves the
  deterministic action by **|Δa| = 0.585**; zeroing the new channels outright, **0.577**;
  rotating the nearest obstacle's two tangents 10°, **0.196**; zeroing all five widths,
  **0.346**. Calibration on the same batch: a 10° goal-bearing rotation moves it **0.253**,
  a 10° rotation of the *old* nearest-point bearing only **0.061**, and a 1 km change in the
  nearest signed distance **0.011**. For comparison, `sac_nav_clearpath`'s binary bit scored
  0.607 against a 0.192 goal-bearing baseline on its own batch — a comparable magnitude, but
  that bit carried no direction and bought nothing; these channels do carry direction and
  bought 9.3 pp.
- **The gain came from both failure classes at once, mostly from violating goals.**
  Outcome shares, 1000 seed-42 episodes, dh20 `ckpt_700000` → arcs `ckpt_400000`: goal-clean
  **77.0% → 86.3%**, goal-via-violation **17.9% → 10.9%**, timeout-drift **2.6% → 1.5%**,
  timeout-obstacle-trapped **1.8% → 0.8%**, timeout-left-sector **0.7% → 0.5%**. The
  violating-goal class — the largest failure mode of the previous run and the one its report
  named as the regression to attack — fell by **7.0 pp**, and total timeouts fell **5.1% →
  2.8%**. Both, not one.
- **The grazing signature is unchanged in character and halved in frequency.** One decision
  before every restricted-area entry the true nearest-polygon margin is **0.296 km** mean /
  0.224 km median, with **100% of 142 entries inside 1.5 km** — statistically the same graze
  dh20 reported (0.38 km, 100% inside 1.5 km). What changed is the count: **0.142 entries per
  episode against 0.289**. The policy did not learn to keep a margin; it learned to need
  fewer approaches.
- **Clean flights now fly *closer* to obstacles, not further.** Minimum clearance on clean
  goals: mean **14.09 km**, median **9.44 km**, p10 **0.74 km**, with 14.4% of clean flights
  passing inside 1 km. `clearance_sum` on clean goals is **1.83** against dh20's 0.91 and
  `sac_nav_clearpath`'s 0.32 — i.e. twice dh20's and 5.7× clearpath's band occupancy, while
  violating half as often. That is the signature of deliberate tight routing rather than the
  veer-away reflex: clearpath bought its distance by avoiding more and scored worse.
- **The primary question moved far less than the scored metrics.** Excess over the
  per-scenario visibility-graph floor, clean goals only, `ckpt_400000`: clear line
  **+7.02 pp mean / +3.52 median** (dh20 +7.67 / +3.50 — unchanged), blocked line
  **+23.15 / +10.08** (dh20 +25.40 / +14.28), all clean **+15.15 / +5.83** (dh20 +15.71 /
  +6.93). Paired on the 305 episodes clean under both policies, blocked-line excess falls
  **−6.22 pp mean / −4.66 pp median** (Wilcoxon p=1.2e-12) — real but small. `ckpt_500000` is
  the path-efficiency leader at **+17.01 / +7.91** blocked-line (paired −8.47 / −5.75,
  p=5.6e-22), closing **40%** of the median gap. None of these is near the floor.
- **A one-step tangent heuristic, written for this report, is nearly path-optimal and still
  loses to the policy on safety.** 1000 seed-42 episodes: **100.0% goal, 907 s, blocked-line
  excess +0.83 pp mean / +0.28 pp median** — essentially on the floor. But **77.1% clean,
  0.335 RA events, 44.39 s RA time**, because raw-polygon tangents with no margin graze
  (median min clearance 3.87 km, 45.4% of flights inside 1 km, 14.0% of entries already
  inside the polygon one decision before). So the residual path excess is not an information
  deficit any more — the information is in the observation and a trivial rule exploits it.
  The policy is trading path for margin, which the reward asks it to do (`w_clearance` is the
  only term that pays for distance from an obstacle).
- **70% of the surviving timeouts are episodes where the straight line to the goal is never
  clear.** `ckpt_300000`, 1000 episodes: **26 of 37 timeouts** have `blocked_frac = 1.000`
  (the line to goal is blocked at every single decision) against **0 of 845 clean goals**.
  All 37 timeouts integrate **>360°** of heading, none ever reaches the 5 km capture radius,
  and mean closest approach is **63.8 km**. In 4,319 traced steps the nearest obstacle's
  subtended arc exceeds **150°** on **34.8%** of obstacle-trapped-timeout steps against
  **2.1%** of clean-goal steps, and the `_arc` degeneracy (viewpoint inside the convex hull →
  both tangents collapse, width 0) fires on **3.8%** of timeout steps and **0.0%** of
  clean-goal steps. The new channels go silent exactly where the agent is stuck.
- **Converged at ~175k of 1M steps and the last 600k were negative.** Rolling-median(200)
  return reaches within 3% of its 54.64 plateau at step **91,710**; rolling goal rate within
  2 pp of its 96.0% plateau at **174,360**; rolling clean-goal rate at **176,807**. After
  convergence the training-log trend is *downward*: from 200k, return **−1.59 per 100k**
  (p<1e-4), goal **−0.28 pp per 100k** (p=0.0074), clean-goal **−1.05 pp per 100k**
  (p<1e-4); from 500k, clean-goal **−1.77 pp per 100k** (p<1e-4). The seed-42 sweep agrees:
  clean-goal peaks at 400k–500k (86.3 / 85.4) and ends at 78.9. **600k of 1M steps bought
  nothing and ~500k actively cost.** This is the fourth consecutive run where `model.zip` is
  beaten by an earlier checkpoint (460k / 800k / 700k / 500k / now 400k).
- **The late-training decay has a clean optimizer signature, measured on held-out rollouts.**
  Against one fixed 4,096-transition batch from **fresh post-training rollouts** (seed 7, not
  the saved buffer): mean |TD| bottoms at **1.76 at 300k** and rises monotonically to
  **4.03 at 1M** (2.3×); twin-critic spread **2.48 → 5.51** (2.2×); mean Q peaks **+19.99 at
  600k** then falls to **+9.00**; the auto-entropy coefficient falls **0.0875 → 0.0283** by
  500k and then *rises* to **0.0754** — the policy re-randomizes late. Actor weight norm grows
  monotonically **44.4 → 115.6** and critic norm **72.2 → 186.1**, with no weight decay in
  the config. Behaviourally the actor saturates: mean |a| on the fixed batch **0.239 (300k) →
  0.635 (1M)**, and per-episode sign-flip rate rises **0.390 → 0.465**. Policy churn between
  consecutive checkpoints never settles: mean |Δa| stays at **0.43–0.56** from 100k to 1M
  with action correlation only 0.47–0.62. The run never stopped moving; it just stopped
  improving at 400k.
- **The 900k dip is real, not small-sample noise.** The in-training seed-43 eval flagged
  900k (clean 70%, RA events 0.45). On seed 42 at 200 episodes it reproduces: clean **70.5%**,
  RA events **0.355**, RA time **33.4 s**, reward **+27.46** — the worst checkpoint after
  100k on both seeds. It coincides with the 900k–950k training block (clean 70.4%, return
  +16.80, the only post-100k block below 77%) and with |TD| 3.42 / spread 4.88. It recovered
  partially by 1M, which is the churn pattern above rather than a one-off.
- **The seed-43 selection protocol worked, and reporting stayed unbiased.** Selection ran on
  100 episodes of seed 43 and picked 300k; reporting is on the disjoint seed-42 first-1000.
  Across the ten checkpoints the two streams rank clean-goal at Spearman **0.817** (p=0.0039,
  Pearson 0.918); seed 43 reads **+3.19 pp** higher on average (a scenario-sample difference,
  not a selection bias, because the streams are disjoint); and the seed-43 pick ranks **3rd of
  10** on seed 42, **1.8 pp** behind the seed-42 leader. The protocol cost 1.8 pp of pick
  quality and bought an unbiased headline. Keep it; go to a 50k grid.
- **No reward hacking and no evidence the observation change perturbed scoring.**
  Reconstruction from logged metrics × the recorded weights matches `total_reward` to <0.01 in
  **99.9%** of 1000 episodes for every model (mean |residual| **0.005**; the exceptions differ
  by exactly 5.0, the known terminal-step restricted-area-event artifact). `clearance_sum` is
  exactly zero in **64.3%** of clean-goal episodes and the clearance term contributes
  **−0.37** against progress's **+6.44** there, so the 5 km band is still a local gradient
  (re-measured independently at **25.2%** sector coverage over 400 fresh scenarios). Spearman
  of `total_reward` against the scored metrics is aligned everywhere except intrusion time
  (**+0.165**), the known traffic-blindness of this MDP. And the control is exact: **hold-course
  reproduces `sac_nav_dh20`'s hold-course bit-for-bit on all 1000 episodes** across every
  scored metric *and* `path_km` to full double precision — the observation change perturbed
  neither the scenario distribution nor the scoring.
- **Still loses to hold-course on goal rate and flight time, and the submission argument is
  now much stronger.** Hold-course: 100.0% goal, 851.9 s, 0.812 RA events, 129.91 s RA time,
  0 sector exits, 96.3 s intrusion time, **43.7% clean**. `ckpt_400000` trades **−2.8 pp goal
  and +307 s flight time** for **−116.7 s restricted time, −0.670 RA events and +42.6 pp of
  fully clean flights (86.3% vs 43.7%)**. dh20's trade was −5.1 pp / +372 s for −105.7 s and
  +33.3 pp. Every leg of the trade improved.

## Reproduction

**Command.** Reconstructed from `artifacts/sac_nav_arcs/config.json` (`written_at`
2026-11-03T21:12:15Z, `git_commit` `55c636b`) and `experiments/configs/sac_nav_arcs.py`:

```bash
python -m experiments.train --config sac_nav_arcs
```

Single continuous segment: one `logs/sac_nav_arcs/training.csv`, episodes 1→8,010, timesteps
300→999,959, monotone in both, no `training_from_*.csv`, no `artifacts/logs/sac_nav_arcs/`,
no resume boundaries. `logs/sac_nav_arcs_stdout.log` reports `time_elapsed 8109` s at
`total_timesteps 999800`, `fps 123`. Checkpoint mtimes run 23:25→01:27 on a monotone
~13.4 min/100k cadence with no gaps.

**Env** — `NavArcsEnv` built from the recorded `config.json`; `CompetitionEnv` defaults except
`d_heading`: `n_intruders=10, n_obstacles=5, d_heading=20.0, d_speed=20/3` (unused — the MDP
issues no SPD command), `action_frequency=10, episode_time_limit=3000.0,
intrusion_distance=5.0, distance_margin=5.0, ac_spd=150.0 m/s, altitude=350,
center=(52.0, 4.0)`. Episode = max 300 decisions. Scenario distribution: `core/scenario.py`
defaults (`sector_area_range=(15_000,23_000)` NM², `obstacle_area_range=(500,1500)` NM²,
`goal_distance_range=(100,170)` km).

Re-measured over 400 freshly generated scenarios (`default_rng(42)`, pure shapely, no
BlueSky): sector **16,544 NM²** mean, obstacle polygon **649.1 NM²** mean, obstacle union
covering **17.4%** of the sector, 5 km clearance band covering **25.2%**. These reproduce the
two previous reports' figures and confirm `clearance_band_km=5.0` is still a local gradient.

**MDP** — `experiments/envs/mdps/nav_arcs.py::NavArcsEnv`, action `Box(-1,1,(1,), float64)` =
heading only. Observation `Dict` of **17 keys / 86 floats**, static geometry only, no intruder
information. Read out of `model.zip`'s stored `observation_space`:

`cos_drift(1), sin_drift(1), waypoint_distance(1), airspeed(1),
obstacle_signed_distance(5), obstacle_cos_bearing(5), obstacle_sin_bearing(5),
obstacle_inside(5), sector_point_distance(12), sector_point_cos_bearing(12),
sector_point_sin_bearing(12), inside_sector(1)` — the 12 dh20 keys, 61 floats — plus
**`obstacle_left_cos_bearing(5), obstacle_left_sin_bearing(5),
obstacle_right_cos_bearing(5), obstacle_right_sin_bearing(5), obstacle_angular_width(5)`** —
the two tangent bearings per obstacle as cos/sin and the subtended angle ÷180, 25 floats.
Tangents are on the **raw** polygon's **convex hull**, not a safety-buffered shape. All ten
checkpoints' stored spaces match the current MDP exactly and all ten loaded and were
evaluated against today's code.

The convex hull was checked for new aliasing and introduces essentially none in the channel
that matters: over 2,000 generated obstacles the hull/polygon **area** ratio is 1.008 median
(1.055 mean, p99 1.439), lifting union coverage of the sector by **+0.9 pp**, while the
**subtended angular width** from 3,200 random in-sector viewpoints is hull−true **0.00°
median, 0.09° mean, 0.00° at p95**. The same measurement reproduces the diagnosis that
motivated the run: the nearest obstacle subtends a **median 71.3° full width (35.6°
half-width)**, >20° on **95.0%** of viewpoints and >45° on **74.1%**.

**Reward and action mapping are dh20's, verified against the recorded config.** All nine
weights dh20 recorded are equal; arcs' `config.json` carries two extra keys that did not
exist in `NavRewardConfig` when dh20 ran, both at their no-op defaults:

| term | weight | metric |
|---|---|---|
| `w_reach` | `+50.0` | Δ`waypoint_reached` |
| `w_progress` | `+0.05` | km closed toward the goal this step |
| `w_restricted_time` | `−0.5` | Δ`time_in_restricted_area` |
| `w_restricted_event` | `−5.0` | Δ`restricted_area_events` |
| `w_sector_time` | `−0.5` | Δ`time_outside_sector` |
| `w_sector_event` | `−5.0` | Δ`sector_exit_events` |
| `w_clearance` | `−0.2` | `clearance_cost()`, `clearance_band_km=5.0` |
| `w_time` | `−0.001` | Δ`flight_time` |
| `clearance_exponent` | `1.0` | linear ramp (key absent from dh20's config; dh20's `clearance_cost` had no exponent, so 1.0 **is** dh20's profile) |
| `w_path_blocked` | `0.0` | term disabled (key absent from dh20's config; `sac_nav_clearpath` added it) |

`d_heading=20.0` and `action_frequency=10` are identical to dh20's recorded values. The
reward reconstruction above (mean |residual| 0.005 over 1000 episodes, 99.9% exact) is the
empirical proof that today's `nav_heading.reward` with these weights is the function the run
trained on.

**SAC** (read from the zips, not the config): `MultiInputPolicy`, `policy_kwargs`
`{'use_sde': False}` so `net_arch` is the SB3 default `[256,256]` with 2 critics;
`learning_rate=3e-4` (constant), `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`,
`tau=0.005`, `learning_starts=100`, `train_freq=1 step`, `gradient_steps=1`,
`target_update_interval=1`, `ent_coef="auto"` (target entropy −1.0, final **0.0754**),
`use_sde=False`, `action_noise=None`, `seed=0`. `num_timesteps=1,000,000`,
`_n_updates=999,900`, `_episode_num=8,010`; `ep_info_buffer` (last 100 episodes) mean return
**+27.92**, mean length **126.1**. From `system_info.txt`: SB3 2.9.0, torch 2.13.0, gymnasium
1.3.0, numpy 2.3.5, cloudpickle 3.1.2, Python 3.13.4, CPU only, macOS arm64.

`artifacts/sac_nav_arcs/best_model.zip` is **byte-identical** to
`checkpoints/ckpt_300000_steps.zip` (sha256
`e1f38ba2d1c6d76d04ae647a76934525946d9ff14ab8891c11848dc8bb5f8b80`). `model.zip` is
`ckpt_1000000_steps.zip` one gradient step later (`_n_updates` 999,900 vs 999,899; actor
`mu.weight` sum −6.3392 vs −6.3424); only `model.zip` was run at 1000 episodes.

**Source changes since the run.** `experiments/envs/mdps/nav_arcs.py` and
`experiments/configs/sac_nav_arcs.py` are untracked new files, unmodified by this analysis.
`experiments/envs/mdps/nav_heading.py` has uncommitted modifications and now carries a 13th
observation key (`path_to_goal_clear`) added for `sac_nav_clearpath` — this is why **dh20's
and clearpath's checkpoints can no longer be loaded** and why their figures here are read from
their persisted per-episode CSVs rather than re-run. `nav_arcs.py` deliberately spells out its
own `OBS_KEYS` and excludes that key, so the arcs checkpoints are unaffected. No env, MDP,
trainer or config source was modified by this analysis; all analysis scripts lived in a
scratchpad outside the repo.

## Results

### Scored metrics, 1000 episodes of seed 42 (official protocol)

| Metric | **ckpt_400000** | ckpt_300000 (`best_model`) | ckpt_500000 | model.zip (1M) | dh20 ckpt_700000 | hold-course | tangent heuristic |
|---|---:|---:|---:|---:|---:|---:|---:|
| Goal completion rate [%] | **97.2** ± 16.5 | 96.3 ± 18.9 | 95.9 ± 19.8 | 94.0 ± 23.8 | 94.9 ± 22.0 | **100.0** ± 0.0 | **100.0** ± 0.0 |
| Flight time [s] | 1158 ± 530 | 1161 ± 533 | **1139** ± 530 | 1257 ± 647 | 1224 ± 599 | **852** ± 135 | 907 ± 181 |
| Intrusion events | 1.593 ± 1.289 | 1.580 ± 1.305 | 1.520 ± 1.282 | 1.582 ± 1.314 | 1.607 ± 1.331 | **1.127** ± 1.134 | 1.300 ± 1.133 |
| Intrusion time [s] | 140.6 ± 174.8 | 142.3 ± 190.9 | 133.4 ± 180.1 | 140.6 ± 189.0 | 134.5 ± 170.6 | **96.3** ± 146.6 | 114.5 ± 162.4 |
| Restricted-area events | **0.142** ± 0.730 | 0.141 ± 0.523 | 0.166 ± 0.647 | 0.170 ± 0.505 | 0.289 ± 1.011 | 0.812 ± 0.885 | 0.335 ± 0.753 |
| Restricted-area time [s] | **13.22** ± 100.80 | 13.58 ± 87.56 | 16.33 ± 98.09 | 14.92 ± 72.70 | 24.20 ± 100.88 | 129.91 ± 163.27 | 44.39 ± 111.12 |
| Sector-exit events | 0.078 ± 0.427 | 0.061 ± 0.343 | 0.062 ± 0.498 | 0.115 ± 0.473 | 0.091 ± 0.435 | **0.000** | 0.001 ± 0.042 |
| Time outside sector [s] | 7.87 ± 53.74 | 7.74 ± 50.48 | 5.15 ± 41.02 | 18.84 ± 92.31 | 6.49 ± 33.05 | **0.00** | 0.09 ± 3.71 |
| _total_reward (not comparable)_ | **+41.30** ± 66.17 | +40.76 ± 59.83 | +40.17 ± 64.33 | +32.57 ± 68.93 | +34.02 ± 66.33 | −17.09 ± 89.15 | +29.28 ± 61.49 |
| **Clean-goal share [%]** | **86.3** | 84.5 | 85.4 | 78.9 | 77.0 | 43.7 | 77.1 |

Episodes with **zero** restricted-area time: hold-course 43.7%, dh20 `ckpt_700000` 84.2%,
arcs `ckpt_300000` 90.0%, `ckpt_400000` **91.4%**, `ckpt_500000` 90.0%, `model.zip` 87.0%,
tangent 77.2%. Episodes with **all** safety metrics at zero including intrusions (which this
MDP cannot see): 9.7% / 13.3% / 16.8% / 16.4% / 17.2% / 15.8% / 19.9%.

**Ship decision.** `ckpt_400000` leads the plateau on goal rate, clean share, RA time, RA
events and reward, but the 300k/400k/500k differences are **not significant**: 400k vs 300k
goal +0.9 pp (p=0.257), clean +1.8 pp (p=0.255, paired binomial p=0.173); 400k vs 500k goal
+1.3 pp (p=0.111), clean +0.9 pp (p=0.564, paired p=0.510). Treat them as a tied plateau and
ship 400k as its point-estimate leader. `model.zip` is decisively worse than 400k on goal rate
(−3.2 pp, p=0.0005), clean share (**−7.4 pp, p=1e-05**, paired 138 vs 64, p=2.1e-07), flight
time (+98 s, p=0.0002), sector time (+11.0 s, p=0.0012) and reward (−8.73, p=0.0039), so the
standing rule holds: **never ship `model.zip`**. If path efficiency
outranks safety, ship **`ckpt_500000`** — it has the run's best blocked-line excess
(+7.91 pp median), best flight time (1139 s) and best sector time (5.15 s) at a cost of
1.3 pp of goal rate and 3.1 s of RA time.

### Outcome classes, `ckpt_400000`, 1000 seed-42 episodes

| outcome | episodes | share | mean return | flight time | restricted t | sector t | clearance cost | detour mean | detour med | closest approach |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal, clean | 863 | **86.3%** | **+55.05** | 1,040 s | 0 s | 0 s | 1.83 | 17.66% | 3.65% | — |
| Goal, via violation | 109 | **10.9%** | −22.82 | 1,625 s | 68.4 s | 64.5 s | 17.46 | 75.58% | 68.63% | — |
| Timeout, drifting | 15 | 1.5% | −1.71 | 3,000 s | 0 s | 0 s | 9.44 | 243% | 247% | 51.6 km |
| Timeout, obstacle-trapped | 8 | 0.8% | −377.92 | 3,000 s | 675.6 s | 0 s | 93.49 | 245% | 234% | 55.6 km |
| Timeout, left sector | 5 | 0.5% | −133.55 | 3,000 s | 71.8 s | 167.6 s | 17.93 | 247% | 250% | 72.2 km |

Same taxonomy across the run (1000 episodes each): `ckpt_300000` 84.5 / 11.8 / 2.1 / 1.2 /
0.4; `ckpt_500000` 85.4 / 10.5 / 2.0 / 1.3 / 0.8; `ckpt_600000` 81.5 / 15.0 / 1.3 / 1.4 /
0.8; `ckpt_800000` 81.7 / 13.7 / 2.7 / 1.4 / 0.5; `model.zip` 78.9 / 15.1 / 2.4 / 0.9 / 2.7.
Hold-course, which never times out, splits **43.7% clean / 56.3% goal-via-violation**; the
tangent heuristic **77.1% / 22.9%**.

Against the two predecessors on the identical episode stream (re-measured here from their
persisted CSVs, not copied from their reports):

| outcome | clearpath `ckpt_500000` | dh20 `ckpt_700000` | **arcs `ckpt_400000`** | Δ vs dh20 |
|---|---:|---:|---:|---:|
| Goal, clean | 74.4% | 77.0% | **86.3%** | **+9.3 pp** |
| Goal, via violation | 19.8% | 17.9% | **10.9%** | **−7.0 pp** |
| Timeout, drifting | 2.7% | 2.6% | 1.5% | −1.1 pp |
| Timeout, obstacle-trapped | 1.9% | 1.8% | 0.8% | −1.0 pp |
| Timeout, left sector | 1.2% | 0.7% | 0.5% | −0.2 pp |
| overall goal rate | 94.2% | 94.9% | **97.2%** | **+2.3 pp** |
| overall flight time | 1,224 s | 1,224 s | **1,158 s** | **−66 s** |
| restricted-area time | 26.43 s | 24.20 s | **13.22 s** | **−10.99 s** |

### The primary question — excess over the geometric floor (clean goals only)

Floor = (optimal obstacle-free path to the 5 km capture disc / straight-line distance − 1) ×
100, per scenario, from `experiments/reports/data/geometric_floors_seed42.csv` (**reused, not
recomputed**). Detour = (`path_km` / `start_goal_km` − 1) × 100 with `path_km` the integrated
true track. Episodes **269 and 391** have non-finite `floor_pct` (goal inside an obstacle,
geometrically impossible) and are excluded from every row. Calibration: hold-course sits at
**−3.92%** detour against a **−4.00%** clear-line floor, i.e. **+0.07 pp** excess mean and
median — the two scales agree to 0.07 pp.

| clean-goal flights | dh20 `ckpt_700000` excess | **arcs `ckpt_400000`** excess | arcs `ckpt_500000` excess | tangent heuristic |
|---|---|---|---|---|
| clear line (nothing in the way) | +7.67 pp mean / +3.50 median | **+7.02 / +3.52** | +6.40 / +3.50 | +0.06 / +0.06 |
| blocked line (must route around) | **+25.40 pp mean / +14.28 median** | **+23.15 / +10.08** | **+17.01 / +7.91** | **+0.83 / +0.28** |
| all clean | +15.71 / +6.93 | **+15.15 / +5.83** | +11.72 / +5.40 | +0.40 / +0.08 |

Full table including floors, p90 and p99, and every checkpoint:
`experiments/reports/data/sac_nav_arcs/summary_excess_over_floor.csv`. The distribution is
heavy-tailed exactly as the brief warned — `ckpt_400000`'s all-clean mean excess is 15.15 pp
against a **5.83 pp median** and a 145.8 pp p99 — so the medians carry the story.

Paired on the episodes that are clean under both policies (the only unbiased comparison,
since the two policies succeed on different episodes):

| checkpoint | blocked-line pairs | arcs excess mean/med | dh20 excess mean/med | Δ mean | Δ med | Wilcoxon p |
|---|---:|---:|---:|---:|---:|---:|
| ckpt_300000 | 300 | 19.15 / 9.97 | 23.68 / 13.91 | −4.53 | −2.70 | 4.6e-05 |
| **ckpt_400000** | 305 | 17.52 / 9.21 | 23.74 / 14.09 | **−6.22** | **−4.66** | 1.2e-12 |
| **ckpt_500000** | 298 | 14.29 / 7.64 | 22.77 / 14.04 | **−8.47** | **−5.75** | 5.6e-22 |
| ckpt_600000 | 278 | 19.21 / 8.11 | 23.24 / 13.83 | −4.03 | −4.92 | 5.0e-12 |
| ckpt_800000 | 272 | 14.95 / 8.26 | 20.52 / 13.83 | −5.57 | −3.60 | 3.5e-11 |
| model.zip | 268 | 24.16 / 9.05 | 21.25 / 13.79 | +2.92 | −3.61 | 1.9e-03 |

On the same pairs the **clear-line** excess did not improve at all (ckpt_300000: +7.44 vs
dh20 +7.43 mean, median +4.14 vs +3.50, i.e. slightly *worse*, Wilcoxon p=1.8e-03). The
entire path gain is on blocked-line scenarios, which is exactly where the new channels carry
information — the mechanism check passes — but the gain is **4.7 pp of median** out of a
**14.0 pp** gap to the heuristic.

### Does the policy use the new channels? (held-out 3,304-state batch, seed 7)

| probe, mean \|Δ deterministic action\| | ckpt_300000 | ckpt_600000 | ckpt_800000 | model.zip |
|---|---:|---:|---:|---:|
| **collapse tangents to the nearest-point bearing, width→0** (= dh20's information) | **0.585** | 0.459 | 0.454 | 0.478 |
| zero all five new channels | 0.577 | 0.532 | 0.563 | 0.568 |
| zero all five `obstacle_angular_width` | 0.346 | 0.211 | 0.257 | 0.236 |
| rotate the nearest obstacle's two tangents by 10° | 0.196 | 0.121 | 0.107 | 0.109 |
| rotate all five obstacles' tangents by 10° | 0.247 | 0.154 | 0.145 | 0.156 |
| _calibration:_ rotate the goal bearing by 10° | 0.253 | 0.166 | 0.163 | 0.162 |
| _calibration:_ rotate the **old** nearest-point bearing by 10° | 0.061 | 0.037 | 0.037 | 0.040 |
| _calibration:_ nearest signed distance −1 km | 0.011 | 0.007 | 0.008 | 0.009 |
| mean \|a\| on this batch | 0.239 | 0.617 | 0.631 | 0.636 |

The ordering is the same for every checkpoint: **arcs ≫ goal bearing ≫ old point bearing ≫
signed distance**. Removing the arcs changes the action about as much as a 23° goal-bearing
rotation would, and about 10× as much as a 10° rotation of the channel dh20 had. The response
is not a sign flip bolted onto one bit the way clearpath's was: zeroing the arcs preserves the
action's sign on **62.1%** of states with a signed mean effect of only −0.073, and sweeping
the nearest slot's width from 0 to 90° moves the mean action monotonically but by only 0.024 —
the channels are used as a graded geometric input, not as a mode switch. On the held-out batch
the nearest obstacle subtends a mean **83.1°** / median **79.1°** of arc (>20° on 95.4% of
states, >45° on 82.1%), i.e. the quantity dh20's observation omitted is large in exactly the
states the policy visits.

### Training progression (100k blocks, `logs/sac_nav_arcs/training.csv`, 8,010 episodes)

| block | 0 | 100k | 200k | 300k | 400k | 500k | 600k | 700k | 800k | 900k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| episodes | 446 | 785 | 836 | 873 | 870 | 889 | 835 | 807 | 884 | 785 |
| mean return | −34.6 | 30.9 | 40.5 | 40.8 | 41.8 | **44.4** | 36.1 | 35.5 | 39.0 | 24.8 |
| median return | −1.9 | 54.59 | 54.73 | 54.71 | 54.84 | 54.71 | 54.59 | 54.62 | 54.72 | 54.49 |
| goal rate % | 47.1 | 92.2 | 94.9 | 97.4 | 96.7 | **98.1** | 94.7 | 94.7 | 97.3 | 92.5 |
| clean-goal % | 35.7 | 75.0 | 81.8 | 84.2 | **86.1** | 85.0 | 80.2 | 78.6 | 81.8 | 73.9 |
| violation rate % | 47.8 | 20.3 | 15.4 | 14.4 | **12.8** | 14.2 | 18.3 | 19.8 | 17.1 | 22.3 |
| restricted time s | 46.1 | 25.0 | 14.9 | 16.6 | 15.1 | **11.7** | 18.0 | 19.9 | 17.7 | 26.1 |
| sector time s | 57.2 | 9.6 | 4.4 | 5.4 | 4.2 | 4.4 | 9.1 | 8.6 | 7.4 | 20.1 |
| flight time s | 2239 | 1270 | 1192 | 1141 | 1145 | **1120** | 1193 | 1235 | 1125 | 1271 |
| goal-via-violation % | 11.4 | 17.2 | 13.0 | 13.2 | **10.6** | 13.1 | 14.5 | 16.1 | 15.5 | 18.6 |
| timeout-drift % | 16.6 | 4.7 | 2.8 | 1.4 | 1.2 | **0.8** | 1.4 | 1.6 | 1.1 | 3.8 |

The comparable dh20 rows, recomputed by me from `logs/sac_nav_dh20/training.csv` with the same
script: goal rate never exceeded 94.1%, clean-goal never exceeded 78.1%, flight time never
fell below 1,245 s, restricted time never below 22.3 s. Every one of those four is beaten
here from the 200k block onwards. The difference between the two runs is also visible in the
*shape*: dh20's post-150k trend was **+0.60 pp clean per 100k** (p=0.006) and rising; this
run's is **−0.75 pp per 100k** (p=1e-4) and falling. Arcs reaches a higher plateau sooner and
then decays off it.

### Checkpoint sweep (seed 42, deterministic; n=1000 where marked, else 200)

| step | n | goal % | clean % | flight s | RA ev | RA s | sector s | intr s | reward | flip | °/step | drift-TO % | goal-viol % | blocked excess (med) | all-clean excess (med) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100k | 200 | 89.0 | 69.5 | 1482 | 0.240 | 25.9 | 9.0 | 108.7 | +28.74 | 0.236 | 4.16 | 9.0 | 19.5 | 38.12 | 16.90 |
| 200k | 200 | 92.0 | 79.0 | 1277 | 0.165 | 7.6 | 7.5 | 105.9 | +41.13 | 0.301 | 4.13 | 6.0 | 13.0 | 15.04 | 9.51 |
| 300k | **1000** | 96.3 | 84.5 | 1161 | 0.141 | 13.6 | 7.7 | 142.3 | +40.76 | 0.390 | 4.56 | 2.1 | 11.8 | 11.68 | 6.81 |
| **400k** | **1000** | **97.2** | **86.3** | 1158 | 0.142 | **13.2** | 7.9 | 140.6 | **+41.30** | 0.455 | 5.09 | 1.5 | 10.9 | 10.08 | 5.83 |
| 500k | **1000** | 95.9 | 85.4 | **1139** | 0.166 | 16.3 | **5.1** | 133.4 | +40.17 | 0.470 | 5.25 | 2.0 | 10.5 | **7.91** | **5.40** |
| 600k | **1000** | 96.5 | 81.5 | 1164 | 0.244 | 16.3 | 7.0 | 129.9 | +38.99 | 0.455 | 5.15 | 1.3 | 15.0 | 8.58 | 5.20 |
| 700k | 200 | 95.0 | 80.5 | 1250 | 0.250 | 23.2 | 1.8 | 112.0 | +37.20 | 0.431 | 5.06 | 3.0 | 14.5 | 9.72 | 5.89 |
| 800k | **1000** | 95.4 | 81.7 | 1182 | 0.189 | 19.9 | 6.4 | 134.5 | +37.28 | 0.442 | 4.99 | 2.7 | 13.7 | 9.11 | 5.82 |
| 900k | 200 | 95.0 | **70.5** | 1224 | 0.355 | 33.4 | 8.9 | 107.1 | +27.46 | 0.420 | 5.13 | 2.5 | 24.5 | 12.77 | 7.42 |
| 1000k | **1000** | 94.0 | 78.9 | 1257 | 0.170 | 14.9 | 18.8 | 140.6 | +32.57 | 0.465 | 5.30 | 2.4 | 15.1 | 10.86 | 6.07 |

The 200-episode sweep rows for 400k and 500k (85.5 / 85.5 clean) were confirmed at 1000
episodes (86.3 / 85.4) — the sweep ranking held. Note the sign-flip rate rising monotonically
0.236 → 0.465 with training while clean share falls after 400k: the same "chatter is learned,
not explored" pattern dh20 reported (0.219 → 0.436), at the same `d_heading`.

### Optimizer diagnostics (held-out fresh rollouts, never the saved buffer)

One fixed **4,096-transition** batch drawn with `default_rng(0)` from **8,192 post-training
rollout steps on seed 7** (two 80-episode collections, one under `ckpt_300000` and one under
`model.zip`, pooled), scored against every checkpoint's own critic, target critic, actor and
entropy coefficient with `gamma=0.99`:

| step | ent coef | \|TD\| mean | \|TD\| median | mean Q (min twin) | twin spread | ‖actor‖ | ‖critic‖ | mean \|a\| | seed-42 clean % |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100k | 0.0875 | 3.935 | 2.883 | −10.25 | 5.168 | 44.4 | 72.2 | 0.580 | 69.5 |
| 200k | 0.0393 | 2.088 | 1.273 | +14.01 | 2.575 | 57.2 | 78.6 | 0.551 | 79.0 |
| 300k | 0.0328 | **1.760** | **1.012** | +16.47 | **2.477** | 66.6 | 90.1 | **0.239** | 84.5 |
| 400k | 0.0292 | 2.053 | 1.044 | +17.69 | 2.871 | 75.2 | 104.9 | 0.601 | **86.3** |
| 500k | 0.0284 | 1.794 | 0.920 | +19.08 | 2.529 | 83.2 | 118.9 | 0.601 | 85.4 |
| 600k | 0.0283 | 2.222 | 1.011 | **+19.99** | 2.984 | 90.3 | 132.0 | 0.617 | 81.5 |
| 700k | 0.0493 | 2.717 | 1.220 | +15.10 | 4.001 | 96.8 | 149.2 | 0.616 | 80.5 |
| 800k | 0.0511 | 3.226 | 1.318 | +12.10 | 4.451 | 103.1 | 163.0 | 0.631 | 81.7 |
| 900k | 0.0420 | 3.421 | 1.132 | +13.89 | 4.875 | 109.6 | 172.6 | 0.624 | 70.5 |
| 1000k | **0.0754** | **4.033** | 1.562 | +9.00 | **5.508** | 115.6 | 186.1 | 0.635 | 78.9 |

Unlike dh20's buffer-based table, nothing here is in-sample for the final checkpoint, so the
endpoint is readable: |TD| and twin spread both reach their *worst post-100k values at 1M*,
the entropy coefficient is 2.7× its 500k minimum, and both weight norms have roughly tripled
with no weight decay configured. The behavioural decay (clean 86.3% at 400k → 78.9% at 1M) and
the critic decay are concurrent. dh20's held-out equivalent was not measured; its
buffer-based numbers are not comparable and its report flagged the endpoint as optimistically
biased.

Policy churn on the fixed observation batch, mean |Δa| between consecutive checkpoints:
0.505 / 0.528 / 0.563 / 0.467 / 0.482 / 0.427 / 0.479 / 0.505 / 0.495 (100k→1M), with
action correlation 0.47 / 0.26 / 0.27 / 0.54 / 0.52 / 0.62 / 0.57 / 0.52 / 0.52. Churn does
not decline with training. `ckpt_300000` is also the one checkpoint with a *gentle* actor
(mean |a| 0.239 vs 0.55–0.64 everywhere else), and every other checkpoint sits ~0.57–0.62
away from it in action space.

### Control quality and failure anatomy (`ckpt_300000`, 1000 episodes; 17 traced episodes, 4,319 steps)

| quantity | successes | timeouts | all | dh20 `ckpt_700000` (all) |
|---|---:|---:|---:|---:|
| action sign flips per consecutive decision | — | — | **0.390** | 0.405 |
| mean \|Δheading\| per step | — | — | **4.56°** | 4.75° |
| mean \|action\| | 0.226 | 0.406 | 0.233 | 0.242 |
| action saturation (\|a\|>0.99) | — | — | 0.8% | 2.5% |
| steps that increase distance to goal | 4.7% | **41.5%** | — | 6.9% / 46.4% |
| blocked fraction of decisions | 0.245 (clean) | 0.948 | 0.317 | not in dh20's CSV |
| min clearance on clean goals, median | 9.44 km (400k) | — | — | not in dh20's CSV |

Failure anatomy, `ckpt_300000`: **26 of 37 timeouts never see an unblocked line to the goal**
(`blocked_frac = 1.000`) against **0 of 845** clean goals; **100%** of timeouts integrate
>360° of heading; **0 of 37** ever reach the 5 km capture radius and only 5 come within 20 km;
mean closest approach **63.8 km**; timeouts start **139.9 km** from goal against 134.7 km
overall. Traced per-step (`traces_ckpt300000_17ep.csv`): obstacle-trapped-timeout steps show
the nearest arc wider than 150° on **34.8%** of steps (clean goals: 2.1%) and action
saturation at **15.1%** (clean goals: 1.4%). The `_arc` degeneracy — viewpoint inside the
hull, both tangents collapse onto the nearest-point bearing and width → 0 — fires on **3.8%**
of timeout steps and **0.0%** of clean-goal steps, and on **25.4%** of goal-via-violation
steps (by design: that is the inside-the-obstacle escape-bearing fallback).

### Reward decomposition, `ckpt_300000`, mean per-episode contribution

| class | reach | progress | clearance | restricted | sector | time | total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Goal, clean | +50.00 | +6.44 | **−0.37** | 0 | 0 | −1.04 | +55.03 |
| Goal, via violation | +50.00 | +6.80 | −3.55 | −38.96 | −29.34 | −1.45 | −16.50 |
| Timeout, drifting | 0 | +2.56 | −1.02 | 0 | 0 | −3.00 | −1.47 |
| Timeout, trapped | 0 | +4.50 | −12.18 | −214.96 | 0 | −3.00 | −225.22 |
| Timeout, left sector | 0 | +1.85 | −5.52 | −79.38 | −178.25 | −3.00 | −264.30 |
| **overall** | **+48.15** | +6.36 | −0.92 | −7.49 | −4.18 | −1.16 | **+40.76** |

`clearance_sum` is exactly zero in **64.3%** of clean-goal episodes (dh20: 81.6% — arcs
spends more time in the band, consistent with tighter routing) and the clearance term costs
**−0.37** against progress's **+6.44** there. The reward still ranks a clean timeout
(**−1.47**) above a violating goal (**−16.50**), so the goal bonus is not buying
corner-cutting. Spearman of `total_reward` against the scored metrics: restricted time
**−0.485**, clearance sum −0.612, progress +0.538, goal +0.303, sector time −0.329, detour
−0.387, excess-over-floor **−0.309**, flight time −0.053 (ns, p=0.097), **intrusion time
+0.165** (p=1.6e-07). Everything is aligned with the objective except intrusion time, which
this MDP cannot see — the inherited defect, slightly milder than dh20's +0.230.

## Recommendations

**Verified by this run (keep):**

1. **Keep `ArcObstacleObservation`.** It is the second unambiguous win in the lineage after
   the polygon encoding: +9.3 pp clean, +2.3 pp goal, −11.0 s RA time, −0.147 RA events,
   −66 s flight time, all against an otherwise byte-identical configuration. The sensitivity
   probe proves the channels are load-bearing rather than correlated with luck.
2. **Keep the disjoint-seed selection protocol** (`eval_seed=43`, report on seed 42). It cost
   1.8 pp of pick quality (its 300k pick ranks 3rd of 10 on seed 42) and removed the +1.6–2.6
   pp reporting bias dh20 documented. Spearman between the two streams' clean-goal ranking is
   0.817 (p=0.004), so 100 episodes of a held-out seed is enough to rank checkpoints.
3. **Ship `ckpt_400000_steps.zip`**, and update `envs/mdps/README.md`'s "current best" row.
   `best_model.zip` (300k) is a defensible alternative within noise; `model.zip` is not.

**Already measured, act on it:**

4. **Cap the next run at 500k.** Convergence is at ~175k, the seed-42 peak is at 400k, and
   from 500k the training-log clean-goal slope is **−1.77 pp per 100k** (p<1e-4) while
   held-out |TD| rises 1.79 → 4.03 and both weight norms triple. 600k of this run's 1M steps
   bought nothing and ~500k cost ~7 pp of clean share. At 123 fps that is **~68 minutes of
   compute per run** recovered, and a 50k checkpoint grid over 500k costs the same ten
   evaluations this run spent on a 100k grid over 1M.
5. **Add weight decay or gradient clipping before the next long run.** Actor norm 44 → 116
   and critic norm 72 → 186 monotone, with `ent_coef` turning back up from 0.0283 (500k) to
   0.0754 (1M) and mean |a| on a fixed batch going 0.239 → 0.635. These are three independent
   signatures of the same late-training divergence, and they are the mechanism behind "the
   final checkpoint is beaten in every run" (now five for five). This is a proposal, not a
   verified fix — it has never been tried in this lineage.

**Proposals (not yet tested), in priority order:**

6. **Buffer the tangents ("graze angles") — this is the obvious next single-variable
   ablation.** The entry signature is unchanged (100% of entries inside 1.5 km, true margin
   0.296 km one decision before) because the tangents mark where the obstacle *ends*, which
   is not a flyable heading. My tangent heuristic makes the same mistake and pays the same
   way: it is path-optimal (+0.28 pp median excess) but only 77.1% clean with 44.4 s of RA
   time. Offsetting each tangent outward by a margin — 1.5–2 km is one to two decision steps
   of lateral travel at `d_heading=20` — should convert path efficiency into clean flights
   without touching the reward. `nav_arcs.py`'s own docstring names this as the follow-up.
7. **Attack the trapped timeouts at the observation, again.** 26 of 37 timeouts never see an
   unblocked line, the nearest arc exceeds 150° on a third of their steps, and the arc
   degenerates to width 0 exactly when the agent is inside a hull concavity. The arcs tell
   the agent *where one obstacle ends*; they do not tell it where a **gap between merged
   obstacles** is. Supplying the merged free-arc union directly (the union-of-blocked-arcs
   computation `nav_arcs.py`'s docstring describes, done in the env rather than left to the
   network) is the natural next step, and it is cheap: the polygons are already in memory and
   the union is interval arithmetic. The population is small (3.7% of episodes) but it is the
   whole residual timeout mass.
8. **Do not spend another run on the clearance term.** Clear-line excess is unmoved across
   the three measured runs (dh20 +7.67, arcs +7.02, clearpath +5.80 pp mean; medians 3.50 /
   3.52 / 2.95) and the clearance term costs −0.37 per clean
   episode against progress's +6.44. The 5 km band is a local gradient at 25.2% sector
   coverage, measured for the fourth time. The lever on path efficiency is the observation
   (item 6), not the weight.
9. **Keep reporting hold-course, and lead the submission with the clean-flight share.**
   Hold-course still wins goal rate (100.0% vs 97.2%) and flight time (852 s vs 1158 s). The
   honest argument is now **86.3% fully clean flights against 43.7%**, a **90% reduction in
   restricted-area time** (13.22 s vs 129.91 s) and an **83% reduction in RA events**, for
   −2.8 pp of goal rate and +307 s. Every leg of that trade is better than dh20's.

## Still open

- **Why the clear-line excess is completely immovable.** Three measured runs, three
  encodings: dh20 **+7.67**, clearpath **+5.80**, arcs `ckpt_400000` **+7.02** pp mean, with
  the median stuck at 3.50 / 2.95 / 3.52 pp — on scenarios where the optimal action is "fly
  straight" and hold-course scores +0.07 pp. The
  policy adds ~3.5% of path on episodes that need none. I did not isolate whether that is the
  clearance band pushing it off the straight line, residual chatter (4.56°/step costs ~0.3 pp
  by the dh20 arithmetic, not 3.5), or an actor bias; the three are separable with a
  zero-`w_clearance` ablation and I did not run one.
- **Whether `ckpt_400000`, `ckpt_300000` or `ckpt_500000` is genuinely best.** All pairwise
  differences are insignificant at n=1000 (p=0.11–0.56). Separating them needs either more
  episodes of a held-out seed or a finer checkpoint grid; the 100k grid cannot locate the peak.
- **Whether the arcs would survive a buffered variant without losing the safety gain.** Item 6
  is a hypothesis with a mechanism, not a result.
- **dh20's minimum-clearance and band-occupancy distributions.** Its persisted CSVs carry no
  `min_clearance_km`, so the "clean flights fly closer to obstacles" comparison rests on
  `clearance_sum` (1.83 vs 0.91) rather than on a clearance distribution, and dh20's
  checkpoints can no longer be loaded to fill the gap (`nav_heading.py` gained a 13th key).
- **Whether the 900k dip is recoverable or a basin.** It reproduces on both seeds and partially
  recovers by 1M, which fits the churn picture, but I have only a 100k grid around it.
- **Whether any of this transfers to the multi-agent env.** Not exercised.

## Provenance

**Logs.** `logs/sac_nav_arcs/training.csv` — 8,010 episodes, one continuous segment, timesteps
300→999,959, both columns monotone. No `training_from_*.csv` and no
`artifacts/logs/sac_nav_arcs/` exist (both checked). `logs/sac_nav_arcs_stdout.log` supplied
`time_elapsed`, `fps` and the last `actor_loss`/`critic_loss`/`ent_coef` values. dh20's
training-progression rows were **recomputed by me** from `logs/sac_nav_dh20/training.csv` with
the same script.

**Checkpoints.** `artifacts/sac_nav_arcs/checkpoints/` — 10 files, `ckpt_100000` …
`ckpt_1000000`, plus `best_model.zip` (byte-identical to `ckpt_300000`) and `model.zip`. Six
models were run at **1000 episodes** (`ckpt_300000`, `ckpt_400000`, `ckpt_500000`,
`ckpt_600000`, `ckpt_800000`, `model.zip`); the remaining four (`ckpt_100000`, `ckpt_200000`,
`ckpt_700000`, `ckpt_900000`) at **200 episodes**. `ckpt_1000000` was not run separately — it
is `model.zip` one gradient step earlier (verified by `_n_updates` and actor weight sum).
`ckpt_400000` and `ckpt_500000` were promoted from 200 to 1000 episodes *after* the sweep
showed them leading, which is the one place this analysis chose what to measure based on what
it had already seen; both rankings held.

**Protocol.** One BlueSky process per model (the process-global-singleton constraint),
`deterministic=True`, `SDL_VIDEODRIVER=dummy`, `render_mode=None`, seed 42 set on the first
reset only and the RNG stream then continued, on the unmodified `core/scenario.py` generator
through `NavArcsEnv` built from `artifacts/sac_nav_arcs/config.json`. 14 rollout processes in
total. No env, MDP, trainer or config source was modified; every analysis script lived in a
scratchpad outside the repo.

**Selection vs reporting.** In-training selection ran every 100k steps on **100 episodes of
seed 43** in a subprocess (`experiments/trainers/callbacks.py::SubprocessEvalCallback` →
`experiments/eval_checkpoint.py`), recorded in `artifacts/sac_nav_arcs/eval_log.csv`, and
copied step 300000 to `best_model.zip` by clean-goal rate. **Everything reported here is on
the official seed-42 first-1000, a disjoint episode stream.** The two are compared in
Conclusions and in Recommendation 2; no number in this report is selected on the episodes it
is reported on.

**Baselines.** Hold-course (zero action) at **1000 episodes**, same protocol, same
config-built env — and it reproduces `sac_nav_dh20`'s persisted hold-course run **bit-for-bit
on all 1000 episodes** across `waypoint_reached`, `flight_time`, `intrusion_events`,
`intrusion_time`, `restricted_area_events`, `time_in_restricted_area`, `sector_exit_events`,
`time_outside_sector`, `path_km`, `start_goal_km` and `n_steps`. Straight-to-goal was **not**
re-run: dh20 established it reproduces hold-course to within noise because the generator spawns
the agent on the goal bearing. The **tangent heuristic is my own implementation written for
this report** (steer at the nearer convex-hull tangent of the nearest union blob that blocks
the straight line, zero margin, else steer at the goal; 1000 episodes) and is **not** the
heuristic quoted in the run brief and in `nav_arcs.py`'s docstring (+6.90 pp mean / +4.25 pp
median). Mine scores +0.83 / +0.28, so the two are different rules and the brief's figure
should not be read as a reproduction of mine.

**Comparison figures.** dh20 `ckpt_700000` and clearpath `ckpt_500000` columns are
**re-measured by me** from `experiments/reports/data/sac_nav_dh20/eval_ckpt700000_1000ep.csv`
and `experiments/reports/data/sac_nav_clearpath/eval_ckpt500000_1000ep.csv` (identical
protocol, identical seed-42 stream, same analysis script), not copied from their reports; my
recomputation reproduces both reports' tables exactly, including dh20's excess-over-floor row
(+25.40 pp mean / +14.28 pp median blocked-line) to two decimals. **Their checkpoints were not
re-run** and cannot be: `nav_heading.py` has since gained a 13th observation key. Three figures
*are* cited rather than measured: dh20's entry margin **0.38 km** with 100% of entries inside
1.5 km, dh20's **43/43** non-returning sector exits (flagged as unverified in
`envs/mdps/README.md`), and clearpath's clear-path-bit sensitivity **0.607 vs 0.192** — all
from their reports, all on their own throwaway harnesses, so matched by description rather
than by shared code.

**Geometric floors.** `experiments/reports/data/geometric_floors_seed42.csv`, 1000 rows,
**reused unchanged, not recomputed**. Validation quoted from `sac_nav_clearpath.md`: straight
line blocked on 56.6%, clear-line floor −4.00%, mean trip 134.6 km. Episodes **269 and 391**
have non-finite `floor_pct` and are excluded from every floor and excess statistic here. My
end-to-end calibration check reproduces that report's: hold-course excess **+0.07 pp** mean and
median against its own clear-line floor.

**Recomputed offline.** SAC losses were never logged (no `tensorboard_log`, no `Monitor`); the
stdout dump carries only the last few `actor_loss`/`critic_loss` values. Critic error, mean Q,
twin spread, weight norms, entropy coefficients, policy churn and the observation-sensitivity
probe were all recomputed by me from the zips. The critic batch is **held-out**: 4,096
transitions drawn with `default_rng(0)` from 8,192 fresh post-training rollout steps on
**seed 7**, pooled from a `ckpt_300000` collection and a `model.zip` collection.
`artifacts/sac_nav_arcs/model_replay_buffer.pkl` (133 MB, holding only the last 100,000
transitions, i.e. steps 900k–1M) was **deliberately not used** — it is in-sample for the final
checkpoint and inverted a previous report's conclusion. The sensitivity batch is 3,304 states
sampled every 3rd step from the same seed-7 `ckpt_300000` rollout; it is the shipped policy's
own state distribution, which favours the shipped checkpoint slightly on "on-distribution"
grounds, and all four checkpoints were probed on the identical batch.

**Geometry.** Sector area, obstacle polygon area, convex-hull inflation, clearance-band
coverage and subtended-width distributions measured over **400 freshly generated scenarios**
at `n_obstacles=5, n_intruders=10`, seeded `default_rng(42)`, in pure shapely/numpy with no
BlueSky, and 3,200 random in-sector, outside-obstacle viewpoints for the angular statistics.

**Traces.** Per-step traces (position, heading, action, distance-to-goal, min clearance,
observed nearest signed distance, observed nearest arc width, blocked-line flag, and the
running scored metrics) for **17 episodes / 4,319 steps** of `ckpt_300000`, chosen to cover
every outcome class and both tails of the excess distribution:
`experiments/reports/data/sac_nav_arcs/traces_ckpt300000_17ep.csv`. Trace-derived shares
(width>150°, degenerate-arc rate, per-class saturation) rest on 3 episodes per failure class —
the smallest sample behind any claim in this report — and are offered as mechanism, not as
population estimates; the per-episode aggregates they are consistent with (`blocked_frac`,
`hdg_abs_integral`, `min_clearance_km`) come from the full 1000-episode runs.

**Entry margins.** `entries_*.csv` record, for every restricted-area entry, the nearest
obstacle's observed signed distance two decisions before and its true signed distance one
decision before. The "one decision before" figure (0.296 km mean for `ckpt_400000`) is the one
comparable to dh20's reported 0.38 km; because dh20's harness is gone, the convention match is
by description. Both figures are reported in the Conclusions to make the ambiguity visible.

**Reward decomposition.** Reconstructed from logged metrics × the weights recorded in
`artifacts/sac_nav_arcs/config.json`, with `progress_sum` and `clearance_sum` accumulated
per decision step by the rollout harness. Residual mean |·| 0.005 over 1000 episodes with
99.9% of episodes exact to <0.01; the 0.1% that differ do so by exactly 5.0, the terminal-step
restricted-area-event artifact both previous reports also saw.

**Not measured.** Sector-exit recovery rate (the dh20/clearpath contradiction) — I logged
`frac_steps_inside_sector` but with only 9 traced sector exits I cannot adjudicate 43/0 vs
55/55, so I report nothing. dh20's held-out critic diagnostics (its table is buffer-based and
not comparable). dh20's and clearpath's min-clearance distributions (columns absent, models
unloadable). Any multi-agent transfer.

**Per-episode data.** `experiments/reports/data/sac_nav_arcs/` — six `eval_*_1000ep.csv`
(`ckpt300000`, `ckpt400000`, `ckpt500000`, `ckpt600000`, `ckpt800000`, `model`) plus
`eval_holdcourse_1000ep.csv` and `eval_tangent_1000ep.csv`, four `sweep42_ckpt*.csv` at 200
episodes, eight `entries_*.csv`, one trace file, and five `summary_*` roll-ups
(scored metrics, checkpoint sweep, excess over floor, training blocks, optimizer diagnostics,
observation sensitivity). The `eval_*` schema is a superset of
`experiments/reports/data/sac_nav_dh20/eval_ckpt700000_1000ep.csv`, so the runs join on
`episode_index`; the added columns are `blocked_steps`, `blocked_frac`, `longest_blocked_run`,
`min_clearance_km`, `mean_clearance_km`, `steps_within_1km`, `steps_within_2km`,
`mean_arc_width_deg`, `max_arc_width_deg`, `mean_nearest_signed_km`, `hdg_abs_integral`,
`n_ra_entries`, `entry_margin_min_km`, `entry_margin_mean_km`, `frac_steps_inside_sector`.
