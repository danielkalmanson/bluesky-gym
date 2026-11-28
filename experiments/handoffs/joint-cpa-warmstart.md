# Handoff — option 2: warm-start `sac_joint_cpa` from the heading policy

**For:** the user, 2026-11-11. **Written:** 2026-11-10 (night), while `sac_joint_cpa_2m`
was training (untouched). **Status:** init built and verified, full run **not launched**,
nothing committed.

**Bottom line.** The warm start works as specified. At step 0 the joint policy *is* the
submission: the heading matches `sac_nav_arcs` `ckpt_400000` to **4.8e-7** on 5,000 real
`JointCpaEnv` states, and the speed output is exactly **0**. It is cheap to run (one
command, ~10 min) and the full pipeline (resume, checkpoint, `eval_checkpoint`) works on it.
**But a 10k-step probe already shows that it does not keep navigation under this reward.**
Resumed for 10k steps and scored on 50 paired episodes, the init's **98% goal / 82% clean /
1138 s** fell to **88% / 68% / 1667 s**. Speed went bang-bang (**32.5%** of decisions at
vmin, **17.2%** at vmax), which is comparable to where the from-scratch run ended after 1M steps
(30.2% / 24.2%). Zeroing the speed output brings back most of it (96% / 76% / 1358 s), so
the main driver is the speed actuator under the net-negative reward, and the heading head
also degrades somewhat. The warm start removes the "nav learned slowly" explanation of the
`sac_joint_cpa` regression. It cannot touch the two the report ranks above it: the reward
pressure on speed, and the turn-direction aliasing in the observation. My recommendation
is at the end. In short, launch this only as a 100k attribution run, and not as a
candidate for the submission.

---

## What was built

| file | what |
|---|---|
| `experiments/warmstart_joint_cpa.py` (new) | conversion → open-loop check → frozen-actor collection → critic-only warmup → save. `python -m experiments.warmstart_joint_cpa` builds the init. `convert()` is generic over any Dict obs that is a superset of the arcs keys. |
| `experiments/verify_joint_cpa_warmstart.py` (new) | closed-loop A/B: `run --side arcs|joint [--no-spd]` per process, then `compare`. `--no-spd` suppresses the joint env's SPD command inside the verification process only. |
| `experiments/configs/sac_joint_cpa_warm.py` (new) | the run config: `sac_joint_cpa`'s env kwargs, reward and SAC hyperparameters spelled out; 500k steps, eval every 50k on seed 43. |
| `experiments/configs/__init__.py` (edited) | registers `sac_joint_cpa_warm` (the file was already modified-uncommitted to register `sac_joint_cpa`). |
| `artifacts/sac_joint_cpa_warm_init/` (gitignored) | `model.zip`, `model_replay_buffer.pkl` (100k transitions, 203 MB), `warmstart.json` (every number below plus the args). |

Nothing under `core/`, `bluesky_gym/` or `experiments/trainers/` was changed, and no MDP
file or existing config was touched. The throwaway runs (`ws_probe_k0`, `ws_probe_k4000`,
`ws_probe_k20000`, `ws_smoke`) and their `artifacts/` and `logs/` directories were deleted.

## Initialisation decisions

| decision | choice | why |
|---|---|---|
| model skeleton | `get_trainer("sac_joint_cpa_warm").create_model(env)`, i.e. exactly what `train.py` builds | `check_hparams` asserts lr 3e-4, buffer 100k, batch 256, γ 0.99, τ 0.005, learning_starts 100, train_freq 1, gradient_steps 1, `ent_coef="auto"`, `policy_kwargs`, and every hidden layer shape ([256, 256] actor and twin critics) are equal to the arcs zip's. The script also asserts that the env and algo kwargs equal `sac_joint_cpa`'s. |
| input columns | copied **by key**, using offsets read from `CombinedExtractor`'s own iteration order | the new keys sort into the middle: `intruder_*` occupy columns 3–42 of 126, between `inside_sector` and `obstacle_angular_width`, so a positional copy would shift 14 of 17 blocks. The four `intruder_*` blocks start at **zero**, so traffic has no effect until trained. |
| actor `mu` | heading row and bias copied, speed row and bias **0** | deterministic speed = tanh(0) = 0 exactly (verified on every state) |
| actor speed `log_std` | weights 0, bias **ln 0.5** (σ = 0.5 pre-tanh, state-independent) | from a sweep of the frozen stochastic actor on 60 paired episodes (seed 5000), below. σ = 0.5 is the largest value with no measurable nav cost. It gives a median **101 kt** of CAS per episode (p5–p95 163–317 kt), so the critic sees most of the 130–317 kt envelope, and it spends only 7% of decisions at the clipped edges. It is ~2× arcs' median heading std (0.24 pre-tanh; heading entropy −0.45 nats). σ = 1.0 starts to cost goal and timeouts and spends 10% at the edges. σ ≤ 0.25 explores about half that range or less. |
| critics (`qf0`, `qf1`, and both targets) | features by key, heading-action column copied, speed-action column **0**; targets from arcs' targets | Q at speed 0 equals arcs' Q exactly (max diff **0.0** on 5,000 states) |
| `log_ent_coef` | **carried over** (α = 0.0292) | resetting to SB3's initial α = 1.0 would be 34× arcs' temperature, which is large against rewards of O(1) per step and would inflate the heading std it inherited. Auto-tuning moves log α by ~lr = 3e-4 per update, so the from-scratch equilibrium (0.076, Δlog α = 0.96) is reachable within ~3k updates if the critic wants it. |
| `target_entropy` | **−2** (SB3 "auto" = −dim A) | identical to `sac_joint_cpa`, so the single-variable claim holds. At init the 2-D policy's entropy is **+0.14** nats, 2.1 nats above target, and with the heading at its −0.45 the speed equilibrium at −2 is σ ≈ 0.05, so exploration is a transient. **Measured: α rises, not falls.** It went 0.029 → 0.049 by 2.4k steps (smoke) and to 0.034 / 0.051 at 10k (K = 4k / 20k probes). The speed mean saturates toward the envelope within ~2k steps, tanh saturation collapses the squashed entropy below target, and α climbs to compensate: the bang-bang signature. |
| optimizers | actor and entropy Adam **fresh**; critic Adam carries the 4k warmup's moments | a fresh critic optimizer would throw away the warmup's step-size statistics. The actor's and α's optimizers never stepped. |
| `num_timesteps` | **0** (also `_n_updates`, `_episode_num`; `_last_obs` cleared) | checkpoint names read as warm-run steps (`ckpt_50000_steps` = 50k steps after init). Side effect: `learning_starts=100` makes the first 100 steps (~1 episode) uniform-random actions, 0.1% of the buffer. |
| warmup data | **100k** transitions = one full buffer, frozen stochastic actor, seed 1000 (770 episodes); held-out 6k, seed 2000 | at the measured 194 steps/s this is 8.6 min. One full buffer means the first actor updates sample 100k transitions of the init's own behaviour, not a near-empty buffer, which is the failure `BaseTrainer.load_replay_buffer` warns about. It is also 770 scenarios: the report's critic overfit its buffer (in-buffer \|TD\| 3.6 vs held-out 10.0), so breadth matters. |
| warmup length | **4,000** critic-only updates | sits in the 2–4k band where the held-out level bias crosses zero, and is the length the 10k-step probe tested. Longer is measurably worse; see the next section. |

Speed-σ sweep (frozen converted actor, stochastic, 60 paired episodes, seed 5000):

| speed σ | goal | clean | flight | intr. events | CAS p5 / p50 / p95 (kt) | at vmin / vmax | CAS range per episode (median) | 2-D entropy |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| ~0 (arcs, stochastic heading) | 95.0% | 83.3% | 1133 s | 1.78 | 291 / 292 / 292 | 0 / 0 | 0.1 kt | — |
| 0.1 | 96.7% | 81.7% | 1174 s | 1.85 | 254 / 289 / 313 | 0 / 3.3% | 27 kt | −1.31 |
| 0.25 | 95.0% | 83.3% | 1166 s | 1.90 | 194 / 285 / 316 | 0.2 / 5.9% | 54 kt | −0.48 |
| **0.5** | **96.7%** | **86.7%** | 1226 s | 1.87 | 163 / 268 / 317 | 0.8 / 6.2% | **101 kt** | +0.14 |
| 1.0 | 93.1% | 86.2% | 1288 s | 1.74 | 139 / 248 / 317 | 3.3 / 7.0% | 147 kt | +0.23 |

## Verification

**Open-loop equivalence.** The deterministic heading over 5,000 states from a deterministic
`JointCpaEnv` rollout (seed 3000, 41 episodes) has max |Δ| = **4.77e-7** and mean 4.8e-8
against arcs on the 17-key sub-observation (float32 summation order). The speed action is
**exactly 0.0 on all 5,000**. Twin-Q at (arcs action, speed 0) equals arcs' Q to **0.0**
(before the warmup). The saved `model.zip` was reloaded and re-checked: same 4.77e-7, speed
exactly 0, `num_timesteps` 0, α 0.0292, `target_entropy` −2.0.

**Closed-loop, 20 seed-42 episodes, deterministic** (`verify_joint_cpa_warmstart.py`):

| | arcs (`NavArcsEnv`) | joint init (SPD issued) | joint init, SPD suppressed |
|---|---:|---:|---:|
| goal / clean | 90% / 80% | 90% / 80% | 90% / 80% |
| intrusion events / time | 1.75 / 108.25 s | 1.75 / 108.05 s | 1.75 / 108.25 s |
| flight time | 1286.65 s | 1313.20 s | 1286.65 s |
| episodes with all 8 scored metrics identical to arcs | — | **10 / 20** | **20 / 20** |
| per-episode max position difference, median / max | — | 34 m / 7.3 km | **4.5 mm / 0.11 m** |
| CAS drift over an episode | 0.000 kt | −0.12 kt mean (−0.06 to −0.28) | 0.000 kt |

So **issuing `SPD <current CAS>` is not behaviourally identical to issuing nothing.** The
cause is a unit constant. `core/actions.py` converts with `MpS2Kt = 1.94384`, but BlueSky
parses knots with `kts = 0.514444` (1/kts = 1.9438462), and the product is **0.9999968**.
Every "hold speed" command therefore lowers the selected CAS by 3.2e-6 relative, which is
**0.00093 kt per decision** (−0.28 kt over 300 decisions, matching the measured maximum to
4 digits). That moves positions by ~5–8 m by decision 50. On 16/20 episodes it stays
sub-100 m and harmless. On **4/20** the trajectory goes chaotic: max position difference
298 m, 432 m, 1.7 km and 7.3 km, and episode 7 takes +528 s, which accounts for the whole
flight-time difference. Goal, clean and intrusion events agree on **all 20**. Intrusion
time differs by ≤2 s and sector time by ≤4 s, on single episodes. With the SPD suppressed
the systems are identical, so nothing else in `JointCpaEnv` (obs code, reward,
`_get_action` order) perturbs the simulation. It is also the mechanism behind the report's
"flight time differs by ≤1 s on 137 episodes" for hold-course under `JointCpaEnv`. It is
physically negligible, but it means a joint policy can never reproduce an arcs trajectory
bit-for-bit. `core/` is off-limits here, so it is only flagged.

**Critic warmup** (held-out: 6,000 transitions from 38 separate seed-2000 episodes,
frozen stochastic actor; "MC" = the soft Monte-Carlo return on the 5,046 states of
episodes that ended at the goal):

| critic | held-out \|TD\| | twin spread | mean Q | Q − MC | corr(Q, MC) |
|---|---:|---:|---:|---:|---:|
| inherited from arcs (update 0) | 3.21 | 3.37 | +13.0 | **+14.4** | 0.29 |
| after 2k | 2.83 | 2.97 | −0.8 | +1.1 | 0.38 |
| **after 4k critic updates (shipped)** | **3.23** | **3.61** | **−11.1** | **−9.0** | **0.41** |
| after 20k | 6.38 | 8.46 | −60.4 | −56.2 | 0.55 |
| after 50k | 10.08 | 14.01 | −92.0 | −84.1 | 0.52 |
| after 100k | 13.64 | 19.56 | −105.9 | −95.8 | 0.50 |
| *ref.* `sac_joint_cpa` `ckpt_1000000`, its own policy, same measure | 10.74 | 14.34 | −67.9 | −44.4 | 0.60 |
| *ref.* `sac_nav_arcs` `ckpt_400000`, nav reward, its own policy | 1.83 | 2.39 | +17.1 | −5.1 | 0.74 |

I first ran the warmup for 100k updates, which is SAC's own replay ratio on a 100k buffer.
That run is **unusable**: Q falls without limit and ends 96 below the Monte-Carlo return,
with twin spread and \|TD\| above the from-scratch critic's. The mechanism is clipped
double-Q, and I checked it directly. On the same buffer and 20k updates, a mean-of-twins
target (`--target-mode mean`, diagnostic only) holds the level at **+6.5**, while the min
target is at **−45.8** on the same held-out set. In normal SAC the actor maximising Q pulls
the other way. With the actor frozen, nothing does. Even with it, the from-scratch joint
critic sits 44 below MC, so a strong low bias is intrinsic to SAC on this reward. Twin
spread and \|TD\| grow under *both* targets (to 7.6 / 6.3 at 20k for the mean target), so
held-out \|TD\| cannot pick the warmup length: it stays at 2.8–3.2 through 4k and only
climbs after that. The criterion used is the level. Q − MC crosses zero in the **2–4k**
band: at 2.2k on this held-out set, and at 3.7k on a second, independently sampled one
from the diagnostic runs, whose update-0 bias was +23.3 rather than +14.4. MC levels from
38 episodes are that noisy. By then the critic has absorbed the one-step intrusion
penalties (corr 0.29 → 0.41) and the min-bias has not yet compounded. I ship **4k**
because it is the length the probes below tested. Its −9.0 is small next to the
+14 → −96 range. The probes are consistent with that choice but cannot separate the
lengths sharply.

**Early-training probes.** These are 10k resumed steps through the real `train.py`, then
deterministic scoring on 50 seed-7000 episodes, paired. Seed 7000 keeps clear of the
seed-42 reporting set and the seed-43 selection set. Each probe ran from its own init with
K critic-warmup updates. Every probe was scored through `experiments/eval_checkpoint.py`,
so the eval subprocess loads converted models.

| | goal | clean | flight | intr. events | RA time | CAS median | at vmin / vmax | **speed zeroed:** goal / clean / flight / RA time |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| init (step 0, = arcs) | 98% | 82% | 1138 s | 1.72 | 22.6 s | 291.5 kt | 0 / 0 | — |
| K = 0, +10k steps | 82% | 66% | 1667 s | 1.80 | 19.2 s | 256 kt | 30.1 / 33.7% | 88% / 62% / 1568 s / 38.4 s |
| **K = 4k, +10k steps** | 88% | 68% | 1667 s | 1.26 | 21.3 s | 199 kt | 32.5 / 17.2% | **96% / 76% / 1358 s / 22.9 s** |
| K = 20k, +10k steps | 94% | 66% | 1497 s | 1.38 | 57.1 s | 227 kt | 14.6 / 12.9% | 98% / 66% / 1245 s / 40.6 s |

All three lose nav within 10k steps. The clean share falls by 14–16 pp, which is more than
2 standard errors at n=50 (SE ≈ 6 pp), and flight time rises by 360–530 s. Speed is already
bang-bang at the envelope edges. Zeroing the speed output gives the heading head back most
of the loss for K = 4k, and the least of it for K = 0, which also has the worst clean
share with speed zeroed. Open-loop heading "drift" from the init (mean |Δa| 0.58–0.61) is
**not** a damage signal: arcs' own `ckpt_300000`/`500000`/`600000` differ from its
`ckpt_400000` by 0.53–0.57 at statistically tied nav. Watch the closed-loop metrics, not
the weights. α after 10k steps: 0.0267 (K=0), 0.0335 (K=4k), 0.0509 (K=20k). Each probe is a single seed at n=50, and the differences *between* K values (goal
82 / 88 / 94%, clean 66 / 68 / 66%) are within ~2 SE of each other. The ranking is weak
evidence, and the common collapse is strong evidence.

**Pipeline smoke test** (on the shipped artifact, using the exact launch form).
`python -m experiments.train --config sac_joint_cpa_warm --name ws_smoke --resume
artifacts/sac_joint_cpa_warm_init --timesteps 3000` printed "Resuming
…/sac_joint_cpa_warm_init/model at 0 steps (100,000 buffered transitions)". It ran
updates from step 100 (critic loss 6.4, α 0.049 at the last log) and wrote `config.json`,
`logs/ws_smoke/training_from_0.csv`, `model.zip` (`num_timesteps` **3000**, so checkpoint
names count warm-run steps) and the buffer. Then `python -m experiments.eval_checkpoint
--config sac_joint_cpa_warm --model artifacts/ws_smoke/model.zip --episodes 20 --seed 43`
loaded it and scored 100% goal / 85% clean / 906 s / 1.10 intrusion events. That is a
smoke number, not a result. The `SubprocessEvalCallback` launch itself did not fire
(eval_freq 50k > 3k), but it runs this same module with `--config <source_key>`, and
`source_key` stays `sac_joint_cpa_warm` under `--name`. The three 10k-step probes
exercised the same path, including `ckpt_10000_steps.zip`. All four throwaway runs'
`artifacts/` and `logs/` directories were deleted.

## Commands

```bash
# 1. build the init (~10 min: 5k-state check, 100k collection at ~195 steps/s, 4k critic updates)
python -m experiments.warmstart_joint_cpa                       # -> artifacts/sac_joint_cpa_warm_init/
# 2. closed-loop A/B (optional, ~1 min each; one env per process)
python -m experiments.verify_joint_cpa_warmstart run --side arcs  --out /tmp/arcs.npz
python -m experiments.verify_joint_cpa_warmstart run --side joint --out /tmp/joint.npz
python -m experiments.verify_joint_cpa_warmstart compare /tmp/arcs.npz /tmp/joint.npz
# 3. the run: pass the DIRECTORY (see note)
nohup python -m experiments.train --config sac_joint_cpa_warm \
    --resume artifacts/sac_joint_cpa_warm_init --timesteps 500000 \
    > logs/sac_joint_cpa_warm_train.out 2>&1 < /dev/null &
```

`--resume artifacts/sac_joint_cpa_warm_init/model` (the form in the task brief) is
**rejected**: `train.py` checks `os.path.exists` on the literal path ("Nothing to
resume: …/model does not exist"). `…/model.zip` would load, but without its replay
buffer, because the buffer is looked up as `<path>_replay_buffer.pkl`. The directory form
resolves to `…/model` and finds both. The fix in `train.py` would be one line (also accept
`path + ".zip"`), but `train.py` was out of scope. Expect ~65–110 steps/s while another run
shares the machine. That means about 1.3–2 h for 500k steps, plus ~1 min per eval
subprocess. Logs go to `logs/sac_joint_cpa_warm/training_from_0.csv`.

## How the `sac_joint_cpa` report bears on this

- **Nav regression (88.3% / 55.4% vs 97.2% / 86.3%).** The report lists three confounded
  causes: speed freedom, traffic inputs diluting the obstacle features, and a net-negative
  reward. A warm start isolates a fourth, "nav is just learned slowly from scratch", and
  the probe already speaks to it. Starting *at* 98% / 82%, 10k steps of this reward take
  it to 88% / 68%. The pressure exists at the plateau, not only on the way to it. So the
  regression is not mainly a learning-speed problem, and initialisation will not fix it.
  The one cause a warm start does test cleanly is input dilution. The traffic columns start
  at zero, so whatever nav loss appears with speed zeroed is heading-side drift under the
  new critic and inputs.
- **Speed collapse (30% at vmin, 24% at vmax).** It reproduces within 10k steps from a
  hold-speed init. The incentive is in the reward and action, as the report suspected. The
  report's Q-quintile evidence (speed falls in low-Q states) and its discounting argument
  both still apply. The warm start does not change either.
- **Turn direction at chance (49.9%).** This is an **observation** gap. CPA, TCPA and the
  current bearing are mirror-symmetric in which side the intruder will pass. The miss-vector
  side gives the opening turn in 99.1% of conflict states, and no observed quantity gives
  more than 55–61%. A warm start adds weights, not information. The traffic columns start
  at zero and will learn the same non-directional "context" use the from-scratch policy
  learned. **Expect no directional avoidance from this run, at any length.**
- **Intrusions never moved and never beat hold-course (1.251 vs 1.127).** The init starts
  at arcs' **1.593**, i.e. worse, because it inherits arcs' detours into head-on traffic
  (0.898 head-on per episode vs hold's 0.471). Of the from-scratch run's intrusion gain
  over arcs, 68% survived blinding the traffic keys and came from a different path. Any gain
  here will most likely come the same way, at the cost of the very nav the warm start
  preserves. The K=4k probe already shows that trade: 1.26 events against the init's 1.72
  on its 50 episodes, alongside the nav loss. My expectation is ~1.2–1.3 events at best,
  still not better than hold-course.
- **Critic 5× noisier than the nav runs.** The warmup fixes the *initial* level
  (+14 → −9), not the intrinsic noise. Measured on the same yardstick, the from-scratch
  critic is at \|TD\| 10.7 / spread 14.3, and this run's critic will head there.
- **Budget (rec. 6: cap at 500k).** Kept as the ceiling. A warm start can only help early,
  so the decisive evidence is in the first 50–100k.

## Risks — what to watch in the first 50–100k steps

1. **Nav against the init, not just against arcs.** Seed-43 eval at 50k (`eval_log.csv`).
   Arcs on seed 43 scores 95% goal / 87% clean / 1.45 events (100 episodes, from the
   report). If 50k sits near the probe's 88% / 68%, the warm start has bought nothing
   durable. In that case stop at 100k and take the attribution result.
2. **Speed at the envelope edges.** `eval_checkpoint` does not log CAS.
   `python -m experiments.verify_joint_cpa_warmstart run --side joint --model
   artifacts/sac_joint_cpa_warm/checkpoints/ckpt_50000_steps.zip --episodes 20 --seed 7000
   --out /tmp/c50.npz` records CAS per decision (trace column 5). The probe says >30% at
   vmin is likely immediately. Flight time in `eval_log.csv` is the cheap proxy: arcs
   1158 s and from-scratch 1552 s on seed 42, and the probe 1667 s on seed 7000.
3. **Timeouts.** These are vmin loiters in the from-scratch run. 12% in the K=4k probe on
   seed 7000, against ≤2% for the init (98% goal).
4. **Intrusions vs hold-course.** 100-episode evals cannot rank on intrusions (the report's
   rec. 5: chunk-to-chunk range 1.10–1.46). Do not stop or continue on intrusion numbers
   before a ≥500-episode paired seed-42 run.
5. **`best_model.zip`** is chosen by clean-goal rate only, as before. Ignore it.
6. **Entropy.** α rises to ~0.05 within the first few thousand steps, as the speed
   output saturates (measured). The from-scratch run settled at 0.065–0.09. A climb
   past ~0.1 means the critic is re-randomising, as in the report's 550–700k episode.

## Recommendation

Option 2 as specified changes initialisation only, and the probe says the binding
constraints sit elsewhere. **I would not spend the 2 h on the full 500k run as a
submission candidate.** If you run it, run it as a **100k attribution run** (`--timesteps
100000`). It answers one question cleanly: does nav decay from a nav-optimal start under
this reward, at full scale and not just at n=50 on one seed? The answer tells you whether
the reward or the speed action must change before any joint run is worth its compute.

Higher-value next steps, in the report's order. None of them is implemented here.

1. **Add the miss-vector side to the observation** (report rec. 2). It is the only lever
   on turn direction, and the measured information gap is large (99.1% vs 55–61%). Run the
   report's scripted pre-check first: arcs heading plus a 20° turn away from the miss side
   when CPA < 5 NM and TCPA < 120 s, over 1000 seed-42 episodes. **The warm start carries
   over:** `convert()` maps by key and zero-fills any new key, so a `JointCpaEnv` variant
   with an `intruder_miss_side` key warm-starts from arcs the same way. Only the
   `TARGET_CONFIG` / `REFERENCE_CONFIG` constants in `main()` need pointing at the new
   config.
2. **Pin or band speed while doing so** (report rec. 3). Heading-only first, or ±25 kt
   around cruise. The probe shows the speed actuator does the damage within 10k steps.
3. **Re-price the intrusion reward** (report rec. 4), e.g. `w_intrusion_time` −0.5 → ~−0.1,
   or a larger `w_reach`, so a goal with one typical intrusion stays positive. Replay the
   per-episode CSVs through the candidate weights first.
4. A warm start that is meant to *preserve* nav needs a trainer change: behaviour-cloning
   or a KL anchor to the arcs actor, or a lower actor lr for the first ~50k steps. Out of
   scope here (`experiments/trainers/*` untouched), noted for completeness.

## Provenance

Scratch outputs (outside the repo, not kept): the speed-σ sweep, 20-episode traces per
side, the 100k-update warmup log and json, min/mean diagnostics, probe evals and their
speed-zeroed variants, and the arcs drift baseline. The shipped init's own numbers are in
`artifacts/sac_joint_cpa_warm_init/warmstart.json`. Seeds: 42 (closed-loop A/B only, no
selection), 1000 (warmup collection), 2000 (held-out), 3000 (open-loop states), 5000 (σ
sweep), 7000 (probes). 43 was used only for the 20-episode smoke eval, as the training callback would use it. Every rollout ran one env and one model per
process. SB3 2.9.0, torch 2.13.0, CPU, sharing the machine with `sac_joint_cpa_2m`.
