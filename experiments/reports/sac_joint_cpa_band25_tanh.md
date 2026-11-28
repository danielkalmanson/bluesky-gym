# sac_joint_cpa_band25_tanh — 1M-step SAC on the banded joint [heading, speed] MDP with the tanh miss-side key

Full report with charts: https://claude.ai/artifact/LjAXkUGtgofVspj6Qz43z6

**Verdict.** The re-encoding did not fix turn direction. Heading agrees with the CPA-opening turn on
**51.5%** of `ckpt_600000`'s 14,881 conflict decisions (episode-bootstrap 95% CI 50.4–52.6%), on
**48.8–51.5%** for every 1000-episode candidate, and on 47.6–53.1% at all 21 checkpoints. Band25 500k
gets 50.2%. The key is now read with the right sign: its gradient points "turn away" in 55–72% of
conflict states from 200k on (median 65%) (band25 55%, linear `sac_joint_cpa_miss` 49%). But the steering that
reading produces is **0–0.04 action units (0–0.8°) per decision**, buried under ~10° of heading
chatter, and it stops growing after ~200k. Intrusions improved over band25, but only to a tie with
hold-course. `ckpt_600000` has **1.173** events against 1.330 for band25 500k (−0.157, p=2e-4) and
1.127 for hold-course (+0.046, p=0.30). No checkpoint significantly beats hold-course, and
900k/950k/1M are significantly worse than it. The miss is direction: the same network with a
scripted turn-away override scores **0.999** events (−0.174 vs live, p<1e-4; −0.128 vs hold,
p=7e-4). **Best checkpoint: `checkpoints/ckpt_600000_steps.zip`**, not `best_model.zip` (= 500k) and
not `model.zip`. It is **not a strict improvement over the submission** `sac_nav_arcs`
`ckpt_400000`. It trades −0.42 intrusion events and −45 s of intrusion time for −19 pp of clean goals
and +32 s of restricted-area time, with goal and flight tied. Binding constraint: the policy does not
learn to turn the CPA-opening way, even with the information present and correctly signed.

## Conclusions

- **Turn direction is still at chance.** Definition unchanged from `sac_joint_cpa.md`: a predicted
  conflict is an intruder converging with CPA < 5 NM within 300 s, with none in loss of separation.
  Only |a_heading| > 0.1 counts, and the opening direction comes from ±10° counterfactual turns on
  reconstructed geometry. CIs come from resampling whole episodes, paired against band25 on the same
  seed-42 scenarios.
  - Over 1000 seed-42 episodes, heading agrees with the opening turn on **51.5%** of conflict
    decisions at 600k, CI [50.4, 52.6], n=14,881 in 1,918 encounters. 1M has 50.5% [49.4, 51.6],
    500k 50.0%, 400k 50.5%, 900k 50.2%, 950k 48.8% and 300k 49.7%.
  - Band25 500k gets **50.2%** [49.1, 51.3] (n=15,745). Paired differences against it run from
    −1.3 to +1.3 pp, and every CI includes 0. 600k is the largest: +1.3 [−0.2, +2.9].
  - All 21 checkpoints, first 200 episodes each: **47.6–53.1%**, pooled **50.2%** over 57,471
    decisions, with no trend in step (Spearman −0.37, p=0.11). Only 200k (53.1% [50.9, 55.3]) and
    150k have CIs that exclude 50%, which is what chance gives across 21 tests.
  - Clustering matters: the episode-bootstrap CI is ~1.35× the naive per-decision SE (±1.1 pp vs
    ±0.8 pp at n=1000 episodes).
  - Encounter level, which is robust to the per-decision chatter: the net heading change over the
    6 decisions after a conflict first appears goes the opening way in **41.7–53.8%** of encounters
    (200k, 600k, 1M; band25 47.1%).
  - Speed agrees with the opening change 50.1% at 600k (band25 50.8%).
  - The information is present and correct. Turning away from the reconstructed miss side opens the
    CPA in **99.1%** of 600k's conflict states. The pre-training check reproduces exactly: the
    observed key predicts the pass side in 100% of 201 hold-course encounters, and the conflict-slot
    median |key| is 0.386 tanh vs 0.041 linear (`smoke_tanh_output.txt`).
- **The key is now read the right way, but weakly, and the reliance does not grow.** Open-loop
  probe on each checkpoint's first 200 seed-42 episodes (slot-0 conflict states, n=1,763–2,361):
  - Flipping slot 0's sign changes the heading sign in **3.9–6.8%** of conflict states (600k: 6.8%
    [4.9, 8.9]). Band25 500k: **0.0%**; linear miss 1M: 0.47%. Mean |Δa_heading| is 0.08–0.13 (band25
    0.016).
  - Most of that is the bigger input, not learning. At 50k, nearly untrained, the flip already
    changes the sign in 4.8% of states. Per key unit the sensitivity is 0.14–0.19, below band25's 0.21.
  - The direction is learned. The share of conflict states whose ∂a_heading/∂key₀ points "turn away
    from the pass side" goes from 50–53% at 50–100k to **55–72%** from 150k on (600k: 72% [68, 76]).
    Band25 is at 55% and linear miss 1M at 49%.
  - But the magnitude is tiny. The flip-induced heading change points away in 52–75% of states, yet
    its mean signed size is **0.000–0.040 action units** (0–0.8° of the 20° per decision). The
    executed heading agrees with −sign(key₀) on 46.8–53.6% of states, chance at every checkpoint.
  - It does not grow with training. The flip share falls with step (Spearman −0.43, p=0.06) and the
    turn-away share is flat after 200k (+0.08, p=0.77). It peaks around 600k.
  - Correction to the pre-measured 200k probe: it ran on **60** episodes (9,585 states), not 200. On
    200 episodes, 200k gives a flip share of 4.7% (not 5.9%), turn-away gradient 65.8% (not 68%) and
    heading vs −sign(key) 53.3% (not 58.8%). Turn agreement 53.1% does reproduce: it was measured on
    steps, and the 200-episode CSV is bit-identical to the earlier one. `probe_miss.py`'s
    `miss_side_slot0_conflict_abs_median_nm` (18.96 NM there) used ×50. Recomputed as 5·artanh(|key|),
    the conflict median is **1.6–2.1 NM** at every checkpoint (2.0 NM on those 60 episodes), against
    1.5 NM for the linear run.
- **Why the reading does not steer: heading chatter swamps it, and avoidance is undirected.**
  - The heading action reverses sign on **60–65%** of consecutive decisions at 400k–1M, mean
    |Δheading| **9–10° per decision**. Band25 is the same (62.7%, 9.5°) and arcs, at the same d_heading = 20°, is
    45.5% / 5.1°. A 0.8° directional bias is invisible under that.
  - The policy still resolves conflicts, by undirected manoeuvring. Small miss distances open after
    almost any manoeuvre: CPA opens on the next decision in 58% of conflict states (band25 55%,
    hold-course 1%).
  - Per encounter: 600k meets **2.33** predicted-conflict encounters per episode against hold's 1.21,
    because it flies 37% longer around obstacles. It intrudes in **45%** of them against hold's 84%.
    Net result: 1.173 events vs 1.127.
- **Correct turn direction is worth about 0.17 events per episode, measured.** This is a test-time
  headroom experiment on 600k, one rule fixed in advance and never tuned. While slot 0 is a predicted
  conflict (0 ≤ TCPA ≤ 300 s, CPA < 5 NM), heading = −sign(key₀) at full deflection; speed stays the
  network's. It fired on 7,537 of 123,938 decisions (6.1%).
  - Seed 42, n=1000, paired against live 600k:
    - intrusions **0.999 vs 1.173** (−0.174, p<1e-4)
    - intrusion time 67.9 vs 95.8 s (−27.9 s, p<1e-4)
    - intrusion-free 40.8 vs 34.3% (+6.5 pp, p<1e-4)
  - Against hold-course: **−0.128 events (p=7e-4)** and −28.4 s. That is the first sub-hold
    intrusion result of any joint policy, though not a pure network.
  - Costs: clean −5.1 pp (p<1e-4), flight +64 s (p<1e-4), sector time +9.4 s (p<1e-4). Goal is
    unchanged (98.5 vs 98.2%).
  - Seed 43, 300 episodes: −0.180 events vs live (p=1e-4), the same size. But −0.013 vs hold
    (p=0.95): live 600k is +0.167 worse than hold on those episodes. Intrusion time beats hold on
    both seeds (−28.4 s, −16.8 s, p≤1e-4).
  - On `ckpt_1000000` (seed 42, n=1000, 7,872 overrides): 1.031 vs 1.230 events (−0.199,
    p<1e-4), −33.0 s of intrusion time, and −0.096 vs hold (p=0.003). Costs: clean −4.5 pp, flight
    +48 s, RA time +6.8 s. The gain is not specific to one checkpoint.
- **Against band25 the intrusion gain is real; against hold-course nothing wins.** Seed 42, first
  1000, paired:
  - vs band25 500k:
    - every candidate is better on intrusions: 600k **−0.157 (p=2e-4)**, 500k −0.163 (p=2e-4), 400k
      −0.138 (p=0.001), 1M −0.100 (p=0.033), 900k −0.085 (p=0.044)
    - intrusion time: 600k −10.7 s (p=0.004)
    - intrusion-free share: 600k +4.7 pp (p=0.005)
    - training log agrees: 300–500k at 1.220 vs 1.407 per episode (Mann-Whitney p=2e-4)
  - vs hold-course (1.127):
    - 300k 1.086 (−0.041, p=0.26), 500k +0.040 (p=0.26), 600k +0.046 (p=0.30), 400k +0.065 (p=0.11)
    - 900k **+0.118 (p=0.006)**, 950k **+0.109 (p=0.005)**, 1M **+0.103 (p=0.013)**
    - intrusion-free share: 600k 34.3% vs 37.4% (p=0.09)
    - only 300k beats hold on intrusion time: 87.2 vs 96.3 s (p=0.003), at 92.5% goal and 1457 s
      flight
  - This is the **first joint run whose best checkpoints are statistically tied with hold-course**.
    Earlier, `sac_joint_cpa_miss` was +0.16 to +0.24 (p<1e-4), run 1 1M +0.082 (p=0.041) and band25
    500k +0.203 (p=3e-6). It is **not** the first to beat hold-course: no pure-network joint checkpoint has.
  - Per flight-hour every candidate is below hold (600k 3.61 vs 4.76; paired-bootstrap Δ −1.16
    [−1.47, −0.85]). That is exposure, not avoidance: only per-episode events are scored.
- **Navigation matches band25; RA time dropped, but less than seed 43 suggested.**
  - 600k vs band25 500k: goal 98.2 vs 98.6% (p=0.60), clean **67.3 vs 63.2% (+4.1 pp, p=0.015)**,
    flight 1171 vs 1143 s (p=0.90), **RA time 45.0 vs 55.5 s (−10.5 s, p=0.003)**.
  - Every candidate has RA time 38–50 s on seed 42, against seed-43 values of 23–50 s at 350–700k.
  - The violating-goal share is a stable **31–35%** across candidates (band25 35.4%, arcs 10.9%), so
    the obstacle-cleanliness defect band25 had is unchanged.
- **Late run: the 950k–1M seed-43 rise is a small real drift on seed 42, not critic trouble.**
  - Seed 42, n=1000: 900k / 950k / 1M have 1.245 / 1.236 / 1.230 events against 1.167 / 1.173 for
    500k / 600k. The paired differences are +0.06 to +0.08 events (p=0.07–0.17).
  - Intrusion time 1M vs 500k: +13.5 s (p=0.0096); 1M vs 600k +9.3 s (p=0.075).
  - Navigation did not degrade: 1M vs 600k is −14 s of flight (p=0.003), and goal is tied.
  - Seed 43's 1.44 at 1M (vs 0.98–1.20 at 650–900k) overstates it. The 200-episode seed-42 sweep
    shows 1M at 1.135, and over checkpoints ≥250k the seed-42/seed-43 rank correlation on intrusions
    is **−0.11 (p=0.70)**.
  - Critic is healthy:
    - SB3 critic loss median 24–29 from 200k on; max single record 56.5; no record > 100
    - the rolling-20 median peaks at **1.21×** its 300–500k level (670k), never near the 2× warning,
      and the last 100k sits at 0.95×
    - α flat at 0.065–0.076
    - held-out |TD| 9.3–10.3 from 250k, twin spread 11.7–13.6, corr(min-Q, discounted return)
      0.60–0.65
- **Speed is still bang-bang inside the band, now biased to the ceiling.**
  - At 600k: **23.3%** of decisions at the 266.6 kt floor, **45.5%** at the 316.6 kt ceiling, 31.2%
    in between, 3.0% within 2 kt of cruise. Band25: 34.3 / 31.9 / 33.8 / 3.3%.
  - Mean CAS 297.6 vs 290.9 kt.
  - In predicted conflicts the mean speed action is **+0.21** (band25 +0.005), and CAS at intrusion
    onset is 306 vs 292 kt. The ceiling share rises with training: 23% at 50k, then 39–50% at every checkpoint from 500k
    except 750k (32%).
- **Learning was slower than band25 but reached the same plateau; ~70% of the steps bought nothing
  on navigation.**
  - Rolling-200 training goal reaches 90% / 95% at **233k / 295k** (band25 145k / 170k). The plateau
    is 98.7% goal from 297k, 64.4% clean from 253k and 1,143 s flight from 625k.
  - 800k–1M slopes are flat on every metric (all p ≥ 0.25).
  - Training intrusions were flat at 1.14–1.31 per 100k block throughout, so no step bought
    intrusions either.
- **Reward is aligned with the objective; no exploitation found.**
  - Per-episode terms at 600k:
    - intrusion −53.8, reach +49.1, progress +6.4, restricted −24.5, sector −5.6, clearance −1.8,
      time −1.2, total −30.8
    - band25: −59.9 / +49.3 / +6.4 / −30.1 / −7.8 / −1.9 / −1.1, total −44.5
  - The intrusion term is the largest, and return rank-correlates with intrusion time (−0.64),
    intrusion events (−0.56), clean (+0.43) and RA time (−0.42).
  - The reconstruction residual (mean |0.505|) is spawn-time events, as documented before.
- **Checkpoint selection.**
  - `best_model.zip` is `ckpt_500000` (sha256 `ef6973b527fe`, identical), picked on seed-43 clean
    rate (71%).
  - On seed 42, 600k matches 500k on every safety metric (intrusions +0.006, p=0.81) and beats it on
    navigation: goal +1.7 pp (p=0.012), flight **−107 s** (p=2e-10).
  - Against 1M, 600k has clean +3.6 pp (p=0.032), intrusion-free +3.6 pp (p=0.034), intrusions
    −0.057 (p=0.17) and intrusion time −9.3 s (p=0.075), for +14 s of flight (p=0.003).
- **Against the submission (arcs `ckpt_400000`) it is a trade-off, not a strict improvement.**
  - 600k vs arcs:
    - goal +1.0 pp (p=0.15)
    - flight +12 s (p=2e-5)
    - **intrusions −0.420 (p=7e-21)**
    - intrusion time **−44.8 s**
    - intrusion-free **+13.0 pp**
    - **clean −19.0 pp** (p<1e-4)
    - **RA events +0.260, RA time +31.8 s** (both p<1e-4)
    - sector time +2.6 s (p=0.07)
  - Summed safety events per episode: 1.65 vs 1.81; summed seconds in violation 151 vs 162.
  - No checkpoint of this run has RA time below 38 s or clean share above 67.3%, against arcs' 13.2 s
    and 86.3%, so none is a strict improvement.
  - The competition has no single scalar (`docs/competition/COMPETITION.md`: "judges weigh these
    together"), so the choice depends on how much weight traffic safety gets against obstacle
    cleanliness.

## Reproduction

**Command.** From `artifacts/sac_joint_cpa_band25_tanh/config.json` (`written_at`
2026-11-17T22:30:34Z = 00:30:34 local, `git_commit` `9963002`, `source_key`
`sac_joint_cpa_band25_tanh`, no resume, no init):

```bash
python -m experiments.train --config sac_joint_cpa_band25_tanh
```

The run is one continuous segment. `logs/sac_joint_cpa_band25_tanh/training.csv` holds episodes
1→7,251 and timesteps 300→999,876, both monotone. There is no `training_from_*.csv` and no
`artifacts/logs/` copy. The stdout (`logs/sac_joint_cpa_band25_tanh_train.out`) has 1,812 SB3 loss
records and 20 eval launches, picks "best on seed 43: step 500000 (clean 71.0%, goal 98.0%)", and ends
"Saved model to artifacts/sac_joint_cpa_band25_tanh/model.zip".

Checkpoint mtimes run 02:14 (50k) → 21:10 (1M). Most 50k intervals took 7–8 min, but several took
2–6 h (50k→100k 5 h 45 min; 450k→650k ~10 h). The cause is not in the logs. It does not affect the
learned result, because training is step-driven. `eval_150000.log` contains the same BlueSky
`txt2hdg needs either a float` traceback the predecessor saw at 400k. That eval completed (51% goal)
and training was unaffected.

**Source state.**
- `experiments/envs/mdps/joint_cpa.py` (00:29:21) and `configs/sac_joint_cpa_band25_tanh.py`
  (00:29:35) predate the run start (00:30:34). No file under `experiments/envs`, `configs`,
  `trainers`, `core` or `bluesky_gym` is newer than `config.json`.
- These files are uncommitted, so `9963002` alone does not reproduce the run; the working tree does.
- The stored `observation_space` (22 keys, 136 floats, `intruder_miss_side` Box(−1, 1, (10,))) equals
  today's `JointCpaMissEnv(miss_side_encoding="tanh")` exactly, and every checkpoint loads.
- Hold-course under this config reproduces the reference hold CSV (made under the unbanded miss env)
  on all 1000 episodes, bit for bit. The band cannot touch a zero action at cruise.
- This analysis modified nothing outside this report and its data dir.

**Env** — `JointCpaMissEnv`, recorded kwargs:
- `d_heading=20.0`, `d_speed=19.0` kt/decision, `action_frequency=10`, `cpa_sort_by="tcpa"`,
  `tangent_buffer_km=0.0`
- `spd_band_kt=(−25, +25)`, giving commanded CAS clipped to **266.58–316.58 kt** (cruise 291.58)
- `miss_side_encoding="tanh"`, `miss_side_scale_nm=5.0`
- `CompetitionEnv` defaults otherwise: `n_intruders=10, n_obstacles=5, episode_time_limit=3000,
  intrusion_distance=5.0`
- Scenario distribution: the official `core/scenario.py` generator.

**MDP** — action `Box(−1,1,(2,))` = [heading ±20°, CAS ±19 kt] per 10 s decision. Observation: the 17
`nav_arcs` keys plus `intruder_tcpa`, `intruder_cpa`, `intruder_cos_bearing`, `intruder_sin_bearing`,
`intruder_miss_side` (10 slots each; slot order converging by TCPA, then diverging by range, then
absent).

**The one change:** `intruder_miss_side` = tanh(cross-track miss at CPA / 5 NM) for **converging**
slots, **0** for diverging and absent slots. It was NM/50 with diverging slots carrying the current
sideways position.

**Reward** — identical to band25 / `sac_joint_cpa`:

| term | weight |
|---|---|
| `w_reach` | +50 |
| `w_progress` | +0.05 / km |
| `w_restricted_time` / `w_restricted_event` | −0.5 / s, −5 |
| `w_sector_time` / `w_sector_event` | −0.5 / s, −5 |
| `w_clearance` | −0.2 (5 km band) |
| `w_time` | −0.001 / s |
| `w_intrusion_time` / `w_intrusion_event` | −0.5 / s, −5 |
| `w_path_blocked` | 0 |

**SAC** (from the zips):
- `MultiInputPolicy`, `policy_kwargs {'use_sde': False}`, net [256,256], 2 critics, actor **101,892**
  parameters
- `learning_rate=3e-4`, `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`, `tau=0.005`,
  `learning_starts=100`, `train_freq=1`, `gradient_steps=1`, `target_update_interval=1`
- `ent_coef="auto"`, target entropy −2.0, final α **0.0669**
- `seed=0`
- `num_timesteps` 1,000,000, `_n_updates` 999,900, `_episode_num` 7,251; `ep_info_buffer` mean
  return −55.3, length 123.2 decisions
- `best_model.zip` = `ckpt_500000` (sha `ef6973b527fe`); `model.zip` (`971588e44058`) is one update
  past `ckpt_1000000` (`2d79dab812e0`)
- SB3 2.9.0, torch 2.13.0, gymnasium 1.3.0, numpy 2.3.5, Python 3.13.4, CPU, macOS arm64
- `_stable_baselines3_version` is not stored in the zip (None); the version comes from
  `system_info.txt`

## Results

### Scored metrics, official protocol (seed 42, first 1000 episodes, deterministic)

Rows follow `scripts/evaluate_competition.py::summarize`; the derived shares follow. Arcs is the
checked-in `data/sac_nav_arcs/eval_ckpt400000_1000ep.csv`, and the other references are the
current-code CSVs named in Provenance.

| metric | 400k | 500k (= best_model) | **600k** | 900k | 950k | 1M | 600k + turn-away override | band25 500k | arcs 400k (submission) | hold-course |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal completion rate [%] | 97.0 | 96.5 | **98.2** | 97.8 | 99.0 | 98.7 | 98.5 | 98.6 | 97.2 | 100.0 |
| Flight time [s] | 1317 | 1278 | **1171** | 1142 | 1127 | 1157 | 1235 | 1143 | 1158 | 852 |
| Intrusion events | 1.192 | 1.167 | **1.173** | 1.245 | 1.236 | 1.230 | 0.999 | 1.330 | 1.593 | 1.127 |
| Intrusion time [s] | 94.7 | 91.6 | **95.8** | 95.8 | 101.3 | 105.1 | 67.9 | 106.4 | 140.6 | 96.3 |
| Restricted-area events | 0.381 | 0.433 | **0.402** | 0.426 | 0.469 | 0.463 | 0.444 | 0.466 | 0.142 | 0.812 |
| Restricted-area time [s] | 42.70 | 38.19 | **45.02** | 45.83 | 50.05 | 43.62 | 47.90 | 55.49 | 13.22 | 129.91 |
| Sector-exit events | 0.137 | 0.119 | **0.075** | 0.082 | 0.067 | 0.090 | 0.114 | 0.082 | 0.078 | 0.000 |
| Time outside sector [s] | 17.77 | 14.92 | **10.48** | 16.70 | 6.95 | 12.39 | 19.92 | 14.72 | 7.87 | 0.00 |
| Clean-goal share [%] | 65.3 | 65.0 | **67.3** | 62.9 | 65.8 | 63.7 | 62.2 | 63.2 | 86.3 | 43.7 |
| Intrusion-free episodes [%] | 32.5 | 34.4 | **34.3** | 31.5 | 31.7 | 30.7 | 40.8 | 29.6 | 21.3 | 37.4 |
| All-zero (clean and intrusion-free) [%] | 17.6 | 18.4 | **19.1** | 15.9 | 16.1 | 15.5 | 23.7 | 15.5 | 16.4 | 9.7 |
| Timeouts [%] | 3.0 | 3.5 | **1.8** | 2.2 | 1.0 | 1.3 | 1.5 | 1.4 | 2.8 | 0.0 |
| Intrusion events per flight-hour | 3.26 | 3.29 | **3.61** | 3.93 | 3.95 | 3.83 | 2.91 | 4.19 | 4.95 | 4.76 |

`ckpt_300000` (not tabled): goal 92.5%, flight 1457 s, intrusions 1.086, intrusion time 87.2 s,
RA time 50.4 s, clean 55.2%, timeouts 7.5%.

Other references, same protocol:
- band50 500k: 97.8 / 63.4 / 1206 / 1.252 / 99.2 / RA 54.5
- linear miss 1M: 83.0 / 56.7 / 1874 / 1.343 / 125.1 / 63.4
- run 1 1M: 89.3 / 55.9 / 1550 / 1.209 / 102.6 / 51.8

The 600k, 1M and other candidates were chosen from the 200-episode seed-42 sweep (below), on
intrusions and navigation together. Their 1000-episode numbers are therefore mildly selection-biased.
The first 200 episodes of every 1000-episode run are bit-identical to its sweep run.

**Paired tests** (Δ, p). Shares use a two-sided binomial on discordant episodes; continuous metrics
use the Wilcoxon signed-rank test.

| Δ (a − b) | goal [pp] | clean [pp] | flight [s] | intr. events | intr. time [s] | intr-free [pp] | RA time [s] | sector time [s] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 600k vs hold | **−1.8 (8e-6)** | **+23.6 (<1e-4)** | **+319 (<1e-4)** | +0.046 (0.30) | −0.5 (0.77) | −3.1 (0.09) | **−84.9 (<1e-4)** | **+10.5 (<1e-4)** |
| 500k vs hold | **−3.5 (<1e-4)** | **+21.3 (<1e-4)** | **+426 (<1e-4)** | +0.040 (0.26) | −4.7 (0.48) | −3.0 (0.11) | **−91.7 (<1e-4)** | **+14.9 (<1e-4)** |
| 1M vs hold | **−1.3 (2e-4)** | **+20.0 (<1e-4)** | **+305 (<1e-4)** | **+0.103 (0.013)** | +8.8 (0.28) | **−6.7 (1e-4)** | **−86.3 (<1e-4)** | **+12.4 (<1e-4)** |
| 300k vs hold | **−7.5 (<1e-4)** | **+11.5 (<1e-4)** | **+605 (<1e-4)** | −0.041 (0.26) | **−9.1 (0.003)** | −0.2 (0.96) | **−79.5 (<1e-4)** | **+29.1 (<1e-4)** |
| 600k vs band25 500k | −0.4 (0.60) | **+4.1 (0.015)** | +28 (0.90) | **−0.157 (2e-4)** | **−10.7 (0.004)** | **+4.7 (0.005)** | **−10.5 (0.003)** | −4.2 (0.62) |
| 1M vs band25 500k | +0.1 (1.0) | +0.5 (0.82) | **+14 (0.003)** | **−0.100 (0.033)** | −1.4 (0.55) | +1.1 (0.53) | **−11.9 (0.012)** | −2.3 (0.73) |
| 600k vs arcs 400k | +1.0 (0.15) | **−19.0 (<1e-4)** | **+12 (2e-5)** | **−0.420 (<1e-4)** | **−44.8 (<1e-4)** | **+13.0 (<1e-4)** | **+31.8 (<1e-4)** | +2.6 (0.066) |
| 1M vs arcs 400k | **+1.5 (0.02)** | **−22.6 (<1e-4)** | −1 (0.30) | **−0.363 (<1e-4)** | **−35.5 (<1e-4)** | **+9.4 (<1e-4)** | **+30.4 (<1e-4)** | **+4.5 (0.024)** |
| 600k vs 500k | **+1.7 (0.012)** | +2.3 (0.18) | **−107 (<1e-4)** | +0.006 (0.81) | +4.2 (0.56) | −0.1 (1.0) | +6.8 (0.11) | **−4.4 (0.049)** |
| 600k vs 1M | −0.5 (0.46) | **+3.6 (0.032)** | **+14 (0.003)** | −0.057 (0.17) | −9.3 (0.075) | **+3.6 (0.034)** | +1.4 (0.68) | −1.9 (0.37) |
| 1M vs 500k | **+2.2 (9e-4)** | −1.3 (0.47) | **−121 (<1e-4)** | +0.063 (0.095) | **+13.5 (0.0096)** | −3.7 (0.032) | +5.4 (0.057) | −2.5 (0.14) |
| 600k + override vs 600k | +0.3 (0.63) | **−5.1 (<1e-4)** | **+64 (<1e-4)** | **−0.174 (<1e-4)** | **−27.9 (<1e-4)** | **+6.5 (<1e-4)** | +2.9 (0.059) | **+9.4 (<1e-4)** |
| 600k + override vs hold | **−1.5 (1e-4)** | **+18.5 (<1e-4)** | **+383 (<1e-4)** | **−0.128 (7e-4)** | **−28.4 (<1e-4)** | +3.4 (0.075) | **−82.0 (<1e-4)** | **+19.9 (<1e-4)** |
| 600k + override vs arcs | +1.3 (0.053) | **−24.1 (<1e-4)** | **+76 (<1e-4)** | **−0.594 (<1e-4)** | **−72.7 (<1e-4)** | **+19.5 (<1e-4)** | **+34.7 (<1e-4)** | **+12.1 (<1e-4)** |

Full tables: `data/sac_joint_cpa_band25_tanh/summary_paired_seed42.csv` and
`summary_paired_override_turnaway.csv`. Per-flight-hour paired-bootstrap CIs are in the first file
(`metric=intr_per_flight_hour`).

### Turn direction and key reliance

| | band25 500k | 300k | 400k | 500k | **600k** | 900k | 950k | 1M | 600k + override |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| conflict decisions with \|a_h\| > 0.1 (1000 eps) | 15,745 | 12,176 | 13,875 | 14,611 | 14,881 | 15,322 | 15,722 | 15,775 | — |
| heading agrees with CPA-opening turn | 50.2% | 49.7% | 50.5% | 50.0% | **51.5%** | 50.2% | 48.8% | 50.5% | 65.6% |
| 95% CI (episode bootstrap) | 49.1–51.3 | 48.6–51.0 | 49.5–51.6 | 48.9–51.0 | 50.4–52.6 | 49.2–51.2 | 47.7–50.0 | 49.4–51.6 | — |
| Δ vs band25, paired 95% CI [pp] | — | −2.0…+1.1 | −1.1…+1.8 | −1.7…+1.2 | −0.2…+2.9 | −1.4…+1.4 | −2.8…+0.1 | −1.1…+1.9 | — |
| speed agrees with CPA-opening change | 50.8% | 50.5% | 50.9% | 50.5% | 50.1% | 49.9% | 49.0% | 50.2% | — |

The override column is lower than 100% because the rule acts on slot 0's observed key while
agreement is scored against the most imminent reconstructed intruder, and the definitions differ in
edge cases.

Open-loop probe on each model's own first 200 seed-42 episodes (slot-0 conflict states):

| | band25 500k (linear) | linear miss 1M¹ | tanh 50k | 200k | 400k | 500k | **600k** | 800k | 1M |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| slot-0 conflict states | 2,221 | 2,817 | 2,277 | 1,841 | 1,993 | 1,763 | 1,777 | 1,932 | 2,230 |
| conflict \|miss side\|, median (key / NM) | 0.036 / 1.8 | 0.03 / 1.5 | 0.32 / 1.6 | 0.35 / 1.8 | 0.35 / 1.8 | 0.34 / 1.8 | 0.38 / 2.0 | 0.32 / 1.7 | 0.37 / 1.9 |
| slot-0 flip: \|Δa_heading\| | 0.016 | 0.021 | 0.082 | 0.099 | 0.110 | 0.104 | 0.127 | 0.098 | 0.098 |
| slot-0 flip: heading sign changes | 0.0% | 0.47% | 4.8% | 4.7% | 6.0% | 4.2% | **6.8%** | 3.9% | 4.5% |
| gradient points "turn away" | 55% | 49% | 53% | 66% | 65% | 60% | **72%** | 68% | 62% |
| flip-induced shift points away | 56% | — | 52% | 67% | 65% | 60% | **75%** | 69% | 63% |
| mean signed shift toward away [action units] | 0.002 | — | 0.004 | 0.027 | 0.023 | 0.017 | **0.040** | 0.025 | 0.015 |
| heading agrees with −sign(key₀) | 52.6% | 47.3% | 50.1% | 53.3% | 50.3% | 50.8% | 53.2% | 48.3% | 50.1% |
| \|∂a_h/∂key₀\| per key unit | 0.21 | 0.30 | 0.14 | 0.15 | 0.16 | 0.17 | 0.18 | 0.15 | 0.14 |
| all-slot flip, \|Δa_h\| all states | 0.559 | 0.611 | 0.242 | 0.401 | 0.463 | 0.439 | 0.453 | 0.431 | 0.433 |
| bearings mirrored: sign flips | 38.1% | 41.5% | 31.6% | 36.6% | 37.0% | 37.7% | 34.5% | 36.3% | 38.2% |

¹ From the predecessor's checked-in `probemiss_1000000.json`.

All 21 checkpoints are in `summary_probe_miss.csv`. The 95% CI on the 600k flip share is 4.9–8.9%,
and on its turn-away share 68–76%.

### Checkpoint sweep (first 200 seed-42 episodes; seed-43 columns are the training-time eval)

| ckpt | goal | clean | flight | intr. ev | Δ vs hold (p) | intr. s | RA s | sector s | timeouts | turn agree [95% CI] | flip0 sign / turn-away grad | floor / ceiling | α | seed-43 goal / clean / intr. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50k | 8.5% | 3.0% | 2911 | 1.250 | +0.125 (0.28) | 96.5 | 180.6 | 164.4 | 91.5% | 50.5 [48.1, 52.7] | 4.8% / 53% | 43 / 23% | 0.144 | 10 / 2 / 1.28 |
| 100k | 33.5% | 14.0% | 2615 | 1.135 | +0.010 (0.83) | 92.3 | 87.5 | 83.8 | 66.5% | 50.7 [47.8, 53.7] | 5.4% / 50% | 29 / 28% | 0.103 | 31 / 13 / 1.18 |
| 150k | 59.5% | 32.0% | 2252 | 1.160 | +0.035 (0.89) | 80.6 | 69.7 | 47.5 | 40.5% | 52.4 [50.3, 54.5] | 5.6% / 58% | 41 / 24% | 0.071 | 51 / 32 / 1.11 |
| 200k | 86.5% | 46.0% | 1696 | 1.120 | −0.005 (0.95) | 86.9 | 55.7 | 23.0 | 13.5% | 53.1 [50.9, 55.3] | 4.7% / 66% | 32 / 33% | 0.070 | 85 / 49 / 1.18 |
| 250k | 91.5% | 54.0% | 1567 | 1.140 | +0.015 (0.91) | 83.2 | 48.5 | 23.0 | 8.5% | 50.4 [47.9, 52.9] | 5.4% / 55% | 30 / 32% | 0.063 | 90 / 55 / 1.13 |
| 300k | 94.5% | 53.0% | 1446 | 1.065 | −0.060 (0.50) | 79.7 | 50.4 | 20.2 | 5.5% | 48.5 [46.1, 51.0] | 5.6% / 66% | 26 / 41% | 0.070 | 95 / 56 / 1.22 |
| 350k | 95.0% | 64.0% | 1370 | 1.170 | +0.045 (0.63) | 79.5 | 36.8 | 16.6 | 5.0% | 49.4 [47.2, 51.9] | 6.0% / 67% | 24 / 44% | 0.067 | 93 / 66 / 1.26 |
| 400k | 98.0% | 71.0% | 1293 | 1.265 | +0.140 (0.19) | 98.5 | 30.8 | 23.9 | 2.0% | 50.2 [47.8, 52.6] | 6.0% / 65% | 29 / 35% | 0.068 | 97 / 67 / 1.18 |
| 450k | 96.5% | 66.0% | 1286 | 1.385 | **+0.260 (0.01)** | 109.9 | 36.9 | 9.5 | 3.5% | 49.4 [47.5, 51.4] | 6.1% / 63% | 31 / 35% | 0.070 | 98 / 64 / 1.24 |
| 500k (= best_model) | 97.0% | 65.0% | 1296 | 1.135 | +0.010 (0.83) | 82.4 | 35.2 | 11.9 | 3.0% | 52.2 [49.9, 54.4] | 4.2% / 60% | 23 / 41% | 0.071 | 98 / 71 / 1.24 |
| 550k | 97.0% | 65.0% | 1222 | 1.150 | +0.025 (0.83) | 92.2 | 44.5 | 20.6 | 3.0% | 51.2 [48.5, 53.9] | 4.8% / 58% | 29 / 39% | 0.073 | 99 / 70 / 1.39 |
| **600k** | 98.5% | 63.5% | 1185 | 1.125 | +0.000 (0.76) | 85.0 | 53.1 | 8.7 | 1.5% | 51.9 [49.3, 54.6] | 6.8% / 72% | 23 / 46% | 0.076 | 96 / 65 / 1.14 |
| 650k | 99.5% | 58.0% | 1180 | 1.160 | +0.035 (0.69) | 81.0 | 45.6 | 10.7 | 0.5% | 51.5 [48.7, 54.2] | 5.9% / 69% | 28 / 40% | 0.075 | 98 / 62 / 1.10 |
| 700k | 99.5% | 64.0% | 1274 | 1.275 | +0.150 (0.11) | 92.0 | 46.8 | 14.7 | 0.5% | 50.8 [48.5, 53.3] | 4.6% / 65% | 23 / 45% | 0.072 | 97 / 70 / 1.20 |
| 750k | 97.0% | 58.0% | 1264 | 1.205 | +0.080 (0.25) | 88.0 | 44.3 | 12.5 | 3.0% | 49.8 [47.4, 52.2] | 4.7% / 70% | 34 / 32% | 0.070 | 100 / 67 / 0.98 |
| 800k | 99.5% | 61.0% | 1177 | 1.220 | +0.095 (0.24) | 83.3 | 42.6 | 15.7 | 0.5% | 49.3 [46.9, 52.0] | 3.9% / 68% | 25 / 45% | 0.070 | 100 / 67 / 1.18 |
| 850k | 97.5% | 60.5% | 1242 | 1.270 | **+0.145 (0.04)** | 101.7 | 54.4 | 20.4 | 2.5% | 47.7 [45.3, 50.1] | 4.7% / 59% | 27 / 41% | 0.068 | 98 / 61 / 1.11 |
| 900k | 98.0% | 65.0% | 1148 | 1.210 | +0.085 (0.33) | 84.1 | 39.4 | 13.6 | 2.0% | 48.7 [46.4, 51.1] | 4.5% / 58% | 20 / 50% | 0.072 | 96 / 63 / 1.17 |
| 950k | 99.0% | 64.5% | 1141 | 1.235 | +0.110 (0.14) | 99.5 | 52.6 | 7.8 | 1.0% | 47.6 [45.4, 50.0] | 5.1% / 68% | 26 / 43% | 0.065 | 97 / 59 / 1.26 |
| 1000k | 99.5% | 62.5% | 1139 | 1.135 | +0.010 (0.83) | 86.6 | 44.1 | 8.2 | 0.5% | 51.1 [48.6, 53.6] | 4.5% / 62% | 24 / 44% | 0.067 | 97 / 65 / 1.44 |
| model.zip | 98.5% | 61.5% | 1158 | 1.205 | +0.080 (0.32) | 92.0 | 45.8 | 9.4 | 1.5% | 50.3 [48.0, 52.8] | 4.1% / 63% | 25 / 43% | — | — |
| _hold-course_ | 100% | 41.5% | 854 | 1.125 | — | 87.9 | 129.1 | 0 | 0% | — | — | — | — | — |
| _band25 500k_ | 99.0% | 59.5% | 1147 | 1.305 | +0.180 | 100.9 | 52.5 | 24.7 | 1.0% | 50.3 [48.1, 52.6] | 0.0% / 55% | 35 / 32% | 0.075 | — |

At n=200 no checkpoint is below hold-course on intrusions at p<0.05. Two are above it (450k, 850k).
Across checkpoints ≥250k, intrusions are uncorrelated with flight time (ρ = −0.12, p=0.64) and with
step (+0.26, p=0.31). Seed-42 vs seed-43 rank correlations (n=16): flight +0.70 (p<0.01), RA +0.50,
clean +0.49, goal +0.31, intrusion time +0.41, **intrusion events −0.11 (p=0.70)**. The n=200 noise
is visible directly: 1M reads 1.135 here and 1.230 at n=1000.

### Outcome classes (seed-42 first 1000, share of episodes)

| outcome | 300k | 400k | 500k | **600k** | 900k | 950k | 1M | band25 500k | arcs | hold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| goal, clean, no intrusion | 15.9% | 17.6% | 18.4% | **19.1%** | 15.9% | 16.1% | 15.5% | 15.5% | 16.4% | 9.7% |
| goal, clean, ≥1 intrusion | 39.3% | 47.7% | 46.6% | 48.2% | 47.0% | 49.7% | 48.2% | 47.7% | 69.9% | 34.0% |
| goal via RA or sector exit | 37.3% | 31.7% | 31.5% | 30.9% | 34.9% | 33.2% | 35.0% | 35.4% | 10.9% | 56.3% |
| timeout, left sector | 3.3% | 1.3% | 1.5% | 0.4% | 1.5% | 0.4% | 0.4% | 0.9% | 0.5% | 0 |
| timeout, RA-trapped | 2.1% | 0.9% | 1.4% | 0.7% | 0.4% | 0.5% | 0.9% | 0.3% | 0.8% | 0 |
| timeout, drifting | 2.1% | 0.8% | 0.6% | 0.7% | 0.3% | 0.1% | 0.0% | 0.2% | 1.5% | 0 |

Per class at 600k:
- **Clean goals with an intrusion** (48.2%) fly 1,021 s and carry 1.8 events and 151 s of LoS.
- **Violating goals** (30.9%) fly 1,370 s with 136 s of RA time and 31 s outside the sector.
- **Timeouts** are 18 episodes in total.

Mean returns are +55.0 / −29.2 / −78.8 for clean-no-intrusion / clean-with-intrusion / violating,
so returns are trimodal, set by the two penalty families, and the shares do not move after 300k. The
violating-goal share is structural: 32–38% in every 50k training block from 200k to 1M, the same as
band25.

A traced clean-goal-with-intrusion episode (600k, ep 547) shows the failure. A converging intruder
holds predicted CPA at 0.2–0.6 NM for three minutes (t=480–660 s). Over those 18 decisions the
heading action alternates sign (+0.84, −0.66, −0.18, +0.62, …), so the heading drifts only from 166°
to 178°. Speed drops to the band floor and the aircraft enters LoS at t≈720 s. It never commits to a
side.

### Training progression (100k blocks, `logs/sac_joint_cpa_band25_tanh/training.csv`, stochastic, 7,251 episodes)

| block | 0 | 100k | 200k | 300k | 400k | 500k | 600k | 700k | 800k | 900k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| episodes | 347 | 457 | 668 | 724 | 793 | 806 | 850 | 869 | 862 | 875 |
| mean return | −300.2 | −90.1 | −47.6 | −42.5 | −35.8 | −37.4 | −27.9 | −36.6 | −33.8 | −36.2 |
| goal rate | 13.0% | 60.4% | 92.2% | 95.6% | 96.3% | 96.2% | 98.0% | 98.9% | 98.8% | 97.9% |
| band25 goal rate | 38.2% | 91.9% | 97.3% | 98.4% | 99.2% | — | — | — | — | — |
| clean-goal share | 4.0% | 31.7% | 56.6% | 60.1% | 63.8% | 62.8% | 63.4% | 64.8% | 65.1% | 63.7% |
| timeout share | 87.0% | 39.6% | 7.8% | 4.4% | 3.7% | 3.9% | 2.0% | 1.2% | 1.2% | 2.1% |
| flight time | 2,873 s | 2,191 s | 1,492 s | 1,378 s | 1,256 s | 1,236 s | 1,172 s | 1,147 s | 1,155 s | 1,138 s |
| intrusion events | 1.20 | 1.26 | 1.24 | 1.26 | 1.18 | 1.28 | 1.14 | 1.28 | 1.31 | 1.30 |
| band25 intrusion events | 1.56 | 1.50 | 1.40 | 1.43 | 1.39 | — | — | — | — | — |
| intrusion events per flight-hour | 1.51 | 2.07 | 2.98 | 3.30 | 3.39 | 3.74 | 3.51 | 4.02 | 4.09 | 4.12 |
| RA time | 211.4 s | 64.7 s | 55.9 s | 48.2 s | 45.7 s | 43.6 s | 41.5 s | 42.4 s | 43.5 s | 42.9 s |
| goal-via-violation share | 8.9% | 28.7% | 35.6% | 35.5% | 32.5% | 33.4% | 34.6% | 34.1% | 33.8% | 34.3% |
| SB3 critic loss (median) | 50.0 | 33.4 | 26.0 | 26.0 | 26.3 | 28.4 | 28.3 | 27.2 | 28.5 | 24.9 |
| α (median of SB3 records) | 0.142 | 0.073 | 0.065 | 0.068 | 0.071 | 0.074 | 0.075 | 0.071 | 0.071 | 0.066 |

Slopes per 100k:
- 500k–1M: goal +0.48 pp (p=0.001), flight −21 s (p=6e-5), clean +0.36 pp (p=0.49), intrusions
  +0.024 (p=0.062), RA time +0.3 s (p=0.80)
- 800k–1M: every metric flat (p ≥ 0.25)
- band25 over its own 300–500k: goal +0.68 pp (p=0.14), intrusions −0.098 (p=0.066)

### Optimizer diagnostics (held-out 4,096 transitions from `ckpt_1000000`'s first 200 seed-42 episodes)

| ckpt | 50k | 100k | 200k | 300k | 400k | 500k | 600k | 700k | 800k | 900k | 950k | 1000k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| α | 0.144 | 0.103 | 0.071 | 0.070 | 0.068 | 0.071 | 0.076 | 0.072 | 0.070 | 0.072 | 0.065 | 0.067 |
| held-out \|TD\| | 15.8 | 12.4 | 10.5 | 9.5 | 9.3 | 9.3 | 9.8 | 10.2 | 10.4 | 10.0 | 9.9 | 10.0 |
| twin spread | 18.4 | 14.1 | 12.6 | 11.9 | 12.5 | 12.8 | 13.0 | 13.2 | 13.6 | 13.5 | 12.9 | 12.8 |
| mean Q | −99.0 | −106.6 | −54.0 | −37.0 | −41.1 | −41.9 | −45.5 | −40.9 | −43.9 | −41.9 | −38.2 | −40.1 |
| corr(min-Q, discounted return) | 0.19 | 0.44 | 0.58 | 0.63 | 0.64 | 0.65 | 0.64 | 0.63 | 0.63 | 0.63 | 0.63 | 0.63 |

There is a mild |TD| rise from 9.3 (500k) to ~10 (650k–1M). No critic divergence, no α rise. The
batch is in-distribution for 1M, which mildly flatters the late checkpoints. The linear-key run's
held-out |TD| was 14.7–16.3 on its own batch; that batch was built the same way but is a different
one, so the comparison is indicative only. All 20 checkpoints are in `summary_critic_heldout.csv`.

## Recommendations

1. **Single-agent submission: keep `sac_nav_arcs` `ckpt_400000` unless the team decides to weight
   traffic safety over obstacle cleanliness.** No checkpoint here is a strict improvement.
   - If that weighting is chosen, the candidate is
     **`artifacts/sac_joint_cpa_band25_tanh/checkpoints/ckpt_600000_steps.zip`**: −0.42 intrusion
     events and −45 s intrusion time vs arcs, at −19 pp clean and +32 s RA time, with goal and flight
     tied.
   - Be explicit in the write-up that it ties, and does not beat, hold-course on intrusions
     (+0.046, p=0.30).
2. **Within this run, use `ckpt_600000`, not `best_model.zip` (500k) and not `model.zip`.**
   - 600k vs 500k: +1.7 pp goal and −107 s flight, safety tied.
   - 600k vs 1M: +3.6 pp clean and +3.6 pp intrusion-free.
   - Do not train this config further: navigation plateaued by ~300k (flight by ~625k), and
     intrusions drift +0.06 worse after 900k.
3. **Next single change (proposal): put the turn-away rule into `_get_action` and fine-tune from
   `ckpt_600000`.**
   - Measured as a test-time override: −0.174 events vs the live network on seed 42 (p<1e-4),
     −0.180 on seed 43 (p=1e-4) and −0.199 on `ckpt_1000000` (p<1e-4); −0.128 vs hold-course on seed 42 (p=7e-4), tied on seed 43 (p=0.95);
     intrusion time below hold on both seeds.
   - Its costs are navigational: −5 pp clean, +64 s flight, +9 s outside the sector. Fine-tuning with
     the rule in the loop lets the nav policy adapt to it; that adaptation is not verified.
   - The rule is a deterministic function of the observation, so it sits inside the competitor-owned
     action hook and changes nothing scored.
   - This is the cheapest test that separates "turn direction is unlearnable from this signal" from
     "turn direction is the missing piece".
4. **Do not expect more observation work to fix direction.** The key is measured correct (100% pass
   side, 99.1% opening rule), the network reads its sign the right way (55–72%, median 65%), and agreement is
   still at chance. What stops the reading from becoming a turn is the size of the learned
   directional component against the heading chatter.
   - Two alternatives to item 3, both untested: a dense shaping term on the change of predicted CPA
     for imminent conflicts, or a heading-reversal penalty to cut the 60–65% sign-flip rate.
   - The project's track record (`nav-mdp-observation-over-reward`) is that reward-weight changes
     have not helped on this MDP. That argues for the action-side change first.
5. **Selection practice.** Rank by seed-42 intrusions and navigation at n ≥ 200, and confirm at
   n=1000. Seed 43 disagreed again on intrusions (ρ = −0.11) after −0.08, −0.31 and +0.21 in earlier
   runs. `best_model.zip` (clean-only on seed 43) picked a checkpoint that is 107 s slower than 600k.

## Still open

- **Why the learned directional component stays at ≤0.04 action units.** Candidates: the heading
  chatter (and the entropy bonus that sustains it) masking a small bias; intrusion credit arriving
  minutes after the decision (median first warning 345–370 s before an intrusion); or the actor finding undirected manoeuvring
  good enough. None was tested causally.
- **Whether the override's nav cost can be trained away.** Measured only as a test-time override,
  not trained.
- **Seed variance.** One training seed. The input encoding and the initialisation are confounded in
  every comparison with band25: same `seed=0` and same input width, but different input statistics
  from step 1. A 6 pp / 0.13-event gap between seeds was within single-seed variance last time. The
  0.157-event gain over band25 sits at that scale, though the training log shows it throughout
  (300–500k, p=2e-4).
- **Why training wall-clock stalled for hours at 50k→100k and 450k→650k.** No log records it. Not
  relevant to the policy.
- **The `txt2hdg` traceback in the 150k eval subprocess.** Not reproduced or traced. It did not
  affect training or that eval's completion.

## Provenance

**Logs.**
- `logs/sac_joint_cpa_band25_tanh/training.csv`: 7,251 episodes, one segment. Used for all training
  numbers.
- `logs/sac_joint_cpa_band25_tanh_train.out`: 1,812 SB3 loss records, 20 eval launches, the
  best-model pick.
- `artifacts/sac_joint_cpa_band25_tanh/eval_log.csv` and `eval_<step>.log`: seed 43, 100 episodes per
  checkpoint. Used only for the seed-43 columns and the rank correlations.
- All 20 checkpoints, `model.zip` and `best_model.zip`: hyperparameters, α, `system_info.txt`,
  sha256.
- Band25: `logs/sac_joint_cpa_band25/training.csv` (3,674 episodes) and its stdout (918 records).
  Linear miss: `logs/sac_joint_cpa_miss/training.csv` and its stdout (1,052 records).
- `model_replay_buffer.pkl` was not used; the critic numbers are held-out.

**New rollouts.** All deterministic, one env and one model per process, at most four at a time, with
no training running.
- Seed 42, 200 episodes, full observations recorded for every episode: all 20 checkpoints,
  `model.zip`, and band25 `ckpt_500000` (needed for its probe; its first 200 episodes are
  bit-identical to the reference `band25_500k.csv`). `sw_200000` is bit-identical to the pre-measured
  `tanh_200k.csv`.
- Seed 42, 1000 episodes: `ckpt_300000`, 400k, 500k, 600k, 900k, 950k, 1M; hold-course under this
  config; 600k and 1M with the turn-away override.
- Seed 43, 300 episodes: 600k live, 600k with override, hold-course.
- The recorder is the predecessor's `record.py`, unchanged; `record_override.py` adds only the
  `--override turnaway` branch. Intrusions are logged per event by wrapping `_update_metrics` in the
  analysis process; the env source is untouched.

**Reused, not re-run** (current code, as provided):
- `scratchpad/band/runs/band25_500k.csv` (+ `_steps.npz`, `_behave.json`) and `band50_500k.csv`
- `scratchpad/miss/runs/full_{1000000,run1,hold}.csv`
- `data/sac_nav_arcs/eval_ckpt400000_1000ep.csv`
- `data/sac_joint_cpa_miss/probemiss_1000000.json` and its sweep CSV

Every reference headline number was recomputed from these CSVs and matches the values given.

**Caveats.**
1. Turn agreement and the encounter analysis use the first report's reconstructed geometry: 10 s
   finite-difference intruder velocity and straight-line CPA.
2. Probe states are each model's own first 200 episodes. Flipping a key creates states the policy
   never saw, so the flip shares bound sensitivity; they do not show use.
3. The candidates were selected on the seed-42 first-200 sweep and then measured on seed-42 first
   1000, which overlap, so the 600k-over-others margins are mildly optimistic. The override rule was
   fixed before it was run, tried once, and checked on seed 43.
4. Per-flight-hour rates are exposure normalisations; only per-episode events are scored.
5. The held-out critic batch comes from 1M's own rollouts and favours late checkpoints.
6. One training seed per configuration.
7. Scripts are in `experiments/reports/data/sac_joint_cpa_band25_tanh/scripts/`: the predecessor's
   `record.py`, `behave.py`, `probe_miss.py` and others, copied, with paths retargeted. They read and
   write the scratch `runs/` directory, so edit `R` to reproduce.
   - `probe_miss.py` is encoding-aware: NM = 5·artanh(|key|) and d key/d NM = (1−key²)/5 under tanh.
     It also saves per-state arrays for the clustered CIs.
   - `turnagree.py` adds the episode bootstrap; `enc_turn.py` is new.
   - Per-episode CSVs are next to the scripts: `eval_<ckpt>_seed42.csv` (1000-episode candidates,
     `holdtanh`, `ovr_*` overrides), `eval_*_seed43.csv`, `sweep42_<step>_200ep.csv`,
     `intrusions_*.csv`, `behaviour_*.json`, `probe/probemiss_*.json` (with per-state `_states.npz`),
     and the `summary_*.csv` tables quoted above.
   - `experiments/reports/data/` is gitignored, so these files exist on this machine only.
