# sac_joint_cpa_band25_tanh_shape_scratch — 1M-step SAC from scratch with potential-based CPA shaping

Full report with charts: https://claude.ai/artifact/VmCdseENLkvxV9A96kgnSS

**Verdict.** Learning with the shaping from step 0 did not reduce heading chatter, and it did not
teach turn direction. Heading agrees with the CPA-opening turn on **47.3–52.1%** of conflict
decisions at all 21 checkpoints (first 200 seed-42 episodes), and on **49.9–50.8%** for the three
1000-episode candidates; tanh 600k scores 51.5%. Chatter is slightly worse, not better. The heading
reverses on **67.7% / 66.6%** of decisions at 700k / 1M over 1000 episodes
(tanh 600k 63.0%, arcs 43.5%). Across the 21 matched checkpoints it averages +2.2 pp above the
unshaped tanh run (Wilcoxon p=8e-5). On seed 42
(first 1000, paired) nothing beats hold-course (1.127 intrusions):
- `ckpt_200000`: 1.099, −0.028 (p=0.41)
- `ckpt_700000`: 1.152, +0.025 (p=0.52)
- `ckpt_1000000`: 1.226, **+0.099 (p=0.005)**

Against tanh 600k (1.173), 700k ties on intrusions (−0.021, p=0.57). It flies **116 s shorter**
(p=7e-19), but loses **6.0 pp clean** (p=2e-4) and adds **+19.9 s RA time** (p=1e-6). The one
real effect of the shaping is faster navigation learning: the training-log goal rate reached its
plateau at 192k steps, against 435k for tanh. The shorter flights are shorter paths, not more speed.
**Keep none of it for submission.** `sac_nav_arcs` `ckpt_400000` stays primary. Tanh `ckpt_600000`
stays the reference joint checkpoint; scratch `ckpt_700000` is its equal on intrusions, not its
better. The binding constraint is still that the critic does not learn which way to turn. That holds
even at checkpoints where one opening decision is measurably worth −8 to −9 pp of LoS.

## Conclusions

- **Turn direction stayed at chance.** Definitions are unchanged from `sac_joint_cpa_band25_tanh.md`:
  conflict decisions have |a_h| > 0.1, the opening side comes from ±10° counterfactuals, and CIs
  resample whole episodes.
  - 21 checkpoints, first 200 seed-42 episodes:
    - every checkpoint is at 47.3–52.1%, pooled over 63,107 decisions
    - tanh at the same step scores 47.6–53.1% (parent sweep)
    - matched-step difference scratch − tanh: mean −1.05 pp (range −4.1 to +2.3)
    - no trend after 300k (Spearman ρ=+0.33, p=0.23)
  - 1000 episodes:
    - 200k 50.8% [49.7, 51.9], 700k 49.9% [48.7, 51.1], 1M 50.2% [49.1, 51.3]
    - tanh 700k 49.7%, tanh 600k 51.5% [50.4, 52.6] (reproduced)
    - paired against tanh 600k: −0.7, −1.6 [−3.2, 0.0], −1.3 pp
  - Speed agreement is also at chance: 47.3–53.4% (sweep), 47.9–50.5% (1000 episodes).
- **Chatter was not avoided; it grew exactly as in the unshaped run.**
  - Heading-sign reversal on consecutive decisions rises from **35.4% at 50k to 66.9% at 1M**
    (ρ=+0.82 with step after 300k, p=2e-4). Mean |Δheading| rises from 6.4° to 10.1–10.3°.
  - Tanh at the same steps: 34.7% → 65.9%. Scratch is +2.2 pp higher on average (−1.9 to +6.6;
    Wilcoxon p=8e-5).
  - 1000 episodes:
    - 700k 67.7% / 10.3°, 1M 66.6% / 10.1°, 200k 52.4% / 8.3°
    - tanh 600k 63.0% / 10.0°, tanh 700k 64.3%, arcs 400k 43.5% / 5.2°
  - The shaping pays for each zig-zag in both directions, and the policy learns the zig-zag anyway.
- **Miss-side key use is no stronger than tanh's.** Open-loop probe, slot-0 conflict states, each
  checkpoint's own first 200 episodes:
  - turn-away gradient share 51–72% (median 62%); tanh at the same steps 50–72%; tanh 600k 72%
  - slot-0 flip changes the heading sign in 3.5–6.1% of states (tanh 600k 6.8%)
  - flip-induced shift toward "away" is −0.001 to 0.032 action units (tanh 600k 0.040)
  - executed heading agrees with −sign(key₀) 47.4–52.6% of the time
- **Seed 42 (first 1000, paired): nothing beats hold-course.**
  - intrusion events vs hold:
    - 200k −0.028 (p=0.41), 700k +0.025 (p=0.52), 1M **+0.099 (p=0.005)**
    - tanh 600k +0.046 (p=0.30), tanh 700k **+0.193 (p=3e-6)**, tanh 1M **+0.103 (p=0.013)**
  - vs tanh 600k:
    - 200k: −0.074 events (p=0.06), but **−10.2 pp clean** (p=2e-9), **+96 s flight**, **+31 s RA**
    - 700k: −0.021 (p=0.57), −7.9 s intrusion time (p=0.10), **−6.0 pp clean** (p=2e-4),
      **−116 s flight**, **+19.9 s RA** (p=1e-6), **+1.5 pp goal** (p=7e-4)
    - 1M: +0.053 (p=0.20), −3.4 pp clean (p=0.052), **−82 s flight**, +6.7 s RA (p=0.037)
  - matched steps:
    - 700k vs tanh 700k: **−0.168 events (p=1e-4)**, −139 s flight, −4.5 pp clean, +23.7 s RA
    - 1M vs tanh 1M: −0.004 (p=0.91), −69 s flight, +0.2 pp clean, +8.1 s RA
    - Across all 21 matched 200-episode pairs scratch is **+0.049 events worse** on average
      (Wilcoxon p=0.035). The 700k win is tanh 700k being a bad checkpoint (1.320), not the
      shaping.
  - vs arcs 400k (current code): −0.37 to −0.49 events, but **−22.6 to −29.4 pp clean** and
    **+41 to +65 s RA time** (all p < 1e-15). This is the trade every joint run has made.
- **The short flight times are real, and they are route length.**
  - Seed-42 flight: 700k 1,054 s, 1M 1,088 s (tanh 600k 1,171; hold 852).
  - On episodes both reach the goal, 700k vs tanh 600k:
    - −93 s, path **−8.6 NM** (86.3 vs 94.8 NM; detour ratio 1.08 vs 1.14), ground speed −2.3 kt
    - in log terms the path explains all of the gap (−0.079 against −0.071 flight); speed works
      slightly the other way
  - Timeouts: 0.3% vs 1.8%. At ~1,950 s extra per timeout that is about 30 s of the 116 s mean gap.
  - The tighter route costs RA:
    - 700k: violating-goal share 38.4% vs 30.9%, RA events 0.474 vs 0.402
    - but violating goals fly 1,171 s vs 1,370 s: the shortcut is cut through a restricted area
      rather than flown round it
    - 1M is milder: RA +6.7 s, path −7.0 NM
  - The training log shows the same thing (flight shorter in every 100k block, p ≤ 0.08; RA time
    +8 to +18 s in every block from 100k). Seed 43 shows it too (1,008–1,120 s from 450k, against tanh
    1,105–1,193 s).
- **Speed use is still bang-bang and unchanged.** Floor / ceiling at 1000 episodes:
  - 200k 18 / 48%, 700k 28 / 40%, 1M 26 / 43% (tanh 600k 23 / 46%, tanh 700k 22 / 48%)
  - sweep range 17–41% / 27–50%, with no trend
  - mean CAS 294.9–299.9 kt
- **The shaping is inert, not exploited.**
  - Net shaping per episode is +1.85 / +1.87 / +1.94 (200k / 700k / 1M), against +1.98 for
    hold-course and +1.90 for tanh 600k, which were never trained on it. It is set by spawn
    geometry.
  - Summed |F| is 25–32 per episode, **14.6–19.9% of summed |reward|**, and cancels out: per-decision
    |F| 0.20–0.30, p1/p99 ±2.0, |F| > 1 on 6.5–10.2% of decisions.
  - No harvesting:
    - mean F on conflict decisions 0.11–0.14 (tanh 600k 0.15)
    - positive share 52–54% (tanh 600k 55%)
    - decisions near traffic (φ ≠ 0) 34–43% (tanh 600k 38%)
  - Return ranks intrusions the same way with or without F (ρ −0.41…−0.53 both ways).
- **A single opening turn is not always undone, and it is not the shaping that decides.**
  The fine-tune's closed-loop replay was repeated: first warning per encounter, heading forced ±20°
  for one decision, policy flies on, first 100 seed-42 episodes. ΔLoS (opening − closing):
  - scratch 700k **−9.0 pp [−13.8, −4.8]**, window events −0.085 [−0.17, 0.00]
  - tanh 700k (unshaped) **−7.9 pp [−13.6, −2.8]**
  - scratch 1M −2.6 pp [−7.9, +2.1], tanh 600k −1.8 pp [−6.6, +3.0], fine-tune 300k −2.8 pp
  - So the one-decision value of direction varies by checkpoint (0 to −9 pp), and the unshaped
    run's 700k has it too.
  - Persistence still pays more. Scratch 700k with 20° then hold for 2 decisions: −12.2 pp; held
    for 5: −17.0 pp [−23.9, −10.1]. Three forced decisions: −16 to −24 pp at every checkpoint
    tested.
  - At every checkpoint the unforced policy picks the opening side on **45.7–56.9%** of first
    warnings.
- **The critic does not prefer the opening turn, even where it is worth something.**
  - min(Q1,Q2) at ±10° on each model's conflict decisions prefers the opening side 47.9–50.7% of
    the time (200k, 400k, 700k, 1M), and 50.6% for tanh 600k. 700k: 48.9% [45.6, 52.3].
  - dQ/da_h points to the opening side 48.3–49.8% of the time.
  - That includes 700k, where the replay above measures a −9 pp LoS advantage. So the critic
    misses a real one-step advantage. It is not just reflecting a zero one.
- **The critic was healthy; this is not instability.**
  - SB3 critic loss median after 300k: 28.6 (tanh 27.1); max 83.7; no record above 100; rolling-20
    peak 1.13× its own 300–500k level (tanh 1.21×)
  - α 0.061–0.080 after 300k (tanh 0.061–0.079), last 0.0715
  - Held-out batch (4,096 transitions from `model.zip`'s first 200 episodes, shaped reward):
    - |TD| 9.7–11.2 from 150k on; tanh 600k 10.4 on the same batch
    - twin spread 12.3–14.4; corr(min-Q, discounted return) 0.61–0.64
- **Training: faster navigation, then flat for 600k steps.**
  - goal rate 93.1% in 100–200k (tanh 60.4%, p=4e-41); rolling goal within 1 pp of plateau at
    192k (tanh 435k)
  - rolling-median return within 5% of plateau at 243k (tanh 260k)
  - after 500k the slopes per 100k are flat: intrusions −0.005 (p=0.69), flight −2.3 s (p=0.59),
    return −1.2 (p=0.25)
  - training-log intrusions 1.21–1.36 in every block, against 1.14–1.31 for tanh; only the 600k
    block differs (p=0.006, tanh lower)
- **Selection.**
  - `best_model.zip` = `ckpt_400000` (identical sha `360bb2052fef`), picked on seed-43 clean (69%).
    On seed 42 it has 1.370 intrusions, +0.245 vs hold (p=0.008), the worst of the sweep after 50k.
  - Seed-43 vs seed-42 rank correlation on intrusions is +0.31 (n=20, p=0.18). Seed 43 again did
    not predict seed 42.
  - `model.zip` is one update past `ckpt_1000000`.
- **HDG incident: a float-formatting bug, not a non-finite action.**
  - The `ArgumentError` at ~841k is BlueSky's `txt2hdg` rejecting a heading printed in
    scientific notation.
  - `HeadingAction.execute` (`core/actions.py:79`) sends `f"HDG {ac_id} {new_hdg}"`. When
    |new_hdg| < 1e-4, Python prints e.g. `-1.4469e-05`. `txt2hdg` only accepts digits, `.`, `-`,
    `T` and `M`, so the string falls through to the navaid lookup and raises.
  - It recurred in this analysis' sweep: `ckpt_150000`, episode 171, decision 96, commanded
    heading −1.447e-05°. That is 1 in 537,450 recorded sweep decisions; 0 in the 462,112 decisions of
    the four new 1000-episode runs, with no traceback in any rollout or replay log. The expected rate is about 2e-4/360 = 5.6e-7 per decision.
  - Zero non-finite actions in either set.
  - The same error appears in older runs' eval logs (e.g. `artifacts/sac_joint_cpa_band25_tanh/eval_150000.log`).
  - Effect: one dropped heading command, so the aircraft keeps its previous target for 10 s.
    Harmless to these numbers.

## Reproduction

**Command.**
- From `artifacts/sac_joint_cpa_band25_tanh_shape_scratch/config.json`: `written_at`
  2026-11-25T19:16:49Z (21:16:49 local), `git_commit` `9963002`, `resume_from` null, seed 0.

```bash
python -m experiments.train --config sac_joint_cpa_band25_tanh_shape_scratch
```

- One segment: `logs/sac_joint_cpa_band25_tanh_shape_scratch/training.csv` holds episodes
  1→8,224 and timesteps 300→999,997, both monotone. There is no `training_from_*.csv`.
- `train_stdout.log`: 2,056 SB3 records and 20 seed-43 evals. It ends "best on seed 43: step 400000
  (clean 69.0%, goal 99.0%)" and "Saved model". It has one traceback (the HDG incident above).
- 20 checkpoints every 50k, 21:24 → 01:07; `model_replay_buffer.pkl` 220 MB.

**Source state.**
- The config (21:16:26) and `joint_cpa.py` (21:16:26) predate `config.json`. `rewards.py` was
  edited at 21:17:25, 36 s after launch, for the sibling `_rev` run. The running process had
  already imported it.
- Today's config resolves to the recorded `reward_config` with one extra field,
  `w_heading_reversal=0.0`, which only `JointCpaReversalEnv` reads. So today's code reproduces the
  run's reward.
- All of it is uncommitted; the working tree, not `9963002`, reproduces the run.
- The stored `observation_space` (22 keys, 136 floats) equals today's `JointCpaShapedEnv`'s and tanh
  600k's. Every checkpoint loads.
- Baselines (tanh 600k, hold, arcs 400k current code) are the fine-tune report's 1000-episode
  rollouts under the same env, reused rather than re-run. Their first 200 episodes match the parent
  sweep CSVs.

**Env** — `JointCpaShapedEnv` (`experiments/envs/mdps/joint_cpa.py`):
- `d_heading=20.0`, `d_speed=19.0` kt/decision, `action_frequency=10`, `cpa_sort_by="tcpa"`,
  `tangent_buffer_km=0.0`
- `spd_band_kt=(−25, +25)`, so CAS runs 266.6–316.6 kt
- `miss_side_encoding="tanh"`, `miss_side_scale_nm=5.0`
- `CompetitionEnv` defaults: `n_intruders=10, n_obstacles=5, episode_time_limit=3000,
  intrusion_distance=5.0`, official `core/scenario.py` generator

**Reward** (`JointRewardConfig`, read from `config.json`):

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
| **`w_cpa_shaping`** | **+5 × (0.99·φ(s′) − φ(s))**, φ = −Σᵢ exp(−max(tcpaᵢ,0)/300 s)·max(0, 1 − cpaᵢ/6 NM), φ(terminal)=0 on goal |

**SAC** (from the zips):
- `MultiInputPolicy`, [256,256], 2 critics, actor 101,892 parameters
- `learning_rate=3e-4`, `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`, `tau=0.005`,
  `learning_starts=100`, `train_freq=1`, `gradient_steps=1`, `target_update_interval=1`,
  `ent_coef="auto"` (target −2.0), `use_sde=False`, `seed=0`
- These are identical to `sac_joint_cpa_band25_tanh`.
- α 0.148 @50k → 0.070 @200k → 0.0715 @1M. Tanh at the same steps: 0.144 / 0.071 / 0.067.
- `num_timesteps` 1,000,000; `_episode_num` 8,224 (tanh 7,251, because its episodes were longer)
- SB3 2.9.0, torch 2.13.0, gymnasium 1.3.0, numpy 2.3.5, Python 3.13.4, CPU, macOS arm64
  (`system_info.txt`; `_stable_baselines3_version` is None)

## Results

### Scored metrics, official protocol (seed 42, first 1000 episodes, deterministic)

| metric | scratch 200k | **scratch 700k** | scratch 1M | tanh 600k | tanh 700k | tanh 1M | arcs 400k (submission, current code) | hold-course |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal completion rate [%] | 98.4 | **99.7** | 98.3 | 98.2 | 98.5 | 98.7 | 97.2 | 100.0 |
| Flight time [s] | 1267 | **1054** | 1088 | 1171 | 1194 | 1157 | 1156 | 852 |
| Intrusion events | 1.099 | **1.152** | 1.226 | 1.173 | 1.320 | 1.230 | 1.592 | 1.127 |
| Intrusion time [s] | 91.4 | **87.9** | 95.4 | 95.8 | 105.4 | 105.1 | 140.3 | 96.3 |
| Restricted-area events | 0.538 | **0.474** | 0.451 | 0.402 | 0.416 | 0.463 | 0.122 | 0.812 |
| Restricted-area time [s] | 75.68 | **64.92** | 51.75 | 45.02 | 41.22 | 43.62 | 10.76 | 129.91 |
| Sector-exit events | 0.142 | **0.052** | 0.064 | 0.075 | 0.106 | 0.090 | 0.077 | 0.000 |
| Time outside sector [s] | 21.71 | **10.73** | 11.03 | 10.48 | 13.94 | 12.39 | 7.80 | 0.00 |
| Clean-goal share [%] | 57.1 | **61.3** | 63.9 | 67.3 | 65.8 | 63.7 | 86.5 | 43.7 |
| Intrusion-free episodes [%] | 36.1 | **34.5** | 32.6 | 34.3 | 29.6 | 30.7 | 21.3 | 37.4 |
| All-zero [%] | 15.7 | **17.0** | 15.9 | 19.1 | 15.9 | 15.5 | 16.5 | 9.7 |
| Timeouts [%] | 1.6 | **0.3** | 1.7 | 1.8 | 1.5 | 1.3 | 2.8 | 0.0 |
| Intrusion events per flight-hour | 3.12 | **3.93** | 4.06 | 3.61 | 3.98 | 3.83 | 4.96 | 4.76 |

The candidates were picked from the 200-episode sweep below:
- 200k: lowest intrusions
- 700k: lowest intrusions once navigation had converged
- 1M: the final checkpoint (= `model.zip` less one update)

Their first 200 episodes are bit-identical to the sweep runs. Tanh 700k was rolled out here, and tanh
1M is the parent's `eval_1000000_seed42.csv`.

**Paired tests** (Δ, p). Shares use a two-sided binomial on discordant episodes; continuous metrics
use the Wilcoxon signed-rank test.

| Δ (a − b) | goal [pp] | clean [pp] | flight [s] | intr. events | intr. time [s] | intr-free [pp] | RA events | RA time [s] | sector time [s] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 200k vs hold | **−1.6 (3e-5)** | **+13.4** | **+415** | −0.028 (0.41) | **−4.9 (0.032)** | −1.3 (0.49) | **−0.274** | **−54.2** | **+21.7** |
| 700k vs hold | −0.3 (0.25) | **+17.6** | **+203** | +0.025 (0.52) | −8.4 (0.07) | −2.9 (0.09) | **−0.338** | **−65.0** | **+10.7** |
| 1M vs hold | **−1.7 (2e-5)** | **+20.2** | **+236** | **+0.099 (0.005)** | −0.9 (0.81) | **−4.8 (0.003)** | **−0.361** | **−78.2** | **+11.0** |
| tanh 600k vs hold | **−1.8 (8e-6)** | **+23.6** | **+319** | +0.046 (0.30) | −0.5 (0.77) | −3.1 (0.09) | **−0.410** | **−84.9** | **+10.5** |
| tanh 700k vs hold | **−1.5 (6e-5)** | **+22.1** | **+342** | **+0.193 (3e-6)** | +9.1 (0.057) | **−7.8 (6e-6)** | **−0.396** | **−88.7** | **+13.9** |
| 200k vs tanh 600k | +0.2 (0.86) | **−10.2 (2e-9)** | **+96 (1e-8)** | −0.074 (0.06) | **−4.3 (0.042)** | +1.8 (0.32) | **+0.136 (2e-6)** | **+30.7 (1e-11)** | **+11.2 (9e-5)** |
| 700k vs tanh 600k | **+1.5 (7e-4)** | **−6.0 (2e-4)** | **−116 (7e-19)** | −0.021 (0.57) | −7.9 (0.10) | +0.2 (0.95) | **+0.072 (0.002)** | **+19.9 (1e-6)** | +0.2 (0.64) |
| 1M vs tanh 600k | +0.1 (1.0) | −3.4 (0.052) | **−82 (2e-18)** | +0.053 (0.20) | −0.4 (0.50) | −1.7 (0.35) | +0.049 (0.054) | **+6.7 (0.037)** | +0.6 (0.54) |
| 700k vs tanh 700k | **+1.2 (0.008)** | **−4.5 (0.010)** | **−140 (7e-21)** | **−0.168 (1e-4)** | **−17.5 (5e-4)** | **+4.9 (0.003)** | **+0.058 (0.005)** | **+23.7 (1e-9)** | **−3.2 (0.027)** |
| 1M vs tanh 1M | −0.4 (0.56) | +0.2 (0.95) | **−69 (2e-8)** | −0.004 (0.91) | −9.7 (0.56) | +1.9 (0.25) | −0.012 (0.88) | **+8.1 (0.032)** | −1.4 (0.18) |
| 700k vs arcs 400k | **+2.5 (5e-6)** | **−25.2** | **−102 (1e-4)** | **−0.440** | **−52.4** | **+13.2** | **+0.352** | **+54.2** | +2.9 (0.27) |
| 1M vs arcs 400k | +1.1 (0.10) | **−22.6** | **−68 (4e-6)** | **−0.366** | **−44.9** | **+11.3** | **+0.329** | **+41.0** | +3.2 (0.32) |
| 700k vs 1M | **+1.4 (0.001)** | −2.6 (0.12) | −34 (0.50) | **−0.074 (0.036)** | **−7.5 (0.031)** | +1.9 (0.26) | +0.023 (0.24) | **+13.2 (0.002)** | −0.3 (0.97) |
| 700k vs fine-tune 210k | **+1.8 (1e-4)** | −2.4 (0.18) | **−119 (7e-16)** | **−0.080 (0.038)** | **−9.4 (0.009)** | **+4.3 (0.009)** | −0.068 (0.10) | **+13.2 (0.001)** | +0.2 (0.85) |

Unmarked bold p-values in the hold and arcs rows are < 1e-7. The full table is
`data/sac_joint_cpa_band25_tanh_shape_scratch/summary_paired_seed42.csv`.

### Turn direction, chatter and the critic

| | tanh 600k | tanh 700k | scratch 200k | scratch 700k | scratch 1M | arcs 400k |
|---|---:|---:|---:|---:|---:|---:|
| conflict decisions, \|a_h\| > 0.1 (1000 eps) | 14,881 | 15,593 | 13,008 | 14,931 | 15,499 | — |
| heading agrees with CPA-opening turn | 51.5% | 49.7% | 50.8% | 49.9% | 50.2% | — |
| 95% CI (episode bootstrap) | 50.4–52.6 | 48.6–50.7 | 49.7–51.9 | 48.7–51.1 | 49.1–51.3 | — |
| Δ vs tanh 600k, paired 95% CI [pp] | — | −3.3…−0.3 | −2.2…+0.8 | −3.2…0.0 | −2.9…+0.3 | — |
| speed agrees with CPA-opening change | 50.1% | 50.2% | 50.5% | 50.0% | 47.9% | — |
| heading reversal rate / mean \|Δhdg\| | 63.0% / 10.0° | 64.3% / 10.0° | 52.4% / 8.3° | 67.7% / 10.3° | 66.6% / 10.1° | 43.5% / 5.2° |
| CAS at band floor / ceiling | 23 / 46% | 22 / 48% | 18 / 48% | 28 / 40% | 26 / 43% | (no SPD) |
| critic prefers opening side (±10°, 200 eps) | 50.6% | — | 50.6% | 48.9% | 47.9% | — |

### Checkpoint sweep (first 200 seed-42 episodes; tanh columns are the parent's sweep at the same step)

| ckpt | goal | clean | flight | tanh flight | intr. ev | Δ vs hold (p) | tanh intr. | Δ vs tanh same step (p) | RA s | turn agree | tanh turn | reversal | tanh reversal | turn-away grad | floor / ceil | α | held-out \|TD\| | seed-43 intr. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50k | 36.5% | 13.5% | 2631 | 2911 | 1.365 | +0.240 (0.053) | 1.250 | +0.115 (0.32) | 167.4 | 47.6 | 50.5 | 35.4% | 34.7% | 53% | 19 / 42% | 0.148 | 17.6 | 1.40 |
| 100k | 82.5% | 37.5% | 1968 | 2615 | 1.210 | +0.085 (0.55) | 1.135 | +0.075 (0.58) | 88.9 | 48.3 | 50.7 | 42.6% | 40.2% | 61% | 30 / 36% | 0.106 | 12.6 | 1.17 |
| 150k | 98.0% | 52.0% | 1428 | 2252 | 1.180 | +0.055 (0.68) | 1.160 | +0.020 (0.99) | 68.1 | 48.8 | 52.4 | 47.0% | 42.8% | 53% | 24 / 37% | 0.082 | 10.7 | 1.29 |
| 200k | 98.5% | 52.5% | 1300 | 1696 | **1.015** | −0.110 (0.18) | 1.120 | −0.105 (0.31) | 77.2 | 50.1 | 53.1 | 52.6% | 46.0% | 51% | 17 / 48% | 0.070 | 10.1 | 1.03 |
| 250k | 98.0% | 53.5% | 1260 | 1567 | 1.210 | +0.085 (0.49) | 1.140 | +0.070 (0.51) | 57.5 | 50.2 | 50.4 | 56.0% | 50.7% | 67% | 24 / 42% | 0.074 | 10.2 | 1.07 |
| 300k | 98.5% | 62.5% | 1212 | 1446 | 1.215 | +0.090 (0.32) | 1.065 | +0.150 (0.09) | 57.7 | 47.3 | 48.5 | 59.3% | 54.3% | 66% | 30 / 34% | 0.066 | 10.4 | 1.36 |
| 350k | 99.0% | 65.0% | 1164 | 1370 | 1.235 | +0.110 (0.25) | 1.170 | +0.065 (0.46) | 64.5 | 50.0 | 49.4 | 62.0% | 57.9% | 69% | 23 / 40% | 0.069 | 10.1 | 1.27 |
| 400k (= best_model) | 98.0% | 57.5% | 1189 | 1293 | 1.370 | **+0.245 (0.008)** | 1.265 | +0.105 (0.26) | 49.5 | 49.1 | 50.2 | 61.9% | 60.4% | 61% | 33 / 32% | 0.070 | 9.8 | 1.29 |
| 450k | 99.5% | 59.5% | 1157 | 1286 | 1.165 | +0.040 (0.64) | 1.385 | **−0.220 (0.022)** | 58.9 | 48.3 | 49.4 | 64.0% | 59.4% | 57% | 34 / 30% | 0.073 | 10.3 | 1.27 |
| 500k | 99.5% | 61.0% | 1164 | 1296 | 1.305 | **+0.180 (0.036)** | 1.135 | **+0.170 (0.012)** | 54.7 | 50.4 | 52.2 | 63.6% | 61.6% | 57% | 35 / 28% | 0.073 | 10.5 | 1.17 |
| 550k | 99.0% | 65.5% | 1160 | 1222 | 1.290 | +0.165 (0.12) | 1.150 | +0.140 (0.18) | 73.7 | 49.4 | 51.2 | 61.9% | 62.1% | 58% | 34 / 30% | 0.076 | 10.3 | 1.23 |
| 600k | 98.5% | 62.0% | 1145 | 1185 | 1.260 | +0.135 (0.19) | 1.125 | +0.135 (0.08) | 65.0 | 47.8 | 51.9 | 62.7% | 62.7% | 54% | 26 / 41% | 0.075 | 11.2 | 1.33 |
| 650k | 99.5% | 59.5% | 1087 | 1180 | 1.165 | +0.040 (0.65) | 1.160 | +0.005 (0.80) | 64.6 | 47.8 | 51.5 | 65.4% | 64.0% | 64% | 25 / 41% | 0.073 | 11.0 | 1.11 |
| **700k** | 99.0% | 58.0% | 1096 | 1274 | **1.110** | −0.015 (0.71) | 1.275 | −0.165 (0.14) | 65.4 | 48.8 | 50.8 | 66.9% | 64.4% | 62% | 30 / 37% | 0.069 | 10.3 | 1.13 |
| 750k | 98.5% | 63.0% | 1138 | 1264 | 1.290 | +0.165 (0.09) | 1.205 | +0.085 (0.47) | 47.3 | 48.9 | 49.8 | 65.1% | 64.4% | 63% | 32 / 36% | 0.066 | 10.1 | 1.31 |
| 800k | 96.5% | 61.0% | 1169 | 1177 | 1.260 | +0.135 (0.16) | 1.220 | +0.040 (0.45) | 46.1 | 51.2 | 49.3 | 64.1% | 65.9% | 65% | 41 / 27% | 0.067 | 9.7 | 1.27 |
| 850k | 94.0% | 61.5% | 1120 | 1242 | 1.240 | +0.115 (0.16) | 1.270 | −0.030 (0.69) | 46.1 | 49.7 | 47.7 | 65.6% | 64.1% | 66% | 24 / 45% | 0.066 | 10.2 | 1.19 |
| 900k | 98.5% | 66.5% | 1084 | 1148 | 1.340 | **+0.215 (0.012)** | 1.210 | +0.130 (0.16) | 55.0 | 49.4 | 48.7 | 67.3% | 65.1% | 62% | 24 / 43% | 0.069 | 10.1 | 1.00 |
| 950k | 98.5% | 59.5% | 1072 | 1141 | 1.330 | **+0.205 (0.019)** | 1.235 | +0.095 (0.42) | 55.8 | 49.9 | 47.6 | 64.7% | 64.0% | 72% | 20 / 50% | 0.073 | 9.7 | 1.17 |
| 1M | 97.0% | 63.5% | 1126 | 1139 | 1.250 | +0.125 (0.20) | 1.135 | +0.115 (0.30) | 53.5 | 49.9 | 51.1 | 66.9% | 65.9% | 68% | 28 / 42% | 0.072 | 10.1 | 1.24 |
| model.zip | 98.0% | 66.0% | 1112 | 1158 | 1.235 | +0.110 (0.23) | 1.205 | +0.030 (0.85) | 51.3 | 52.1 | 50.3 | 67.0% | 65.6% | 68% | 28 / 42% | — | 10.1 | — |
| _hold-course_ | 100% | 41.5% | 854 | — | 1.125 | — | — | — | 129.1 | — | — | — | — | — | — | — | — | — |
| _tanh 600k_ | 98.5% | 63.5% | 1185 | — | 1.125 | +0.000 | — | — | 53.1 | 51.9 | — | 62.7% | — | 72% | 23 / 46% | 0.076 | 10.4 | 1.14 |

Sweep summary:
- At n=200 no checkpoint is significantly below hold-course; four are above it at p<0.05 (400k, 500k,
  900k, 950k).
- Flight time is shorter than tanh's at the same step at every checkpoint (21/21, mean −194 s), and
  falls with step (ρ=−0.74 after 300k, p=0.002). Intrusions do not trend (ρ=+0.21, p=0.44).
- Held-out |TD| is on this run's shaped batch.

### Closed-loop counterfactual: what one decision's direction is worth

Replays cover the first 100 seed-42 episodes and the first warning of each encounter (up to 3 per
episode). The heading at decision k is forced ±20°, the policy flies on, and the window is 40
decisions. Opening = the side with the larger CPA at k+1. Δ = opening − closing; CIs bootstrap over
encounters. The tanh 600k and fine-tune 300k rows are the fine-tune report's.

| model, forcing | n enc. | ΔCPA k+3 [NM] | ΔCPA k+6 | ΔCPA k+12 | LoS open / close | ΔLoS [pp] | Δ intrusion events in window | policy turns opening way |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| scratch 700k, 1 decision | 188 | +0.69 | +0.57 [−0.13, 1.23] | +0.54 | 45.7 / 54.8% | **−9.0 [−13.8, −4.8]** | −0.085 [−0.17, 0.00] | 45.7% |
| scratch 1M, 1 decision | 190 | +0.60 | +0.19 [−0.29, 0.68] | +0.26 | 50.0 / 52.6% | −2.6 [−7.9, +2.1] | +0.03 [−0.05, +0.11] | 55.3% |
| tanh 700k, 1 decision | 177 | +1.03 | +0.85 [0.40, 1.32] | +0.37 | 45.8 / 53.7% | **−7.9 [−13.6, −2.8]** | −0.079 [−0.16, 0.00] | 50.3% |
| tanh 600k, 1 decision | 167 | +1.08 | +0.26 [−0.23, 0.77] | −0.04 | 46.7 / 48.5% | −1.8 [−6.6, +3.0] | +0.07 [−0.03, +0.17] | 56.9% |
| fine-tune 300k, 1 decision | 179 | +0.29 | +0.33 | +0.10 | 48.6 / 51.4% | −2.8 [−8.4, +2.8] | −0.04 | 50.3% |
| scratch 700k, 20° then hold 2 | 188 | +4.49 | +1.20 | +0.69 | 45.2 / 57.4% | **−12.2 [−19.1, −6.4]** | **−0.16 [−0.28, −0.05]** | — |
| scratch 700k, 20° then hold 5 | 188 | +4.49 | +4.57 | +0.62 | 44.7 / 61.7% | **−17.0 [−23.9, −10.1]** | **−0.14 [−0.26, −0.03]** | — |
| scratch 700k, 3 decisions (60°) | 188 | +4.33 | +3.07 | +1.08 | 38.3 / 58.0% | **−19.7 [−27.7, −11.2]** | **−0.18 [−0.34, −0.02]** | — |
| scratch 1M, 3 decisions | 190 | — | — | — | — | **−23.7 [−31.6, −15.3]** | **−0.25** | — |
| tanh 700k, 3 decisions | 177 | — | — | — | — | **−21.5 [−29.4, −13.6]** | **−0.28** | — |

What the replays show:
- **Not specific to the shaping.** One decision's direction is worth −8 to −9 pp of LoS at 700k in
  both runs, and nothing at 600k or 1M. It is a property of the checkpoint's continuation.
- **Not exploited.** Where the advantage exists, the actor (45.7%, 50.3%) and the critic (48.9%) are
  still at chance.
- **Persistence still dominates.** Held turns and three-decision turns are worth −12 to −24 pp
  everywhere.

Determinism:
- every replayed episode reproduced its plain run (0 of 400 non-deterministic)
- the single-decision variant in the hold-only run matches the full run exactly (−9.0 pp)

### Shaping term (seed 42, first 1000, per episode)

| | hold | tanh 600k | tanh 700k | scratch 200k | scratch 700k | scratch 1M |
|---|---:|---:|---:|---:|---:|---:|
| net shaping Σ F | +1.98 | +1.90 | +1.97 | +1.85 | +1.87 | +1.94 |
| Σ \|F\| | 5.4 | 30.9 | 32.5 | 25.4 | 30.3 | 32.2 |
| Σ \|F\| / Σ \|reward\| | 3.0% | 19.6% | 19.8% | 14.6% | 18.5% | 19.9% |
| per-decision \|F\| mean / p99 | 0.06 / 1.08 | 0.26 / 2.00 | 0.27 / 2.06 | 0.20 / 1.72 | 0.29 / 1.99 | 0.30 / 2.08 |
| mean F on conflict decisions | −0.04 | 0.15 | 0.11 | 0.11 | 0.13 | 0.14 |
| decisions with φ ≠ 0 | 55% | 38% | 39% | 34% | 42% | 43% |
| ρ(Σ F, intrusion events) | +0.89 | +0.71 | +0.72 | +0.70 | +0.72 | +0.76 |
| return / return − Σ F | −68.4 / −70.4 | −28.9 / −30.8 | −34.2 / −36.2 | −48.9 / −50.8 | −34.7 / −36.6 | −32.9 / −34.8 |

### Outcome classes (seed-42 first 1000, share of episodes)

| outcome | scratch 200k | scratch 700k | scratch 1M | tanh 600k | tanh 700k | tanh 1M | arcs | hold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| goal, clean, no intrusion | 15.7% | 17.0% | 15.9% | 19.1% | 15.9% | 15.5% | 16.5% | 9.7% |
| goal, clean, ≥1 intrusion | 41.4% | 44.3% | 48.0% | 48.2% | 49.9% | 48.2% | 70.0% | 34.0% |
| goal via RA or sector exit | 41.3% | 38.4% | 34.4% | 30.9% | 32.7% | 35.0% | 10.7% | 56.3% |
| timeout, left sector | 0.7% | 0.3% | 0.5% | 0.4% | 0.6% | 0.4% | 0.5% | 0 |
| timeout, RA-trapped | 0.6% | 0 | 0.7% | 0.7% | 0.2% | 0.9% | 0.8% | 0 |
| timeout, drifting | 0.3% | 0 | 0.5% | 0.7% | 0.7% | 0 | 1.5% | 0 |

700k by class:
- clean goals fly 971–973 s (tanh 600k 1,021–1,055 s)
- violating goals fly 1,171 s with 169 s RA and 24 s outside the sector (tanh 600k 1,370 s, 136 s,
  31 s)
- mean returns +55.8 / −24.4 / −83.9

The violating-goal share (34–41%) is structural, as in every joint run. The faster-flying checkpoints
buy their time partly by putting more episodes into it.

### Training progression (100k blocks; stochastic actor; shaped return for scratch, unshaped for tanh)

| block | 0 | 100k | 200k | 300k | 400k | 500k | 600k | 700k | 800k | 900k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| episodes (scratch / tanh) | 393 / 347 | 669 / 457 | 820 / 668 | 872 / 724 | 881 / 793 | 907 / 806 | 919 / 850 | 929 / 869 | 916 / 862 | 918 / 875 |
| goal rate, scratch | 41.0% | **93.1%** | 98.5% | 98.5% | 99.0% | 99.1% | 98.8% | 99.1% | 98.3% | 98.3% |
| goal rate, tanh | 13.0% | 60.4% | 92.2% | 95.6% | 96.3% | 96.2% | 98.0% | 98.9% | 98.8% | 97.9% |
| clean share, scratch / tanh | 17 / 4% | 52 / 32% | 57 / 57% | 62 / 60% | 65 / 64% | 64 / 63% | 64 / 63% | 61 / 65% | 66 / 65% | 61 / 64% |
| flight time, scratch / tanh [s] | 2540 / 2873 | 1490 / 2191 | 1215 / 1492 | 1143 / 1378 | 1130 / 1256 | 1099 / 1236 | 1084 / 1172 | 1072 / 1147 | 1087 / 1155 | 1086 / 1138 |
| intrusion events, scratch | 1.24 | 1.36 | 1.21 | 1.31 | 1.25 | 1.26 | 1.24 | 1.23 | 1.24 | 1.24 |
| intrusion events, tanh | 1.20 | 1.26 | 1.24 | 1.26 | 1.18 | 1.28 | 1.14 | 1.28 | 1.31 | 1.30 |
| RA time, scratch / tanh [s] | 179 / 211 | 77 / 65 | 72 / 56 | 60 / 48 | 59 / 46 | 51 / 44 | 50 / 41 | 56 / 42 | 52 / 43 | 61 / 43 |
| goal-via-violation, scratch / tanh | 24 / 9% | 41 / 29% | 42 / 36% | 36 / 36% | 34 / 33% | 35 / 33% | 35 / 35% | 38 / 34% | 33 / 34% | 37 / 34% |
| SB3 critic loss median, scratch / tanh | 65 / 50 | 41 / 33 | 33 / 26 | 30 / 26 | 31 / 26 | 31 / 28 | 29 / 28 | 27 / 27 | 26 / 29 | 27 / 25 |
| α median, scratch / tanh | 0.140 / 0.142 | 0.078 / 0.073 | 0.072 / 0.065 | 0.069 / 0.068 | 0.073 / 0.071 | 0.075 / 0.074 | 0.074 / 0.075 | 0.067 / 0.071 | 0.066 / 0.071 | 0.072 / 0.066 |

Mann-Whitney per block, scratch vs tanh:
- goal: p ≤ 4e-4 through 500k, n.s. after
- flight: p ≤ 0.02 through 800k
- intrusions: n.s. in every block except 600k (p=0.006, tanh lower)

## Recommendations

1. **Submission: keep `sac_nav_arcs` `ckpt_400000`.** No checkpoint of this run beats hold-course on
   seed-42 intrusions, and every one loses ≥ 22 pp clean and ≥ 41 s RA time against arcs.
2. **Do not keep this run as the joint reference.**
   - `ckpt_700000` ties tanh 600k on intrusions (−0.021, p=0.57) and flies 116 s shorter, but loses
     6.0 pp clean and 20 s RA time. It is a different point on the same nav–RA trade, not an
     improvement.
   - If a shorter-flight joint checkpoint is ever wanted, it is
     `artifacts/sac_joint_cpa_band25_tanh_shape_scratch/checkpoints/ckpt_700000_steps.zip`.
     Do not use `best_model.zip` (= 400k, +0.245 events vs hold on seed 42) or `model.zip`
     (+0.099 vs hold, p=0.005 at 1M).
   - Do not train this config further.
3. **Retire CPA shaping as a lever for turn direction.**
   - From a trained critic (the fine-tune) and from step 0 (this run), it moved neither direction
     (≈ 50%) nor chatter (+2.2 pp, worse).
   - Its only measurable effect was faster early navigation, plus tighter routes that trade clean
     share for flight time.
4. **What this predicts for `sac_joint_cpa_band25_tanh_rev`** (heading-reversal penalty +
   `prev_heading_action` obs; not analysed here). This is a prediction, not a measurement.
   - The reversal penalty is the first lever that targets chatter directly. Chatter is not a
     by-product of the reward's shape: it grew identically with and without shaping (35% → 66%).
     So expect the reversal rate to fall toward arcs' 43%.
   - Lower chatter alone should not move turn direction. At 700k, one opening decision is worth −8
     to −9 pp of LoS in both runs, and neither actor nor critic picks it.
   - So judge `_rev` on two separate questions: (a) does reversal fall? (b) does turn agreement rise
     above ~52% at n=1000? If (a) holds without (b), the bottleneck is credit for direction, not
     persistence. The 30 s `action_frequency` proposal would then be expected to fail the same way.
   - Judge it on seed-42 paired intrusions vs hold **and** on clean/RA vs tanh 600k. The shorter
     flights here came with RA cost.
5. **Fix, separately from any training run, the HDG formatting bug.** `core/actions.py:79` should
   format the heading with fixed precision (e.g. `f"{new_hdg:.6f}"`). It drops about one command
   per 2M decisions. It is not a scoring-path bug, and changing it changes no stored checkpoint's
   numbers measurably, but it is a latent source of tracebacks in every run. This is a proposal and
   was not applied (read-only investigation).
6. **Selection practice unchanged.** Rank by seed-42 intrusions and navigation at n ≥ 200, then
   confirm at n=1000. Seed 43 failed again (ρ=+0.31 on intrusions), and `best_model.zip` picked one
   of the worst seed-42 checkpoints.

## Still open

- **Why the one-decision value differs by checkpoint** (−9 pp at 700k in both runs, ~0 at 600k and
  1M). It may be how strongly each continuation reverses. The scratch 700k reversal rate is the
  highest of the four, so the simple "more chatter undoes more" story does not fit. I did not
  trace it.
- **Why the critic misses a −9 pp LoS advantage.** At about 5 + 0.5 × LoS seconds per event that
  advantage is worth roughly 1–2 reward units per encounter. It is comparable to the ±10° Q gap the
  critic does produce (median 1.4), but in an unrelated direction. Off-policy queries at ±10° with
  reconstructed geometry may understate the critic. The closed-loop replays use real dynamics.
- **Why shaping sped up early navigation.** Goal reached 93% vs 60% in 100–200k. The shaping is
  near zero away from traffic, so this could be seed luck in a single paired comparison. There is
  one seed per configuration.
- **Seed variance.** One training seed; matched-step differences of ±0.1–0.2 events between single
  checkpoints (e.g. 450k −0.220, 500k +0.170) show how noisy single-checkpoint comparisons are.
- **The arcs current-code drift** (21/1000 episodes vs the Nov-4 CSV) is inherited from the
  fine-tune report and still not isolated.

## Provenance

**Logs.**
- `logs/sac_joint_cpa_band25_tanh_shape_scratch/training.csv`: 8,224 episodes, one segment.
- `train_stdout.log`: 2,056 SB3 records, 20 eval launches, one HDG traceback, the best-model pick.
- `artifacts/sac_joint_cpa_band25_tanh_shape_scratch/eval_log.csv`: seed 43, 100 episodes per
  50k. Used only for the seed-43 column and the seed-43 flight times.
- Zips: all 20 checkpoints, `model.zip` and `best_model.zip`. Hyperparameters, α, `system_info.txt`,
  sha256, actor-weight hashes, and α of tanh at the same step (`summary_zips.csv`).
- Comparison: `logs/sac_joint_cpa_band25_tanh/training.csv` (7,251 episodes) and the parent's
  `sb3_stdout_losses.csv` (1,812 tanh records), `summary_*_sweep_200ep.csv`,
  `summary_probe_miss.csv`, `sweep42_<step>_200ep.csv`, `eval_1000000_seed42.csv`.
- `model_replay_buffer.pkl` was not used. Critic numbers come from a held-out seed-42 batch.

**New rollouts.** All deterministic, one env and model per process, at most three of mine at a time.
- Seed 42, 200 episodes with full observations: all 20 checkpoints and `model.zip`.
- Seed 42, 1000 episodes: scratch 200k, 700k and 1M, and tanh 700k (all under this run's config;
  the shaped env changes nothing in the dynamics, as the fine-tune report verified bit for bit).
- Closed-loop counterfactuals, first 100 seed-42 episodes: scratch 700k (full and hold variants),
  scratch 1M and tanh 700k (full variants).
- Offline: probes on all 21 sweep runs, critic direction on four checkpoints plus tanh 600k, and
  held-out TD on all 21 zips plus tanh 600k.

**Reused, not re-run.**
- The fine-tune report's 1000-episode tanh 600k, hold-course and arcs 400k (current code) rollouts,
  and its tanh 600k and fine-tune 300k counterfactuals.
- Tanh 600k turn agreement (51.5%) and reversal (63.0%) reproduce exactly from those files.

**Caveats.**
1. Turn agreement, the probe and the critic preference use the parent's reconstructed geometry
   (10 s finite-difference intruder velocity, straight-line CPA). The counterfactuals use the env's
   `cpa_tcpa` and real sim dynamics.
2. The candidates were chosen on the seed-42 first-200 sweep and confirmed on the seed-42 first
   1000, which overlap. That flatters 200k and 700k; neither wins anyway.
3. Counterfactual CIs are encounter-level (up to 3 encounters per episode), not episode-clustered.
   "Opening" is defined by the forced variants' k+1 CPA, so ΔCPA at k+1 is positive by construction.
4. "Tanh at the same step" at n=200 uses the parent's sweep CSVs, which were produced under the
   parent's config. Its first 200 episodes match this env's for tanh 600k bit for bit.
5. The machine slept several times during the rollouts (BlueSky sim time is unaffected; wall-clock
   timings in the logs are not). I ran `caffeinate -i -s` for the remainder; it does not prevent
   lid-close sleep.
6. One training seed per configuration.
7. Scripts are in `experiments/reports/data/sac_joint_cpa_band25_tanh_shape_scratch/scripts/`.
   - They read and write the scratch `shape_scratch/runs/` directory, so edit the paths to
     reproduce.
   - New here: `zipinfo2.py`, `train_prog2.py`, `losses2.py`, `sweep2.py`, `flightdecomp.py`,
     `hdgcheck.py`, `scored2.py`, `chartdata2.py`.
   - The rest are the fine-tune report's, retargeted.
   - `experiments/reports/data/` is gitignored, so these files exist on this machine only.
8. This analysis modified no source and did not touch `sac_joint_cpa_band25_tanh_rev`'s artifacts
   or logs.
