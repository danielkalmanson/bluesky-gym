# sac_joint_cpa_band25_tanh_rev — 1M-step SAC from scratch with a heading-reversal penalty and `prev_heading_action`

Full report with charts: https://claude.ai/artifact/EhvNfcYRmY6HRU81KBK5Sc

**Verdict.** The reversal penalty did not cut chatter, and it did not teach turn direction. On the
first 1000 seed-42 episodes the heading reverses on **63.3%** of decisions at 900k and 1M, and on
**58.7%** at 500k (tanh 600k 63.0%, arcs 43.5%). At matched checkpoints that is only
**−1.6 pp below the unpenalized tanh run** (Wilcoxon p=8e-4, n=20). It still pays the penalty: 25.5
per episode unweighted (−12.7 reward), against 28.2 for tanh 600k. Turn agreement is
**50.0 / 49.7 / 50.1%** at 500k / 900k / 1M (tanh 600k 51.5%). On seed 42 (first 1000, paired)
nothing beats hold-course (1.127 intrusions):
- `ckpt_500000`: 1.166, +0.039 (p=0.28), with **−3.4 pp goal** (p=1e-10) and 3.4% timeouts
- `ckpt_900000`: 1.230, **+0.103 (p=0.008)**
- `ckpt_1000000` (= `best_model.zip`): 1.313, **+0.186 (p=5e-6)**

Against tanh 600k (1.173), 500k ties on intrusions (−0.007, p=0.99) and loses 1.6 pp goal (p=0.029).
900k and 1M fly **67 s shorter** (p ≤ 3e-8) but add intrusion events (+0.057, p=0.09; +0.140,
p=6e-4). The mechanism is clear: the critic learned the penalty and then lost it. At 50k it
prices the `prev_heading_action` key at about the size of the penalty. From 300k on it ignores the
key, and it prefers reversing over continuing (46.7% continue at 1M, as tanh's critic with no
penalty at all). The actor follows. **Keep none of it for submission.** `sac_nav_arcs`
`ckpt_400000` stays primary, and tanh `ckpt_600000` stays the reference joint checkpoint. The
binding constraint is unchanged: the critic does not resolve the heading action finely enough to
see either a 0.19-per-reversal penalty or the opening side.

## Conclusions

- **Chatter barely moved.** Reversal = the heading-action sign changes between consecutive decisions
  (parent definition). Seed-42 first 200 episodes per checkpoint:
  - **36.6% at 50k → 63.4% at 1M** (ρ=+0.89 with step after 300k, p=1e-5)
  - matched tanh: 34.7% → 65.9%; rev − tanh mean **−1.6 pp** (range −4.5 to +1.9; Wilcoxon p=8e-4)
  - rev − shape_scratch: −3.8 pp (p=6e-6). So the penalty is worth about 2 pp of chatter against no
    change and about 4 pp against CPA shaping.
  - 1000 episodes:
    - 500k 58.7% / 9.3°, 900k 63.3% / 9.8°, 1M 63.3% / 9.7° (reversal / mean |Δheading|)
    - tanh 600k 63.0% / 10.0°, tanh 700k 64.3%, shape_scratch 700k 67.7%, arcs 400k 43.5% / 5.2°
  - The stochastic training actor did the same: 64.6% reversal in the last 100k replay transitions.
- **No persistence, and no loss of turn authority either.** The heading-action distribution is tanh's:
  - 1M against tanh 600k (1000 episodes):
    - |a_h| 0.509 vs 0.523; |a_h| < 0.1 on 16.0% vs 15.2%; |a_h| > 0.9 on 17.4% vs 18.7%
    - lag-1 autocorrelation −0.38 vs −0.38; mean same-sign run 1.57 vs 1.58 decisions
    - net/gross heading change over 60 s 0.33 vs 0.34
  - It did not learn small or zero turns, and it did not learn to hold a turn.
  - The size of a reversal fell slightly: mean −a_h·a_prev given a reversal is 0.366 vs 0.384.
- **The policy barely reads `prev_heading_action`.**
  - Open loop, own first 200 episodes at 1M:
    - ∂a_h/∂prev = +0.045 (positive in 69% of states)
    - zeroing the key moves a_h by 0.033 and the implied reversal rate from 63.4% to 64.7%
    - flipping it changes the heading sign in 4.1% of states
  - Open loop, zeroing the key moves the implied reversal rate by less than 1.3 pp at every
    checkpoint, from 50k on.
  - Closed loop (200 episodes, key edited before every decision):
    - zeroed: reversal +1.3 pp at 500k and +3.1 pp at 900k
    - flipped: +3.9 pp and +3.4 pp
    - no scored metric changes (all paired p ≥ 0.06)
  - The key's whole contribution to persistence is a few points of reversal rate.
- **The critic learned the penalty early and then lost it.** On each checkpoint's own states with
  |a_prev|, |a_h| > 0.1, compare min-Q at a_h = ±|a_h| on the previous side (continue) and the
  opposite side (reverse), speed fixed. The penalty alone makes continuing better by 0.5·|a_h|·|a_prev|.
  - 50k: critic prefers continuing **55.8%** [54.9, 56.6], median ΔQ +0.47, actor keeps sign 60.7%
  - The key's effect on ΔQ (live − key zeroed) averages **+0.092**, the same as the median penalty
    difference (0.092). The regression slope on the penalty is 0.77.
  - 300k on: **46.5–49.3%** continue, median ΔQ −0.04 to −0.16, against a penalty advantage of
    +0.12 to +0.19
  - 1M: 46.7% [45.6, 47.7], key effect **+0.000**, slope −0.03; actor keeps sign 31.3%
  - Tanh 600k's critic (no penalty, no key): 47.7%, ΔQ −0.11. From 300k on the rev critic is
    indistinguishable from it.
  - The critic's continue/reverse gap has median |ΔQ| 1.42 at 1M, 7× the penalty term.
- **The chatter is not a heading-feedback overshoot.** All angular features are own heading − bearing,
  so rotating every (cos, sin) pair gives the loop gain G = −20°·∂a_h/∂heading:
  - median G **0.28 at 50k → 0.75 at 1M** (tanh 600k 0.66). G > 1 in 40% of states, G > 2 in 8%.
  - Overshoot would need G > 1, and reversal is high at every gain. At 1M it is 67% at G 0–0.5, 73%
    at G 1–2 and 51% at G < 0. The state-level correlation is 0.13.
  - So chatter is mostly not the policy overcorrecting its own last turn.
- **Turn direction is still at chance.** The definitions are the parent's: |a_h| > 0.1, the opening
  side comes from ±10° counterfactuals, and CIs resample episodes.
  - 21 checkpoints, first 200 episodes: **48.2–51.8%**. Matched tanh difference −0.36 pp (range −4.2
    to +2.8, p=0.52). Correlation with step after 300k: ρ=−0.49 (p=0.06).
  - 1000 episodes:
    - 500k **50.0%** [49.0, 51.1], 900k **49.7%** [48.7, 50.8], 1M **50.1%** [49.2, 51.1]
    - paired against tanh 600k (51.5%): −1.5 [−3.0, +0.1], −1.7 [−3.2, −0.2], −1.3 [−2.8, +0.1] pp
  - Chatter inflates both halves:
    - when the opening turn continues the previous sign, 1M agrees 28.6%; when it reverses, 71.0%
    - their mean, which cancels chatter, is 49.8% (tanh 600k 51.7%)
  - Speed agreement 48.8–50.2%.
- **Miss-side key use got weaker, not stronger.**
  - Turn-away gradient share 40–73% (median 61%). It falls late: 900k 48%, 950k 40%, 1M 56%
    (tanh 600k 72%).
  - Flipping slot 0 changes the heading sign in 3.8–7.8% of conflict states.
  - The shift toward "away" is −0.015 to +0.043 action units.
- **One forced opening turn is kept a little longer at 500k, and not at 900k.** The closed-loop
  replay is the shape reports' (first warning per encounter, heading forced ±20° for one decision,
  policy flies on, first 100 seed-42 episodes). ΔLoS = opening − closing:
  - 500k: **−5.4 pp [−10.8, 0.0]**, window intrusion events **−0.13 [−0.21, −0.05]**,
    ΔCPA k+6 +1.12 NM [0.54, 1.73]
  - 900k: −0.5 pp [−3.7, +2.6]; ΔCPA k+3 already +0.06 NM
  - Earlier runs: tanh 600k −1.8, tanh 700k −7.9, scratch 700k −9.0, scratch 1M −2.6 pp. The rev
    values are inside that range.
  - The heading gap between the opening and closing variants three decisions later is 15.0° (500k)
    and 12.4° (900k) of the 40° forced, against 11.6–15.9° for every earlier run. The penalty did not
    make the policy keep a turn.
  - Persistence still pays:
    - 500k with 20° then held 2 decisions (= a 30 s decision): **−14.4 pp [−22.2, −6.6]**
    - held 5 decisions: −16.2 pp
    - three forced decisions: −22.8 pp at 500k, −10.0 pp [−17.9, −2.1] at 900k
  - The unforced policy picks the opening side on 53.3% (500k) and 50.5% (900k) of first warnings.
- **Seed 42 (first 1000, paired): nothing beats hold-course.**
  - intrusion events vs hold:
    - 500k +0.039 (p=0.28), 900k **+0.103 (p=0.008)**, 1M **+0.186 (p=5e-6)**
    - tanh 500k +0.040 (0.26), tanh 600k +0.046 (0.30), tanh 900k **+0.118 (0.006)**,
      tanh 1M **+0.103 (0.013)**
  - matched steps are ties:
    - 500k vs tanh 500k −0.001 (p=0.94)
    - 900k vs tanh 900k −0.015 (0.92)
    - 1M vs tanh 1M +0.083 (0.069)
    - all 20 sweep pairs: +0.033 mean (p=0.27)
  - vs tanh 600k:
    - 500k: −0.007 (0.99), **−1.6 pp goal** (0.029), +49 s flight (0.05), +4.7 s RA (0.044)
    - 900k: +0.057 (0.086), **−67 s flight** (3e-8), −2.5 pp clean (0.15), **−4.3 pp intrusion-free**
      (0.010)
    - 1M: **+0.140 (6e-4)**, **+9.0 s intrusion time** (0.004), −67 s flight (3e-14), clean +0.3 pp
  - vs arcs 400k (current code): −0.28 to −0.43 events, but **−18.9 to −21.7 pp clean** and
    **+39 to +41 s RA time** (all p < 1e-10). Same trade as every joint run.
  - vs shape_scratch 700k: 900k +0.078 (p=0.019), 1M +0.161 (p=9e-5). Both are shorter on RA time
    (−13 / −16 s).
- **Penalty side effects: a fixed tax, no new failure mode.**
  - Cost per episode (seed 42, 1000):
    - 500k 23.4 → −11.7 reward (7.8% of summed |reward|)
    - 900k 25.7 → −12.8 (8.4%); 1M 25.5 → −12.7 (8.3%)
    - replay buffer 9.7%; tanh 600k would have paid 28.2 → −14.1
  - Return reflects it: 1M −50.5 vs tanh 1M −36.2.
  - RA, sector and timeouts are tanh-like at 900k/1M:
    - RA time 51.4 / 49.4 s (tanh 600k 45.0), sector time 11.7 / 10.6 s (10.5)
    - timeouts 1.1 / 0.8% (1.8%)
  - 500k is the slow outlier: 3.4% timeouts, the same as tanh 500k's 3.5%.
- **Chatter did not move into the speed action.**
  - Speed-sign flips: 500k 26.1%, 900k 22.4%, 1M 20.1% (tanh 600k 23.6%)
  - CAS at band floor / ceiling: 500k 34 / 31%, 900k 23 / 47%, 1M 19 / 54% (tanh 600k 23 / 46%)
  - Speed stays bang-bang, drifting toward the ceiling late (mean CAS 290.7 → 301.1 kt).
- **The slow seed-43 navigation is not a rev effect.**
  - Seed-43 flight 1,161–1,399 s from 150k to 550k. Seed 42 (first 200) at 250k–550k is 1,287–1,438 s;
    tanh at the same steps is 1,222–1,567 s.
  - Before 250k rev is much faster than tanh: 150k 1,347 vs 2,252 s; training-log goal 50.9% vs
    13.0% in 0–100k.
  - Late: seed-42 flight 1,104 s at 900k and 1M (1000 episodes), against tanh 600k 1,171 s and
    tanh 1M 1,157 s (−54 s, p=2e-5).
  - Seed-43 flight ranks the checkpoints like seed 42 (ρ=+0.96). Seed-43 intrusions do not
    (ρ=+0.09, p=0.7).
- **The critic was healthy; this is not instability.**
  - SB3 critic loss median after 300k: 26.2 (tanh 27.1); max 68.9; no record above 100; rolling-20
    peak 1.30× its own 300–500k level (tanh 1.21×)
  - α 0.063–0.079 after 300k; zip α 0.0711 at 1M (tanh 1M 0.0669)
  - Held-out batch (4,096 transitions from `model.zip`'s first 200 seed-42 episodes, rev reward):
    - |TD| 7.9–11.6 from 150k on; tanh 600k 10.5 on the same batch
    - twin spread 9.0–14.7; corr(min-Q, discounted return) 0.62–0.66
- **Training: same as tanh after 300k.**
  - Faster start:
    - goal 91.7% vs 60.4% in 100–200k (p=5e-37)
    - rolling goal within 1 pp of plateau at 349k (tanh 435k)
    - rolling-median return within 5% of plateau at 152k (tanh 260k)
  - From 300k every 100k block ties tanh on intrusions, goal, clean, flight and RA (Mann-Whitney
    p ≥ 0.06). The only exception is 900k sector time (p=0.04).
  - After 500k, intrusions trend up (+0.018 per 100k, p=0.16) and flight down (−24.8 s per 100k,
    p=1e-6).
  - Seed-42 sweep intrusions rise with step after 300k (ρ=+0.73, p=0.002). 950k is +0.29 above
    hold at n=200 (p=0.003).
- **Selection.**
  - `best_model.zip` = `ckpt_1000000` (identical sha `d498f006a36f`), picked on seed-43 clean
    (72%). On seed 42 it is the worst of the three candidates: +0.186 vs hold (p=5e-6).
  - `model.zip` is one update past `ckpt_1000000`.
- **HDG incident recurred once.** `sw_250000`, episode 94, decision 19: the heading was commanded as
  4.47e-05°, which BlueSky's `txt2hdg` rejects (`core/actions.py:79` prints the float in scientific
  notation). That is 1 in 566,857 sweep decisions and 0 in the 344,076 decisions of the three
  1000-episode runs. Training and eval logs have no traceback. The effect is one dropped heading
  command.

## Reproduction

**Command.**
- From `artifacts/sac_joint_cpa_band25_tanh_rev/config.json`: `written_at` 2026-11-25T19:41:14Z
  (21:41 local), `git_commit` `9963002`, `resume_from` null, seed 0.

```bash
python -m experiments.train --config sac_joint_cpa_band25_tanh_rev
```

- One segment: `logs/sac_joint_cpa_band25_tanh_rev/training.csv` holds episodes 1→7,739 and
  timesteps 300→999,909, both monotone. There is no `training_from_*.csv`.
- `train_stdout.log`: 1,934 SB3 records and 20 seed-43 evals. It ends "best on seed 43: step 1000000
  (clean 72.0%, goal 99.0%)" and "Saved model". It has no traceback.
- 20 checkpoints every 50k, 21:53 → 01:42; `model_replay_buffer.pkl` 221 MB. The run trained
  alongside `sac_joint_cpa_band25_tanh_shape_scratch` (fps 69).

**Source state.**
- `joint_cpa_rev.py` (21:17:26), `rewards.py` (21:17:25), the config and `configs/__init__.py`
  (21:18:23) all predate `config.json`, and none has changed since.
- `core/actions.py` was last edited Nov 10, as for the parent runs.
- Everything is uncommitted: the working tree, not `9963002`, reproduces the run.
- The stored `observation_space` (23 keys, 137 floats) equals today's `JointCpaReversalEnv`'s. It
  differs from tanh 600k's by the one key. Every checkpoint loads.
- Hold-course under this env reproduces the reused hold rollout's scored metrics bit for bit (first
  200 episodes).

**Env** — `JointCpaReversalEnv` (`experiments/envs/mdps/joint_cpa_rev.py`), a subclass of
`JointCpaMissEnv`:
- `d_heading=20.0`, `d_speed=19.0` kt/decision, `action_frequency=10`, `cpa_sort_by="tcpa"`,
  `tangent_buffer_km=0.0`
- `spd_band_kt=(−25, +25)`, `miss_side_encoding="tanh"`, `miss_side_scale_nm=5.0`
- `CompetitionEnv` defaults: `n_intruders=10, n_obstacles=5, episode_time_limit=3000,
  intrusion_distance=5.0`, official `core/scenario.py` generator
- observation = tanh's 22 keys + `prev_heading_action` (the previous decision's clipped a_h, 0 after
  reset)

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
| `w_path_blocked`, `w_cpa_shaping` | 0 |
| **`w_heading_reversal`** | **−0.5 × max(0, −a_h · a_h,prev)** per decision |

**SAC** (from the zips):
- `MultiInputPolicy`, [256,256], 2 critics, actor 102,148 parameters (tanh 101,892: one extra
  input)
- `learning_rate=3e-4`, `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`, `tau=0.005`,
  `learning_starts=100`, `train_freq=1`, `gradient_steps=1`, `target_update_interval=1`,
  `ent_coef="auto"` (target −2.0), `use_sde=False`, `seed=0`
- These are identical to `sac_joint_cpa_band25_tanh`.
- α 0.106 @50k → 0.057 @200k → 0.071 @1M. Tanh at the same steps: 0.144 / 0.071 / 0.067.
- `num_timesteps` 1,000,000; `_episode_num` 7,739 (tanh 7,251)
- SB3 2.9.0, torch 2.13.0, gymnasium 1.3.0, numpy 2.3.5, Python 3.13.4, CPU, macOS arm64
  (`system_info.txt`; `_stable_baselines3_version` is None)

## Results

### Scored metrics, official protocol (seed 42, first 1000 episodes, deterministic)

| metric | **rev 500k** | rev 900k | rev 1M (= best_model) | tanh 500k | tanh 600k | tanh 900k | tanh 1M | shape_scratch 700k | arcs 400k (submission, current code) | hold-course |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal completion rate [%] | **96.6** | 98.9 | 99.2 | 96.5 | 98.2 | 97.8 | 98.7 | 99.7 | 97.2 | 100.0 |
| Flight time [s] | **1220** | 1104 | 1103 | 1278 | 1171 | 1142 | 1157 | 1054 | 1156 | 852 |
| Intrusion events | **1.166** | 1.230 | 1.313 | 1.167 | 1.173 | 1.245 | 1.230 | 1.152 | 1.592 | 1.127 |
| Intrusion time [s] | **99.8** | 99.8 | 104.8 | 91.6 | 95.8 | 95.8 | 105.1 | 87.9 | 140.3 | 96.3 |
| Restricted-area events | **0.468** | 0.443 | 0.420 | 0.433 | 0.402 | 0.426 | 0.463 | 0.474 | 0.122 | 0.812 |
| Restricted-area time [s] | **49.72** | 51.45 | 49.39 | 38.19 | 45.02 | 45.83 | 43.62 | 64.92 | 10.76 | 129.91 |
| Sector-exit events | **0.080** | 0.081 | 0.070 | 0.119 | 0.075 | 0.082 | 0.090 | 0.052 | 0.077 | 0.000 |
| Time outside sector [s] | **9.75** | 11.67 | 10.56 | 14.92 | 10.48 | 16.70 | 12.39 | 10.73 | 7.80 | 0.00 |
| Clean-goal share [%] | **64.9** | 64.8 | 67.6 | 65.0 | 67.3 | 62.9 | 63.7 | 61.3 | 86.5 | 43.7 |
| Intrusion-free episodes [%] | **33.6** | 30.0 | 29.9 | 34.4 | 34.3 | 31.5 | 30.7 | 34.5 | 21.3 | 37.4 |
| All-zero [%] | **18.8** | 15.5 | 15.7 | 18.4 | 19.1 | 15.9 | 15.5 | 17.0 | 16.5 | 9.7 |
| Timeouts [%] | **3.4** | 1.1 | 0.8 | 3.5 | 1.8 | 2.2 | 1.3 | 0.3 | 2.8 | 0.0 |
| Intrusion events per flight-hour | **3.44** | 4.01 | 4.28 | 3.29 | 3.61 | 3.93 | 3.83 | 3.93 | 4.96 | 4.76 |

The candidates were picked from the 200-episode sweep below:
- 500k: lowest intrusions of the sweep
- 900k: lowest intrusions once navigation had converged (goal ≥ 97%)
- 1M: the final checkpoint (= `best_model.zip`)

Each has a tanh 1000-episode rollout at the same step (the parent's `eval_<step>_seed42.csv`). The
first 200 episodes of each candidate are bit-identical to its sweep run.

**Paired tests** (Δ, p). Shares use a two-sided binomial on discordant episodes; continuous metrics
use the Wilcoxon signed-rank test.

| Δ (a − b) | goal [pp] | clean [pp] | flight [s] | intr. events | intr. time [s] | intr-free [pp] | RA events | RA time [s] | sector time [s] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 500k vs hold | **−3.4 (1e-10)** | **+21.2** | **+368** | +0.039 (0.28) | +3.5 (0.40) | **−3.8 (0.032)** | **−0.344** | **−80.2** | **+9.8** |
| 900k vs hold | **−1.1 (1e-3)** | **+21.1** | **+252** | **+0.103 (0.008)** | +3.5 (0.31) | **−7.4 (1e-5)** | **−0.369** | **−78.5** | **+11.7** |
| 1M vs hold | **−0.8 (0.008)** | **+23.9** | **+251** | **+0.186 (5e-6)** | **+8.4 (0.013)** | **−7.5 (1e-5)** | **−0.392** | **−80.5** | **+10.6** |
| tanh 600k vs hold | **−1.8 (8e-6)** | **+23.6** | **+319** | +0.046 (0.30) | −0.5 (0.77) | −3.1 (0.09) | **−0.410** | **−84.9** | **+10.5** |
| 500k vs tanh 600k | **−1.6 (0.029)** | −2.4 (0.17) | +49 (0.05) | −0.007 (0.99) | +4.1 (0.33) | −0.7 (0.73) | **+0.066 (0.034)** | **+4.7 (0.044)** | −0.7 (0.79) |
| 900k vs tanh 600k | +0.7 (0.21) | −2.5 (0.15) | **−67 (3e-8)** | +0.057 (0.086) | +4.0 (0.13) | **−4.3 (0.010)** | +0.041 (0.22) | +6.4 (0.20) | +1.2 (0.47) |
| 1M vs tanh 600k | +1.0 (0.052) | +0.3 (0.91) | **−67 (3e-14)** | **+0.140 (6e-4)** | **+9.0 (0.004)** | **−4.4 (0.010)** | +0.018 (0.75) | +4.4 (0.55) | +0.1 (0.92) |
| 500k vs tanh 500k | +0.1 (1.0) | −0.1 (1.0) | **−57 (0.007)** | −0.001 (0.94) | +8.3 (0.26) | −0.8 (0.69) | +0.035 (0.32) | **+11.5 (0.002)** | **−5.2 (0.012)** |
| 900k vs tanh 900k | +1.1 (0.08) | +1.9 (0.30) | −38 (0.45) | −0.015 (0.92) | +3.9 (0.18) | −1.5 (0.39) | +0.017 (0.89) | +5.6 (0.71) | −5.0 (0.45) |
| 1M vs tanh 1M | +0.5 (0.38) | **+3.9 (0.027)** | **−54 (2e-5)** | +0.083 (0.069) | −0.3 (0.29) | −0.8 (0.67) | −0.043 (0.099) | +5.8 (0.85) | −1.8 (0.52) |
| 500k vs arcs 400k | −0.6 (0.51) | **−21.6** | **+64 (2e-11)** | **−0.426** | **−40.4** | **+12.3** | **+0.346** | **+39.0** | +2.0 (0.14) |
| 900k vs arcs 400k | **+1.7 (0.008)** | **−21.7** | −52 (0.086) | **−0.362** | **−40.5** | **+8.7** | **+0.321** | **+40.7** | **+3.9 (0.028)** |
| 1M vs arcs 400k | **+2.0 (5e-4)** | **−18.9** | **−53 (9e-5)** | **−0.279** | **−35.5** | **+8.6** | **+0.298** | **+38.6** | **+2.8 (0.041)** |
| 900k vs shape_scratch 700k | −0.8 (0.057) | **+3.5 (0.045)** | **+50 (0.008)** | **+0.078 (0.019)** | **+11.9 (0.002)** | **−4.5 (0.007)** | −0.031 (0.09) | **−13.5 (6e-5)** | +0.9 (0.34) |
| 500k vs 900k | **−2.3 (6e-4)** | +0.1 (1.0) | **+116 (4e-17)** | −0.064 (0.069) | +0.1 (0.16) | **+3.6 (0.029)** | +0.025 (0.44) | −1.7 (0.71) | −1.9 (0.47) |
| 900k vs 1M | −0.3 (0.63) | −2.8 (0.086) | +0.6 (0.019) | **−0.083 (0.020)** | −5.0 (0.40) | +0.1 (1.0) | +0.023 (0.31) | +2.1 (0.71) | +1.1 (0.95) |

Unmarked bold p-values in the hold and arcs rows are < 1e-7. The full table is
`data/sac_joint_cpa_band25_tanh_rev/summary_paired_seed42.csv`.

### Chatter, turn direction and the critic

| | tanh 600k | tanh 700k | shape_scratch 700k | rev 500k | rev 900k | rev 1M | arcs 400k |
|---|---:|---:|---:|---:|---:|---:|---:|
| heading reversal rate (1000 eps) | 63.0% | 64.3% | 67.7% | **58.7%** | 63.3% | 63.3% | 43.5% |
| mean \|Δheading\| per decision | 10.0° | 10.0° | 10.3° | 9.3° | 9.8° | 9.7° | 5.2° |
| mean \|a_h\| / share \|a_h\| < 0.1 / > 0.9 | 0.52 / 15 / 19% | 0.53 / 15 / 19% | 0.54 / 14 / 19% | 0.48 / 18 / 15% | 0.51 / 16 / 18% | 0.51 / 16 / 17% | 0.27 / 45 / 5% |
| lag-1 autocorrelation of a_h | −0.38 | −0.40 | −0.48 | −0.28 | −0.38 | −0.38 | −0.16 |
| Σ max(0, −a_h·a_prev) per episode (rev pays ×0.5) | 28.2 | 29.4 | 28.6 | 23.4 | 25.7 | 25.5 | 9.3 |
| conflict decisions, \|a_h\| > 0.1 | 14,881 | 15,593 | 14,931 | 14,233 | 16,111 | 15,864 | — |
| heading agrees with CPA-opening turn | 51.5% | 49.7% | 49.9% | 50.0% | 49.7% | 50.1% | — |
| 95% CI (episode bootstrap) | 50.4–52.6 | 48.6–50.7 | 48.7–51.1 | 49.0–51.1 | 48.7–50.8 | 49.2–51.1 | — |
| agreement when opening continues / reverses the previous sign | 32.6 / 70.8% | 29.8 / 69.5% | 26.0 / 72.5% | 35.1 / 65.1% | 29.8 / 69.1% | 28.6 / 71.0% | — |
| speed agrees with CPA-opening change | 50.1% | 50.2% | 50.0% | 50.2% | 48.8% | 50.0% | — |
| CAS at band floor / ceiling | 23 / 46% | 22 / 48% | 28 / 40% | 34 / 31% | 23 / 47% | 19 / 54% | (no SPD) |
| speed-action sign flips | 23.6% | 22.7% | 24.9% | 26.1% | 22.4% | 20.1% | — |

Critic on each model's own first-200 states (|a_prev|, |a_h| > 0.1):

| | tanh 600k | rev 50k | rev 100k | rev 200k | rev 300k | rev 500k | rev 700k | rev 900k | rev 1M |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| critic prefers continuing over reversing | 47.7% | **55.8%** | 55.1% | 51.8% | 49.3% | 48.1% | 46.5% | 47.5% | 46.7% |
| median ΔQ continue − reverse | −0.11 | +0.47 | +0.36 | +0.08 | −0.04 | −0.10 | −0.16 | −0.10 | −0.12 |
| median penalty advantage of continuing | (none) | 0.09 | 0.09 | 0.10 | 0.12 | 0.16 | 0.19 | 0.19 | 0.19 |
| ΔQ change when the key is zeroed (mean) | — | **+0.092** | +0.095 | +0.024 | −0.034 | +0.016 | −0.002 | −0.006 | **−0.000** |
| actor keeps the previous sign | 32.0% | 60.7% | 57.3% | 50.0% | 41.8% | 37.0% | 32.3% | 31.7% | 31.3% |
| heading-loop gain G, median / share > 1 | 0.66 / 37% | 0.28 / 10% | 0.35 / 14% | 0.46 / 21% | 0.57 / 29% | 0.67 / 37% | 0.70 / 39% | 0.71 / 39% | 0.75 / 40% |

### Checkpoint sweep (first 200 seed-42 episodes; tanh columns are the parent's sweep at the same step)

| ckpt | goal | clean | flight | tanh flight | intr. ev | Δ vs hold (p) | tanh intr. | Δ vs tanh same step (p) | RA s | turn agree | tanh turn | reversal | tanh reversal | scratch reversal | \|a_h\| | penalty Σ/ep | key zeroed: reversal | turn-away grad | floor / ceil | α | held-out \|TD\| | seed-43 intr. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50k | 41.0% | 15.5% | 2605 | 2911 | 1.220 | +0.095 (0.49) | 1.250 | −0.030 (0.75) | 166.2 | 47.7 | 50.5 | 36.6% | 34.7% | 35.4% | 0.33 | 15.8 | 37.2% | 48% | 37 / 18% | 0.106 | 13.0 | 1.26 |
| 100k | 76.0% | 38.5% | 1993 | 2615 | 1.325 | +0.200 (0.087) | 1.135 | **+0.190 (0.034)** | 107.8 | 51.3 | 50.7 | 39.2% | 40.2% | 42.6% | 0.34 | 13.3 | 40.1% | 68% | 30 / 23% | 0.084 | 11.3 | 1.16 |
| 150k | 95.0% | 51.5% | 1347 | 2252 | 1.180 | +0.055 (0.60) | 1.160 | +0.020 (0.87) | 89.8 | 51.0 | 52.4 | 44.4% | 42.8% | 47.0% | 0.34 | 10.7 | 44.4% | 50% | 27 / 27% | 0.057 | 8.4 | 1.28 |
| 200k | 92.0% | 56.0% | 1371 | 1696 | 1.225 | +0.100 (0.40) | 1.120 | +0.105 (0.29) | 49.8 | 48.8 | 53.1 | 45.2% | 46.0% | 52.6% | 0.35 | 11.8 | 45.5% | 63% | 39 / 22% | 0.057 | 7.9 | 1.28 |
| 250k | 91.5% | 57.5% | 1438 | 1567 | 1.105 | −0.020 (0.81) | 1.140 | −0.035 (0.69) | 47.6 | 51.6 | 50.4 | 49.3% | 50.7% | 56.0% | 0.38 | 15.7 | 49.0% | 73% | 36 / 26% | 0.061 | 8.3 | 1.20 |
| 300k | 94.0% | 56.0% | 1434 | 1446 | 1.085 | −0.040 (0.69) | 1.065 | +0.020 (0.97) | 44.1 | 50.9 | 48.5 | 52.2% | 54.3% | 59.3% | 0.40 | 18.4 | 51.8% | 66% | 36 / 28% | 0.066 | 9.4 | 1.26 |
| 350k | 95.0% | 60.5% | 1347 | 1370 | 1.115 | −0.010 (0.80) | 1.170 | −0.055 (0.55) | 46.1 | 50.9 | 49.4 | 54.2% | 57.9% | 62.0% | 0.42 | 19.2 | 53.9% | 64% | 31 / 34% | 0.065 | 9.6 | 1.25 |
| 400k | 95.5% | 61.5% | 1287 | 1293 | 1.220 | +0.095 (0.36) | 1.265 | −0.045 (0.54) | 54.4 | 49.1 | 50.2 | 57.8% | 60.4% | 61.9% | 0.45 | 22.4 | 58.1% | 61% | 34 / 34% | 0.066 | 10.4 | 1.20 |
| 450k | 96.0% | 63.5% | 1309 | 1286 | 1.195 | +0.070 (0.65) | 1.385 | **−0.190 (0.016)** | 41.2 | 51.6 | 49.4 | 59.5% | 59.4% | 64.0% | 0.48 | 25.4 | 59.6% | 63% | 33 / 30% | 0.071 | 10.5 | 1.34 |
| **500k** | 93.5% | 61.5% | 1290 | 1296 | **1.075** | −0.050 (0.59) | 1.135 | −0.060 (0.68) | 50.4 | 51.8 | 52.2 | 57.9% | 61.6% | 63.6% | 0.48 | 24.4 | 59.0% | 63% | 35 / 30% | 0.074 | 10.6 | 1.17 |
| 550k | 95.5% | 65.0% | 1299 | 1222 | 1.235 | +0.110 (0.23) | 1.150 | +0.085 (0.34) | 48.7 | 50.7 | 51.2 | 57.5% | 62.1% | 61.9% | 0.48 | 24.0 | 58.9% | 59% | 32 / 33% | 0.071 | 10.8 | 1.14 |
| 600k | 98.0% | 61.0% | 1194 | 1185 | 1.230 | +0.105 (0.18) | 1.125 | +0.105 (0.20) | 66.5 | 50.7 | 51.9 | 60.9% | 62.7% | 62.7% | 0.50 | 25.3 | 62.2% | 57% | 26 / 41% | 0.066 | 10.3 | 1.11 |
| 650k | 97.5% | 61.5% | 1148 | 1180 | 1.290 | +0.165 (0.089) | 1.160 | +0.130 (0.20) | 56.5 | 48.6 | 51.5 | 63.3% | 64.0% | 65.4% | 0.51 | 26.4 | 63.9% | 63% | 35 / 33% | 0.072 | 10.0 | 1.22 |
| 700k | 97.0% | 65.0% | 1187 | 1274 | 1.240 | +0.115 (0.31) | 1.275 | −0.035 (0.89) | 43.9 | 48.4 | 50.8 | 62.7% | 64.4% | 66.9% | 0.51 | 26.7 | 63.1% | 64% | 30 / 38% | 0.076 | 10.6 | 1.20 |
| 750k | 96.5% | 61.5% | 1218 | 1264 | 1.320 | +0.195 (0.061) | 1.205 | +0.115 (0.27) | 52.5 | 48.3 | 49.8 | 62.3% | 64.4% | 65.1% | 0.52 | 28.5 | 63.2% | 61% | 33 / 33% | 0.074 | 11.4 | 1.34 |
| 800k | 100% | 66.0% | 1122 | 1177 | 1.230 | +0.105 (0.28) | 1.220 | +0.010 (0.82) | 55.1 | 48.4 | 49.3 | 63.1% | 65.9% | 64.1% | 0.52 | 26.1 | 63.9% | 60% | 20 / 51% | 0.074 | 11.1 | 1.28 |
| 850k | 99.5% | 63.0% | 1127 | 1242 | 1.235 | +0.110 (0.37) | 1.270 | −0.035 (0.46) | 63.2 | 50.5 | 47.7 | 63.3% | 64.1% | 65.6% | 0.51 | 26.4 | 64.0% | 56% | 22 / 49% | 0.075 | 11.6 | 1.20 |
| **900k** | 99.0% | 62.5% | 1141 | 1148 | 1.220 | +0.095 (0.36) | 1.210 | +0.010 (0.88) | 62.9 | 51.3 | 48.7 | 63.2% | 65.1% | 67.3% | 0.52 | 27.3 | 64.0% | 48% | 23 / 46% | 0.069 | 11.6 | 1.33 |
| 950k | 99.0% | 64.5% | 1132 | 1141 | 1.415 | **+0.290 (0.003)** | 1.235 | +0.180 (0.089) | 57.5 | 48.2 | 47.6 | 63.0% | 64.0% | 64.7% | 0.52 | 26.9 | 63.5% | 40% | 23 / 48% | 0.071 | 10.8 | 1.40 |
| **1M (= best_model)** | 99.5% | 64.5% | 1135 | 1139 | 1.305 | +0.180 (0.089) | 1.135 | +0.170 (0.089) | 56.8 | 49.6 | 51.1 | 63.4% | 65.9% | 66.9% | 0.52 | 27.0 | 64.7% | 56% | 18 / 54% | 0.071 | 10.9 | 1.28 |
| model.zip | 99.5% | 65.0% | 1131 | 1158 | 1.315 | +0.190 (0.078) | 1.205 | +0.110 (0.23) | 53.3 | 49.4 | 50.3 | 63.2% | 65.6% | 67.0% | 0.52 | 26.2 | 64.3% | 53% | 18 / 55% | — | 10.9 | — |
| _hold-course_ | 100% | 41.5% | 854 | — | 1.125 | — | — | — | 129.1 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| _tanh 600k_ | 98.5% | 63.5% | 1185 | — | 1.125 | +0.000 | — | — | 53.1 | 51.9 | — | 62.6% | — | — | 0.53 | 28.9 | — | 72% | 23 / 46% | 0.076 | 10.5 | 1.14 |

Sweep summary:
- At n=200 no checkpoint is significantly below hold-course, and 950k is above it (p=0.003).
- Intrusions rise with step after 300k (ρ=+0.73, p=0.002), as do reversal (ρ=+0.89), |a_h| (ρ=+0.93)
  and the penalty paid (ρ=+0.88). Flight falls (ρ=−0.89).
- Reversal is below tanh's at 17 of 20 matched steps, by 1.6 pp on average.
- "key zeroed: reversal" is the open-loop reversal rate with `prev_heading_action` set to 0. Compare
  it with the "reversal" column: they differ by under 1.3 pp at every checkpoint.
- Held-out |TD| is on this run's reward, penalty included.

### Closed-loop counterfactual: what one decision's direction is worth

Replays cover the first 100 seed-42 episodes and the first warning of each encounter (up to 3 per
episode). The heading at decision k is forced ±20°, the policy flies on, and the window is 40
decisions. Opening = the side with the larger CPA at k+1. Δ = opening − closing; CIs bootstrap over
encounters. Rows without "rev" are the shape reports'.

| model, forcing | n enc. | ΔCPA k+3 [NM] | ΔCPA k+6 | ΔCPA k+12 | \|Δhdg\| k+3 (of 40°) | LoS open / close | ΔLoS [pp] | Δ intrusion events in window | policy turns opening way |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rev 500k, 1 decision | 167 | +1.42 | +1.12 [0.54, 1.73] | +0.21 | 15.0° | 46.7 / 52.1% | **−5.4 [−10.8, 0.0]** | **−0.13 [−0.21, −0.05]** | 53.3% |
| rev 900k, 1 decision | 190 | +0.06 | −0.12 [−0.65, 0.40] | +0.63 | 12.4° | 50.0 / 50.5% | −0.5 [−3.7, +2.6] | +0.06 [−0.02, +0.13] | 50.5% |
| tanh 600k, 1 decision | 167 | +1.08 | +0.26 | −0.04 | 13.6° | 46.7 / 48.5% | −1.8 [−6.6, +3.0] | +0.07 | 56.9% |
| tanh 700k, 1 decision | 177 | +1.03 | +0.85 | +0.37 | 15.9° | 45.8 / 53.7% | −7.9 [−13.6, −2.8] | −0.08 | 50.3% |
| shape_scratch 700k, 1 decision | 188 | +0.69 | +0.57 | +0.54 | 15.2° | 45.7 / 54.8% | −9.0 [−13.8, −4.8] | −0.09 | 45.7% |
| rev 500k, 20° then hold 2 (= 30 s) | 167 | +4.81 | +1.61 | +0.89 | — | 41.9 / 56.3% | **−14.4 [−22.2, −6.6]** | **−0.16 [−0.27, −0.04]** | — |
| rev 500k, 20° then hold 5 | 167 | +4.81 | +4.80 | +1.41 | — | 43.7 / 59.9% | **−16.2 [−24.0, −8.4]** | **−0.26 [−0.39, −0.13]** | — |
| rev 500k, 3 decisions (60°) | 167 | +4.87 | +4.60 | +1.99 | — | 32.3 / 55.1% | **−22.8 [−32.3, −13.2]** | **−0.44 [−0.62, −0.27]** | — |
| rev 900k, 3 decisions (60°) | 190 | — | — | — | — | — | **−10.0 [−17.9, −2.1]** | −0.04 | — |

What the replays show:
- **The penalty did not buy persistence.** The heading gap between the variants three decisions after
  a 40° forced difference is 15.0° / 12.4°, inside the 11.6–15.9° range of every earlier run. The
  500k CPA advantage at k+6 (+1.12 NM) is in the range seen before (tanh 700k +0.85, scratch 700k
  +0.57).
- **Not exploited.** Where one decision is worth something (500k), the policy still picks the
  opening side on 53% of first warnings.
- **Holding still dominates.** Forced holds of 30 s or more are worth −14 to −23 pp at 500k.

Determinism: every replayed episode reproduced its plain run (0 of 300 non-deterministic).

### Outcome classes (seed-42 first 1000, share of episodes)

| outcome | rev 500k | rev 900k | rev 1M | tanh 500k | tanh 600k | tanh 900k | tanh 1M | arcs | hold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| goal, clean, no intrusion | 18.8% | 15.5% | 15.7% | 18.4% | 19.1% | 15.9% | 15.5% | 16.5% | 9.7% |
| goal, clean, ≥1 intrusion | 46.1% | 49.3% | 51.9% | 46.6% | 48.2% | 47.0% | 48.2% | 70.0% | 34.0% |
| goal via RA or sector exit | 31.7% | 34.1% | 31.6% | 31.5% | 30.9% | 34.9% | 35.0% | 10.7% | 56.3% |
| timeout, left sector | 1.0% | 0.4% | 0.2% | 1.5% | 0.4% | 1.5% | 0.4% | 0.5% | 0 |
| timeout, RA-trapped | 1.7% | 0.5% | 0.3% | 1.4% | 0.7% | 0.4% | 0.9% | 0.8% | 0 |
| timeout, drifting | 0.7% | 0.2% | 0.3% | 0.6% | 0.7% | 0.3% | 0 | 1.5% | 0 |

500k by class:
- clean goals fly 1,025–1,080 s
- violating goals fly 1,397 s with 140 s RA and 24 s outside the sector
- mean returns +44.0 / −46.0 / −91.8

The class shares match tanh at the same step within 1–3 pp. The penalty changed no outcome class.

### Training progression (100k blocks; stochastic actor; rev return includes the penalty)

| block | 0 | 100k | 200k | 300k | 400k | 500k | 600k | 700k | 800k | 900k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| episodes (rev / tanh) | 426 / 347 | 676 / 457 | 747 / 668 | 775 / 724 | 791 / 793 | 817 / 806 | 855 / 850 | 874 / 869 | 888 / 862 | 890 / 875 |
| goal rate, rev | 50.9% | **91.7%** | 94.8% | 95.9% | 96.3% | 96.9% | 97.8% | 98.2% | 98.2% | 98.8% |
| goal rate, tanh | 13.0% | 60.4% | 92.2% | 95.6% | 96.3% | 96.2% | 98.0% | 98.9% | 98.8% | 97.9% |
| clean share, rev / tanh | 27 / 4% | 52 / 32% | 57 / 57% | 63 / 60% | 63 / 64% | 63 / 63% | 62 / 63% | 65 / 65% | 69 / 65% | 65 / 64% |
| flight time, rev / tanh [s] | 2345 / 2873 | 1474 / 2191 | 1333 / 1492 | 1288 / 1378 | 1260 / 1256 | 1218 / 1236 | 1166 / 1172 | 1140 / 1147 | 1122 / 1155 | 1119 / 1138 |
| intrusion events, rev | 1.25 | 1.32 | 1.24 | 1.28 | 1.24 | 1.21 | 1.19 | 1.34 | 1.30 | 1.25 |
| intrusion events, tanh | 1.20 | 1.26 | 1.24 | 1.26 | 1.18 | 1.28 | 1.14 | 1.28 | 1.31 | 1.30 |
| RA time, rev / tanh [s] | 140 / 211 | 81 / 65 | 62 / 56 | 44 / 48 | 57 / 46 | 39 / 44 | 53 / 41 | 47 / 42 | 46 / 43 | 49 / 43 |
| goal-via-violation, rev / tanh | 24 / 9% | 40 / 29% | 37 / 36% | 32 / 36% | 33 / 33% | 34 / 33% | 35 / 35% | 33 / 34% | 29 / 34% | 34 / 34% |
| mean return, rev / tanh | −198 / −300 | −80 / −90 | −56 / −48 | −48 / −43 | −57 / −36 | −44 / −37 | −54 / −28 | −57 / −37 | −51 / −34 | −49 / −36 |
| SB3 critic loss median, rev / tanh | 33 / 50 | 25 / 33 | 22 / 26 | 23 / 26 | 26 / 26 | 25 / 28 | 25 / 28 | 29 / 27 | 29 / 29 | 27 / 25 |
| α median, rev / tanh | 0.102 / 0.142 | 0.057 / 0.073 | 0.063 / 0.065 | 0.066 / 0.068 | 0.072 / 0.071 | 0.070 / 0.074 | 0.072 / 0.075 | 0.074 / 0.071 | 0.074 / 0.071 | 0.070 / 0.066 |

Mann-Whitney per block, rev vs tanh:
- goal: p ≤ 0.05 through 200k, n.s. after
- flight: p ≤ 0.002 through 300k, n.s. after
- intrusions: n.s. in every block (p ≥ 0.2)

## Recommendations

1. **Submission: keep `sac_nav_arcs` `ckpt_400000`.** No checkpoint of this run beats hold-course on
   seed-42 intrusions, and every candidate loses ≥ 18.9 pp clean and ≥ 38 s RA time against arcs.
2. **Discard this run as a joint reference.**
   - Its best seed-42 checkpoint is
     `artifacts/sac_joint_cpa_band25_tanh_rev/checkpoints/ckpt_500000_steps.zip`. It ties tanh 600k on
     intrusions (−0.007) but navigates worse (−1.6 pp goal, 3.4% timeouts). It is exactly tanh 500k
     again (−0.001 events, ±0.1 pp goal and clean).
   - Tanh `ckpt_600000` stays the reference joint checkpoint.
   - Do not use `best_model.zip` / `model.zip` (+0.186 / 1M vs hold, p=5e-6). Do not train this config
     further: intrusions rise with step after 300k.
3. **Retire the reversal penalty at this weight as a persistence lever.** It costs 12–13 reward per
   episode and moves reversal by ~2 pp. The critic stops seeing it after ~200k (key effect 0.000 at
   1M, slope −0.03 against an ideal 1). Raising the weight is not well supported either:
   - At 50k the critic represented a 0.09 penalty while its own continue/reverse gap was 2.6.
   - What changed is not the ratio but training: the critic dropped the key once the navigation policy
     formed.
   - A bigger weight would be a guess, and at −2 or more a real avoidance swing starts to cost a
     sizeable fraction of an intrusion event.
4. **Next single change (proposal, not verified): `action_frequency=30` on the tanh joint MDP**, with
   no reversal penalty and no `prev_heading_action`.
   - Why: every persistence result so far points at the decision interval.
     - A held 30 s turn is worth −12 to −14 pp LoS at every checkpoint tested (shape_scratch 700k
       −12.2, rev 500k −14.4).
     - The penalty failed to make the policy hold a 10 s turn, and the chatter is not a feedback
       overshoot that a smaller gain would cure.
     - A 30 s cadence makes persistence structural: a turn cannot be undone for 30 s. It also cuts
       the decisions between first warning and LoS by 3×, which is the credit-assignment lever that
       direction still needs.
   - Rules: it is a competitor-tunable MDP choice, does not touch scoring resolution (metrics sample at
     1 s), and is not an action override.
   - Judge it on two separate questions:
     - (a) mean |Δheading| over 30 s and turn agreement above ~52% at n=1000
     - (b) seed-42 paired intrusions vs hold, with clean/RA vs tanh 600k
   - The shape_scratch report expected this proposal to fail if reversal fell without direction
     improving. Reversal did not fall here, so that prediction was not tested.
   - Alternative if 30 s costs too much navigation: an absolute heading-offset action (a_h maps to a
     target offset from the goal bearing, so a constant output is a held heading). It is a larger
     change and is not supported by any measurement here.
5. **Fix, separately from any run, the HDG formatting bug** (`core/actions.py:79`, e.g.
   `f"{new_hdg:.6f}"`). It recurred once in 566,857 sweep decisions. This is a proposal and was not
   applied (read-only investigation).
6. **Selection practice unchanged.** Rank by seed-42 intrusions and navigation at n ≥ 200, then
   confirm at n=1000. Seed 43 ranked intrusions at ρ=+0.09, and `best_model.zip` picked the worst of
   the three 1000-episode candidates.

## Still open

- **Why the critic drops the `prev_heading_action` key after ~200k.** At 50–100k it prices the key at
  exactly the penalty. By 300k its effect is zero, while the penalty's share of the reward grows
  (pen/episode 11 → 27). I did not trace whether this is capacity, the interaction form
  (a product of an action and an input), or replay-buffer composition.
- **What sustains the chatter.** It is not heading-feedback overshoot: reversal is 67% even at loop
  gain 0–0.5. It also does not come from the speed action, and the actor's own key barely matters.
  The critic prefers reversing at equal magnitude (ΔQ −0.12), in tanh and rev alike. Why that is the
  value of the chattering continuation is unexplained.
- **Why the one-decision value varies by checkpoint** (−5.4 pp at rev 500k, ~0 at rev 900k, tanh 600k
  and scratch 1M; −8 to −9 pp at 700k in the unpenalized runs). Three forced decisions are also
  weaker at rev 900k (−10.0 pp) than at the earlier checkpoints (−12 to −24 pp). Not traced.
- **Early navigation speed-up.** Goal reached 91.7% vs 60.4% in 100–200k, as it did for shape_scratch
  (93.1%). Both ran with the same seed in parallel. It may be the penalty's damping of early random
  heading, or seed luck. There is one seed per configuration.
- **Seed variance.** One training seed; single-checkpoint matched differences of ±0.19 events (100k,
  450k) show how noisy one checkpoint is.

## Provenance

**Logs.**
- `logs/sac_joint_cpa_band25_tanh_rev/training.csv`: 7,739 episodes, one segment.
- `train_stdout.log`: 1,934 SB3 records, 20 eval launches, no traceback, the best-model pick.
- `artifacts/sac_joint_cpa_band25_tanh_rev/eval_log.csv`: seed 43, 100 episodes per 50k. Used only
  for the seed-43 columns.
- Zips: all 20 checkpoints, `model.zip` and `best_model.zip`. Hyperparameters, α, `system_info.txt`,
  sha256, actor-weight hashes and tanh α at the same step are in `summary_zips.csv`.
- `model_replay_buffer.pkl`: last 100k transitions, used only for the stochastic reversal rate and the
  penalty share (`replay_buffer_check.txt`).
- Comparison:
  - `logs/sac_joint_cpa_band25_tanh/training.csv` (7,251 episodes)
  - the parent's `sb3_stdout_losses.csv`, `sweep42_<step>_200ep.csv` and `eval_<step>_seed42.csv`
    (500k, 900k, 1M)
  - the shape_scratch sweep summary (tanh and scratch reversal / turn agreement at matched steps) and
    its counterfactual summaries

**New rollouts.** All deterministic, one env and model per process, at most four of mine at a time.
- Seed 42, 200 episodes with full observations: all 20 checkpoints, `model.zip`, and hold-course under
  this env.
- Seed 42, 1000 episodes: 500k, 900k and 1M.
- Seed 42, 200 episodes with `prev_heading_action` zeroed or flipped before every decision: 500k and
  900k.
- Closed-loop counterfactuals, first 100 seed-42 episodes: 500k (full and hold variants) and 900k
  (full variants).
- Offline:
  - miss-side and prev-key probes on all 21 sweep runs
  - heading-loop gain and critic continue/reverse tests on 12 checkpoints plus tanh 600k
  - held-out TD on all 21 zips plus tanh 600k

**Reused, not re-run.**
- 1000-episode tanh 600k, tanh 700k, hold-course, arcs 400k (current code) and shape_scratch 700k
  rollouts with per-decision traces (fine-tune and shape_scratch reports).
- Tanh 600k turn agreement (51.5%), reversal (63.0%) and penalty sum (28.2/episode) reproduce exactly
  from those files.

**Caveats.**
1. Turn agreement, the probes and the critic tests use reconstructed geometry or open-loop edits of
   recorded observations. Zeroing `prev_heading_action` creates states the policy never visits. The
   closed-loop ablation and the counterfactuals use real sim dynamics.
2. The heading-loop gain rotates every angular feature but holds TCPA, CPA and the miss-side key
   fixed, although they also depend on own heading. It measures the steering response to bearings
   only.
3. The candidates were chosen on the seed-42 first-200 sweep and confirmed on the seed-42 first 1000,
   which overlap. That flatters 500k; it still does not win.
4. Counterfactual CIs are encounter-level (up to 3 per episode), not episode-clustered. "Opening" is
   defined by the forced variants' k+1 CPA, so ΔCPA at k+1 is positive by construction.
5. "Tanh at the same step" at n=200 uses the parent's sweep CSVs, produced under the parent's env; its
   scored metrics are the same scenarios.
6. One training seed per configuration.
7. Scripts are in `experiments/reports/data/sac_joint_cpa_band25_tanh_rev/scripts/`.
   - They read and write the scratch `rev/runs/` directory, so edit the paths to reproduce.
   - New here: `revstats.py`, `probe_prev.py`, `probe_hdg.py`, `critic_rev.py`, `sweep3.py`,
     `chartdata3.py`, `build_page3.py`, and the `--prev` option in `record.py`.
   - The rest are the shape_scratch report's, retargeted.
   - `experiments/reports/data/` is gitignored, so these files exist on this machine only.
8. This analysis modified no source and did not touch any training run's artifacts or logs.
