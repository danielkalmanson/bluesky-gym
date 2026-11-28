# sac_joint_cpa_band25_tanh_shape — 300k-step fine-tune of tanh `ckpt_600000` with potential-based CPA shaping

Full report with charts: https://claude.ai/artifact/7nF7JKx2WFQvGiAfHK9m4S

**Verdict.** The shaping did not move turn direction, and the fine-tune left the policy slightly
worse than where it started. Heading agrees with the CPA-opening turn on **48.9–52.1%** of conflict
decisions at all 14 checkpoints (first 200 seed-42 episodes) and on **49.9–50.3%** for the four
1000-episode candidates, paired **−1.2 to −1.5 pp** against the start point (tanh 600k, 51.5%). At
200k it was 48.9% [46.4, 51.3], so the pre-registered stop rule (< 55% by 200k) was met. On seed 42
(first 1000, paired) every candidate has **more** intrusions than hold-course: +0.084 (60k, p=0.011)
to +0.161 (120k, p=2e-4). Every candidate is also +0.04 to +0.12 events worse than tanh 600k
(120k p=0.003), and three of the four lose 3.6–6.6 pp of clean goals. **No checkpoint of this run
should be kept.** Tanh `ckpt_600000` stays the best joint checkpoint, and `sac_nav_arcs` `ckpt_400000`
stays the submission. The binding constraint is not the timing of the credit. The shaping pays an
agreeing turn **+1.24 reward more** than a disagreeing one on the same decision. But a single
decision's direction is worth nothing under the policy's own continuation: force one 20° turn to the
opening side and that intruder's predicted CPA is +5.1 NM a decision later, +0.26 NM [−0.22, 0.77]
six decisions later, and its LoS rate is unchanged (−1.8 pp [−6.6, +3.0]). The policy turns back.
The same 20° turn **held** for 30 s cuts LoS with that intruder by 8.4 pp [1.8, 15.0], and held for
60 s by 19.2 pp. Potential-based shaping cannot change a one-decision advantage by construction,
and the critic is accordingly at chance on direction (46.7–51.9%). The next lever is decision
persistence (e.g. a 30 s `action_frequency`), not reward.

## Conclusions

- **Turn direction did not improve; the stop rule was met.** The definitions are unchanged from
  `sac_joint_cpa_band25_tanh.md`: conflict decisions have |a_h| > 0.1, the opening side comes from
  ±10° counterfactuals, and CIs resample whole episodes.
  - Sweep, first 200 seed-42 episodes:
    - every one of the 14 checkpoints is at **48.9–52.1%**, pooled 50.0% over 43,670 decisions
    - no trend with step (Spearman +0.12, p=0.69)
    - every paired CI against tanh 600k on the same 200 episodes (51.9%) includes or lies below 0
      (−3.0 to +0.2 pp)
    - 200k: 48.9% [46.4, 51.3]
  - 1000 episodes: 60k 50.3%, 120k 50.0%, 210k 50.0%, 300k 49.9%; tanh 600k 51.5% [50.4, 52.6]
    (reproduced exactly), band25 500k 50.2%. Paired against 600k: −1.2 to −1.5 pp, CIs about
    [−3.0, 0.0].
  - The confound check: scoring against the **total** shaping potential (all intruders, the
    quantity the shaping pays for) instead of the most imminent intruder changes the label on only
    12% of decisions. Agreement is still 49.4–50.6% (600k 51.3%), and 49.6–50.1% on
    single-conflict decisions.
  - Encounter level, net heading change over the 6 decisions after first warning: 41.1–51.3%
    opening (600k 48.7%, band25 47.1%; 200 episodes).
- **The key reading got weaker, and chatter got worse.** Open-loop probe, slot-0 conflict states,
  each checkpoint's own first 200 episodes:
  - the turn-away gradient share fell from **72%** (600k, reproduced) to **51–67%** (median 59%)
  - the slot-0 flip changes the heading sign in 3.1–5.5% of states (600k 6.8%)
  - the mean flip-induced shift toward "away" is −0.001 to 0.027 action units (600k 0.040)
  - the executed heading agrees with −sign(key₀) 47.3–53.0% of the time
  - heading reversal rate **60.0–64.9%** of consecutive decisions, rising with step (ρ=+0.79,
    p=7e-4); mean |Δheading| 9.5–10.3° per decision (600k: 62.7%, 10.0°). At 1000 episodes:
    60.3–64.3% (600k 63.0%).
- **Seed 42 (first 1000): nothing beats hold-course, and nothing beats the start point.** Paired
  tests:
  - intrusion events vs hold (1.127): 60k **+0.084 (p=0.011)**, 120k **+0.161 (p=2e-4)**, 210k
    **+0.105 (p=0.007)**, 300k **+0.110 (p=0.033)**. Tanh 600k: +0.046 (p=0.30).
  - vs tanh 600k (1.173): +0.038 (p=0.36), **+0.115 (p=0.003)**, +0.059 (p=0.11), +0.064 (p=0.24).
    Intrusion-free share −1.7 to −4.1 pp (210k p=0.018, 120k p=0.036).
  - intrusion time vs hold: tied for 60k, 210k and 300k (p ≥ 0.6); 120k +12.1 s (p=0.023).
  - nav cost vs tanh 600k:
    - clean: 60k −6.6 pp (p=9e-5), 210k −3.6 (p=0.037), 300k −6.2 (p=3e-4), 120k +0.2 (p=0.95)
    - RA events +0.05 to +0.14 (210k p=2e-5, 300k p=3e-4)
    - RA time +4.3 to +8.3 s (120k −1.3 s)
    - 60k also: flight +106 s (p=2e-13), goal −1.4 pp (p=0.044), sector time +8.8 s (p=0.003)
  - vs arcs 400k (current code): −0.30 to −0.38 intrusion events, but **−19.0 to −25.8 pp clean**
    and **+33 to +43 s RA time** (all p < 1e-10). That is the same trade the parent found, slightly
    worse on both sides.
  - vs band25 500k: −0.04 to −0.12 events (60k p=0.013, 300k p=0.019, 210k p=0.043, 120k p=0.60).
- **Why the shaping cannot work here: one decision's direction is undone by the next.**
  Closed-loop counterfactuals replay seed-42 episodes deterministically. For each encounter's first
  warning, the heading at that decision is forced ±20°, then the policy takes over. Measured over
  167–180 encounters in the first 100 episodes, opening minus closing side:
  - **1 forced decision** (tanh 600k):
    - predicted CPA +5.14 NM at k+1, +1.08 at k+3, +0.26 [−0.22, 0.77] at k+6, −0.04 at k+12
    - LoS with that intruder 46.7% vs 48.5% (−1.8 pp [−6.6, +3.0])
    - window intrusion events +0.07 [−0.04, +0.17]
    - shape 210k / 300k are the same: CPA +0.17 / +0.33 NM at k+6, LoS −2.2 / −2.8 pp, n.s.
      The one exception is 210k's window events, −0.09 [−0.17, −0.02].
  - **3 forced decisions** (60°):
    - CPA +4.67 NM at k+6, +2.36 at k+12
    - LoS **34.7% vs 56.3%** (−21.6 pp [−29.3, −13.2])
    - window events −0.21 [−0.34, −0.08]
    - 300k: −15.6 pp LoS, −0.23 events
  - **Persistence, not magnitude, carries the value.** One 20° turn, after which the relative
    heading action is held at 0 for 2 more decisions (= a single 30 s decision), versus held for 5:
    - tanh 600k, held 2: CPA +1.05 NM [0.52, 1.56] at k+6; LoS −8.4 pp [−15.0, −1.8]
    - tanh 600k, held 5: CPA +4.94 NM at k+6; LoS **−19.2 pp [−26.9, −12.0]**; window events
      −0.18 [−0.29, −0.07]
    - shape 300k: −6.1 pp [−11.7, −0.6] held 2; −13.4 pp [−21.2, −6.1] and −0.22 events held 5
    - A 20° turn held for 60 s does about as much as the 60° turn.
  - So under the learned continuation the true one-step advantage of direction is near zero. The
    critic's indifference is consistent with that.
  - Potential-based shaping leaves Q(s,a) − Q(s,a′) unchanged (Ng et al. 1999: Q′ = Q − Φ(s)).
    Its +1.24 immediate pay-out for the right turn is repaid on the next decision when the policy
    turns back. The trace below shows exactly that.
- **The critic does not prefer the opening turn, before or after.** min(Q1,Q2) was evaluated at
  heading ±0.5 (= ±10°) with the policy's own speed, on each checkpoint's conflict decisions:
  - Q(+10°) > Q(−10°) on the opening side in **46.7–51.9%** of decisions at every checkpoint (600k
    50.6% [47.5, 53.6])
  - dQ/da_h points to the opening side 46.4–52.0% of the time
  - the critic does separate the two sides: |Q(+10°) − Q(−10°)| has a median of 1.5–1.8, but in a
    direction unrelated to the geometry
  - the actor heads the critic's preferred way on 54–58% of decisions
- **The shaping is not exploited, and it is not distorting behaviour.** It is simply inert at the
  episode level. Seed 42, n=1000:
  - Per decision: |F| has a mean of 0.23–0.27 for the learned policies against 0.06 for
    hold-course; 1st/99th percentiles ±2.0; |F| > 1 on 8–10% of decisions.
  - The chatter generates large ± terms that cancel: summed |F| is 29–32 per episode, **18–20% of
    the summed |reward|**, while the net sum is only **+1.89–1.97** per episode.
  - That net is the same for hold-course (+1.98) and tanh 600k (+1.90), so it is set by the spawn
    geometry, not the policy: −5·φ(s₀) ≈ +1.07, plus the (1−γ) drift ≈ +0.8. Against it stand an
    intrusion term of −54 to −61 and a reach term of +48 to +49.
  - The credit is real: on conflict decisions an agreeing heading earns **F = +0.76…+0.82**, a
    disagreeing one **−0.44…−0.47**. That is a gap of **+1.20…+1.30** per decision (counterfactual
    ±10° potential gap, median 1.18–1.24), about a quarter of an intrusion event.
  - No harvesting:
    - mean F on conflict decisions 0.13–0.15 (600k 0.15)
    - positive share 53–54% (600k 54.5%)
    - time near traffic (φ ≠ 0) 35–40% of decisions (600k 38%)
    - encounters per episode 2.29–2.42 (600k 2.33); intruded share 46–48% (600k 45%)
  - The episode shaping sum correlates with intrusion events (ρ=+0.70–0.74), because LoS exits pay
    back φ. Under discounting it telescopes to −Φ(s₀), so it is not a hack surface. Return still
    ranks intrusions the same way with or without F (ρ −0.51…−0.60 both ways).
  - Speed is still bang-bang:
    - floor / ceiling / interior: 60k 22/44/34%, 120k 23/42/36%, 210k 25/43/32%, 300k
      **32/35/33%** (600k 23/46/31%, band25 34/32/34%)
    - 300k drifted back toward band25's split
    - mean speed action in predicted conflicts +0.08 to +0.23 (600k +0.21)
  - Side effects: RA events +0.05–0.14, sector time up to +8.8 s, timeouts 2.1–3.2% vs 1.8%. Both
    are small and mostly within noise; see the paired table.
- **Training bought nothing; the log agrees with the rollouts.** Stochastic training log
  (2,487 episodes) against the parent's own continuation from the **same** 600k weights under the
  unshaped reward (`training.csv`, 600–900k, 2,581 episodes):
  - whole run: intrusions 1.296 vs 1.246 (Mann-Whitney p=0.053), intrusion-free 29.6 vs 33.1%
    (p=0.007), goal 97.7 vs 98.6% (p=0.018), flight 1,202 vs 1,158 s (p=0.001)
  - 0–100k is a perturbation: intrusions 1.253 vs 1.142 (p=0.04), flight 1,252 vs 1,172 s (p=5e-4)
  - 200–300k is a tie with the unshaped continuation: intrusions 1.302 vs 1.312 (p=0.71), flight
    1,165 vs 1,155 s (p=0.62). The flight slope recovers −35 s per 100k (p=0.003); the intrusion
    slope is +0.017 per 100k (p=0.54).
- **The critic stayed healthy; this is not instability.**
  - SB3 critic loss: median 28.4 (parent 600–900k: 28.2), max 58.3 (56.5), no record above 100;
    the rolling-20 median peaks at 1.33× the parent's 300–500k level (parent 1.21×)
  - α 0.068–0.084 (parent 0.066–0.079), last 0.074
  - Held-out batch (4,096 transitions from `model.zip`'s first 200 episodes, shaped reward):
    - |TD| 10.3–11.6, against 11.0 for 600k scored on the same batch
    - twin spread 13.3–14.9; corr(min-Q, discounted return) 0.57–0.60 (600k 0.61)
  - The first 30k moved mean Q from −48 to −20, recovering to −46…−51 by 100k. This matches the
    actor-loss jump from 23 to 53, and the 0–100k nav perturbation.
- **Selection.**
  - `best_model.zip` is `ckpt_300000` (identical sha `21f74e713567`), picked on seed-43 clean
    (65%).
  - `model.zip` is one update past it.
  - Seed-43 vs seed-42 rank correlation on intrusions is −0.49 (n=6, p=0.33), so seed 43 again did
    not predict seed 42.
  - The least-bad checkpoint is `ckpt_210000`: it ties 600k on intrusions (+0.059, p=0.11) and
    flight, but loses 3.6 pp clean and gains 0.14 RA events. It is not a candidate.

## Reproduction

**Command.**
- From `artifacts/sac_joint_cpa_band25_tanh_shape/config.json`: `written_at`
  2026-11-24T17:38:40Z (19:38:40 local), `git_commit` `9963002`, `resume_from`
  `artifacts/sac_joint_cpa_band25_tanh_shape_init`.
- The init record is `artifacts/sac_joint_cpa_band25_tanh_shape_init/finetune_init.json`.

```bash
python -m experiments.finetune_init_joint_cpa --critic-steps 0      # source ckpt_600000, prefill 20,000, heldout 4,000, seed 1000, threads 2
python -m experiments.train --config sac_joint_cpa_band25_tanh_shape --resume artifacts/sac_joint_cpa_band25_tanh_shape_init
```

- The init filled a 20,000-transition buffer with the frozen stochastic 600k actor under the
  shaped reward: 157 episodes, goal 95.5%, 1.127 intrusions, return −24.2.
- It reset `num_timesteps` and `_episode_num` to 0 and ran no critic update.
- `_n_updates` was **not** reset: it continues from 599,899 to 899,798, so SB3's `n_updates` reads
  600k + fine-tune steps.
- The actor in the init zip is bit-identical to `ckpt_600000` (actor-weight sha `9c0498d901a2`).
- Training was one segment: `logs/sac_joint_cpa_band25_tanh_shape/training_from_0.csv` holds
  episodes 1→2,487 and timesteps 300→299,917, both monotone. There is no `training.csv` and no
  `artifacts/logs/` copy.
- The stdout has 621 SB3 records and 6 seed-43 evals, and ends "best on seed 43: step 300000 (clean
  65.0%, goal 99.0%)" and "Saved model". The `eval_*.log` files contain no tracebacks.
- Checkpoints span 19:43 (30k) to 20:23 (300k), with `time_elapsed` 2,683 s. Checkpoints were saved
  every 30k plus every 50k: 30, 50, 60, 90, 100, 120, 150, 180, 200, 210, 240, 250, 270, 300k.

**Source state.**
- `joint_cpa.py` and `rewards.py` (19:19:04), the config (19:19:17) and `finetune_init_joint_cpa.py`
  (19:20:41) all predate `config.json` (19:38:40). All are uncommitted, so the working tree, not
  `9963002`, reproduces the run.
- The stored `observation_space` (22 keys, 136 floats) equals today's `JointCpaShapedEnv`'s, and
  every checkpoint loads.
- The shaped env changes nothing in the dynamics. Tanh 600k under this config reproduces the
  parent's `eval_600000_seed42.csv` on all 1000 episodes, and hold-course reproduces
  `eval_holdtanh_seed42.csv` and `sac_nav_arcs/eval_holdcourse_1000ep.csv`, all bit for bit.
- **Arcs drifted:** `sac_nav_arcs` `ckpt_400000` under today's code differs from the checked-in
  Nov-4 `eval_ckpt400000_1000ep.csv` on **21/1000** episodes.
  - RA time is 10.76 vs 13.22 s (paired p=0.012) and RA events 0.122 vs 0.142. Intrusions (1.592 vs
    1.593), goal and clean are unchanged.
  - `nav_arcs.py` was modified on Nov 4 at 20:15, after that CSV (02:05). I did not isolate the
    cause.
  - Arcs issues no SPD command, so the Nov-10 `MpS2Kt` change in `core/actions.py` cannot be it.
  - This report uses the current-code arcs numbers. The parent used the checked-in CSV.
- This analysis modified nothing outside this report and its data dir.

**Env** — `JointCpaShapedEnv` (subclass of `JointCpaMissEnv`), recorded kwargs:
- `d_heading=20.0`, `d_speed=19.0` kt/decision, `action_frequency=10`, `cpa_sort_by="tcpa"`,
  `tangent_buffer_km=0.0`
- `spd_band_kt=(−25, +25)`, so CAS runs 266.58–316.58 kt
- `miss_side_encoding="tanh"`, `miss_side_scale_nm=5.0`
- `CompetitionEnv` defaults: `n_intruders=10, n_obstacles=5, episode_time_limit=3000,
  intrusion_distance=5.0`, official `core/scenario.py` generator
- Observation and action are identical to `sac_joint_cpa_band25_tanh`.

**Reward** — the parent's terms plus one:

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
| **`w_cpa_shaping`** | **+5 × (0.99·φ(s′) − φ(s))**, φ = −Σᵢ exp(−max(tcpaᵢ,0)/300 s)·max(0, 1 − cpaᵢ/6 NM), true sim state, φ(terminal)=0 on goal capture |

There are no intruder deletions in `CompetitionEnv`, so φ is continuous within an episode. Truncation
bootstraps and keeps the real φ.

**SAC** (from the zips):
- Same as the parent: `MultiInputPolicy`, [256,256], 2 critics, actor 101,892 parameters
- `learning_rate=3e-4`, `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`, `tau=0.005`,
  `learning_starts=100`, `train_freq=1`, `gradient_steps=1`, `ent_coef="auto"` (target −2.0),
  `use_sde=False`, `seed=0`
- α 0.0761 at the start, 0.0759 at the end
- `num_timesteps` 300,000; `_episode_num` 2,487
- SB3 2.9.0, torch 2.13.0, gymnasium 1.3.0, numpy 2.3.5, Python 3.13.4, CPU, macOS arm64
  (`system_info.txt`; `_stable_baselines3_version` is None)
- Actor weights moved 0.89 relative-L2 from 600k over 300k steps. The parent's own 600k→900k
  continuation moved 0.88, so the fine-tune moved as far, not farther.

## Results

### Scored metrics, official protocol (seed 42, first 1000 episodes, deterministic)

| metric | shape 60k | shape 120k | shape 210k | shape 300k (= best_model) | **tanh 600k (start)** | band25 500k | arcs 400k (submission, current code) | hold-course |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal completion rate [%] | 96.8 | 97.8 | 97.9 | 97.5 | **98.2** | 98.6 | 97.2 | 100.0 |
| Flight time [s] | 1277 | 1194 | 1173 | 1167 | **1171** | 1143 | 1156 | 852 |
| Intrusion events | 1.211 | 1.288 | 1.232 | 1.237 | **1.173** | 1.330 | 1.592 | 1.127 |
| Intrusion time [s] | 96.3 | 108.4 | 97.3 | 102.8 | **95.8** | 106.4 | 140.3 | 96.3 |
| Restricted-area events | 0.465 | 0.451 | 0.542 | 0.505 | **0.402** | 0.466 | 0.122 | 0.812 |
| Restricted-area time [s] | 53.32 | 43.77 | 51.74 | 49.31 | **45.02** | 55.49 | 10.76 | 129.91 |
| Sector-exit events | 0.122 | 0.069 | 0.069 | 0.070 | **0.075** | 0.082 | 0.077 | 0.000 |
| Time outside sector [s] | 19.31 | 8.20 | 10.56 | 14.19 | **10.48** | 14.72 | 7.80 | 0.00 |
| Clean-goal share [%] | 60.7 | 67.5 | 63.7 | 61.1 | **67.3** | 63.2 | 86.5 | 43.7 |
| Intrusion-free episodes [%] | 32.6 | 30.8 | 30.2 | 31.8 | **34.3** | 29.6 | 21.3 | 37.4 |
| All-zero (clean and intrusion-free) [%] | 16.6 | 16.0 | 17.1 | 16.0 | **19.1** | 15.5 | 16.5 | 9.7 |
| Timeouts [%] | 3.2 | 2.2 | 2.1 | 2.5 | **1.8** | 1.4 | 2.8 | 0.0 |
| Intrusion events per flight-hour | 3.41 | 3.88 | 3.78 | 3.82 | **3.61** | 4.19 | 4.96 | 4.76 |

The candidates were picked from the 200-episode sweep below: 60k for the lowest intrusions, 120k for
the best clean and RA, 210k for a tie with 600k, and 300k as the final checkpoint and `best_model`.
Their first 200 episodes are bit-identical to the sweep runs.

**Paired tests** (Δ, p). Shares use a two-sided binomial on discordant episodes; continuous metrics
use the Wilcoxon signed-rank test.

| Δ (a − b) | goal [pp] | clean [pp] | flight [s] | intr. events | intr. time [s] | intr-free [pp] | RA events | RA time [s] | sector time [s] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 60k vs hold | **−3.2 (5e-10)** | **+17.0 (<1e-4)** | **+425 (<1e-4)** | **+0.084 (0.011)** | −0.0 (0.74) | **−4.8 (0.006)** | **−0.347** | **−76.6 (<1e-4)** | **+19.3 (<1e-4)** |
| 120k vs hold | **−2.2 (5e-7)** | **+23.8 (<1e-4)** | **+343 (<1e-4)** | **+0.161 (2e-4)** | **+12.1 (0.023)** | **−6.6 (2e-4)** | **−0.361** | **−86.1 (<1e-4)** | **+8.2 (<1e-4)** |
| 210k vs hold | **−2.1 (1e-6)** | **+20.0 (<1e-4)** | **+321 (<1e-4)** | **+0.105 (0.007)** | +1.0 (0.60) | **−7.2 (3e-5)** | **−0.270** | **−78.2 (<1e-4)** | **+10.6 (<1e-4)** |
| 300k vs hold | **−2.5 (6e-8)** | **+17.4 (<1e-4)** | **+315 (<1e-4)** | **+0.110 (0.033)** | +6.5 (0.64) | **−5.6 (0.001)** | **−0.307** | **−80.6 (<1e-4)** | **+14.2 (<1e-4)** |
| tanh 600k vs hold | **−1.8 (8e-6)** | **+23.6 (<1e-4)** | **+319 (<1e-4)** | +0.046 (0.30) | −0.5 (0.77) | −3.1 (0.09) | **−0.410** | **−84.9 (<1e-4)** | **+10.5 (<1e-4)** |
| 60k vs tanh 600k | **−1.4 (0.044)** | **−6.6 (9e-5)** | **+106 (2e-13)** | +0.038 (0.36) | +0.5 (0.86) | −1.7 (0.34) | **+0.063 (0.022)** | +8.3 (0.13) | **+8.8 (0.003)** |
| 120k vs tanh 600k | −0.4 (0.60) | +0.2 (0.95) | +24 (0.52) | **+0.115 (0.003)** | **+12.6 (0.009)** | **−3.5 (0.036)** | +0.049 (0.13) | −1.3 (0.64) | −2.3 (0.39) |
| 210k vs tanh 600k | −0.3 (0.73) | **−3.6 (0.037)** | +2 (0.32) | +0.059 (0.11) | +1.5 (0.25) | **−4.1 (0.018)** | **+0.140 (2e-5)** | **+6.7 (0.010)** | +0.1 (0.79) |
| 300k vs tanh 600k | −0.7 (0.35) | **−6.2 (3e-4)** | −4 (0.92) | +0.064 (0.24) | +7.0 (0.50) | −2.5 (0.16) | **+0.103 (3e-4)** | **+4.3 (0.042)** | +3.7 (0.49) |
| 210k vs arcs 400k | +0.7 (0.36) | **−22.8 (<1e-4)** | **+17 (2e-4)** | **−0.360 (<1e-4)** | **−42.9 (<1e-4)** | **+8.9 (<1e-4)** | **+0.420** | **+41.0 (<1e-4)** | +2.8 (0.30) |
| 300k vs arcs 400k | +0.3 (0.78) | **−25.4 (<1e-4)** | **+11 (2e-5)** | **−0.355 (<1e-4)** | **−37.5 (<1e-4)** | **+10.5 (<1e-4)** | **+0.383** | **+38.6 (<1e-4)** | **+6.4 (0.043)** |
| tanh 600k vs arcs 400k | +1.0 (0.15) | **−19.2 (<1e-4)** | **+14 (1e-5)** | **−0.419 (<1e-4)** | **−44.5 (<1e-4)** | **+13.0 (<1e-4)** | **+0.280** | **+34.3 (<1e-4)** | +2.7 (0.058) |
| 210k vs band25 500k | −0.7 (0.28) | +0.5 (0.82) | +30 (0.66) | **−0.098 (0.043)** | −9.1 (0.063) | +0.6 (0.77) | **+0.076 (0.039)** | −3.8 (0.19) | −4.2 (0.38) |
| 300k vs band25 500k | −1.1 (0.09) | −2.1 (0.25) | +24 (0.45) | **−0.093 (0.019)** | −3.6 (0.17) | +2.2 (0.21) | +0.039 (0.25) | −6.2 (0.24) | −0.5 (0.86) |
| 210k vs 300k | +0.4 (0.62) | +2.6 (0.12) | +6 (0.40) | −0.005 (0.78) | −5.5 (0.45) | −1.6 (0.34) | +0.037 (0.55) | +2.4 (0.91) | −3.6 (0.42) |

The RA-event p-values against hold and arcs are all < 1e-15. The full table, including every pair
and the arcs current-code vs checked-in rows, is `data/sac_joint_cpa_band25_tanh_shape/summary_paired_seed42.csv`.

### Turn direction, key reliance and the critic

| | band25 500k | **tanh 600k (start)** | shape 60k | 120k | 210k | 300k |
|---|---:|---:|---:|---:|---:|---:|
| conflict decisions, \|a_h\| > 0.1 (1000 eps) | 15,745 | 14,881 | 14,542 | 15,555 | 15,459 | 15,556 |
| heading agrees with CPA-opening turn | 50.2% | **51.5%** | 50.3% | 50.0% | 50.0% | 49.9% |
| 95% CI (episode bootstrap) | 49.1–51.3 | 50.4–52.6 | 49.2–51.4 | 48.9–51.0 | 49.0–51.1 | 48.9–51.1 |
| Δ vs tanh 600k, paired 95% CI [pp] | −2.9…+0.2 | — | −2.7…+0.4 | −3.0…0.0 | −3.0…+0.1 | −3.1…0.0 |
| agrees with total-potential opening turn | — | 51.3% | 50.3% | 49.4% | 50.6% | 49.5% |
| speed agrees with CPA-opening change | 50.8% | 50.1% | 51.0% | 50.4% | 49.9% | 50.8% |
| heading reversal rate / mean \|Δhdg\| | 62.7% / 9.5° | 63.0% / 10.0° | 60.3% / 9.7° | 61.9% / 9.9° | 62.3% / 9.9° | 64.3% / 10.1° |
| CAS at band floor / ceiling / interior | 34 / 32 / 34% | 23 / 46 / 31% | 22 / 44 / 34% | 23 / 42 / 36% | 25 / 43 / 32% | 32 / 35 / 33% |

Probe and critic, each model's own first 200 seed-42 episodes:

| | tanh 600k | 30k | 60k | 100k | 120k | 150k | 200k | 210k | 250k | 270k | 300k |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| heading agrees with opening turn | 51.9% | 49.8% | 49.9% | 50.9% | 49.5% | 49.5% | 48.9% | 51.3% | 50.8% | 50.0% | 49.3% |
| slot-0 flip changes heading sign | 6.8% | 4.4% | 3.7% | 4.4% | 3.8% | 3.7% | 4.2% | 5.1% | 5.4% | 5.0% | 4.6% |
| gradient points "turn away" | **72%** | 58% | 57% | 58% | 63% | 59% | 54% | 54% | 60% | 65% | 66% |
| flip-induced shift toward away [action units] | 0.040 | 0.016 | 0.011 | 0.012 | 0.016 | 0.012 | 0.004 | 0.011 | 0.017 | 0.027 | 0.024 |
| critic prefers the opening side (±10°) | 50.6% | 49.5% | 46.7% | 48.3% | 49.1% | 49.7% | 48.3% | 51.7% | 50.1% | 49.5% | 51.4% |
| actor heads the critic's preferred way | 55.4% | 53.7% | 55.1% | 56.0% | 57.3% | 57.4% | 55.6% | 56.7% | 57.5% | 56.8% | 57.0% |
| heading reversal rate | 62.7% | 60.1% | 60.4% | 62.4% | 62.8% | 64.3% | 63.6% | 62.4% | 64.2% | 63.4% | 64.9% |

All checkpoints are in `summary_probe_miss.csv`, `summary_critic_turn_preference_200ep.csv` and
`summary_checkpoint_sweep_seed42_200ep.csv`. The tanh 600k probe reproduces the parent's
`probemiss_600000.json` exactly (72.0% / 6.8%).

### Closed-loop counterfactual: what one decision's direction is worth

Replays cover the first 100 seed-42 episodes and the first warning of each encounter (up to 3 per
episode). The heading at decision k is forced ±20°, the policy flies on, and the window is 40
decisions. Opening = the side with the larger CPA at k+1. Δ = opening − closing; CIs bootstrap over
encounters.

| model, forcing | n enc. | ΔCPA k+1 [NM] | ΔCPA k+3 | ΔCPA k+6 | ΔCPA k+12 | LoS with that intruder, open / close | ΔLoS [pp] | Δ intrusion events in window |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| tanh 600k, 1 decision | 167 | +5.14 | +1.08 | +0.26 [−0.22, 0.77] | −0.04 | 46.7 / 48.5% | −1.8 [−6.6, +3.0] | +0.07 [−0.04, +0.17] |
| tanh 600k, 3 decisions | 167 | +5.14 | +4.81 | +4.67 | +2.36 | 34.7 / 56.3% | **−21.6 [−29.3, −13.2]** | **−0.21 [−0.34, −0.08]** |
| shape 210k, 1 decision | 180 | +4.74 | +0.57 | +0.17 | −0.14 | 45.6 / 47.8% | −2.2 [−6.7, +2.8] | −0.09 [−0.17, −0.02] |
| shape 210k, 3 decisions | 180 | +4.74 | +4.42 | +3.44 | +1.11 | 36.1 / 48.3% | **−12.2 [−20.6, −3.3]** | **−0.18 [−0.33, −0.04]** |
| shape 300k, 1 decision | 179 | +4.86 | +0.29 | +0.33 | +0.10 | 48.6 / 51.4% | −2.8 [−8.4, +2.8] | −0.04 [−0.13, +0.06] |
| shape 300k, 3 decisions | 179 | +4.86 | +4.48 | +3.20 | +1.61 | 35.8 / 51.4% | **−15.6 [−23.5, −7.3]** | **−0.23 [−0.37, −0.09]** |
| tanh 600k, 20° then hold 2 (one 30 s decision) | 167 | +5.14 | +5.06 | +1.05 | +0.61 | 44.3 / 52.7% | **−8.4 [−15.0, −1.8]** | −0.07 [−0.17, +0.03] |
| tanh 600k, 20° then hold 5 | 167 | +5.14 | +5.06 | +4.94 | +1.49 | 42.5 / 61.7% | **−19.2 [−26.9, −12.0]** | **−0.18 [−0.29, −0.07]** |
| shape 300k, 20° then hold 2 | 179 | +4.86 | +4.84 | +0.72 | −0.05 | 46.9 / 53.1% | **−6.1 [−11.7, −0.6]** | **−0.09 [−0.18, −0.01]** |
| shape 300k, 20° then hold 5 | 179 | +4.86 | +4.84 | +4.68 | +1.23 | 42.5 / 55.9% | **−13.4 [−21.2, −6.1]** | **−0.22 [−0.32, −0.13]** |

On those encounters the unforced policy turns to the opening side on 56.9% (600k), 53.3% (210k) and
50.3% (300k) of first warnings, and its LoS rate is 46.1–49.2%. The replays reproduce the recorded
rollouts exactly (heading, action and CPA at the forced decision; every episode replayed identically, 0 of 500
non-deterministic). Data: `summary_counterfactual_turn.csv`.

A traced encounter (shape 300k, episode 1, AC3, crossing 57°) shows the mechanism directly. For 13
decisions (t = 20–140 s) the heading alternates by about 15° every decision (45→30→46→31→…→55→39):
actions −0.76, +0.90, −0.77, +0.93, … Each left turn opens AC3's predicted CPA to 4.4–6.6 NM, and
the next right turn closes it to 2.3–3.4 NM. The shaping alternates between −0.37 and +0.30, while a
second intruder (AC4) swings between 0.1 and 8.2 NM in counter-phase. Net heading change over the 22 decisions is −10°, the
shaping sums to −1.44, and the aircraft enters LoS at t = 227 s (50 s, min 4.46 NM).

### Checkpoint sweep (first 200 seed-42 episodes; seed-43 column is the training-time eval)

| ckpt | goal | clean | flight | intr. ev | Δ vs hold (p) | intr. s | RA s | sector s | timeouts | turn agree [95% CI] | reversal | turn-away grad | floor / ceiling | α | held-out \|TD\| | seed-43 intr. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| _tanh 600k (start)_ | 98.5% | 63.5% | 1185 | 1.125 | +0.000 (0.76) | 85.0 | 53.1 | 8.7 | 1.5% | 51.9 [49.3, 54.6] | 62.7% | 72% | 23 / 46% | 0.076 | 11.0 | 1.14 |
| 30k | 94.5% | 53.5% | 1361 | 1.210 | +0.085 (0.27) | 92.3 | 58.1 | 23.2 | 5.5% | 49.8 [47.6, 52.0] | 60.1% | 58% | 29 / 36% | 0.082 | 11.6 | — |
| 50k | 94.5% | 59.0% | 1338 | 1.190 | +0.065 (0.46) | 81.3 | 57.5 | 32.4 | 5.5% | 48.9 [46.5, 51.4] | 61.3% | 51% | 25 / 38% | 0.079 | 11.0 | 1.34 |
| 60k | 96.0% | 59.0% | 1294 | 1.090 | −0.035 (0.63) | 75.2 | 55.0 | 31.8 | 4.0% | 49.9 [47.5, 52.5] | 60.4% | 57% | 22 / 43% | 0.081 | 11.3 | — |
| 90k | 96.5% | 61.0% | 1259 | 1.310 | +0.185 (0.06) | 96.3 | 55.2 | 11.6 | 3.5% | 49.7 [47.2, 52.2] | 62.4% | 62% | 29 / 34% | 0.075 | 11.5 | — |
| 100k | 97.0% | 68.5% | 1224 | 1.335 | **+0.210 (0.035)** | 98.7 | 31.5 | 18.4 | 3.0% | 50.9 [48.3, 53.3] | 62.4% | 58% | 25 / 40% | 0.076 | 11.1 | 1.27 |
| 120k | 98.0% | 70.0% | 1207 | 1.205 | +0.080 (0.42) | 89.5 | 32.1 | 9.3 | 2.0% | 49.5 [47.1, 51.7] | 62.8% | 63% | 23 / 41% | 0.073 | 11.2 | — |
| 150k | 97.0% | 64.0% | 1210 | 1.230 | +0.105 (0.29) | 91.0 | 41.2 | 7.5 | 3.0% | 49.5 [47.3, 51.8] | 64.3% | 59% | 30 / 35% | 0.073 | 11.3 | 1.21 |
| 180k | 98.5% | 60.5% | 1211 | 1.160 | +0.035 (0.52) | 82.6 | 47.9 | 7.7 | 1.5% | 52.1 [49.7, 54.7] | 63.8% | 61% | 28 / 37% | 0.069 | 11.2 | — |
| 200k | 98.0% | 62.0% | 1208 | 1.205 | +0.080 (0.32) | 91.7 | 57.9 | 5.4 | 2.0% | **48.9 [46.4, 51.3]** | 63.6% | 54% | 24 / 42% | 0.072 | 10.8 | 1.30 |
| 210k | 97.5% | 60.0% | 1173 | 1.125 | +0.000 (0.95) | 80.6 | 51.0 | 12.4 | 2.5% | 51.3 [48.8, 53.9] | 62.4% | 54% | 23 / 44% | 0.073 | 10.7 | — |
| 240k | 100% | 62.5% | 1152 | 1.375 | **+0.250 (0.008)** | 90.6 | 54.6 | 2.6 | 0% | 49.8 [47.8, 51.9] | 64.2% | 55% | 30 / 38% | 0.072 | 10.4 | — |
| 250k | 98.0% | 65.0% | 1189 | 1.265 | +0.140 (0.09) | 90.2 | 47.0 | 5.6 | 2.0% | 50.8 [48.6, 53.1] | 64.2% | 60% | 28 / 40% | 0.072 | 10.3 | 1.25 |
| 270k | 98.0% | 64.5% | 1203 | 1.330 | **+0.205 (0.039)** | 95.5 | 42.9 | 8.8 | 2.0% | 50.0 [47.6, 52.5] | 63.4% | 65% | 31 / 37% | 0.075 | 10.6 | — |
| 300k (= best_model) | 98.5% | 56.5% | 1176 | 1.240 | +0.115 (0.19) | 91.5 | 59.2 | 10.4 | 1.5% | 49.3 [47.0, 51.7] | 64.9% | 66% | 31 / 36% | 0.076 | 10.3 | 1.13 |
| model.zip | 97.5% | 55.5% | 1187 | 1.270 | +0.145 (0.10) | 94.3 | 61.6 | 10.7 | 2.5% | 49.0 [46.6, 51.4] | 64.5% | 68% | 32 / 35% | — | — | — |
| _hold-course_ | 100% | 41.5% | 854 | 1.125 | — | 87.9 | 129.1 | 0 | 0% | — | — | — | — | — | — | — |

At n=200 no checkpoint is below hold-course on intrusions; three are above it at p<0.05 (100k, 240k,
270k). Flight falls with step (ρ=−0.90, p=1e-5); intrusions do not (ρ=+0.34, p=0.23). Tanh 600k's
seed-43 value is the parent's training-time eval. Held-out |TD| is on this run's shaped batch, where
600k scores 11.0.

### Shaping term (seed 42, first 1000, per episode unless stated)

| | hold | tanh 600k | 60k | 120k | 210k | 300k |
|---|---:|---:|---:|---:|---:|---:|
| net shaping Σ F | +1.98 | +1.90 | +1.89 | +1.97 | +1.92 | +1.95 |
| Σ \|F\| | 5.4 | 30.9 | 29.3 | 31.9 | 31.9 | 32.0 |
| Σ \|F\| / Σ \|reward\| | 3.0% | 19.6% | 17.7% | 19.5% | 19.5% | 19.2% |
| per-decision \|F\| mean / p99 | 0.06 / 1.08 | 0.26 / 2.00 | 0.23 / 1.84 | 0.27 / 1.97 | 0.27 / 1.99 | 0.27 / 2.01 |
| F on conflict decisions, heading agrees / disagrees | — | +0.78 / −0.46 | +0.76 / −0.46 | +0.77 / −0.47 | +0.82 / −0.47 | +0.76 / −0.44 |
| mean F on conflict decisions | −0.04 | 0.15 | 0.13 | 0.13 | 0.15 | 0.14 |
| decisions with φ ≠ 0 | 55% | 38% | 35% | 39% | 40% | 40% |
| ρ(Σ F, intrusion events) | +0.89 | +0.71 | +0.70 | +0.74 | +0.70 | +0.71 |
| return / return − Σ F | −68.4 / −70.4 | −28.9 / −30.8 | −39.5 / −41.4 | −34.4 / −36.4 | −34.6 / −36.5 | −37.8 / −39.8 |

Reward decomposition per episode (300k): intrusion −57.6, reach +48.8, progress +6.4, restricted
−27.2, sector −7.4, clearance −2.0, time −1.2, **shaping +1.95**, total −37.8. For tanh 600k:
−53.8 / +49.1 / +6.4 / −24.5 / −5.6 / −1.8 / −1.2 / +1.90, total −28.9. The residual (mean |0.505|)
is the spawn-time events documented before. By class, clean-goal episodes with an intrusion earn
+2.6 of shaping and clean ones without +0.7, because LoS exits pay φ back.

### Outcome classes (seed-42 first 1000, share of episodes)

| outcome | 60k | 120k | 210k | 300k | **tanh 600k** | band25 500k | arcs | hold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| goal, clean, no intrusion | 16.6% | 16.0% | 17.1% | 16.0% | **19.1%** | 15.5% | 16.5% | 9.7% |
| goal, clean, ≥1 intrusion | 44.1% | 51.5% | 46.6% | 45.1% | 48.2% | 47.7% | 70.0% | 34.0% |
| goal via RA or sector exit | 36.1% | 30.3% | 34.2% | 36.4% | 30.9% | 35.4% | 10.7% | 56.3% |
| timeout, left sector | 1.5% | 0.7% | 0.7% | 1.0% | 0.4% | 0.9% | 0.5% | 0 |
| timeout, RA-trapped | 1.1% | 1.3% | 1.3% | 1.1% | 0.7% | 0.3% | 0.8% | 0 |
| timeout, drifting | 0.6% | 0.2% | 0.1% | 0.4% | 0.7% | 0.2% | 1.5% | 0 |

At 300k, clean goals with an intrusion fly 997 s with 1.9 events and 167 s of LoS. Violating goals
fly 1,312 s with 129 s of RA time and 24 s outside the sector. Mean returns are +55.6 / −34.4 /
−70.4. The classes and their shares are the parent's. The violating-goal share (30–36%) is still
structural, and the fine-tune did not touch it.

### Training progression (50k blocks; stochastic actor)

| fine-tune block | 0 | 50k | 100k | 150k | 200k | 250k |
|---|---:|---:|---:|---:|---:|---:|
| episodes | 404 | 392 | 422 | 414 | 425 | 430 |
| mean return (shaped) | −35.1 | −50.0 | −43.0 | −30.4 | −38.6 | −35.5 |
| goal rate | 98.0% | 96.2% | 98.1% | 97.8% | 98.4% | 97.4% |
| clean-goal share | 58.9% | 61.5% | 65.6% | 62.3% | 63.1% | 64.0% |
| flight time | 1,232 s | 1,272 s | 1,178 s | 1,206 s | 1,170 s | 1,159 s |
| intrusion events | 1.15 | 1.36 | 1.40 | 1.26 | 1.35 | 1.25 |
| parent 600k→900k, same block (unshaped) | 1.10 | 1.18 | 1.27 | 1.29 | 1.29 | 1.33 |
| intrusion-free share | 34.7% | 28.3% | 25.1% | 28.0% | 29.9% | 31.9% |
| RA time | 53.7 s | 49.0 s | 49.6 s | 44.8 s | 49.8 s | 45.9 s |
| goal-via-violation share | 39.1% | 34.7% | 32.5% | 35.5% | 35.3% | 33.5% |
| SB3 critic loss (median) | 17.1 | 26.3 | 29.9 | 30.8 | 29.3 | 29.5 |
| α (median of SB3 records) | 0.080 | 0.079 | 0.072 | 0.071 | 0.073 | 0.075 |

Both runs drift up in intrusions from the same 600k start: the parent's continuation +0.23 over
300k, this run +0.10. The shaped run is ahead in two of the six blocks (150k, 250k), by at most
0.08, and behind in four. The 200–300k comparison is a tie (p=0.71).

## Recommendations

1. **Submission: keep `sac_nav_arcs` `ckpt_400000`.** Nothing here changes the parent's
   conclusion. The best joint checkpoint is still
   `artifacts/sac_joint_cpa_band25_tanh/checkpoints/ckpt_600000_steps.zip`. It is a trade-off
   against arcs (−0.42 events, −19 pp clean, +34 s RA time) and ties hold-course on intrusions.
2. **Discard this run.** Do not ship any of its checkpoints, `best_model.zip` (= 300k) or
   `model.zip`, and do not train this config further.
   - Every 1000-episode candidate is worse than hold-course on intrusions (p ≤ 0.033) and no better
     than its own start point.
   - 200–300k ties the unshaped continuation of the same weights.
3. **Do not pursue more per-decision reward shaping for turn direction.**
   - The shaping was correct, immediate and large (+1.24 per agreeing decision) and still moved
     nothing.
   - Potential-based shaping cannot change the advantage the critic has to learn, and the measured
     one-decision advantage under the learned continuation is ~0.
   - A non-potential CPA bonus would change the optimal policy. In this chatter it would pay the
     ±F cycle shown in the trace, so I would expect it to be farmed, not learned. That is untested.
4. **Next single change (proposal): make each heading decision persist.**
   - The counterfactuals show that direction is worth −6 to −22 pp of LoS per encounter only when
     the turn is held. A single 20° decision is undone (−1.8 pp, n.s.). The same 20° held for 30 s gives −8.4 pp
     [−15.0, −1.8] on the start point, and held for 60 s −19.2 pp. Under a 10 s cadence the policy
     cannot express persistence through a one-step advantage, because the next decision reverses
     it. These forced turns are a measurement of the value of persistence, not a proposed
     controller.
   - The cheapest RL-only version is `action_frequency` 10 → 30 s with `d_heading` unchanged. That
     makes one decision a 20° turn held for 30 s, which is the "1 turn + hold 2" variant above.
     Scoring runs at 1 s and the time budget is in sim seconds, so the score is untouched
     (`CLAUDE.md`).
   - Train it under a new name, without the shaping, so the comparison is a single change against
     `sac_joint_cpa_band25_tanh`.
   - The risk is navigation: arcs-style obstacle tangents were learned at a 10 s cadence. Judge it
     on seed-42 paired intrusions vs hold-course **and** clean/RA vs tanh 600k.
   - Alternatives, both unverified: a heading-reversal penalty, or an absolute heading-offset
     action whose repeated output holds a heading by construction.
   - Hand-written action overrides are out of bounds and are not proposed.
5. **Selection practice unchanged.** Rank by seed-42 intrusions and navigation at n ≥ 200, then
   confirm at n=1000. Seed 43 again failed to predict seed-42 intrusions (ρ = −0.49).
   `best_model.zip` picked the final checkpoint, which loses 6.2 pp clean to the start point.

## Still open

- **Whether a 30 s cadence keeps navigation.** The persistence benefit is measured on
  counterfactuals of a 10 s policy, not on a policy trained at 30 s.
- **Why the deterministic policy oscillates.** The period-2 limit cycle in the trace looks like a
  closed-loop over-gain. I did not trace which inputs drive it (goal bearing, intruder bearing, or
  the two intruders in counter-phase).
- **Whether the critic absorbed −Φ.** Theory predicts Q_shaped − Q = −5·φ(s). Regressing each
  checkpoint's Q minus 600k's Q on φ(s) over 23,575 states gives slopes of −5.3 to −1.3 with
  r ≈ −0.02 to −0.06. Checkpoint-to-checkpoint Q drift (±3–26 units; the parent's own 700k/900k
  give −3.3/+3.6) swamps the ~1-unit offset. This is inconclusive.
- **Shaping from scratch.** Only a fine-tune from a trained critic was tested. With an untrained
  critic the shaping could matter early, though the persistence result argues it would hit the same
  ceiling.
- **Seed variance.** There was one fine-tune seed and one init seed.
- **The arcs current-code drift** (21/1000 episodes, RA time −2.5 s) is not isolated.

## Provenance

**Logs.**
- `logs/sac_joint_cpa_band25_tanh_shape/training_from_0.csv`: 2,487 episodes, one segment.
- `train_stdout.log`: 621 SB3 records, 6 eval launches, the best-model pick.
- `artifacts/sac_joint_cpa_band25_tanh_shape/eval_log.csv`: seed 43, 100 episodes per 50k. Used only
  for the seed-43 column.
- All 14 checkpoints, `model.zip`, `best_model.zip` and the init zip: hyperparameters, α,
  `system_info.txt`, sha256, actor-weight hashes and drift (`summary_zips.csv`).
- Parent comparison: `logs/sac_joint_cpa_band25_tanh/training.csv` (600k–900k slice, 2,581 episodes)
  and the parent's `sb3_stdout_losses.csv` (646 records in that slice).
- `model_replay_buffer.pkl` was not used. The critic numbers come from a held-out seed-42 batch.

**New rollouts.** All deterministic, one env and model per process, at most four at a time, with no
training running.
- Seed 42, 200 episodes with full observations: all 14 checkpoints and `model.zip`.
- Seed 42, 1000 episodes: shape 60k, 120k, 210k, 300k.
- Re-run to get per-step data (1000 episodes):
  - tanh 600k under this config (first 200 with observations)
  - band25 500k under its own config
  - arcs 400k under its own config
  - hold-course
- Closed-loop counterfactual replays, first 100 seed-42 episodes:
  - 600k, 210k and 300k with 5 variants each
  - 600k and 300k with the hold variants
- The recorder is the parent's `record_override.py` with the override removed and `r_shape` / φ
  recorded per decision. Intrusions are logged by wrapping `_update_metrics` in the analysis
  process; the env source is untouched.

**Reused, not re-run.**
- The parent's `eval_600000_seed42.csv` and `eval_holdtanh_seed42.csv`. Both were re-run and match
  bit for bit, and the re-runs are what is used.
- `probemiss_600000.json` (reproduced) and the parent's training-time seed-43 value for tanh 600k
  (1.14).
- The parent's scratch rollouts (band25 500k etc.) no longer exist, so band25 was re-run. It matches
  the parent's published numbers (98.6 / 1143 / 1.330 / 106.4 / 55.49) and its 200-episode
  `sweep42_b25obs` CSV bit for bit.

**Caveats.**
1. Turn agreement, the encounter analysis and the ±10° shaping gap use the parent's reconstructed
   geometry: 10 s finite-difference intruder velocity and straight-line CPA. The closed-loop
   counterfactuals use the env's own `cpa_tcpa` and real sim dynamics.
2. Probe and critic-preference states are each model's own first 200 episodes. The critic was
   queried off-policy at ±10°.
3. The candidates were chosen on the seed-42 first-200 sweep and confirmed on seed-42 first-1000,
   which overlap. Since none of them wins, this bias only flatters the run.
4. The counterfactual "opening side" is defined by the k+1 CPA of the forced variants, so ΔCPA at
   k+1 is positive by construction. The later columns and the LoS and event columns are not.
   Up to 3 encounters per episode share an episode, so the CIs are encounter-level, not
   episode-clustered.
5. The 3-decision forcing turns 60° and also holds the turn. The hold variants separate persistence
   from magnitude. The counterfactual window records only that intruder's geometry and the
   window's intrusion events, so the navigation cost of holding a heading (goal, RA, sector) was
   not measured.
6. One training seed per configuration.
7. Scripts are in `experiments/reports/data/sac_joint_cpa_band25_tanh_shape/scripts/`. They read and
   write the scratch `runs/` directory, so edit the paths to reproduce.
   - `record.py`: the parent's recorder plus `r_shape` and φ
   - `turnagree.py`, `behave.py`, `enc_turn.py`, `probe_miss.py`, `probe_table.py`: the parent's,
     retargeted
   - new: `shaping.py`, `shape_credit.py`, `turn_total.py`, `critic_dir.py`, `critic_shift.py`,
     `cf_turn.py`, `cf_summary.py`, `cf_hold_summary.py`, `trace_conflict.py`
   - per-episode CSVs: `eval_<run>_seed42.csv`, with `summary_*.csv` alongside
   - `experiments/reports/data/` is gitignored, so these files exist on this machine only.
