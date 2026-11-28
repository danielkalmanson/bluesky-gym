# sac_joint_cpa_2m — SAC continued from 1M to 2M steps on the joint [heading, speed] traffic MDP

Full report with charts: https://claude.ai/artifact/Aa3F5gojXwF4JE4Si5ehbe

**Verdict.** The extra 1M bought a modest, real navigation gain, nearly all of it in the first
300k steps of the continuation. It bought nothing on traffic, and a critic divergence along the way
nearly ended the run. Paired on the official seed-42 first-1000 against the 1M baseline, two
checkpoints from this run match or beat it on every scored metric. **`ckpt_1950000`**: 94.2% goal
(+5.9 pp), 62.1% clean (+6.7 pp), 1416 s (−135 s), timeouts 11.7% → 5.8%. **`ckpt_1300000`**:
63.4% clean (+8.0 pp), 1450 s (−102 s), 42.2 s restricted-area time (−9.9 s). Intrusions did not
move at any candidate checkpoint: 1.228–1.304 events against 1.251, every p ≥ 0.30. The heading turns the
CPA-opening way within 4 pp of chance at every one of 41 checkpoints from 50k to 2M (46.0–53.1%;
pooled over 107,214 conflict decisions, 49.9%), and speed stayed bang-bang.

At 1.70–1.82M the critic diverged. SB3's critic-loss median went from 24.5 to 16,450, α from 0.076
to 0.59, and corr(Q, realised return) from 0.58 to −0.09. Deterministic goal fell to **28%** at
1.75M, with half of all episodes leaving the sector and never coming back. Training recovered on
its own by 1.9M, with a cleaner critic than at any point in the first 1M, but the recovered policy
turns less and spends **+23 s more in restricted areas** (scenario-paired, p=0.012).

**Ship nothing from this run.** `sac_nav_arcs` `ckpt_400000` still beats `ckpt_1950000` by 3.0 pp
goal, 24.2 pp clean share, 258 s of flight and 45 s of RA time. Hold-course still beats every
checkpoint on intrusions (+0.10 to +0.18 events, p ≤ 0.027). If a joint checkpoint is carried
forward, take **`ckpt_1950000`**. If restricted-area time weighs more than goal, take
`ckpt_1300000` instead: it gives up 5.4 pp of goal (p<1e-4) for −16.4 s of RA time (p=3e-5). Do
not use `best_model.zip` (1.15M, dominated by 1.3M on RA) or `model.zip` (2M: −3.7 pp goal and
+100 s against 1.95M).

**Was it worth it? As 1M steps, no.** By 1.1M the deterministic flight time had already fallen
88 s, and nothing structural changed after that. In the training log, goal-episode flight time
stopped falling at 1.0M (+4.6 s/100k afterwards, p=0.31, against −44.9 s/100k before). The binding
constraint is the same as at 1M: the observation, not training length.

## Conclusions

- **The continuation bought navigation, not avoidance.** These are seed-42 first-1000 results,
  deterministic and paired on identical scenarios.
  - `ckpt_1950000` vs 1M: goal **94.2% vs 88.3%** (+5.9 pp, p<1e-4), clean **62.1% vs 55.4%**
    (+6.7 pp, p=6e-5), flight **1416 vs 1552 s** (−135 s, p<1e-4), time outside the sector
    −3.6 s (p=0.035).
  - `ckpt_1300000` vs 1M: clean **63.4%** (+8.0 pp, p=1e-5), flight −102 s (p<1e-4), RA events
    **0.342 vs 0.499** (p<1e-4), RA time **42.2 vs 52.1 s** (p=0.003).
  - Both hold on the 800-episode hold-out, episodes 200–999; candidates were picked on episodes
    0–199. On it, 1.95M is +5.25 pp goal (p=4e-5) and +6.4 pp clean (p=5e-4); 1.3M is +8.25 pp
    clean (p=3e-5) and −11.9 s RA (p=0.005).
  - Intrusions: every candidate is at **1.228–1.304 events and 99–105 s**, against 1M's
    1.251 / 104.7 s (all p ≥ 0.18).
- **The plateau came early.** On the deterministic seed-42 runs, flight time was 1552 s at 1M,
  **1463 s at 1.1M**, 1450 s at 1.3M and 1416 s at 1.95M. 1.95M vs 1.3M is −34 s, p=0.64, so
  essentially all of the flight gain had arrived by 1.1M.
  - In the stochastic training log the continuation got slightly *worse* before the collapse. Over
    1.0–1.7M, goal fell **−1.30 pp/100k** (p=5e-7) and flight rose **+25.9 s/100k** (p=9e-6).
  - Goal-episode flight time stopped improving at 1.0M: 1301 s in the 1.0M block, 1289–1328 s
    through 1.6M, 1309 s at 1.9M.
  - The first report's "flight time still falling at 1M" was the last of that trend, not a
    sign of more to come.
- **Intrusions never moved, not even when navigation collapsed.**
  - Training blocks from 0 to 2M: **1.20–1.43 events, 104–133 s** per episode in every 100k block.
  - The collapsed `ckpt_1750000` reaches the goal in 28% of the first 200 seed-42 episodes and
    still flies **1.205 events** (1M: 1.230 on the same 200).
  - Per 1,000 s flown, intrusion time rose from 69.4 to **78.9 s** (1.0M → 1.9M blocks), because
    flights got shorter and the traffic did not get avoided.
- **Turn direction is still chance: pooled 49.9% over 41 checkpoints.**
  - On predicted-conflict states (first 200 seed-42 episodes per checkpoint, ±1.0 pp SE), heading
    agrees with the CPA-opening turn at **46.0–53.1%** across all 41 checkpoints from 50k to 2M
    (pooled **49.9%** over 107,214 decisions), and **48.3–52.4%** across the 21 checkpoints of
    this run. The extremes (650k at −4 SE, 400k at +3 SE) are on opposite sides and not
    adjacent, which is what 41 draws around 50% look like.
  - Over 1000 episodes: `ckpt_1950000` **49.5%**, `ckpt_1300000` 51.0%, `ckpt_2000000` 50.2%,
    1M 49.9%.
  - The unobserved miss-side rule still gives the opening direction in **99.2%** of 1.95M's
    18,362 conflict states. The policy agrees with it 49.7% of the time.
  - The observation-equivalent lookup gets 57.4%. The first report's aliasing finding stands
    unchanged after 2× the training.
- **The 1.72–1.82M collapse was a critic divergence, and it gave about 250k steps of warning.**
  SB3's own `critic_loss`, 1,583 records:
  - 50k-block median 24.5 at 1.0M, **37** at 1.05M, 32–40 through 1.4M, **60–65** at
    1.45–1.55M, **163** at 1.6M, **680** at 1.7M, then 3,870 in the 1.75M block (10k-bin peak
    16,450; largest single record 5.37M at 1.842M).
  - The 20-record rolling median crossed 2× its 1.0–1.1M level at **1.475M**, 4× at 1.616M and
    10× at 1.730M.
  - Training-episode goal rate first broke at 1.72M: 67% in the 10k bin, against 85–95% before.
  - Fixed held-out batch (the first report's 4,096 seed-42 transitions): |TD| 10.0 (1M) →
    10.4–10.9 (1.05–1.45M) → 12.4 (1.5M) → 13.9 (1.65M) → **36.2 (1.75M)**. Mean Q went from −49
    to −94 at 1.65M and **−306 at 1.8M**.
  - On its own seed-42 states, corr(min-Q, discounted return) was **0.58 at 1M, −0.09 at 1.75M
    and 0.10 at 1.8M**: the critic stopped ranking states altogether.
- **What the collapsed policy did: slow, weakly steered drifting with an absorbing sector exit.**
  `ckpt_1750000`, first 200 seed-42 episodes:
  - **72% timeouts**: 48.0% left the sector, 17.5% were trapped in a restricted area, 6.5%
    drifted. Mean sector time 390 s, RA time 190 s.
  - Of the left-sector timeouts, 78% end outside the sector, first exiting at a median 2,000 s.
  - 72% of all timeouts have goal distance *rising* over the second half, and 82% net-turn right
    (1M: 48%).
  - vmin occupancy was 47.6% (1M: 32.2%).
  - The heading's response to a ±10° goal-bearing rotation fell to **0.159** (1M 0.247), and mean
    |a_heading| to **0.280** (1M 0.448).
  - This was not loitering *at* obstacles: the RA-trapped share is a third of the left-sector
    share. `ckpt_1800000` is the same failure, milder: 52% timeouts (25.5 / 13.5 / 13.0%).
- **The auto-entropy coefficient followed the critic; it did not lead.**
  - The policy entropy implied by SB3's logged `ent_coef_loss` stays at **−1.95 to −2.04** (the
    target is −2) in every 50k block from 0.7M to 2M, the collapse included.
  - α had to rise to hold that target as the critic's scale grew: 0.076 → 0.10 (1.05M) → 0.13
    (1.5M) → 0.16 (1.6M) → **0.44** (1.75M block). Over the same span the actor loss, ≈ −Q, went
    56 → 78 → 98 → 321.
  - At α=0.5 with entropy pinned near −2, the soft-target entropy term (−α·H per step) is about
    −1. That is roughly 3× the healthy run's mean per-step reward (−50 over ~150 decisions), so a
    high α deepens the Q drop. But α rose only after the critic did, so the divergence started
    upstream of it.
- **The recovery was complete on nav and left a lasting shift toward restricted areas.**
  - Per seed-42 scenario, averaged over the 14 pre-collapse checkpoints (1.05–1.7M) against the
    4 post-recovery ones (1.85–2.0M), first 200 episodes: goal **85.3% → 91.9%** (p=3e-7) but RA
    time **51.1 → 74.5 s** (p=0.012). Clean share (p=0.28), flight (p=0.23) and intrusions
    (p=0.29) are unchanged.
  - The RA shift is a heavier tail, not a typical-scenario shift. The median scenario is unchanged
    (80 worse, 80 better), but the worst 10% of scenarios gain ≥127 s each. Sector time is mixed:
    mean +5.7 s (p=0.024), yet 83 scenarios improve and 29 worsen.
  - Seed 43 agrees: RA time 46.1 s → **75.7 s** across checkpoints (p=0.0007).
  - Mechanistically, the post-recovery heading is smaller and calmer: mean |a_heading| 0.33–0.37
    vs 0.42–0.46 at 1.0–1.45M, sign flips 0.51–0.54 vs 0.58–0.62, turns >5° on 56% of conflict
    steps vs 68%.
    It cuts through obstacles more.
  - The critic came back *healthier* than ever: held-out |TD| **6.4–7.8**, twin spread 8.2–9.4,
    corr(Q, return) 0.63–0.66.
- **Speed is unchanged: bang-bang at the envelope edges.**
  - From 1M on, vmin (130 kt) holds **27–39%** of decisions at every non-collapsed checkpoint
    (first 200 seed-42 episodes each; no trend over 0.5–2M, ρ=0.13). vmax (317 kt) rose from 14%
    at 500k to 22–24% at 1M and 25–36% after. Cruise (±2 kt of 291.6 kt) is 1.0–1.7% at every
    checkpoint.
  - `ckpt_1950000`: median CAS 253 kt, 26.0% at vmin, 34.2% at vmax. Mean CAS still explains
    goal-episode flight time (Spearman **−0.79**) and not intrusions (−0.02).
  - The 1.1M flight gain is speed: median CAS 244 kt vs 210.5 kt at 1M, vmax 34% vs 24%.
- **Checkpoint-to-checkpoint differences need a noise floor, and here is one.**
  - `ckpt_1000000` (the first report's 1M) and `sac_joint_cpa/model.zip` (what this run resumed,
    = `ckpt_1000001`) differ by **one gradient update** (max weight difference 7e-4).
  - That update changes **192 of the first 200** seed-42 trajectories.
  - On seed 43 (100 episodes) it moves goal 97% → 94% and intrusions 1.16 → 1.32.
  - At n=1000 on seed 42 it gives intrusion events −0.040 (**p=0.020**) and intrusion-free +1.7
    pp (p=0.043). Treat a p≈0.02 intrusion difference between checkpoints as noise.
  - On fixed states (the 1M policy's 32,654 seed-42 states), the actor churns by mean
    |Δa_heading| 0.42–0.52 between consecutive 50k checkpoints outside the collapse (0.60–0.68
    around it). From 1.1M on, its heading sign agrees with the 1M actor on only 55–60% of states
    (52% at the collapse; 50% is chance).
  - Across this run's 19 checkpoints, seed-42/seed-43 rank correlation is +0.77 for goal and
    +0.68 for flight, but **+0.21 (p=0.39) for intrusions**.

## Reproduction

**Command.** From `artifacts/sac_joint_cpa_2m/config.json` (`written_at`
2026-11-09T23:21:53Z, `git_commit` `9963002`, `source_key` `sac_joint_cpa`,
`training.resume_from` `artifacts/sac_joint_cpa`, `total_timesteps` 1,000,000):

```bash
python -m experiments.train --config sac_joint_cpa --name sac_joint_cpa_2m \
    --resume artifacts/sac_joint_cpa --timesteps 1000000
```

`logs/sac_joint_cpa_2m_train.out` opens with "Resuming artifacts/sac_joint_cpa/model at 1,000,000
steps (100,000 buffered transitions)", ends at `time_elapsed` 9,591 s (fps 104), and records 21
`SubprocessEvalCallback` launches plus the best-model pick ("step 1150000 (clean 66.0%, goal
91.0%)"). It is a single resumed segment. `logs/sac_joint_cpa_2m/training_from_1000000.csv` holds
episodes 1→6,331 and timesteps 1,000,111→1,999,941, both monotone. There is no
`artifacts/logs/sac_joint_cpa_2m/`. Checkpoint mtimes run 01:21 → 04:01 local on a ~7–8 min/50k
cadence with no gaps.

**Resume semantics.** The run resumed `model.zip`, not `ckpt_1000000_steps.zip`, and the two are
not the same weights. `model.zip` is saved one gradient update later (`_n_updates` 999,900 vs
999,899, max actor weight difference 7.0e-4). `ckpt_1000001_steps.zip` is bit-identical to
`model.zip` in all actor and critic weights. The first report's "1M" rows are `ckpt_1000000`; this
report keeps them as the 1M baseline, as instructed, and gives `ckpt_1000001` separately as the
noise floor. The resume was otherwise clean. All three optimizer states are in the zip, and the
SB3 losses in the 50k steps after the resume (10k-bin critic-loss medians 22.6–26.0, α
0.077–0.082) match the 50k before (22.6–25.9, 0.072–0.075).

**Source state.** Every file the run depends on predates its start and is unmodified since:
`joint_cpa.py` 09 Nov 22:12, `configs/sac_joint_cpa.py` 22:18, `configs/rewards.py` and
`core/actions.py` 08 Nov, everything else earlier. The stored `observation_space` equals the
current `JointCpaEnv`'s exactly, so all 21 checkpoints load and run against today's code. Nothing
was modified by this analysis.

**Env, MDP, reward.** These are identical to `sac_joint_cpa` (see that report): `JointCpaEnv`,
`n_intruders=10, n_obstacles=5, d_heading=20°, d_speed=19 kt, action_frequency=10,
episode_time_limit=3000`. Action `Box(-1,1,(2,))` = [heading, CAS]. 21 observation keys / 126
floats: the 17 `nav_arcs` keys plus `intruder_{tcpa,cpa,cos_bearing,sin_bearing}` × 10. Reward:
`w_reach +50, w_progress +0.05, w_restricted_time/event −0.5/−5, w_sector_time/event −0.5/−5,
w_clearance −0.2 (band 5 km), w_time −0.001, w_intrusion_time −0.5, w_intrusion_event −5`. The
recorded `config.json` reward block matches the first run's field for field.

**SAC** (from `model.zip`): `MultiInputPolicy`, `net_arch` [256,256], actor 99,332 parameters,
`learning_rate=3e-4` constant, `buffer_size=100_000`, `batch_size=256`, `gamma=0.99`,
`tau=0.005`, `learning_starts=100`, `train_freq=1`, `gradient_steps=1`,
`target_update_interval=1`, `ent_coef="auto"`, target entropy −2.0, `use_sde=False`, `seed=0`.
`num_timesteps` 2,000,000, `_n_updates` 1,999,900, `_episode_num` 11,577, final α **0.0705**,
`ep_info_buffer` mean return −50.8 / length 143.9. SB3 2.9.0, torch 2.13.0, gymnasium 1.3.0,
numpy 2.3.5, Python 3.13.4, CPU, macOS arm64. `best_model.zip` is `ckpt_1150000_steps.zip`
(sha256 `d96c6f64ae6a…`, identical), picked on seed-43 clean-goal rate (66%), which ignores
intrusions.

## Results

### Scored metrics, official protocol (seed 42, first 1000 episodes, deterministic)

The table has the same shape as `scripts/evaluate_competition.py::summarize`, plus derived shares.
The 1M, hold-course and arcs columns are the checked-in per-episode CSVs (`data/sac_joint_cpa/`,
`data/sac_nav_arcs/`); every other column is a new 1000-episode run.

| metric | 1M `ckpt_1000000` | `ckpt_1100000` | `ckpt_1150000` (= best_model) | `ckpt_1300000` | **`ckpt_1950000`** | `ckpt_2000000` (= model.zip) | arcs `ckpt_400000` | hold-course |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal completion rate [%] | 88.3 | 90.0 | 89.5 | 88.8 | **94.2** | 90.5 | 97.2 | 100.0 |
| Flight time [s] | 1552 | 1463 | 1481 | 1450 | **1416** | 1516 | 1158 | 852 |
| Intrusion events | 1.251 | 1.236 | 1.228 | 1.249 | 1.266 | 1.304 | 1.593 | 1.127 |
| Intrusion time [s] | 104.7 | 105.2 | 101.3 | 99.2 | 103.1 | 105.1 | 140.6 | 96.3 |
| Restricted-area events | 0.499 | 0.480 | 0.410 | **0.342** | 0.486 | 0.476 | 0.142 | 0.813 |
| Restricted-area time [s] | 52.14 | 49.22 | 51.15 | **42.19** | 58.64 | 60.18 | 13.22 | 129.93 |
| Sector-exit events | 0.138 | 0.093 | 0.092 | 0.097 | 0.064 | 0.071 | 0.078 | 0.000 |
| Time outside sector [s] | 17.42 | 21.60 | 17.90 | 17.42 | 13.85 | 20.70 | 7.87 | 0.00 |
| Clean-goal share [%] | 55.4 | 57.9 | 60.8 | **63.4** | 62.1 | 61.1 | 86.3 | 43.7 |
| Intrusion-free episodes [%] | 31.6 | 32.3 | 32.5 | 31.8 | 30.5 | 30.3 | 21.3 | 37.4 |
| All-zero (clean and intrusion-free) [%] | 11.8 | 14.3 | 15.1 | 16.0 | 14.6 | 13.8 | 16.4 | 9.7 |
| Timeouts [%] | 11.7 | 10.0 | 10.5 | 11.2 | **5.8** | 9.5 | 2.8 | 0.0 |

**Paired against 1M** (Δ, p: McNemar-type binomial for shares, Wilcoxon for continuous metrics).
`ckpt_1000001` is the same policy one gradient update later: the noise floor.

| Δ vs 1M | `ckpt_1000001` (noise floor) | `ckpt_1100000` | `ckpt_1150000` | `ckpt_1300000` | `ckpt_1950000` | `ckpt_2000000` |
|---|---:|---:|---:|---:|---:|---:|
| goal [pp] | +1.1 (0.080) | +1.7 (0.15) | +1.2 (0.31) | +0.5 (0.73) | **+5.9 (<1e-4)** | +2.2 (0.084) |
| clean [pp] | +0.4 (0.73) | +2.5 (0.14) | **+5.4 (0.002)** | **+8.0 (1e-5)** | **+6.7 (6e-5)** | **+5.7 (0.001)** |
| flight [s] | −2.6 (0.23) | **−88.1 (<1e-4)** | **−70.6 (2e-5)** | **−101.8 (<1e-4)** | **−135.5 (<1e-4)** | −35.7 (0.18) |
| intrusion events | −0.040 (0.020) | −0.015 (0.76) | −0.023 (0.48) | −0.002 (0.77) | +0.015 (0.79) | +0.053 (0.30) |
| intrusion time [s] | −1.8 (0.15) | +0.5 (0.95) | −3.4 (0.45) | −5.5 (0.18) | −1.6 (0.66) | +0.4 (0.49) |
| RA events | +0.024 (0.38) | −0.019 (1.0) | **−0.089 (0.012)** | **−0.157 (<1e-4)** | −0.013 (0.78) | −0.023 (0.33) |
| RA time [s] | +0.9 (0.33) | −2.9 (0.31) | −1.0 (0.11) | **−9.9 (0.003)** | +6.5 (0.39) | +8.0 (0.31) |
| time outside sector [s] | +2.1 (0.064) | +4.2 (0.54) | +0.5 (0.64) | −0.0 (0.17) | **−3.6 (0.035)** | +3.3 (0.99) |

1.1M, 1.3M and 1.95M were chosen for these 1000-episode runs from the first 200 of these same
episodes, plus seed 43 (see the sweep below). On the 800-episode hold-out (episodes 200–999)
against 1M: 1.1M −74.9 s (p<1e-4), +3.0 pp clean (p=0.12). 1.3M +8.25 pp clean (p=3e-5), −98.5 s,
−0.155 RA events (p=1e-5), −11.9 s RA (p=0.005). 1.95M +5.25 pp goal (p=4e-5), +6.4 pp clean
(p=5e-4), −129.9 s. Selection did not manufacture these gains.

**Among the candidates:**
- 1.3M vs 1.95M: goal −5.4 pp (p<1e-4), RA events −0.144 (p<1e-4), RA time −16.4 s (p=3e-5).
  Clean (+1.3 pp, p=0.46), flight (+34 s, p=0.64) and intrusions (−0.017, p=0.78) are tied.
- 1.95M vs 2M: +3.7 pp goal (p=3e-4), −99.8 s (p<1e-4).
- 1.3M vs 1.15M (best_model): −0.068 RA events (p=0.009), −9.0 s RA (p=0.016).

**Against the baselines:**
- vs hold-course on intrusions: 1.1M +0.109 (p=0.024), 1.15M +0.101 (p=0.027), 1.3M +0.122
  (p=0.014), 1.95M +0.139 (p=0.001), 2M +0.177 (p=4e-5). No checkpoint of either run beats doing
  nothing on intrusions.
- vs arcs: 1.95M is −3.0 pp goal (p=4e-4), −24.2 pp clean, +258 s, +45.4 s RA, and −0.327
  events / −37.5 s intrusion. 1.3M is −8.4 pp goal, −22.9 pp clean, +291 s, +29.0 s RA, and
  −0.344 / −41.4 s.

### Checkpoint sweep (first 200 seed-42 episodes; seed-43 columns are the training-time eval)

| ckpt | goal | clean | flight | intr. events | Δ vs hold (p) | intr. time | RA time | sector time | timeouts | seed-43 goal / clean / intr. / RA s | α |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1000001 | 88.0% | 53.0% | 1609 s | 1.195 | +0.070 (0.35) | 104.9 s | 54.0 s | 21.8 s | 12.0% | 94 / 56 / 1.32 / 53.8 | 0.076 |
| 1050000 | 89.0% | 51.0% | 1523 s | 1.185 | +0.060 (0.55) | 101.6 s | 63.5 s | 16.3 s | 11.0% | 90 / 58 / 1.20 / 53.4 | 0.083 |
| 1100000 | 91.5% | 53.5% | 1488 s | 1.135 | +0.010 (0.96) | 92.1 s | 59.2 s | 28.4 s | 8.5% | 92 / 62 / 1.16 / 32.5 | 0.103 |
| 1150000 | 87.5% | 58.0% | 1529 s | 1.135 | +0.010 (0.98) | 97.5 s | 40.6 s | 23.6 s | 12.5% | 91 / 66 / 1.36 / 53.4 | 0.092 |
| 1200000 | 86.0% | 56.0% | 1594 s | 1.215 | +0.090 (0.28) | 100.6 s | 64.7 s | 19.4 s | 14.0% | 91 / 63 / 1.26 / 55.4 | 0.097 |
| 1250000 | 87.0% | 58.0% | 1567 s | 1.160 | +0.035 (0.70) | 86.9 s | 54.5 s | 34.0 s | 13.0% | 93 / 64 / 1.24 / 35.1 | 0.092 |
| 1300000 | 87.0% | 60.0% | 1514 s | 1.150 | +0.025 (0.66) | 87.9 s | 46.7 s | 21.8 s | 13.0% | 86 / 58 / 1.31 / 41.1 | 0.103 |
| 1350000 | 87.0% | 57.0% | 1547 s | 1.160 | +0.035 (0.79) | 91.7 s | 49.5 s | 26.0 s | 13.0% | 90 / 59 / 1.34 / 44.3 | 0.106 |
| 1400000 | 83.0% | 50.5% | 1555 s | 1.160 | +0.035 (0.74) | 95.2 s | 51.1 s | 15.8 s | 17.0% | 88 / 60 / 1.19 / 56.9 | 0.105 |
| 1450000 | 86.5% | 58.0% | 1546 s | 1.185 | +0.060 (0.55) | 97.9 s | 48.9 s | 23.1 s | 13.5% | 86 / 61 / 1.01 / 58.4 | 0.113 |
| 1500000 | 78.0% | 56.5% | 1707 s | 1.135 | +0.010 (0.98) | 85.1 s | 39.8 s | 32.9 s | 22.0% | 85 / 57 / 1.27 / 38.6 | 0.135 |
| 1550000 | 85.5% | 58.5% | 1708 s | 0.980 | −0.145 (0.10) | 86.3 s | 51.1 s | 27.7 s | 14.5% | 83 / 58 / 1.17 / 31.6 | 0.126 |
| 1600000 | 77.5% | 50.0% | 1697 s | 1.250 | +0.125 (0.14) | 96.0 s | 41.6 s | 48.2 s | 22.5% | 82 / 52 / 1.14 / 42.8 | 0.130 |
| 1650000 | 82.5% | 53.5% | 1668 s | 1.305 | +0.180 (0.074) | 110.0 s | 53.7 s | 31.2 s | 17.5% | 86 / 57 / 1.34 / 49.5 | 0.185 |
| 1700000 | 85.5% | 55.5% | 1477 s | 1.250 | +0.125 (0.27) | 97.2 s | 50.5 s | 32.1 s | 14.5% | 88 / 57 / 1.37 / 52.7 | 0.125 |
| **1750000** | **28.0%** | **13.5%** | **2610 s** | 1.205 | +0.080 (0.63) | 108.0 s | **190.2 s** | **389.8 s** | **72.0%** | 30 / 19 / 1.68 / 148.8 | **0.517** |
| **1800000** | **48.0%** | 33.0% | 2282 s | 1.310 | +0.185 (0.092) | 129.2 s | 99.1 s | 236.6 s | 52.0% | 51 / 38 / 1.52 / 107.7 | 0.282 |
| 1850000 | 93.5% | 52.0% | 1528 s | 1.190 | +0.065 (0.56) | 90.5 s | 101.6 s | 28.4 s | 6.5% | 96 / 51 / 1.31 / 83.6 | 0.223 |
| 1900000 | 87.5% | 55.0% | 1530 s | 1.195 | +0.070 (0.70) | 92.1 s | 61.8 s | 53.0 s | 12.5% | 91 / 61 / 1.25 / 72.8 | 0.082 |
| 1950000 | 95.0% | 61.0% | 1471 s | 1.255 | +0.130 (0.16) | 100.5 s | 62.2 s | 19.8 s | 5.0% | 92 / 58 / 1.26 / 66.0 | 0.070 |
| 2000000 | 91.5% | 59.0% | 1580 s | 1.285 | +0.160 (0.066) | 100.0 s | 72.3 s | 30.5 s | 8.5% | 89 / 59 / 1.29 / 80.3 | 0.071 |
| _hold-course_ | 100% | 41.5% | 854 s | 1.125 | — | 87.9 s | 129.2 s | 0 s | 0% | 100 / 46 / 1.06 / — | — |
| _arcs `ckpt_400000`_ | 95.0% | 85.5% | 1190 s | 1.500 | +0.375 | — | — | — | 5.0% | 95 / 87 / 1.45 / — | — |

The combined nav+intrusion view used for the 1000-episode picks is the mean rank over all eight
scored metrics, on seed-42 first-200 and seed-43 100 pooled episode-weighted
(`summary_combined_rank_s42_200_s43_100.csv`). It ranked 1.1M first (5.38), 1.3M second (7.75)
and 1.95M fifth (8.62), while 1.95M was second on the nav-only rank (6.0, after 1.1M's 4.75).
1.1M's sweep lead on intrusions (1.135 at n=200) shrank to 1.236 at n=1000, as the first
report's 400k/500k leads did.

No checkpoint differs from hold-course on intrusion events at p<0.05 at n=200, and nothing between
1.0M and 2.0M looks like a trend in that column. 1.55M's 0.980 is the lowest of either run; 1.65M
and 1.8M are highest at 1.305–1.310. On seed 43 one checkpoint (1.45M, 1.01 events) dipped
below hold-course's 1.06; its seed-42 value is 1.185.

### The collapse, 1.6M–1.9M

| | 1.6M | 1.65M | 1.7M | **1.75M** | **1.8M** | 1.85M | 1.9M | 1.95M | 2.0M |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SB3 critic loss, 50k-block median | 163 | 132 | 680 | **3,870** | 389 | 94 | 27 | 27 | — |
| share of SB3 records with critic loss > 100 | 81% | 66% | 89% | 100% | 100% | 45% | 0% | 0% | — |
| α (checkpoint) | 0.130 | 0.185 | 0.125 | **0.517** | 0.282 | 0.223 | 0.082 | 0.070 | 0.071 |
| held-out \|TD\| / twin spread | 12.2 / 15.9 | 13.9 / 19.3 | 10.2 / 13.1 | **36.2 / 39.7** | 24.8 / 31.1 | 25.6 / 24.8 | 6.4 / 8.2 | 6.5 / 8.8 | 7.8 / 9.4 |
| held-out mean Q | −58.9 | −93.7 | −78.9 | −175.3 | **−306.1** | −129.9 | −59.8 | −50.4 | −52.2 |
| corr(Q, return), own seed-42 goal episodes | — | — | — | **−0.09** | 0.10 | — | — | 0.63 | 0.66 |
| training goal rate, 50k block (stochastic) | 79.1% | 87.5% | 76.7% | **33.8%** | 91.0% | 93.6% | 92.6% | 91.8% | — |
| training timeouts, left sector, 50k block | 7.1% | 3.6% | 11.7% | **39.5%** | 2.5% | 2.3% | 1.2% | 1.7% | — |
| deterministic goal, seed 42 first 200 | 77.5% | 82.5% | 85.5% | **28.0%** | 48.0% | 93.5% | 87.5% | 95.0% | 91.5% |

At 10k resolution the stochastic training episodes break at 1.72M (goal 67.3%) and bottom out at
1.76–1.77M (**19–22%** goal, 42–65% left-sector timeouts, mean return −393 to −397). They are back
above 90% by 1.81M. The deterministic checkpoints lag because they are 50k snapshots. The critic
was already failing well before the behaviour. Isolated critic-loss records of 723 (1.694M) and
3,000 (1.712M) appear while training goal is still 85–95%. The 50k-median had been rising for
350k steps.

Outcome classes of the collapsed checkpoints (first 200 seed-42 episodes):

| outcome | 1M | 1.75M | 1.8M |
|---|---:|---:|---:|
| goal, clean, no intrusion | 13.5% | 2.5% | 5.5% |
| goal, clean, with intrusion | 39.5% | 11.0% | 27.5% |
| goal via RA or sector exit | 33.5% | 14.5% | 15.0% |
| timeout, left sector | 1.5% | **48.0%** (mean 770 s outside) | 25.5% (855 s) |
| timeout, RA-trapped | 6.5% | 17.5% (504 s inside) | 13.5% (356 s) |
| timeout, drifting | 5.5% | 6.5% | 13.0% |
| timeouts ending outside the sector | 0% | 52% | 15% |
| timeouts with net right turn | 48% | 82% | 88% |
| timeouts with goal distance rising over the 2nd half | 33% | 72% | 37% |
| decisions at vmin / mean \|a_heading\| | 32.2% / 0.448 | 47.6% / 0.280 | 44.0% / 0.269 |

Observation ranges in the collapsed rollouts (1.8M, 45,683 states) stay close to 1M's:
sector-point distance max 2.01 vs 1.80, waypoint distance max 1.40 vs 1.32, obstacle signed
distance max 1.61 vs 1.45. The bounded keys I checked (drift, intruder TCPA/CPA, inside-sector)
stay in their boxes. So the divergence was not driven by out-of-range inputs.

### Outcome classes, seed-42 first 1000

| outcome | 1M | 1.1M | 1.15M | 1.3M | **1.95M** | 2M | arcs | hold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| goal, clean, no intrusion | 11.8% | 14.3% | 15.1% | 16.0% | 14.6% | 13.8% | 16.4% | 9.7% |
| goal, clean, ≥1 intrusion | 43.6% | 43.6% | 45.7% | 47.4% | 47.5% | 47.3% | 69.9% | 34.0% |
| goal via RA or sector exit | 32.9% | 32.1% | 28.7% | **25.4%** | 32.1% | 29.4% | 10.9% | 56.3% |
| timeout, left sector | 2.5% | 2.9% | 2.9% | 2.6% | **0.5%** | 2.0% | 0.5% | 0 |
| timeout, RA-trapped | 4.3% | 2.4% | 2.3% | 2.3% | 2.3% | 4.5% | 0.8% | 0 |
| timeout, drifting (vmin loiter) | 4.9% | 4.7% | 5.3% | 6.3% | **3.0%** | 3.0% | 1.5% | 0 |

`ckpt_1950000` per class: clean goals fly 1,197–1,315 s, violating goals 1,500 s with 163.5 s of RA
time, and timeouts sit at vmin on 59% of their steps. The violating-goal share did not shrink:
25.4–32.9% across every candidate, against 28.1% after 500k in the first run's training log. It
remains a structural defect, not undertraining. 1.95M halved timeouts of all three kinds about
equally: left sector 2.5 → 0.5%, RA-trapped 4.3 → 2.3%, drifting 4.9 → 3.0%.

Reward decomposition at 1.95M, mean per episode: intrusion −57.9 against reach +47.1, progress
+6.3, restricted −31.8, sector −7.2, clearance −2.4, time −1.4. The total is −46.9, still net
negative, the same shape as the first report (1M: −58.6 / +44.2 / … / −50.2). Spearman(total
reward, scored metric) at 1.95M: intrusion time −0.62, intrusion events −0.55, RA time −0.47, goal
+0.18. The return is still mostly an intrusion score.

### Training progression (100k blocks, both CSVs stitched, stochastic policy, 11,577 episodes)

| block | 800k | 900k | 1.0M | 1.1M | 1.2M | 1.3M | 1.4M | 1.5M | 1.6M | **1.7M** | 1.8M | 1.9M |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| episodes | 619 | 634 | 656 | 670 | 674 | 657 | 606 | 604 | 625 | 478 | 669 | 692 |
| mean return | −49.0 | −51.2 | −55.4 | −51.2 | −52.0 | −51.9 | −60.8 | −62.9 | −59.3 | **−198.7** | −76.6 | −51.5 |
| goal rate | 85.8% | 86.4% | 87.3% | 89.3% | 88.9% | 87.5% | 80.9% | 80.6% | 83.5% | **59.2%** | 92.4% | 92.2% |
| clean-goal share | 60.7% | 56.2% | 59.3% | 59.1% | 55.5% | 58.3% | 54.3% | 54.5% | 52.5% | 37.7% | 59.3% | 60.8% |
| timeout share | 14.2% | 13.6% | 12.7% | 10.7% | 11.1% | 12.5% | 19.1% | 19.4% | 16.5% | 40.8% | 7.6% | 7.8% |
| flight time | 1,615 s | 1,573 s | 1,516 s | 1,492 s | 1,480 s | 1,518 s | 1,648 s | 1,651 s | 1,597 s | 2,088 s | 1,491 s | 1,441 s |
| goal-episode flight | 1,385 s | 1,349 s | 1,301 s | 1,310 s | 1,289 s | 1,306 s | 1,328 s | 1,327 s | 1,320 s | 1,459 s | 1,367 s | 1,309 s |
| intrusion events | 1.20 | 1.31 | 1.27 | 1.30 | 1.28 | 1.33 | 1.27 | 1.25 | 1.26 | 1.43 | 1.34 | 1.37 |
| intrusion time | 106.2 s | 111.3 s | 105.2 s | 109.1 s | 107.2 s | 107.8 s | 108.8 s | 107.9 s | 104.0 s | 133.5 s | 110.5 s | 113.7 s |
| intrusion s per 1,000 s flown | 65.8 | 70.8 | 69.4 | 73.1 | 72.5 | 71.1 | 66.0 | 65.4 | 65.1 | 63.9 | 74.1 | 78.9 |
| RA time | 44.2 s | 40.2 s | 52.2 s | 51.7 s | 51.2 s | 43.1 s | 55.1 s | 51.8 s | 51.2 s | 109.2 s | 78.6 s | 52.5 s |
| goal-via-violation share | 25.0% | 30.3% | 28.0% | 30.1% | 33.4% | 29.2% | 26.6% | 26.2% | 31.0% | 21.5% | 33.0% | 31.4% |
| SB3 critic loss (median) | 24.1 | 24.5 | 28.0 | 33.6 | 33.1 | 35.3 | 48.2 | 63.1 | 143 | **2,235** | 211 | 27.1 |
| α (median) | 0.078 | 0.075 | 0.083 | 0.093 | 0.095 | 0.102 | 0.110 | 0.126 | 0.158 | 0.271 | 0.222 | 0.069 |

The 0–700k blocks are in the first report; the stitched file
(`training_stitched_0_2M.csv`) and the full 100k and 50k tables are in the data folder. Slopes,
stochastic episodes, per 100k steps:

| span | goal | clean | flight | goal-episode flight | intrusion events | RA time |
|---|---:|---:|---:|---:|---:|---:|
| 0.5–1.0M | +0.11 pp (p=0.80) | −0.13 pp (p=0.83) | **−40.4 s (p=2e-5)** | **−44.9 s (p=7e-9)** | −0.02 (p=0.30) | −5.1 s (p=0.002) |
| 1.0–1.7M | **−1.30 pp (p=5e-7)** | **−1.14 pp (p=0.002)** | **+25.9 s (p=9e-6)** | +4.6 s (p=0.31) | −0.00 (p=0.65) | +0.15 s (p=0.88) |

Post-recovery, stochastic 1.85–2.0M vs 1.0–1.7M: goal 92.7% vs 85.6% (p=1e-9), timeouts 7.3% vs
14.4%, flight 1,441 vs 1,554 s (p=0.002), clean 60.6% vs 56.3% (p=0.011), intrusion events 1.39
vs 1.28 (p=0.009), RA time 56.1 vs 50.8 s (p=0.11). Part of the post-recovery training gain is the
lower α (0.07 vs 0.09–0.13), which means less action noise in the logged episodes.

### Behaviour at the recommended checkpoint vs 1M (the first report's diagnostics, re-run)

| | 1M | 1.15M | 1.3M | **1.95M** | 2M |
|---|---:|---:|---:|---:|---:|
| heading agrees with CPA-opening turn (conflict states, 1000 eps) | 49.9% | 49.5% | 51.0% | **49.5%** | 50.2% |
| speed agrees with CPA-opening change | 49.0% | 48.6% | 51.7% | 49.4% | 48.8% |
| CPA-opening dir = away from miss side (unobserved) | 99.1% | 99.1% | 99.3% | 99.2% | 99.2% |
| … = away from current bearing / binned obs lookup | 60.1% / 55.7% | 62.6% / 57.1% | 63.5% / 58.2% | 62.8% / 57.4% | 62.3% / 59.6% |
| realised next-step Δmiss when heading agreed / disagreed | +1.57 / −0.68 NM | +1.65 / −0.69 | +1.64 / −0.74 | +1.52 / −0.69 | +1.46 / −0.66 |
| CAS median / mean | 210.5 / 218.0 kt | 236.0 / 228.0 | 240.6 / 228.2 | 253.4 / 232.9 | 213.8 / 219.8 |
| decisions at vmin / vmax / cruise ±2 kt | 30.2 / 24.2 / 1.6% | 27.2 / 31.9 / 1.5% | 30.9 / 35.6 / 1.4% | **26.0 / 34.2 / 1.6%** | 34.5 / 28.4 / 1.6% |
| mean CAS clear / predicted conflict / in intrusion | 208 / 243 / 240 | 218 / 252 / 248 | 217 / 251 / 250 | 221 / 257 / 255 | 208 / 246 / 241 |
| mean \|a_heading\| / sign flips per decision / \|Δhdg\| | 0.448 / 0.599 / 8.8° | 0.450 / 0.595 / 8.8° | 0.455 / 0.605 / 8.9° | **0.373 / 0.536 / 7.3°** | 0.367 / 0.537 / 7.2° |
| turns >5° on clear / conflict steps | 57.4 / 68.8% | 58.0 / 68.7% | 59.2 / 68.2% | 50.2 / 56.4% | 48.4 / 56.4% |
| intrusions: head-on / crossing / overtaking per episode | 0.548 / 0.476 / 0.227 | 0.556 / 0.460 / 0.212 | 0.590 / 0.460 / 0.199 | 0.588 / 0.459 / 0.219 | 0.617 / 0.476 / 0.211 |
| intrusions predicted beforehand / median warning | 92.0% / 363 s | 91.9% / 368 s | 92.0% / 375 s | 92.1% / 377 s | 92.3% / 373 s |

Perturbation probe (mean |Δa| heading / speed; states from each checkpoint's own first 200 seed-42
episodes):

| | 1M | 1.15M | 1.75M (collapsed) | **1.95M** | 2M |
|---|---:|---:|---:|---:|---:|
| traffic block shuffled | 0.706 / 0.691 | 0.706 / 0.634 | 0.641 / 0.542 | 0.676 / 0.675 | 0.676 / 0.672 |
| goal bearing shuffled | 0.659 / 0.393 | 0.661 / 0.447 | 0.566 / 0.351 | 0.673 / 0.336 | 0.668 / 0.357 |
| obstacle block shuffled | 0.753 / 0.685 | 0.761 / 0.628 | 0.661 / 0.469 | 0.727 / 0.637 | 0.724 / 0.615 |
| goal bearing rotated ±10° | 0.247 / 0.090 | 0.234 / 0.092 | **0.159** / 0.065 | 0.261 / 0.087 | 0.259 / 0.085 |
| slot-0 bearing rotated 10° | 0.043 / 0.030 | 0.041 / 0.026 | 0.029 / 0.014 | 0.035 / 0.022 | 0.034 / 0.022 |
| traffic effect, conflict / clear states (heading) | 0.727 / 0.702 | 0.717 / 0.705 | 0.640 / 0.642 | 0.676 / 0.674 | 0.673 / 0.673 |
| mirror bearings: heading sign flips, conflict / clear | 41.4 / 35.6% | 40.6 / 38.4% | 32.5 / 33.0% | 37.2 / 36.4% | 35.6 / 37.1% |
| traffic-induced heading Δ points away from slot-0 | 52.6% (n=2,101) | 53.9% | 46.1% | 58.5% (n=2,021) | 50.6% |

Nothing qualitative changed. The network still reads the traffic block as hard as the goal
bearing, as hard in clear states as in conflict states, and gets no direction out of it. 1.95M's
58.5% "turns away from slot-0" in the counterfactual probe is the one number that moved (~7.6 SE
above 50%). It does not show up closed-loop: heading agreement with the opening turn is 49.5%,
and turning away from the observed bearing only opens the CPA 62.8% of the time anyway.

Value/speed relation (the first report's Q-quintile test):
- 1.95M: speed action by min-Q quintile (bottom → top) −0.07, −0.14, −0.02, +0.05, +0.32; vmin
  occupancy 26, 36, 34, 31, 18%.
- 1M: −0.23, −0.27, −0.20, +0.01, +0.31; vmin 36, 43, 41, 28, 13%.
- The slow-when-pessimistic gradient is weaker at 1.95M (Spearman Q vs CAS **0.14** vs 0.31 at 1M;
  2M 0.13; 1.15M 0.43), and 76.3% of states still have negative min-Q (1M 83.0%).

### Optimizer diagnostics (held-out seed-42 batch, the first report's exact 4,096 transitions)

| checkpoint | 1M | 1.05M | 1.1M | 1.15M | 1.2M | 1.3M | 1.4M | 1.5M | 1.6M | 1.65M | 1.7M | 1.75M | 1.8M | 1.85M | 1.9M | 1.95M | 2.0M |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| α | 0.076 | 0.083 | 0.103 | 0.092 | 0.097 | 0.103 | 0.105 | 0.135 | 0.130 | 0.185 | 0.125 | 0.517 | 0.282 | 0.223 | 0.082 | 0.070 | 0.071 |
| held-out \|TD\| | 10.04 | 10.43 | 10.67 | 10.57 | 10.81 | 10.68 | 10.06 | 12.36 | 12.25 | 13.87 | 10.18 | 36.24 | 24.84 | 25.63 | 6.35 | 6.55 | 7.80 |
| twin spread | 13.7 | 14.3 | 15.3 | 15.0 | 15.3 | 15.3 | 15.0 | 16.8 | 15.9 | 19.3 | 13.1 | 39.7 | 31.1 | 24.8 | 8.2 | 8.8 | 9.4 |
| mean Q | −48.7 | −49.4 | −56.3 | −57.3 | −60.0 | −58.5 | −55.3 | −70.4 | −58.9 | −93.7 | −78.9 | −175.3 | −306.1 | −129.9 | −59.8 | −50.4 | −52.2 |

The batch is from `ckpt_750000`'s rollouts and is in no checkpoint's buffer. Each checkpoint is
scored with its own critic, target critic, actor and α. The stochastic next action adds ±0.15
sampling noise to |TD|: the weight-identical 1M and 1000001 score 10.04 and 9.90. On each
checkpoint's own seed-42 states, Q − discounted-return on goal episodes was −43.4 (1M), −53.4
(1.15M), −34.9 (1.95M) and −34.1 (2M). Correlation was 0.58, 0.59, 0.63 and 0.66. The
post-recovery critic is both less biased and better ranked. The saved replay buffer
(`model_replay_buffer.pkl`) holds only 1.9–2.0M transitions, so the collapse-era data that would
show the trigger is gone; it was not used.

## Recommendations

1. **Keep `sac_nav_arcs` `ckpt_400000` as the single-agent submission** (re-verified on the
   checked-in CSVs). Against 1.95M and 1.3M it wins goal by 3.0–8.4 pp, clean share by 23–24 pp,
   flight by 258–291 s and RA time by 29–45 s. It concedes 0.33–0.34 intrusion events and
   37–41 s of intrusion time. No joint checkpoint beats hold-course on intrusions, so the joint
   line's one advantage over arcs is not an advantage over doing nothing.
2. **If a joint checkpoint is carried forward (warm start, MA baseline), use
   `artifacts/sac_joint_cpa_2m/checkpoints/ckpt_1950000_steps.zip`.** It is the only checkpoint of
   either run at or better than 1M on all eight scored metrics with a significant goal gain
   (+5.9 pp), the shortest flights (1416 s) and half the timeouts. It also has the best-calibrated
   critic: held-out |TD| 6.5 vs 10.0, which matters if it is fine-tuned. Pick `ckpt_1300000`
   instead if RA time is weighted above goal (42.2 vs 58.6 s, −5.4 pp goal). Do not use
   `best_model.zip` (1.15M) or `model.zip` (2M).
3. **Do not train this configuration further.** There is no plateau left to reach. Goal-episode
   flight time has been flat since 1.0M, the deterministic flight gain was complete by 1.1–1.3M,
   and intrusions and turn direction never moved in 2M steps. Its one remaining source of change is
   critic instability. For any future joint run, cap at the point the first report suggested
   (~500k) plus at most ~300k, and **add a critic-health stop**: halt or roll back when the
   20-record rolling median of SB3's `critic_loss` exceeds 2× its post-convergence level, or α
   exceeds 1.5× (here 1.475M and 1.482M, 250k steps before the behaviour broke). Both are
   already in the stdout SB3 writes; this is a few lines in a callback (proposal, not
   implemented).
4. **The observation fix from the first report is still the next thing to do**: add the side of
   the predicted miss vector per slot. 2M steps and a full critic reset-by-divergence did not move
   turn agreement off 50% (46.0–53.1% across 41 checkpoints). The information is not learnable from
   these keys, as before (pooled 49.9%). Not re-verified here beyond the 99.2% rule accuracy at
   1.95M.
5. **Treat the critic as the fragile part of this reward** (proposals, none measured). The joint
   reward makes the critic ~5× noisier than the nav runs', and here it diverged once in 2M steps.
   Cheap mitigations to try one at a time: re-price the intrusion terms (first report item 4); a
   larger `buffer_size` than 100k (≈650 episodes); a lower critic learning rate after convergence.
6. **Checkpoint selection.** Rank on navigation only at 100–200 episodes. Seed-43 transfers goal
   (ρ=+0.77) and flight (+0.68) across checkpoints, but not intrusions (+0.21, p=0.39). A single
   gradient update moves seed-42 intrusions by 0.040 at p=0.02. Intrusion comparisons need ≥1000
   paired episodes and an effect well above that floor.

## Still open

- **What triggered the critic divergence.** Every measured signal points at the critic first: the
  loss tail from 1.4M, the outlier records from 1.69M, then α, then behaviour. Inputs stayed in
  range and entropy stayed on target. The replay buffer from 1.6–1.8M was never saved, so I could
  not score the transitions that produced the 5.37M-loss records or check whether a few
  large-penalty transitions dominated. n=1 run; I cannot say whether this configuration diverges
  reliably or this run was unlucky.
- **Why it recovered.** It was not a simple flush of collapse-era data. At 1.88–1.89M, critic-loss
  medians were back to 33–48 while the 100k FIFO buffer still held mostly 1.78–1.89M transitions.
  α fell from 0.27 to 0.07 over 1.8–1.9M. I could not separate the cause from the effect.
- **Whether the post-recovery RA shift is permanent.** All four post-recovery checkpoints
  (1.85–2.0M) sit above the pre-collapse mean RA time on seed 42 (61.8–101.6 s vs 51.1 s) and
  above every pre-collapse checkpoint on seed 43 (66.0–83.6 s vs ≤58.4 s). Without training past 2M I cannot say whether it decays.
- **Whether 1.95M is a stable optimum or a good draw.** Its neighbours are worse at n=1000 (2M:
  −3.7 pp goal, +100 s) and at n=200 (1.9M: 87.5% goal). The actor churns by |Δa_heading| ~0.45
  between consecutive checkpoints. The recommendation is for that specific file, whose official
  numbers are measured, not for "training to ~2M".
- **Why seed 43 flattered 1M.** The first report's open question resolves partly: its 97% was
  `ckpt_1000000`. One update later (`ckpt_1000001` = `model.zip`), seed 43 gives 94%, reproduced
  exactly by re-running `model.zip` (`repro_seed43_1M_weights.csv`). Part of the seed-42/43 gap was
  one-update chaos.

## Provenance

**Logs.** `logs/sac_joint_cpa/training.csv` (5,246 episodes) and
`logs/sac_joint_cpa_2m/training_from_1000000.csv` (6,331 episodes) were stitched on `timesteps`
(the second file's `episodes` restarts at 1) into `training_stitched_0_2M.csv`: 11,577 episodes,
matching `_episode_num`. SB3 stdout: `logs/sac_joint_cpa_train.out` and
`logs/sac_joint_cpa_2m_train.out` (1,311 + 1,583 loss records, every ~4 episodes). Also used:
`artifacts/sac_joint_cpa_2m/eval_log.csv` + `eval_<step>.log` (seed 43, 100 episodes per
checkpoint), and all 21 checkpoints, `model.zip` and `best_model.zip` (hyperparameters, α,
`system_info.txt`, sha256).

**New rollouts.** All deterministic, one env and one model per process, recorder copied
unchanged from the first report:
- 1000 seed-42 episodes each for `ckpt_1000001`, `ckpt_1100000`, `ckpt_1150000`, `ckpt_1300000`,
  `ckpt_1950000` and `ckpt_2000000`.
- The first 200 seed-42 episodes for every other 2M-run checkpoint.
- 200 episodes of `ckpt_1950000` again with full observations, which reproduce the 1000-episode
  run's first 200 exactly.
- Two seed-43 re-evals through `experiments.eval_checkpoint` (`model.zip` and `ckpt_1000001`,
  both 94% / 1476.52 s / 1.32).

The rollouts are deterministic: `full_1000001[:200]` equals the independent `sw_1000001` run on
200/200 episodes. The 1M, hold-course and arcs per-episode data are the first report's checked-in
CSVs, not re-run. The first report's 0–1M step traces (still in this machine's scratch directory)
fed the 0–1M turn-agreement curve. Per-decision traces were recorded for every rollout, and full
observations for the first 200 episodes of 1.15M, 1.75M, 1.8M, 1.95M and 2M (probe, Q-speed,
Q-vs-return).

**Caveats.** (1) The candidates for the 1000-episode runs were picked partly on the same first 200
seed-42 episodes they are reported on; the 800-episode hold-out is reported alongside and confirms
every claimed gain. (2) The training-time seed-43 eval is 100 episodes and moves 3 pp of goal from
one gradient update. Its RA-time shift (46 → 76 s) is significant across checkpoints (p=0.0007)
but each value is noisy. (3) Turn agreement, encounter and intrusion-anatomy numbers use the first
report's reconstructed geometry, with the same caveats (10 s finite-difference intruder velocity,
straight-line CPA). (4) The policy entropy backed out of `ent_coef_loss` is a per-batch estimate;
it shows entropy pinned near target, not its fine structure. (5) Held-out critic numbers use a
batch from the 750k policy; post-collapse policies are further from it, which if anything should
*raise* their |TD|, yet it fell to 6.4–7.8. (6) n=1 training seed. (7) The analysis scripts are in
`experiments/reports/data/sac_joint_cpa_2m/scripts/` (they read and write a scratch `runs/`
directory; edit `R` to reproduce). Per-episode CSVs, sweep files and JSON summaries sit next to
them. Like every other run's data directory, `experiments/reports/data/` is gitignored, so those
files exist on this machine only.
