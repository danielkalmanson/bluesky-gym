# sac_nav_arcs_buf — 500k-step SAC, single-variable ablation of `sac_nav_arcs`: tangents dilated by 5 km


**Verdict.** The hypothesis is falsified, cleanly and on its own primary metric. Dilating the
reported tangent by the clearance band did **not** move blocked-line path excess — paired on the
339 episodes clean under both policies, excess over the geometric floor changes by **+0.15 pp
mean / +0.02 pp median (Wilcoxon p=0.755)** against `sac_nav_arcs` `ckpt_400000` — and it cost
**4.0 pp of clean-goal share (86.3% → 82.3%, p=0.014; paired 65 episodes gained, 105 lost,
p=0.0027)** and **56% more restricted-area entries (0.142 → 0.221 per episode, p=0.016)**. **Do
not ship it: keep `artifacts/sac_nav_arcs/checkpoints/ckpt_400000_steps.zip`.** The one thing
that worked is the cost side the brief asked about: clean flights now keep real margin — flights
passing inside 1 km fall **14.4% → 6.4%** and the p10 minimum clearance rises **0.74 → 1.51 km**
— so the buffer did exactly what it was designed to do to the *observation* and the policy did
exactly what it was designed to do with it, and path efficiency did not follow. The measured
mechanism for the loss is that the same dilation **tripled the share of states where the nearest
obstacle's reported arc exceeds 150°** (3.76% → 11.22%, and 10.8% → 34.8% in the 5–10 km band),
i.e. it bought margin by throwing away the steering information in exactly the close-in regime
where it is needed. On trends: the run converged **later** than any of the five before it
(rolling clean-goal within 2 pp of plateau at **262,530 steps** vs arcs' 176,807), was **flat,
not declining, from 300k** (clean-goal slope +0.21 pp/100k, p=0.89), and every held-out critic
diagnostic is at its best of the run at 500k — but the matched control kills the "so train
longer" reading: **`sac_nav_arcs` restricted to its own first 500k has the same flat-after-300k
shape (+0.05 pp/100k, p=0.97)**, and its documented −1.05 pp/100k decline lives entirely in
500k–1M. 500k was the right budget; 1M is not justified by anything measured here.

## Conclusions

- **The primary question is answered negative, and it is the headline.** Excess over the
  per-scenario visibility-graph floor, clean goals only, blocked line: `ckpt_500000`
  **+20.02 pp mean / +10.17 median** against arcs `ckpt_400000` **+23.15 / +10.08** and arcs
  `ckpt_500000` **+17.01 / +7.91**. Paired on the episodes clean under both (the only unbiased
  comparison): vs arcs `ckpt_400000` n=339, **Δ +0.15 mean / +0.02 median, p=0.755** — a
  statistical zero; vs arcs `ckpt_500000` n=341, **Δ +4.45 / +2.30, p=2.6e-10** — significantly
  *worse*. The clear-line excess also did not improve: **+9.24 / +3.91** against arcs
  `ckpt_400000`'s +7.02 / +3.52 (paired +2.48 mean / +0.33 median, p=0.079). The flown one-step
  tangent heuristic still sits at **+0.83 / +0.28**. Making the reported tangent flyable moved
  the policy's path by nothing measurable.
- **So the policy is not choosing margin over distance because the efficient line clips.** That
  was the run's stated mechanism and it is now excluded: when the reported bearing *is* flyable,
  the policy flies it with more margin (sub-1 km passes halve) and the same amount of extra
  path. Whatever caps path efficiency on blocked-line scenarios is neither the absence of extent
  information (`sac_nav_arcs` settled that) nor the absence of a pre-applied margin on it. This
  reframes the next shaping question: the residual is not "the agent cannot see a flyable
  tangent", it is "the agent does not value 15 pp of path at all" — see **What this implies for
  the next run**.
- **It cost clean share, and the loss is concentrated exactly where the dilation bites.** 1000
  seed-42 episodes, `ckpt_500000` vs arcs `ckpt_400000`: clean **82.3% vs 86.3%** (p=0.014,
  paired 65 gained / 105 lost, p=0.0027), goal **96.3% vs 97.2%** (p=0.257), RA events **0.221
  vs 0.142** (p=0.016), RA time **17.55 s vs 13.22 s** (p=0.284), flight time 1162 s vs 1158 s
  (p=0.869), reward +40.57 vs +41.30 (p=0.779). Sector time is the one metric that improved
  (**3.28 s vs 7.87 s**, p=0.013). The 105 lost episodes are **91.4% blocked-line** against a
  56.6% base rate, and under `buf` they carry a mean observed arc of **108.8°** (max 169.6°)
  against **98.5°** (max 141.8°) under `arcs` on the same scenarios.
- **The cost side moved in the intended direction — this part of the hypothesis is confirmed.**
  Minimum clearance on clean goals, `ckpt_500000` vs arcs `ckpt_400000`: fraction of flights
  inside 1 km **6.4% vs 14.4%**, inside 2 km **14.2% vs 22.8%**, p10 **1.51 vs 0.74 km**, steps
  spent inside 1 km **0.17 vs 0.31**. Median minimum clearance is flat (9.49 vs 9.44 km). So on
  the flights it completes cleanly the policy stopped grazing. But the entries it does make are
  the same graze as before, just more of them: 219 entries vs 142, true nearest-polygon margin
  one decision before **0.218 km vs 0.296 km**, **71.2% vs 66.2%** of entries inside 1.5 km.
- **Measured mechanism for the loss: the dilation saturates the arc.** On 5,000 seed-7 states
  under `ckpt_500000`, with both encodings computed from the same live BlueSky state, the
  dilation widens the nearest obstacle's reported arc by **+12.35° median** (+14.45 mean, p90
  +26.63°, 96.5% of states widened by >5°; per-tangent **±5.07° / −5.29° median**, which
  reconciles with the config's pre-launch "+6.2° median" — that figure is per tangent, mine is
  the total width). Measured again on `sac_nav_arcs`'s own trajectories it is **+12.02° median**,
  so this is not a flight-path artefact. The price: the share of states whose nearest arc exceeds
  **150°** goes **3.76% → 11.22%** (×2.98) on `buf` trajectories and **5.42% → 13.62%** on `arcs`
  trajectories, and in the 5–10 km clearance band **10.8% → 34.8%**. The `sac_nav_arcs` report
  established that >150° arcs are the signature of the stuck regime (34.8% of obstacle-trapped
  timeout steps vs 2.1% of clean-goal steps). Buffering moved ordinary approach states into that
  regime. The implementation's 180°-singularity fallback to the raw arc is **not** the mechanism:
  it fires on 0.04% of nearest-slot observations and 0.01% over all five slots, and the
  degenerate-arc rate is identical at both settings (0.0035).
- **The policy does read the buffered channel — at exactly the strength the arcs policy reads
  the same perturbation, which is the point.** On the 5,000-state dual batch, swapping the
  buffered arcs for the raw arcs moves `ckpt_500000`'s deterministic action by **|Δa| = 0.193**
  (0.256 on blocked-line states, 0.153 on clear-line), against **0.274** for a 10° goal-bearing
  rotation and **0.572** for zeroing the arcs outright — ratio to the goal baseline **0.70**.
  `sac_nav_arcs` `ckpt_400000`, which never saw a dilated tangent, responds to the identical
  swap with |Δa| = 0.130 against a 0.177 goal baseline — ratio **0.73**. `buf`'s own earlier
  checkpoints: 0.82 (300k), 0.71 (400k). So the buffered channel is used as a graded geometric
  input, but the run did not learn a *different* reading of it than the policy trained on raw
  tangents already had. Buffering changed what the number means, not how the network uses it.
  On the separate 4,096-state probe batch the standard arcs ordering is intact and unchanged:
  collapse-tangents-to-point **0.612**, zero-all-new **0.577**, zero-all-widths **0.344**, rotate
  nearest tangents 10° **0.178**, _calibration_ goal bearing 10° **0.273**, old point bearing 10°
  **0.061**, nearest signed distance −1 km **0.010**.
- **Trend 1 — this run converged later than any of the five before it.** Rolling-median(200)
  return reaches within 3% of its 54.84 plateau at step **142,228** (arcs 91,710; dh20 81,170);
  rolling goal rate within 2 pp of its 97.5% plateau at **218,370** (arcs 174,360); rolling
  clean-goal within 2 pp of its 83.0% plateau at **262,530** (arcs 176,807). Against the
  five-run prior of 100–175k this is **~90k steps late on the metric the lineage cares about**.
  The 50k training blocks show where it went: `buf` trails `arcs` by **43 pp of clean share at
  the 50k block (9.8% vs 53.0%)**, 19 pp at 100k, 9 pp at 150k, 6 pp at 200k, 2 pp at 250k, and
  then crosses over (350k: 85.0% vs 81.6%; 450k: 84.1% vs 84.9%). Buffering cost sample
  efficiency and reached the same plateau.
- **Trend 2 — flat from 300k, not declining; but the matched control says that is not evidence
  for a longer run.** Training-log slopes: from 200k clean-goal **+2.46 pp/100k (p=0.0054)**,
  return +2.63 (p=0.021); from 250k **+1.22 (p=0.280)**; from 300k **+0.21 (p=0.894)**; from
  350k −0.70 (p=0.769). Nothing is declining, which is new — `sac_nav_arcs` over its full 1M ran
  at **−1.05 pp/100k (p<1e-4)** from 200k. But recomputing arcs **on its first 500k only** gives
  from 200k +1.72 (p=0.040), from 250k +1.26 (p=0.244), from 300k **+0.05 (p=0.972)** — the same
  flat-after-300k shape. **Arcs' decline is a property of its 500k–1M tail, not of its first
  500k.** This run therefore gives no independent evidence that training past 500k would help,
  and arcs' own tail is direct evidence that it hurts.
- **Trend 3 — the final checkpoint "won" on seed 43 and is a statistical tie on seed 42.** The
  seed-43 pick was step 500000 (86.0% clean / 97.0% goal), the first time in six runs the last
  checkpoint was selected. On the seed-42 first-1000 it ranks **2nd of 10 at 82.3%**, behind the
  200-episode read of `ckpt_350000` (84.5%) — which fell to **82.5% at 1000 episodes**, i.e. a
  tie. Within-run pairwise at n=1000: 500k vs 350k clean **−0.2 pp, p=0.907** (paired 92 gained /
  94 lost, p=0.942); 500k vs 400k **+0.9 pp, p=0.602**; 500k vs 300k **+2.5 pp, p=0.154**. So
  **350k / 400k / 500k are a tied plateau** and `ckpt_500000` is its point-estimate leader
  (best RA time 17.55 s, best blocked-line excess +10.17 median, best reward +40.57). "The last
  checkpoint finally wasn't beaten" is true; "it won" is not supported.
- **Trend 4 — the optimizer is in its healthiest state of the run at 500k, with no sign of the
  late-training divergence arcs showed.** One fixed 4,096-transition batch from 8,192 **fresh
  post-training seed-7 rollout steps** (never the saved buffer), scored against every checkpoint:
  mean |TD| falls **monotonically 7.235 (50k) → 1.637 (500k)**, twin-critic spread **9.675 →
  2.354**, mean Q **−57.44 → +19.14**, auto-entropy coefficient **0.1171 → 0.0295** with no late
  rise (arcs went 0.0283 at 500k → 0.0754 at 1M). Weight norms grow monotonically with no weight
  decay configured — actor **35.0 → 83.4**, critic **67.2 → 111.7** — which is the same drift
  arcs had at the same step (83.2 / 118.9). Policy churn on a fixed batch never settles: |Δa|
  between consecutive checkpoints stays at **0.42–0.58** with action correlation 0.32–0.60, as in
  every previous run.
- **The residual gap to the 99.8% geometric ceiling is 17.5 pp, and 14.0 pp of it is
  goal-via-violation.** `ckpt_500000`, 1000 episodes: clean **82.3%**, goal-via-violation
  **14.0%** (RA-only **10.9%**, sector **3.1%**), timeouts **3.7%** (drift 2.3%,
  obstacle-trapped 1.1%, left-sector 0.3%), geometrically impossible **0.2%**. Arcs `ckpt_400000`
  on the same stream: 86.3 / 10.9 (6.8 + 4.1) / 2.8 / 0.2. The whole regression is in the
  RA-only violating-goal class (**6.8% → 10.9%**) plus 0.9 pp of timeouts.
- **The violating share is shrinking in training but has stopped shrinking on held-out
  scenarios.** Among training goals the violating fraction falls **20.9% (200k block) → 13.6%
  (450k block)**, which is undertraining rather than a structural floor. But the seed-42 sweep
  flattens from 350k (clean 82.5 / 81.4 / 79.5 / 82.3 at 350k/400k/450k/500k), so the shrinkage
  does not survive as held-out progress. Both readings are in the report because they disagree,
  and the held-out one is the one that counts.
- **No reward hacking, and the scoring is provably unperturbed.** Reconstruction from logged
  metrics × the recorded weights matches `total_reward` to <0.01 in **99.9%** of 1000 episodes
  for every model (mean |residual| **0.005**; the exceptions differ by exactly 5.0, the known
  terminal-step restricted-area-event artifact). The clearance term costs **−0.28** per clean
  episode against progress's **+6.44**, and `clearance_sum` is exactly zero in **64.4%** of clean
  goals, so the 5 km band is still a local gradient. Spearman of `total_reward` against the
  scored metrics is aligned everywhere except intrusion time (**+0.190**), the inherited
  traffic-blindness. The reward still ranks a clean timeout (**−1.43**) above a violating goal
  (**−21.89**). And the control is exact: **hold-course under this config reproduces
  `sac_nav_arcs`'s hold-course bit-for-bit on all 1000 episodes** across every scored metric and
  `path_km` to full double precision, so the observation change perturbed neither the scenario
  distribution nor the scoring.
- **Still loses to hold-course on goal rate and flight time, and the submission argument is
  weaker than arcs'.** Hold-course: 100.0% goal, 851.9 s, 0.812 RA events, 129.91 s RA time,
  43.7% clean. `ckpt_500000` trades **−3.7 pp goal and +310 s flight time** for **−112.4 s
  restricted time, −0.591 RA events and +38.6 pp of fully clean flights**. Arcs `ckpt_400000`'s
  trade was −2.8 pp / +307 s for −116.7 s, −0.670 events and **+42.6 pp**. Every leg is worse.

## Reproduction

**Command.** Reconstructed from `artifacts/sac_nav_arcs_buf/config.json` (`written_at`
2026-11-04T19:33:47Z, `git_commit` `55c636b`) and `experiments/configs/sac_nav_arcs_buf.py`:

```bash
python -m experiments.train --config sac_nav_arcs_buf
```

Single continuous segment: one `logs/sac_nav_arcs_buf/training.csv`, episodes 1→3,591, timesteps
300→499,909, monotone in both, no `training_from_*.csv`, no `artifacts/logs/sac_nav_arcs_buf/`,
no resume boundaries (both locations checked). `logs/sac_nav_arcs_buf_stdout.log` reports
`time_elapsed 4806` s at `total_timesteps 499,359`, `fps 103`, last `actor_loss −19.6`,
`critic_loss 1.66`, `ent_coef 0.0293`. Checkpoint mtimes run 21:40→22:53 on a monotone
~8.1 min/50k cadence with no gaps.

**Env** — `NavArcsEnv` built from the recorded `config.json`; `CompetitionEnv` defaults except
`d_heading`: `n_intruders=10, n_obstacles=5, d_heading=20.0, d_speed=20/3` (unused — the MDP
issues no SPD command), `action_frequency=10, episode_time_limit=3000.0, intrusion_distance=5.0,
distance_margin=5.0, ac_spd=150.0 m/s, altitude=350, center=(52.0, 4.0)`. Episode = max 300
decisions. Scenario distribution: `core/scenario.py` defaults (`sector_area_range=(15_000,23_000)`
NM², `obstacle_area_range=(500,1500)` NM², `goal_distance_range=(100,170)` km). **The single
changed kwarg is `tangent_buffer_km=0.0 → 5.0`**; verified present in the recorded
`config.json` and live on the built env (`tangent_buffer_nm = 2.6997840172786174`).

Sector area, obstacle area, obstacle-union coverage and 5 km clearance-band coverage were **not
re-measured** — they are scenario-generator properties, independent of the observation, and
`experiments/envs/mdps/README.md` lists them as standing facts measured four times (16,544 NM²
sector, 649.1 NM² obstacle, 17.4% union coverage, **25.2% band coverage**). The bit-for-bit
hold-course control above is the evidence that the generator is unchanged.

**MDP** — `experiments/envs/mdps/nav_arcs.py::NavArcsEnv`, action `Box(-1,1,(1,), float64)` =
heading only. Observation `Dict` of **17 keys / 86 floats**, static geometry only, no intruder
information. Read out of `model.zip`'s stored `observation_space`:

`cos_drift(1), sin_drift(1), waypoint_distance(1), airspeed(1), obstacle_signed_distance(5),
obstacle_cos_bearing(5), obstacle_sin_bearing(5), obstacle_inside(5), sector_point_distance(12),
sector_point_cos_bearing(12), sector_point_sin_bearing(12), inside_sector(1),
obstacle_left_cos_bearing(5), obstacle_left_sin_bearing(5), obstacle_right_cos_bearing(5),
obstacle_right_sin_bearing(5), obstacle_angular_width(5)`.

Identical in shape to `sac_nav_arcs`'s — the ablation changes the *values* in the five tangent
channels, not the space. **All ten checkpoints' stored spaces match the current MDP exactly and
all ten loaded and were evaluated against today's code** (checked by `==` against the live
`observation_space`).

What the dilation does, in the code that ran (`nav_arcs.py::ArcObstacleObservation.observe`): for
each slot whose hull does not contain the viewpoint, `buf = min(tangent_buffer_nm, 0.5 *
hulls[i].exterior.distance(point))`, then `_arc(..., buffer_nm=buf)` takes the extreme bearings
as `max/min` over vertices of `bearing(v) ± asin(buf/|P−v|)`. So the full 5 km dilation applies
only when the hull is ≥10 km away and is half the clearance below that — it fades continuously to
0 on approach, as the config docstring says. One stale comment in that function claims a `0.9`
factor; the code uses `0.5`, and the docstring immediately above it says "half the hull
clearance", which is what runs.

**Reward and action mapping are `sac_nav_dh20`'s, verified against the recorded config** — every
weight in `artifacts/sac_nav_arcs_buf/config.json` equals the live `NavRewardConfig` field
(checked programmatically; zero mismatches) and equals `sac_nav_arcs`'s:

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
| `clearance_exponent` | `1.0` | linear ramp |
| `w_path_blocked` | `0.0` | term disabled |

The reward reconstruction (mean |residual| 0.005 over 1000 episodes, 99.9% exact) is the
empirical proof that today's `nav_heading.reward` with these weights is the function the run
trained on.

**SAC** (read from the zips, not the config): `MultiInputPolicy`, `policy_kwargs`
`{'use_sde': False}` so `net_arch` is the SB3 default `[256,256]` with 2 critics;
`learning_rate=3e-4` (constant), `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`,
`tau=0.005`, `learning_starts=100`, `train_freq=1 step`, `gradient_steps=1`,
`target_update_interval=1`, `ent_coef="auto"` (target entropy −1.0, final **0.0295**),
`use_sde=False`, `action_noise=None`, `seed=0`. All ten checkpoints carry identical
hyperparameters. `model.zip`: `num_timesteps=500,000`, `_n_updates=499,900`,
`_episode_num=3,591`; `ep_info_buffer` (last 100 episodes) mean return **+40.00**, mean length
**114.6**. From `system_info.txt`: SB3 2.9.0, torch 2.13.0, gymnasium 1.3.0, numpy 2.3.5,
cloudpickle 3.1.2, Python 3.13.4, CPU only, macOS arm64. (`_stable_baselines3_version` is present
as a zip member but reads `None` through `load_from_zip_file`.)

`artifacts/sac_nav_arcs_buf/best_model.zip` is **byte-identical** to
`checkpoints/ckpt_500000_steps.zip` (sha256 prefix `16b27131cf7aa233`) — the seed-43 selection
picked the final checkpoint. `model.zip` is the same model one gradient step later
(`_n_updates` 499,900 vs 499,899; actor `mu.weight` sum −7.814137 vs −7.814017), so **only
`ckpt_500000` was evaluated** and `model.zip` / `best_model.zip` figures are identical to it by
construction.

**Source changes since the run.** None by this analysis. `experiments/envs/mdps/nav_arcs.py`,
`experiments/configs/sac_nav_arcs.py` and `experiments/configs/sac_nav_arcs_buf.py` are
untracked new files, unmodified here. `experiments/envs/mdps/nav_heading.py` has uncommitted
modifications and carries a 13th observation key (`path_to_goal_clear`) added for
`sac_nav_clearpath`, which is why **dh20's and clearpath's checkpoints can no longer be loaded**
and why their figures here are read from their persisted per-episode CSVs rather than re-run.
`nav_arcs.py` spells out its own `OBS_KEYS` and excludes that key, so both arc runs are
unaffected. No env, MDP, trainer or config source was modified; every analysis script lived in a
scratchpad outside the repo.

## Results

### Scored metrics, 1000 episodes of seed 42 (official protocol)

| Metric | **buf ckpt_500000** | buf ckpt_350000 | buf ckpt_400000 | buf ckpt_300000 | **arcs ckpt_400000** | arcs ckpt_500000 | dh20 ckpt_700000 | hold-course | tangent heuristic |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal completion rate [%] | 96.3 ± 18.9 | 96.8 ± 17.6 | 97.4 ± 15.9 | **97.6** ± 15.3 | 97.2 ± 16.5 | 95.9 ± 19.8 | 94.9 ± 22.0 | **100.0** ± 0.0 | **100.0** ± 0.0 |
| Flight time [s] | 1162 ± 540 | 1165 ± 531 | 1149 ± 512 | **1144** ± 493 | 1158 ± 530 | 1139 ± 530 | 1224 ± 599 | **852** ± 135 | 907 ± 186 |
| Intrusion events | 1.557 ± 1.312 | **1.535** ± 1.294 | 1.597 ± 1.318 | 1.557 ± 1.332 | 1.593 ± 1.289 | 1.520 ± 1.282 | 1.607 ± 1.331 | **1.127** ± 1.134 | 1.300 ± 1.171 |
| Intrusion time [s] | 143.6 ± 202.1 | **132.5** ± 174.8 | 142.4 ± 184.5 | 133.8 ± 177.4 | 140.6 ± 174.8 | 133.4 ± 180.1 | 134.5 ± 170.6 | **96.3** ± 146.6 | 114.5 ± 160.3 |
| Restricted-area events | **0.221** ± 0.738 | 0.219 ± 0.694 | 0.222 ± 0.666 | 0.282 ± 0.877 | **0.142** ± 0.730 | 0.166 ± 0.647 | 0.289 ± 1.011 | 0.812 ± 0.885 | 0.335 ± 0.715 |
| Restricted-area time [s] | **17.55** ± 78.53 | 21.18 ± 88.20 | 18.80 ± 75.71 | 20.44 ± 73.13 | **13.22** ± 100.80 | 16.33 ± 98.09 | 24.20 ± 100.88 | 129.91 ± 163.27 | 44.39 ± 112.97 |
| Sector-exit events | 0.047 ± 0.284 | **0.046** ± 0.316 | 0.093 ± 0.493 | 0.067 ± 0.450 | 0.078 ± 0.427 | 0.062 ± 0.498 | 0.091 ± 0.435 | **0.000** | 0.001 ± 0.032 |
| Time outside sector [s] | **3.28** ± 22.61 | 3.42 ± 28.25 | 7.86 ± 44.22 | 3.39 ± 24.35 | 7.87 ± 53.74 | 5.15 ± 41.02 | 6.49 ± 33.05 | **0.00** | 0.09 ± 2.81 |
| _total_reward (not comparable)_ | **+40.57** ± 48.71 | +38.86 ± 56.58 | +38.04 ± 54.10 | +39.18 ± 46.35 | **+41.30** ± 66.17 | +40.17 ± 64.33 | +34.02 ± 66.33 | −17.09 ± 89.15 | +29.28 ± 62.31 |
| **Clean-goal share [%]** | **82.3** | 82.5 | 81.4 | 79.8 | **86.3** | 85.4 | 77.0 | 43.7 | 77.1 |

Episodes with **zero** restricted-area time: hold-course 43.7%, dh20 84.2%, buf `ckpt_300000`
83.9%, buf `ckpt_350000`/`ckpt_400000` 86.0%, buf `ckpt_500000` **87.4%**, arcs `ckpt_400000`
**91.4%**, tangent 77.2%. Episodes with **all** safety metrics at zero including intrusions
(which this MDP cannot see): 9.7% / 13.3% / 16.0% / 16.1% / 16.2% / 16.1% / 16.4% / 19.9%.

**Ship decision.** Within this run, 350k / 400k / 500k are a tied plateau (pairwise p=0.15–0.91)
and `ckpt_500000` is its point-estimate leader. Against the lineage it is **4.0 pp of clean
share worse than the standing best** (p=0.014, paired p=0.0027) with 56% more restricted-area
entries, and it does not win the metric the run was built for. **Ship nothing from this run;
`artifacts/sac_nav_arcs/checkpoints/ckpt_400000_steps.zip` remains the submission.** The one
case for `buf ckpt_500000` is sector behaviour (0.047 events / 3.28 s vs 0.078 / 7.87 s,
p=0.056 / p=0.013), which is not a metric the lineage is losing on.

### Outcome classes, `buf ckpt_500000`, 1000 seed-42 episodes

| outcome | episodes | share | mean return | flight time | restricted t | sector t | clearance cost | detour mean | detour med | closest approach |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal, clean | 823 | **82.3%** | **+55.14** | 1,025 s | 0 s | 0 s | 1.41 | 16.09% | 4.33% | — |
| Goal, via violation — RA only | 109 | **10.9%** | −24.61 | 1,443 s | 131.6 s | 0 s | 27.49 | 63.94% | 46.50% | — |
| Goal, via violation — sector | 31 | **3.1%** | −12.31 | 1,625 s | 17.1 s | 99.2 s | 6.97 | 71.61% | 55.43% | — |
| Timeout, drifting | 23 | 2.3% | −1.43 | 3,000 s | 0 s | 0 s | 3.38 | 218% | 201% | 76.1 km |
| Timeout, obstacle-trapped | 11 | 1.1% | −133.12 | 3,000 s | 225.0 s | 0 s | 38.47 | 238% | 233% | 67.3 km |
| Timeout, left sector | 3 | 0.3% | −81.68 | 3,000 s | 64.7 s | 68.0 s | 17.78 | 241% | 228% | 84.1 km |

Same taxonomy across the three 1000-episode `buf` checkpoints (clean / goal-viol-RA /
goal-viol-sector / TO-drift / TO-trap / TO-sector): `ckpt_300000` 79.8 / 14.9 / 2.9 / 1.6 / 0.4 /
0.4; `ckpt_350000` 82.5 / — / — / — / — / — (aggregate 14.3 goal-viol, 3.2 timeouts);
`ckpt_400000` 81.4 / 11.1 / 4.9 / 0.4 / 1.6 / 0.6; `ckpt_500000` as above. Against the
predecessors on the identical episode stream:

| outcome | dh20 `ckpt_700000` | **arcs `ckpt_400000`** | **buf `ckpt_500000`** | Δ buf vs arcs |
|---|---:|---:|---:|---:|
| Goal, clean | 77.0% | **86.3%** | **82.3%** | **−4.0 pp** |
| Goal, via violation (RA only) | — | 6.8% | 10.9% | **+4.1 pp** |
| Goal, via violation (sector) | — | 4.1% | 3.1% | −1.0 pp |
| Goal, via violation (total) | 17.9% | 10.9% | 14.0% | +3.1 pp |
| Timeouts (total) | 5.1% | 2.8% | 3.7% | +0.9 pp |
| geometrically impossible | 0.2% | 0.2% | 0.2% | 0 |
| overall goal rate | 94.9% | **97.2%** | 96.3% | −0.9 pp |
| overall flight time | 1,224 s | 1,158 s | 1,162 s | +4 s |
| restricted-area time | 24.20 s | **13.22 s** | 17.55 s | +4.33 s |

### The primary question — excess over the geometric floor (clean goals only)

Floor = (optimal obstacle-free path to the 5 km capture disc / straight-line distance − 1) × 100,
per scenario, from `experiments/reports/data/geometric_floors_seed42.csv` (**reused, not
recomputed**). Detour = (`path_km` / `start_goal_km` − 1) × 100 with `path_km` the integrated true
track. Episodes **269 and 391** have non-finite `floor_pct` (goal inside an obstacle,
geometrically impossible) and are excluded from every row, as in the arcs report. Calibration:
hold-course sits at **−3.92%** detour against a **−4.00%** clear-line floor, i.e. **+0.07 pp**
excess mean and median.

| clean-goal flights | dh20 `ckpt_700000` | arcs `ckpt_400000` | arcs `ckpt_500000` | **buf `ckpt_350000`** | **buf `ckpt_400000`** | **buf `ckpt_500000`** | tangent heuristic |
|---|---|---|---|---|---|---|---|
| clear line | +7.67 / +3.50 | **+7.02 / +3.52** | +6.40 / +3.50 | +9.06 / +4.62 | +7.37 / +3.74 | **+9.24 / +3.91** | +0.06 / +0.06 |
| blocked line | +25.40 / +14.28 | **+23.15 / +10.08** | +17.01 / +7.91 | +24.50 / +12.14 | +21.55 / +10.63 | **+20.02 / +10.17** | **+0.83 / +0.28** |
| all clean | +15.71 / +6.93 | +15.15 / +5.83 | +11.72 / +5.40 | +16.56 / +7.31 | +14.18 / +6.30 | **+14.47 / +6.50** | +0.40 / +0.08 |

(mean / median pp. Full table including floors, p90, p99 and every swept checkpoint:
`experiments/reports/data/sac_nav_arcs_buf/summary_excess_over_floor.csv`. The distribution is
heavy-tailed — `ckpt_500000`'s all-clean mean 14.47 pp against a 6.50 pp median and a 151.1 pp
p99 — so the medians carry the story.)

Paired on the episodes clean under **both** policies, which is the only unbiased comparison:

| buf checkpoint | reference | bin | pairs | buf mean/med | ref mean/med | Δ mean | Δ med | Wilcoxon p |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **ckpt_500000** | arcs ckpt_400000 | **blocked** | 339 | 17.96 / 9.29 | 17.80 / 8.86 | **+0.15** | **+0.02** | **0.755** |
| ckpt_500000 | arcs ckpt_400000 | clear | 419 | 9.28 / 3.88 | 6.80 / 3.52 | +2.48 | +0.33 | 0.079 |
| ckpt_500000 | arcs ckpt_500000 | blocked | 341 | 18.30 / 9.58 | 13.84 / 7.31 | **+4.45** | **+2.30** | 2.6e-10 |
| ckpt_500000 | dh20 ckpt_700000 | blocked | 292 | 17.01 / 9.25 | 20.82 / 13.49 | −3.82 | −2.96 | 1.4e-10 |
| ckpt_400000 | arcs ckpt_400000 | blocked | 336 | 19.31 / 10.24 | 18.70 / 8.98 | +0.60 | +0.14 | 0.271 |
| ckpt_350000 | arcs ckpt_400000 | blocked | 341 | 20.96 / 10.97 | 19.40 / 8.99 | +1.56 | +1.23 | 0.028 |
| ckpt_300000 | arcs ckpt_400000 | blocked | 330 | 21.00 / 10.23 | 21.38 / 9.35 | −0.37 | +0.68 | 0.118 |

Every `buf` checkpoint is within noise of, or worse than, arcs `ckpt_400000` on blocked-line
excess, and every one of them is worse than arcs `ckpt_500000`. The only improvement anywhere in
this table is against dh20, i.e. the gain the arcs encoding already delivered.

### Checkpoint sweep (seed 42, deterministic; n=1000 where marked, else 200)

| step | n | goal % | clean % | flight s | RA ev | RA s | sector s | intr s | reward | flip | °/step | goal-viol % | timeout % | min-clear med (km) | frac <1 km | blocked excess mean/med | clear excess mean/med |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50k | 200 | 14.5 | 9.0 | 2831 | 0.965 | 78.6 | 37.0 | 115.1 | −62.43 | 0.199 | 4.08 | 5.5 | 85.5 | 7.58 | 0.000 | 80.82 / 35.28 | 59.91 / 56.46 |
| 100k | 200 | 29.0 | 19.5 | 2592 | 0.570 | 59.4 | 34.9 | 118.2 | −39.40 | 0.188 | 4.15 | 9.5 | 71.0 | 9.02 | 0.026 | 72.77 / 32.78 | 54.57 / 30.98 |
| 150k | 200 | 87.5 | 63.0 | 1506 | 0.505 | 52.9 | 14.7 | 127.2 | +9.47 | 0.229 | 3.91 | 24.5 | 12.5 | 10.58 | 0.079 | 36.52 / 19.37 | 24.57 / 8.18 |
| 200k | 200 | 94.5 | 74.5 | 1229 | 0.225 | 28.7 | 4.3 | 116.3 | +33.31 | 0.265 | 3.78 | 20.0 | 5.5 | 12.21 | 0.067 | 27.36 / 18.02 | 8.99 / 6.73 |
| 250k | 200 | 92.0 | 77.0 | 1269 | 0.195 | 21.5 | 3.2 | 119.7 | +36.32 | 0.325 | 4.22 | 15.0 | 8.0 | 10.06 | 0.052 | 24.22 / 13.48 | 12.89 / 6.51 |
| 300k | **1000** | **97.6** | 79.8 | **1144** | 0.282 | 20.4 | 3.4 | 133.8 | +39.18 | 0.346 | 4.08 | 17.8 | 2.4 | 9.83 | 0.078 | 23.76 / 11.25 | 8.30 / 5.11 |
| **350k** | **1000** | 96.8 | **82.5** | 1165 | 0.219 | 21.2 | 3.4 | **132.5** | +38.86 | 0.362 | 4.13 | 14.3 | 3.2 | 8.54 | 0.074 | 24.50 / 12.14 | 9.06 / 4.62 |
| 400k | **1000** | 97.4 | 81.4 | 1149 | 0.222 | 18.8 | 7.9 | 142.4 | +38.04 | 0.419 | 4.69 | 16.0 | 2.6 | 10.31 | **0.053** | 21.55 / 10.63 | **7.37 / 3.74** |
| 450k | 200 | 97.5 | 79.5 | **1129** | 0.305 | 27.0 | 2.5 | 116.5 | +36.16 | 0.438 | 4.94 | 18.0 | 2.5 | 7.44 | 0.088 | **18.61 / 9.92** | 4.63 / 2.95 |
| **500k** | **1000** | 96.3 | 82.3 | 1162 | **0.221** | **17.5** | **3.3** | 143.6 | **+40.57** | 0.436 | 4.99 | 14.0 | 3.7 | 9.49 | 0.064 | **20.02 / 10.17** | 9.24 / 3.91 |

The 200-episode row for 350k read 84.5% clean and fell to **82.5%** at 1000 episodes — a 2.0 pp
optimistic bias, which is the scale of 200-episode noise and the reason the plateau cannot be
ranked at that sample size. Sign-flip rate rises monotonically **0.199 → 0.436** with training,
as in dh20 (0.219 → 0.436) and arcs (0.236 → 0.465) at the same `d_heading`.

### Trends across training

#### Training log, 50k blocks (`logs/sac_nav_arcs_buf/training.csv`, 3,591 episodes)

| block | 0k | 50k | 100k | 150k | 200k | 250k | 300k | 350k | 400k | 450k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| episodes | 174 | 183 | 265 | 363 | 424 | 429 | 433 | 440 | 433 | 447 |
| mean return | -140.9 | -38.7 | +7.7 | +25.3 | +35.0 | +36.7 | +40.8 | +42.0 | +35.6 | **+44.1** |
| median return | -81.1 | -5.9 | +52.9 | +54.6 | +54.7 | +54.8 | +54.9 | +54.8 | +54.8 | +54.9 |
| goal rate % | 10.3 | 19.1 | 70.2 | 89.3 | 95.8 | 97.7 | 97.0 | **98.0** | 96.3 | 97.3 |
| clean-goal % | 6.3 | 9.8 | 52.1 | 69.7 | 75.7 | 80.0 | 82.4 | **85.0** | 79.9 | 84.1 |
| goal-via-violation % | 4.0 | 9.3 | 18.1 | 19.6 | 20.0 | 17.7 | 14.5 | **13.0** | 16.4 | 13.2 |
| timeout % | 89.7 | 80.9 | 29.8 | 10.7 | 4.2 | 2.3 | 3.0 | **2.0** | 3.7 | 2.7 |
| restricted-area events | 1.190 | 0.727 | 0.374 | 0.289 | 0.245 | 0.247 | 0.189 | 0.193 | 0.208 | **0.183** |
| restricted time s | 119.0 | 54.5 | 35.9 | 28.1 | 25.0 | 20.9 | 14.5 | 17.2 | 17.4 | **11.8** |
| sector time s | 137.8 | 25.5 | 16.1 | 13.1 | 5.6 | 8.7 | 6.9 | **3.1** | 12.9 | 4.0 |
| flight time s | 2864 | 2733 | 1877 | 1380 | 1175 | 1162 | 1150 | 1131 | 1151 | **1113** |

Comparable `sac_nav_arcs` rows over its **first 500k**, recomputed by me with the same script —
clean-goal %: 9.1 / 53.0 / 71.3 / 78.4 / 81.4 / 82.2 / 86.7 / 81.6 / 87.2 / 84.9. `buf` trails
by 43 pp at the 50k block and 19 pp at 100k, is level by 250k, and the two are indistinguishable
over 350k–500k. The buffered encoding is harder to learn from and lands in the same place.

#### Convergence and post-convergence slope

| quantity (rolling window 200 episodes) | buf | arcs (full 1M) | dh20 |
|---|---|---|---|
| median-return plateau | 54.84 | 54.64 | 54.73 |
| step at which it first comes within 3% | **142,228** | 91,710 | 81,170 |
| goal-rate plateau | 97.5% | 96.0% | 93.0% |
| step within 2 pp | **218,370** | 174,360 | 136,222 |
| clean-goal plateau | 83.0% | 80.0% | 76.0% |
| step within 2 pp | **262,530** | 176,807 | 185,578 |

| OLS slope from step … | buf clean-goal | buf return | arcs[first 500k] clean-goal | arcs[full 1M] clean-goal |
|---|---|---|---|---|
| 150k | +3.86 pp/100k (p<1e-4) | +4.43 (p<1e-4) | +2.30 (p=0.0007) | −0.75 (p=0.0001) |
| 200k | **+2.46 pp/100k (p=0.0054)** | +2.63 (p=0.021) | +1.72 (p=0.040) | **−1.05 (p<1e-4)** |
| 250k | +1.22 (p=0.280) | +2.17 (p=0.140) | +1.26 (p=0.244) | — |
| 300k | **+0.21 (p=0.894)** | +1.23 (p=0.539) | **+0.05 (p=0.972)** | −1.54 (p<1e-4) |
| 350k | −0.70 (p=0.769) | +2.22 (p=0.489) | — | — |
| 500k | n/a (run ends) | — | — | −1.77 (p<1e-4) |

Read the two middle columns together: this is the finding that decides the next run's length.
**`buf` is flat from 300k and `arcs` was also flat from 300k over the same step range** — the
−1.05 pp/100k decline that motivated the 500k budget is a property of arcs' 500k–1M tail, and
stopping at 500k neither reproduces nor refutes it. The tail of this run bought a little: the
last 400 episodes average 84.5% clean against 81.8% for the 400 before them, and the 450k block
is the run's best on RA events (0.183), RA time (11.8 s) and flight time (1,113 s). But the
held-out sweep is flat over the same range (82.5 / 81.4 / 79.5 / 82.3 at 350k–500k), so the
training-log improvement is not generalisation.

#### Optimizer diagnostics (held-out fresh rollouts, never the saved buffer)

One fixed **4,096-transition** batch drawn with `default_rng(0)` from **8,192 post-training
rollout steps on seed 7** (two 120-episode collections, one under `ckpt_300000` and one under
`ckpt_500000`, pooled), scored against every checkpoint's own critic, target critic, actor and
entropy coefficient with `gamma=0.99`:

| step | ent coef | \|TD\| mean | \|TD\| median | mean Q (min twin) | twin spread | ‖actor‖ | ‖critic‖ | mean \|a\| | seed-42 clean % |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50k | 0.1171 | 7.235 | 4.902 | −57.44 | 9.675 | 35.0 | 67.2 | 0.609 | 9.0 |
| 100k | 0.0613 | 4.861 | 2.457 | −49.27 | 5.730 | 44.4 | 69.7 | 0.552 | 19.5 |
| 150k | 0.0766 | 3.493 | 2.499 | −4.46 | 4.140 | 51.3 | 74.4 | 0.503 | 63.0 |
| 200k | 0.0571 | 2.366 | 1.611 | +7.33 | 3.350 | 57.2 | 78.9 | 0.547 | 74.5 |
| 250k | 0.0457 | 2.140 | 1.336 | +12.38 | 3.058 | 62.5 | 84.0 | 0.500 | 77.0 |
| 300k | 0.0349 | 1.807 | 1.180 | +14.94 | 2.750 | 67.1 | 88.4 | **0.358** | 79.8 |
| 350k | 0.0345 | 1.711 | 1.196 | +15.97 | 2.477 | 71.4 | 94.4 | 0.533 | **82.5** |
| 400k | 0.0329 | 1.695 | 1.070 | +18.09 | 2.533 | 75.8 | 100.1 | 0.538 | 81.4 |
| 450k | 0.0335 | 1.657 | 1.002 | +18.97 | **2.308** | 79.5 | 106.3 | 0.568 | 79.5 |
| **500k** | **0.0295** | **1.637** | **0.916** | **+19.14** | 2.354 | 83.4 | 111.7 | 0.406 | 82.3 |

Every column except the weight norms is monotone in the healthy direction and reaches its best
value at 500k. Compare arcs, whose |TD| bottomed at 1.760 (300k) and rose to 4.033 by 1M, whose
twin spread went 2.477 → 5.508 and whose entropy coefficient turned back up from 0.0283 (500k)
to 0.0754 (1M). At the matched step the two runs are near-identical (arcs at 500k: |TD| 1.794,
spread 2.529, ent 0.0284, ‖actor‖ 83.2, ‖critic‖ 118.9). The actor and critic norms grow
monotonically here too — 35.0 → 83.4 and 67.2 → 111.7, with no weight decay configured — so the
mechanism arcs' report blamed for its late decay is present and simply has not had enough steps
to do damage. Policy churn on a fixed observation batch, mean |Δa| between consecutive
checkpoints: 0.421 / 0.577 / 0.490 / 0.439 / 0.422 / 0.419 / 0.421 / 0.451 / 0.486 (50k→500k),
action correlation 0.63 / 0.32 / 0.48 / 0.56 / 0.58 / 0.60 / 0.58 / 0.53 / 0.37. Churn does not
decline with training.

#### Selection (seed 43, 100 episodes) against reporting (seed 42, 1000 episodes)

| step | seed-43 goal % | seed-42 goal % | seed-43 clean % | seed-42 clean % | seed-42 n |
|---:|---:|---:|---:|---:|---:|
| 50k | 15.0 | 14.5 | 10.0 | 9.0 | 200 |
| 100k | 38.0 | 29.0 | 29.0 | 19.5 | 200 |
| 150k | 90.0 | 87.5 | 65.0 | 63.0 | 200 |
| 200k | 96.0 | 94.5 | 75.0 | 74.5 | 200 |
| 250k | 96.0 | 92.0 | 82.0 | 77.0 | 200 |
| 300k | 100.0 | 97.6 | 85.0 | 79.8 | 1000 |
| 350k | 99.0 | 96.8 | 80.0 | **82.5** | 1000 |
| 400k | 96.0 | 97.4 | 84.0 | 81.4 | 1000 |
| 450k | 99.0 | 97.5 | 81.0 | 79.5 | 200 |
| **500k** | 97.0 | 96.3 | **86.0** | 82.3 | 1000 |

Across all ten checkpoints the two streams rank clean-goal at Spearman **0.794 (p=0.0061**,
Pearson 0.992) and goal rate at **0.917 (p=0.0002)**; seed 43 reads **+2.85 pp** higher on clean
and **+2.32 pp** higher on goal (a scenario-sample difference, not a selection bias — the streams
are disjoint; arcs measured +3.19 pp). **But restricted to the six post-250k checkpoints the
rank correlation collapses to Spearman +0.029 (p=0.957).** 100 episodes of a held-out seed can
separate converged from unconverged and nothing finer. That is consistent with the within-run
pairwise tests at n=1000 (p=0.15–0.91) and it is the real reason the seed-43 pick looked like a
breakthrough: the plateau is flat and 100 episodes sampled the top of it.

### Does the policy use the buffered channel? (dual-encoding batch, 5,000 seed-7 states)

Both encodings computed from the same live BlueSky state — the buffered one the policy acted on,
the raw one from a second `ArcObstacleObservation(tangent_buffer_km=0.0)` instance. 39.1% of the
states have the straight line to the goal blocked.

| probe, mean \|Δ deterministic action\| | buf ckpt_500000 | buf ckpt_400000 | buf ckpt_300000 | arcs ckpt_400000 | arcs ckpt_500000 |
|---|---:|---:|---:|---:|---:|
| **buffered arcs → raw arcs** | **0.193** | 0.127 | 0.130 | 0.130 | 0.131 |
| … on blocked-line states only | 0.256 | 0.175 | 0.183 | 0.174 | 0.178 |
| … on clear-line states only | 0.153 | 0.096 | 0.097 | 0.102 | 0.102 |
| … signed mean / sign preserved | −0.024 / 0.760 | −0.005 / 0.910 | −0.019 / 0.914 | −0.016 / 0.922 | −0.028 / 0.916 |
| zero all five arc channels | 0.572 | 0.559 | 0.569 | 0.650 | 0.639 |
| _calibration:_ goal bearing +10° | 0.274 | 0.178 | 0.159 | 0.177 | 0.184 |
| **ratio (buffered→raw) / (goal +10°)** | **0.70** | 0.71 | 0.82 | **0.73** | 0.71 |
| mean \|a\| on this batch | 0.270 | 0.549 | 0.558 | 0.617 | 0.609 |

The last row of ratios is the result: the policy trained **on** dilated tangents responds to
losing them in the same proportion as the policy trained **without** them responds to gaining
them. The dilation is read as a graded change to an input the network already used, not as a new
capability — which is consistent with the behavioural outcome (safety margin changed, path did
not).

What the dilation actually did to the observation, same batch:

| quantity, nearest obstacle slot | on buf `ckpt_500000` trajectories | on arcs `ckpt_400000` trajectories |
|---|---:|---:|
| reported arc width, buffered (mean / median) | 98.8° / 96.8° | — |
| reported arc width, raw (mean / median) | 84.4° / 81.8° | — |
| **widening (mean / median / p10 / p90 / p99)** | **+14.45 / +12.35 / +6.32 / +26.63 / +36.50** | +14.00 / +12.02 / — / +25.36 / — |
| per-tangent shift, left / right (median) | +5.07° / −5.29° | — |
| share widened by >5° / >10° | 96.5% / 64.4% | — |
| **share of states with arc >150°, buffered vs raw** | **11.22% vs 3.76%** | **13.62% vs 5.42%** |
| … in the 5–10 km clearance band | 34.8% vs 10.8% | 42.8% vs 11.3% |
| … in the 10–20 km band | 13.4% vs 1.4% | 14.0% vs 2.2% |
| 180°-singularity fallback-to-raw rate | 0.04% nearest / 0.01% all slots | 0.00% |
| degenerate-arc rate (all five slots) | 0.0035 buffered / 0.0035 raw | 0.0035 / 0.0035 |

Per-episode, over the full 1000-episode seed-42 runs, the mean observed arc width is **93.8°**
under `buf` against **79.7°** under `arcs` (+14.1°), and it orders the outcome classes the same
way in both: `buf` clean 90.1° / goal-violating 109.6° / timeout 115.2°; `arcs` 76.8° / 98.0° /
95.8°. The restricted-area entries the policy does make happen at a mean reported arc of
**134.8°** under `buf` against **105.8°** under `arcs`.

### Reward decomposition, `buf ckpt_500000`, mean per-episode contribution

| class | reach | progress | clearance | restricted | sector | time | total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Goal, clean | +50.00 | +6.44 | **−0.28** | 0 | 0 | −1.03 | +55.14 |
| Goal, via violation | +50.00 | +6.66 | −4.59 | −59.96 | −12.51 | −1.48 | −21.89 |
| Timeout, drifting | 0 | +2.25 | −0.68 | 0 | 0 | −3.00 | −1.43 |
| Timeout, trapped | 0 | +2.34 | −7.69 | −125.23 | 0 | −3.00 | −133.12 |
| Timeout, left sector | 0 | +1.21 | −3.56 | −35.67 | −40.67 | −3.00 | −81.68 |
| **overall** | **+48.15** | +6.32 | −0.99 | −9.88 | −1.87 | −1.16 | **+40.57** |

`clearance_sum` is exactly zero in **64.4%** of clean-goal episodes (arcs `ckpt_300000`: 64.3% —
unchanged) and the clearance term costs **−0.28** against progress's **+6.44** there, so the 5 km
band remains a local gradient and not drag. Spearman of `total_reward` against the scored
metrics: restricted time **−0.544**, clearance sum −0.565, progress +0.565, goal +0.293, sector
time −0.273, detour −0.378, excess-over-floor **−0.274**, flight time −0.050 (ns, p=0.113),
**intrusion time +0.190** (p=1.3e-09). Everything aligns with the objective except intrusion
time, which this MDP cannot see.

### Local minima and absorbing states

All **37** timeouts under `ckpt_500000` run the full 3,000 s. **27 of 37** never see an unblocked
line to the goal at any decision (`blocked_frac = 1.000`) against **0 of 823** clean goals;
**100%** integrate >360° of heading; **0 of 37** ever reach the 5 km capture radius and only 3
come within 20 km; mean closest approach **74.1 km**; they start **142.9 km** from goal against
134.7 km overall, and **44.3%** of their decisions increase the distance to the goal (clean
goals: 4.9%). They are not simply drifting outward — over the second half of an episode they
close a net 22.6 km — but they never reach the capture radius. Arcs `ckpt_400000` had **28**
timeouts, 16 of them never-clear. Action saturation is negligible (|a|>0.99 on 0.8% of
decisions) and mean |a| is 0.254 — there is no degenerate bang-bang control here, the trapped
episodes circle at moderate commanded turn rates.

13 per-step traces (2,547 steps, `traces_ckpt500000.csv`), selected to cover the loss cases
rather than to be representative: the seven goal-via-violation episodes spend **23.4%** of their
steps on average with the arc degenerate (viewpoint inside the hull — by design the
inside-the-obstacle escape fallback, firing on 0.0% / 0.0% / 18.6% / 33.2% / 28.0% / 31.7% /
52.5% of their steps), and four of them spend **58, 63, 81 and 93 steps** with a *negative*
clearance, i.e. flying through the interior of a restricted area for 10–15 minutes of simulated
time rather than clipping a corner; the three timeouts sit at `blocked_frac` 0.93–1.00 with
0.0–13.7% action saturation. These are mechanism illustrations on 3–6 episodes per class, not population
estimates — the 1000-episode aggregates above are the population numbers.

## Recommendations

**Verified by this run (act on it):**

1. **Do not ship anything from `sac_nav_arcs_buf`; keep
   `artifacts/sac_nav_arcs/checkpoints/ckpt_400000_steps.zip`.** The ablation is 4.0 pp of clean
   share and 0.079 RA events/episode worse (p=0.014 / p=0.016) and does not win the metric it was
   built for (paired blocked-line excess p=0.755). `experiments/envs/mdps/README.md`'s "current
   best" line and lineage table need the sixth row added and the `tangent_buffer_km` idea moved
   to "measured neutral-to-worse — do not re-run".
2. **Revert `tangent_buffer_km` to 0.0 for any future arcs-based run, and do not retry it at a
   smaller value without first fixing the saturation.** The failure is not "5 km was too much" in
   a tunable sense — it is that dilating a *reported angular extent* pushes the arc toward 180°
   fastest in the regime where the arc is most informative, because the dilation is capped at
   half the hull clearance and the raw arc is already 142° median inside 5 km. A smaller buffer
   would buy less saturation, but the margin benefit it is meant to buy (sub-1 km passes
   14.4% → 6.4%) bought no scored metric at 5 km, so there is no measured reason to expect a
   fraction of it to. If the
   margin idea is revisited it should be as a **separate channel** (report both the raw tangent
   and a flyable-offset bearing) so the extent signal is not overwritten — untested proposal.
3. **Keep the 500k budget and the 50k checkpoint grid.** The grid was worth it: it located the
   plateau start at 350k, which a 100k grid would have put at 300k or 400k. The budget was
   correct for a different reason than the config argued — not because this run would have
   declined past 500k (it was flat, not declining) but because arcs' 500k–1M tail is direct
   evidence that the extra steps cost ~7 pp of clean share, and nothing measured here contradicts
   that. At 103 fps, 500k steps is **80 minutes** of training plus ten 100-episode seed-43 evals.
4. **Stop selecting inside the plateau on 100 episodes.** Seed 43 and seed 42 rank the ten
   checkpoints at Spearman 0.794 overall but **+0.029 (p=0.957)** across the six post-250k ones.
   Either raise `eval_episodes` to ~400 (which would still cost less than one 50k training block)
   or accept that the plateau is unrankable and ship its midpoint. The disjoint-seed protocol
   itself should stay — it is what kept the "+2.85 pp" sampling difference out of the headline.

**Already measured, carry into the next run (see the next section):**

5. **Do not expect `Φ = C·clear_path_to_goal` to move blocked-line excess**, and do not set
   `C = 25`. Both claims are measured below.
6. **Add weight decay or gradient clipping before any run longer than 500k.** Actor norm 35 → 83
   and critic norm 67 → 112 monotone over 500k, with no weight decay configured — the same
   trajectory arcs was on when it decayed over its second 500k. Still a proposal, still never
   tried in this lineage.

**Unchanged from the arcs report (do not re-litigate):**

7. **The timeout residual is an observation problem at the merged-obstacle level.** 27 of 37
   timeouts never see an unblocked line; the arcs give the extent of *one* obstacle and not the
   *gap between two*. The union-of-blocked-arcs computation remains the natural next observation
   change and is untouched by this run.
8. **Do not spend another run on the clearance term.** Clear-line excess across four measured
   runs: dh20 +7.67, clearpath +5.80, arcs +7.02, buf **+9.24** pp mean (medians 3.50 / 2.95 /
   3.52 / 3.91). The clearance term costs −0.28 per clean episode against progress's +6.44 and
   `clearance_sum` is exactly 0 on 64.4% of clean goals. Four measurements, no movement.
9. **Lead the submission with clean-flight share.** Arcs `ckpt_400000`: 86.3% fully clean against
   hold-course's 43.7%, a 90% cut in restricted-area time and an 83% cut in RA events, for
   −2.8 pp of goal rate and +307 s.

## What this implies for the next run

The next run is already decided: potential-based clear-path shaping, `Φ(s) = C·clear_path_to_goal(s)`,
reward term `γΦ(s') − Φ(s)` with `C ≈ 25`, `w_reach` at 50, on the arcs observation. Three things
measured here bear on it, and two of them are warnings.

**On whether the potential targets the right quantity — it does not discriminate the efficient
route.** On the **277** blocked-line episodes that are clean under both `buf ckpt_500000` and the
near-path-optimal tangent heuristic, the policy's line to goal is blocked for **51.6 decisions**
and the heuristic's for **53.7** (Wilcoxon **p=1.4e-07**) — the policy already clears the line
*sooner* than the route it should be imitating, while carrying **+17.02 pp** of excess against the
heuristic's **+0.85 pp**. Repeat it with arcs `ckpt_400000`: 51.7 vs 52.6 decisions
(p=7.1e-07), excess 16.62 vs 0.83. And across policies the sign is wrong in the aggregate too:
among clean blocked-line goals the heuristic has the **highest** blocked fraction of any policy
measured (**0.551** against the policy's 0.482), because the short way round an obstacle hugs it
and keeps the line clipped until you round the corner. Within a single policy, excess does
correlate with blocked time (Spearman **+0.279** against `blocked_frac`, **+0.482** against
`blocked_steps`, n=399, p<1e-7), so the potential is not noise — but it is a weak within-policy
correlate whose across-policy sign is backwards. Ng/Harada/Russell guarantees the optimal policy
is preserved, which cuts both ways: it also guarantees the term cannot *create* the preference
for a shorter path that the reward currently does not express. **If path efficiency is the
objective, the term that is missing is one that pays for path length — `path_km` or
`start_goal_km / path_km` — not one that pays for line-of-sight.** The 15 pp gap has survived
three reward configurations and two observation encodings while `w_time` sat at −0.001 (−1.03
per clean episode, 1.9% of the goal bonus) and no term in the reward references distance flown.
That is the single most likely explanation left standing, and it is cheap to test.

**On `C`.** At `C = 25` and `γ = 0.99` the per-step drag for being clear is `(1−γ)C = 0.250`.
Measured against the existing dense terms on `ckpt_500000`'s 823 clean goals, per decision step:
progress **+0.0657**, time **−0.00995**, clearance **−0.00229**. So the shaping term would be
**3.8× the progress term, 25× the time term and 109× the clearance term** — the three terms the
lineage has repeatedly measured as local gradients rather than constants. Summed over a
clean-goal episode (103 decisions) the exact undiscounted contribution
`(γ−1)C·#clear_steps + γC·1[clear at T] − C·1[clear at 0]` is **−30.71** under the
optimality-preserving `Φ(terminal) = 0` convention — **61% of the entire +50 goal bonus** — or
**−5.96** if the terminal state is scored as clear. Either way `total_reward` stops being
comparable to the five previous runs and the critic's target scale shifts materially, in a
lineage where every reported return is quoted against +54.8. **`C ≈ 5` puts the drag at 0.050 per
step, 0.76× progress, which is the band where the dense terms in this MDP have been measured to
behave as gradients.** If `C = 25` is kept, fix `Φ(terminal)` explicitly and say which convention
the logs are under.

**On length.** Cap at 500k. The matched comparison in this report — `buf`'s clean-goal slope
+0.21 pp/100k (p=0.894) from 300k against `arcs`-restricted-to-500k's +0.05 pp/100k (p=0.972) —
says the two runs have the same shape, and arcs' second 500k is the only direct evidence either
way: −1.05 pp/100k from 200k over the full 1M, clean share 86.3% at 400k falling to 78.9% at 1M,
|TD| rising 1.76 → 4.03 and the entropy coefficient turning back up 0.0283 → 0.0754. Nothing in
this run supports a 1M budget. The one caveat worth stating plainly: **this run's own 500k gives
no evidence that 500k–1M would be harmful** — every held-out critic diagnostic here is at its
best of the run at 500k, and convergence was ~90k later than arcs', so a `buf`-style slow starter
is the one case where a longer run could in principle pay. If the next run also converges late
(watch the rolling clean-goal crossing, which was 262,530 here against 176,807 for arcs), 750k
would be defensible. Decide it from the 50k-grid evals, not in advance.

**On the standing "observation beats reward" conclusion.** It survives but narrows. Five runs
said every gain came from the observation; this is the sixth and the first *observation* change
that paid nothing. What it isolates is useful: the arcs gain came from **representing extent**,
not from **pre-applying margin to it**. "Change the observation" is not the lever — "give the
network a quantity it could not otherwise compute" is, and a dilated tangent is a monotone
transform of a tangent it already had.

## Still open

- **Why the policy accepts ~15 pp of excess path.** This run removes the best-standing
  explanation (the reported tangent was not flyable) without supplying a replacement. The
  reward's only distance-related term is `w_time = −0.001`, worth −1.03 per clean episode against
  a +50 goal bonus; I did **not** run the obvious ablation (raise `w_time`, or add an explicit
  `path_km` penalty) and so cannot distinguish "the reward never asks for a short path" from
  "the policy cannot represent one".
- **Whether a smaller buffer would separate the margin benefit from the saturation cost.** The
  two move together by construction, but I measured only 0.0 and 5.0 km. Analytically the
  per-vertex widening is `asin(buf/|P−v|)`, which is near-linear in `buf` at fixed range, so
  1–2 km should give roughly a fifth to two fifths of the measured +12.35° — but that is
  arithmetic, not a measurement, and whether the margin benefit scales the same way is
  untested.
- **Why `buf` converged ~90k steps later than `arcs` from an identical seed, optimizer and
  reward.** A plausible story is that a saturating input is harder to fit early, but I have one
  seed per setting and cannot separate that from seed noise. This is the single biggest
  confound in the whole comparison: **both runs are n=1 at seed 0**, and a 4.0 pp clean-share
  difference is within the range two seeds of the same configuration could produce. I have no
  seed replicate for either run and this report cannot rule that out.
- **Whether `ckpt_350000` or `ckpt_500000` is genuinely the better `buf` checkpoint.** p=0.907 at
  n=1000, paired 92 gained / 94 lost. Moot given the recommendation, but the plateau is
  unresolvable at this sample size.
- **The clean-episode arc statistics in the traces.** The three clean episodes I traced were
  selected as the *widest-arc* clean episodes, so their 58% >150° share is a selection artefact
  and must not be read as a population figure. The population figure from the dual batch is
  11.22% over all visited states.
- **dh20's and clearpath's minimum-clearance distributions**, needed to put this run's sub-1 km
  numbers on a four-run axis: their persisted CSVs carry no `min_clearance_km` and their
  checkpoints can no longer be loaded (`nav_heading.py` gained a 13th key).
- **Whether any of this transfers to the multi-agent env.** Not exercised.

## Provenance

**Logs.** `logs/sac_nav_arcs_buf/training.csv` — 3,591 episodes, one continuous segment,
timesteps 300→499,909, both columns monotone. No `training_from_*.csv` and no
`artifacts/logs/sac_nav_arcs_buf/` exist (both checked). `logs/sac_nav_arcs_buf_stdout.log`
supplied `time_elapsed`, `fps` and the last `actor_loss` / `critic_loss` / `ent_coef` values.
`sac_nav_arcs`'s and `sac_nav_dh20`'s training-progression and slope rows were **recomputed by
me** from `logs/sac_nav_arcs/training.csv` and `logs/sac_nav_dh20/training.csv` with the same
script; my recomputation reproduces the arcs report's published slopes (−1.05 pp/100k from 200k,
p<1e-4) and convergence steps (91,710 / 174,360 / 176,807) exactly.

**Checkpoints.** `artifacts/sac_nav_arcs_buf/checkpoints/` — 10 files, `ckpt_50000` …
`ckpt_500000`, plus `best_model.zip` (sha256-identical to `ckpt_500000`) and `model.zip`
(`ckpt_500000` one gradient step later, verified by `_n_updates` and actor `mu.weight` sum). Four
models were run at **1000 episodes** (`ckpt_300000`, `ckpt_350000`, `ckpt_400000`, `ckpt_500000`);
the remaining six (`ckpt_50000`, `ckpt_100000`, `ckpt_150000`, `ckpt_200000`, `ckpt_250000`,
`ckpt_450000`) at **200 episodes**. `ckpt_350000` was promoted from 200 to 1000 episodes *after*
the sweep showed it leading — the one place this analysis chose what to measure based on what it
had already seen — and its ranking did **not** hold (84.5% → 82.5%), which is reported above
rather than buried. `model.zip` and `best_model.zip` were not run separately because they are
`ckpt_500000`.

**Protocol.** One BlueSky process per model (the process-global-singleton constraint),
`deterministic=True`, `SDL_VIDEODRIVER=dummy`, `render_mode=None`, seed 42 set on the **first
reset only** and the RNG stream then continued, on the unmodified `core/scenario.py` generator
through `NavArcsEnv` built from `experiments/configs/sac_nav_arcs_buf.py` — whose every field was
checked equal to the recorded `artifacts/sac_nav_arcs_buf/config.json`. 17 rollout processes in
total (11 scored evaluations, 1 hold-course, 2 seed-7 held-out collections, 2 seed-7
dual-encoding collections, 1 trace run). Scored-metric geometry routes through
`core/tools.py::kwikqdrdist`. No env, MDP, trainer or config source was modified; every analysis
script lived in a scratchpad outside the repo.

**Selection vs reporting.** In-training selection ran every 50k steps on **100 episodes of seed
43** in a subprocess (`experiments/trainers/callbacks.py::SubprocessEvalCallback` →
`experiments/eval_checkpoint.py`), recorded in `artifacts/sac_nav_arcs_buf/eval_log.csv`, and
copied step 500000 to `best_model.zip` by clean-goal rate. **Everything reported here is on the
official seed-42 first-1000, a disjoint episode stream.** No number in this report is selected on
the episodes it is reported on.

**Baselines.** Hold-course (zero action) at **1000 episodes** under this run's config, and it
reproduces `sac_nav_arcs`'s persisted hold-course run **bit-for-bit on all 1000 episodes** across
`waypoint_reached`, `flight_time`, `intrusion_events`, `intrusion_time`,
`restricted_area_events`, `time_in_restricted_area`, `sector_exit_events`, `time_outside_sector`,
`path_km`, `start_goal_km` and `n_steps`. Straight-to-goal was **not** re-run: dh20 established
it reproduces hold-course because the generator spawns the agent on the goal bearing. The
**tangent heuristic was not re-run** — its numbers are read from
`experiments/reports/data/sac_nav_arcs/eval_tangent_1000ep.csv`, which is the arcs report's own
implementation on the identical seed-42 stream. That is valid here because the heuristic reads the
raw polygons directly and never touches the observation, so `tangent_buffer_km` cannot affect it;
the bit-for-bit hold-course match is the evidence that the two configs produce the same scenario
stream. It is **not** the heuristic quoted in `nav_arcs.py`'s docstring (+6.90 pp mean).

**Comparison figures.** arcs `ckpt_300000` / `ckpt_400000` / `ckpt_500000` / `model.zip` and dh20
`ckpt_700000` columns are **re-measured by me** from their persisted
`eval_*_1000ep.csv` with the same analysis script, not copied from their reports; my
recomputation reproduces the arcs report's table exactly (97.2 / 86.3 / 1158 / 0.142 / 13.22 and
blocked-line +23.15 / +10.08) and dh20's (+25.40 / +14.28). **arcs' and dh20's models were
re-loaded only where needed**: arcs `ckpt_400000` and `ckpt_500000` were loaded for the
dual-encoding and sensitivity probes (their observation space is unchanged and they load fine);
dh20's and clearpath's cannot be loaded at all (`nav_heading.py` gained a 13th key) so every dh20
figure here comes from its CSV.

**Geometric floors.** `experiments/reports/data/geometric_floors_seed42.csv`, 1000 rows, **reused
unchanged, not recomputed**. Episodes **269 and 391** have non-finite `floor_pct` and are excluded
from every floor and excess statistic, as in the arcs and clearpath reports. My end-to-end
calibration reproduces theirs: hold-course excess **+0.07 pp** mean and median against its own
clear-line floor, and 56.6% of the 1000 scenarios have the straight line blocked.

**Recomputed offline.** SAC losses were never logged (no `tensorboard_log`, no `Monitor` metrics
beyond the stdout dump). Critic error, mean Q, twin spread, weight norms, entropy coefficients,
policy churn, the observation-sensitivity probe and the dual-encoding comparison were all
recomputed by me from the zips. The critic batch is **held-out**: 4,096 transitions drawn with
`default_rng(0)` from 8,192 fresh post-training rollout steps on **seed 7**, pooled from a
`ckpt_300000` collection (120 episodes) and a `ckpt_500000` collection (120 episodes).
`artifacts/sac_nav_arcs_buf/model_replay_buffer.pkl` (139 MB, holding only the last 100,000
transitions, i.e. steps 400k–500k) was **deliberately not used** — it is in-sample for the final
checkpoint and inverted a previous report's conclusion.

**Probe batches and their biases.** The 4,096-state sensitivity batch is sampled every 3rd step
from the seed-7 `ckpt_500000` rollout, and the 5,000-state dual-encoding batch likewise — both
are the **recommended checkpoint's own state distribution**, which favours it on
"on-distribution" grounds; all five probed models were run on the identical batch, and the
`arcs ckpt_400000` row in the sensitivity table is therefore off-distribution for that model.
That is why the dual-encoding measurement was repeated on a second 5,000-state batch collected
under **arcs `ckpt_400000`** on the same seed: the widening (+12.02° vs +12.35° median) and the
>150° inflation (5.42% → 13.62% vs 3.76% → 11.22%) reproduce, so neither is an artefact of whose
trajectories were sampled. The `mean |a|` row is the one quantity where the on-distribution bias
bites hardest — `ckpt_500000` reads 0.270 on its own states against 0.55–0.62 for every other
checkpoint, exactly as arcs' `ckpt_300000` read 0.239 there — and I do not interpret it.

**Traces.** Per-step traces (position, heading, action, distance-to-goal, min clearance, observed
nearest signed distance, observed nearest arc width, blocked-line flag, and the running scored
metrics) for **13 episodes / 2,547 steps** of `ckpt_500000`:
`experiments/reports/data/sac_nav_arcs_buf/traces_ckpt500000.csv`. The selection is deliberately
**not** representative — 4 episodes with the largest clean→violating swing against arcs, 3
timeouts from that swing, 3 clean episodes picked for the *widest* observed arc, 3 violating
under both policies — so trace-derived shares are mechanism illustrations on 3–6 episodes per
class and are the smallest sample behind anything in this report.

**Entry margins.** `entries_*.csv` record, for every restricted-area entry, the nearest
obstacle's observed signed distance two decisions before, its true signed distance one decision
before, and the observed arc width. The "one decision before" true margin (0.218 km for
`ckpt_500000`, 0.296 km for arcs `ckpt_400000`) is computed by the same harness for both, so that
comparison is exact; dh20's reported 0.38 km is matched by description only, since its harness is
gone.

**Reward decomposition.** Reconstructed from logged metrics × the weights recorded in
`artifacts/sac_nav_arcs_buf/config.json`, with `progress_sum` and `clearance_sum` accumulated per
decision step by the rollout harness. Residual mean |·| 0.005 over 1000 episodes with 99.9% of
episodes exact to <0.01; the 0.1% that differ do so by exactly 5.0, the terminal-step
restricted-area-event artifact all three previous reports also saw.

**Next-run shaping arithmetic.** The `Φ = C·clear_path` figures are **computed from the persisted
per-episode CSVs**, not simulated: the exact undiscounted sum of `γΦ(s')−Φ(s)` over an episode
reduces to `(γ−1)C·(#clear steps, t=1..T−1) + γC·1[clear at T] − C·1[clear at 0]`, and all three
inputs are logged (`n_steps − blocked_steps`, `waypoint_reached`, `line_blocked`). It is therefore
what that term **would have paid on trajectories these policies actually flew** — it is not a
prediction of what a policy trained under it would do, and nothing here can be. Saved as
`summary_next_run_shaping_evidence.json`.

**Not measured.** Scenario geometry (sector/obstacle areas, band coverage) — cited from the
README's standing facts rather than re-derived, with the bit-for-bit hold-course match as the
evidence the generator is unchanged. Sector-exit recovery rate (the standing dh20/clearpath
contradiction) — only 34 of `ckpt_500000`'s 1000 episodes record any time outside the sector, too few to adjudicate. A seed replicate
of either arc run. Any intermediate `tangent_buffer_km`. Any multi-agent transfer.

**Per-episode data.** `experiments/reports/data/sac_nav_arcs_buf/` — four `eval_*_1000ep.csv`
(`ckpt300000`, `ckpt350000`, `ckpt400000`, `ckpt500000`) plus `eval_holdcourse_1000ep.csv`, six
`sweep42_ckpt*.csv` at 200 episodes, eleven `entries_*.csv`, one trace file, and nine `summary_*`
roll-ups: `summary_scored_metrics_seed42.csv`, `summary_checkpoint_sweep_seed42.csv`,
`summary_excess_over_floor.csv`, `summary_training_blocks_50k.csv`,
`summary_training_blocks_100k.csv`, `summary_selection_seed43_vs_seed42.csv`,
`summary_optimizer_diagnostics.json`, `summary_observation_sensitivity.json`,
`summary_buffer_mechanism.json`, `summary_arc_saturation.json`,
`summary_next_run_shaping_evidence.json`. The `eval_*` schema is identical to
`experiments/reports/data/sac_nav_arcs/`'s, so the two runs join on `episode_index` — which is
how every paired comparison in this report was computed.
