# MDP variants

One file per MDP idea, each a `CompetitionEnv`/`CompetitionZooEnv` subclass
overriding `_get_obs`, `_get_reward`, `_get_action`. Variants are never
overwritten — copy a template, give it a name, wire it into a config.

This file is also the lineage record for the competition nav work: six measured
runs. **Read "Already tried" before proposing a change** — four of the six
measured neutral-to-worse and the reasons are specific.

Other files here: `speed_avoid.py` (speed-only collision avoidance, traffic-only
obs, `sac_speed`), `multi_policy.py` (one rollout, two independent heads — nav +
speed — on the same aircraft, `concurrent_competition`), `joint_cpa.py` (one
policy owning heading + speed: `nav_arcs` obs + per-intruder CPA/TCPA/bearing, intrusion
reward, `sac_joint_cpa`; `JointCpaMissEnv` adds the signed miss side at CPA,
`sac_joint_cpa_miss`; `JointCpaShapedEnv` adds potential-based CPA shaping,
`sac_joint_cpa_band25_tanh_shape[_scratch]`), `joint_cpa_rev.py`
(`JointCpaReversalEnv`: heading-reversal penalty + `prev_heading_action` obs,
`sac_joint_cpa_band25_tanh_rev`), `basic_mdp_single.py`
and `template_*.py` (starting points).

## Current best

**Submit `artifacts/sac_nav_arcs/checkpoints/ckpt_400000_steps.zip`.** On the
official seed-42 first-1000: **97.2% goal, 86.3% clean, 1158 s, 0.142 RA events,
13.22 s RA time**. It beats the previous best (`sac_nav_dh20` `ckpt_700000`) on
every scored metric at once, paired on the same scenarios — clean-goal share
+9.3 pp (142 episodes gained, 49 lost, p=1.1e-11), goal rate +2.3 pp, RA time
−10.99 s, flight time −66 s. Note 300k/400k/500k are a statistically tied
plateau (pairwise p=0.11–0.56), so 400k is the point-estimate leader, not a
significant winner; **`ckpt_500000` is the pick if path efficiency outranks
safety** (best blocked-line excess and flight time). `sac_nav_arcs_buf`
challenged this pick on a single variable and lost on clean share (82.3% vs
86.3%, p=0.014), so the choice stands.

Previously best, now superseded: `sac_nav_dh20` `ckpt_700000` (94.9 / 77.0).
`sac_nav_clearpath` measured worse than dh20 on clean-goal share (74.4% vs
77.0%), restricted-area time (26.43 s vs 24.20 s) and sector time (21.51 s vs
6.49 s), and its own report recommends against submitting it.

## Lineage

Headline figures are the shipped checkpoint on the official protocol (seed 42,
first 1000 episodes, `deterministic=True`). Reward weights live in the matching
`experiments/configs/<name>.py`; each run's report is `experiments/reports/<name>.md`.

| config (run) | MDP file / class | changed vs predecessor | goal % | flight s | RA time s | clean % |
|---|---|---|---:|---:|---:|---:|
| `sac_nav` (`sac_nav`) | `nav_heading.NavHeadingEnv`, disc obstacle obs | baseline: heading-only, 12 obs keys, `d_heading=45`, `w_reach=10`, `clearance_band_km=15` | — | — | — | — |
| `sac_nav` (`--name sac_nav_polyobs`) | `nav_heading.NavHeadingEnv` + `PolygonObstacleObservation` | obstacle disc → polygon signed distance; `clearance_band_km` 15 → 5, measured from the polygon edge | 90.2 | 1309 | 19.94 | 77.3 |
| `sac_nav_dh20` | same | `d_heading` 45 → 20; `w_reach` 10 → 50 | **94.9** | **1224** | **24.20** | **77.0** |
| `sac_nav_clearpath` | same + `path_to_goal_clear` (13 keys) | `w_clearance` −0.2 → −1.0 with `clearance_exponent` 2.0; `w_path_blocked` −0.15 | 94.2 | 1224 | 26.43 | 74.4 |
| **`sac_nav_arcs`** | `nav_arcs.NavArcsEnv`, `ArcObstacleObservation` (17 keys) | obstacles as angular intervals: 2 tangent bearings + subtended width per obstacle. Reward/action byte-for-byte `sac_nav_dh20` | **97.2** | **1158** | **13.22** | **86.3** |
| `sac_nav_arcs_buf` | `nav_arcs.NavArcsEnv`, `tangent_buffer_km=5.0` | tangent bearings dilated by the clearance band so the reported tangent is flyable. Otherwise byte-for-byte `sac_nav_arcs`; 500k steps, eval every 50k | 96.3 | 1162 | 17.55 | 82.3 |
| _hold-course (zero action)_ | — | reference, not a policy | 100.0 | 852 | 129.91 | 43.7 |

Shipped checkpoints: polyobs `ckpt_800000`, dh20 `ckpt_700000`, clearpath
`ckpt_500000`, arcs `ckpt_400000`. `sac_nav_arcs_buf` is **not** shipped; its
own best was `ckpt_500000`, the first time in six runs the final checkpoint was
selected on the seed-43 eval — and on seed 42 at n=1000 it is a tie with 350k
and 400k, not a winner. The first `sac_nav` run has **no seed-42 figures** — the polygon
observation changed the observation space, so its checkpoints cannot be loaded
and only its training logs survive (86.4% goal, 57.7% clean, 28.6%
goal-via-violation over 7,004 episodes; ship pick was `ckpt_460000`). The
cross-run clean-goal chain quoted elsewhere (76.7% → 77.0% → 74.4%) uses
polyobs's `model.zip`, not its shipped `ckpt_800000` (77.3%). Note that
`configs/sac_nav.py` as it stands reproduces **polyobs**, not row 1 — reproducing
the original disc run means reverting both the observation and the 15 km band.

## Already tried — don't repeat

**Worked — keep.**

- **Polygon signed distance instead of a disc.** The core `ObstacleObservation`
  encodes each restricted area as centroid + enclosing radius: over 1,500
  generated obstacles the disc averages 3,060 NM² against a 659 NM² polygon, so
  77% of what the policy saw as "obstacle" was legal airspace — identical
  observations, different legality. Goal-via-violation **28.6% → 9.7%**, median
  return −6.13 → +14.64. The one unambiguous win in the whole lineage.
- **`w_reach` 10 → 50.** Total timeouts **13.6% → 5.1%**, wandering-timeout class
  7.8% → 2.6%, goal rate to **94.9%**, flight time −134 s. The reward still ranks
  a clean timeout (−2.2) above a violating goal (−15.2), so it did not buy
  corner-cutting.
- **`clearance_band_km=5.0` measured from the polygon edge.** Re-measured
  independently in three runs at 25.1% sector coverage, −0.14/−0.18/−0.32 reward
  per clean episode against progress's +6.4. A local gradient, not drag.

- **Obstacles as arcs instead of points** (`nav_arcs.py`). The one change since
  the polygon encoding that moved the scored metrics. Each obstacle carries its
  two tangent bearings and subtended width, so extent is representable and a gap
  between obstacles becomes a union over blocked arcs. Clean-goal share
  **77.0% → 86.3%**, goal rate 94.9% → 97.2%, RA time 24.20 → 13.22 s, all
  paired on the same seed-42 scenarios. Verified causal rather than incidental:
  the improvement appears **only** on blocked-line scenarios (excess over the
  geometric floor −4.19 pp median) and is **zero** on clear-line ones (+0.01 pp),
  and collapsing the arcs back to dh20's information content moves the action
  more than a 10° goal-bearing rotation does.

**The arc encoding fails at both ends of its range — the standing open problem.**

`nav_arcs` reports each obstacle's subtended interval, which stops indicating a
usable direction when it is very wide (the obstacle wraps the view and both
tangents point backwards) or degenerate (width 0, the agent inside a hull
concavity). Restricted-area entries concentrate in exactly those states: of
`ckpt_400000`'s 142 entries on 1000 seed-42 episodes, **45.1% occur with the
nearest arc wider than 150°** against a **5.42%** population base rate — an
**8.3× enrichment** — and the width distribution at entry is bimodal (median
142.5°, p10 **0.0°**), so 64.8% sit above 90° and the rest cluster at the
degenerate end. Three previously separate findings reduce to this one mechanism:
the 6.8 pp of RA-only violating goals, the 1.1 pp of obstacle-trapped timeouts
(34.8% of their steps exceed 150°), and `sac_nav_arcs_buf`'s 4.0 pp regression
(buffering tripled the >150° share). **The fix is a representation that stays
well-defined there** — the merged free-arc union (the complement of the union of
blocked arcs) gives a direction regardless of how wide or degenerate the blocked
intervals are, and it is the one candidate that is genuinely uncomputable from
the current 86 floats, needing interval union and sorting across slots.

One loose end worth chasing before building it: in `entries_ckpt400000.csv` the
observed margin at entry (median **1.089 km**) exceeds the true nearest-polygon
margin (median **0.224 km**). If the policy's own clearance channel
systematically overstates clearance by ~0.9 km at the moment of entry that is a
cheap fix with real upside, but the two columns' definitions have not been
reconciled and the gap may be an artefact of which obstacle each refers to.

**Measured neutral-to-worse — do not re-run.**

> Provenance note: most figures below are citable to a report in
> `experiments/reports/`. Three are not, because they come from analysis done
> after the last report was written: the 40.9% polygon-edge band coverage, the
> `gamma` crossover at 138 decision steps, and the ray-fan gap statistics. All
> three are reproducible from `core/scenario.py` geometry in seconds and were
> re-verified when this file was written; the gamma entry carries its own
> derivation so it can be checked by hand.

- **`CLEARANCE_BAND_KM=15`.** The "71% of the sector" that condemned it was
  measured from the *enclosing disc*, outside a mean 29.5 NM radius; from the
  polygon edge 15 km covers only **40.9%**. The 15 km number was never
  re-measured against the polygon encoding, so "15 km is drag" is not a result
  about 15 km. 5 km is what is measured and shipped.
- **`d_heading` 45 → 20 to cure heading chatter.** Chatter fell as designed —
  sign flips per consecutive decision **0.712 → 0.405**, |Δheading| 12.34° →
  4.75°/step — and the clean-goal detour **did not move: 16.9% → 16.8%**. The
  hypothesis was dead on arrival by arithmetic: a 12.34°/step perpendicular
  wiggle costs `1/cos(12.34°) − 1` ≈ **2.4 pp** of path, against a 16.8% detour.
  The detour is deliberate obstacle routing, not oscillation. Cost: escape
  latency rose to **~83 s per incursion** (from 59–71 s), so `d_heading=20` is
  kept for continuity, not because it paid.
- **Quadratic clearance ramp (`clearance_exponent=2`, `w_clearance=−1.0`).**
  Intended as a reshape — cheaper beyond 4 km, steeper at the edge. Replayed on
  bit-identical hold-course trajectories it is a **4.62× strengthening** of the
  linear profile with Spearman **0.9995** between the two: a rescaling. The
  policy duly avoided *more* (clean flights 38–45% further from obstacles) and
  goal-via-violation rose **17.9% → 19.8%** with the entry margin untouched
  (0.41 km vs 0.38 km, 100% of entries inside 1.5 km). Validate any clearance
  reshape by replaying a checked-in 1000-episode trajectory set through the
  candidate profile — two minutes from the CSVs — before a 3-hour run.
- **Binary `path_to_goal_clear` observation + `w_path_blocked=−0.15`.** The
  policy reads the bit harder than the goal bearing (|Δa| **0.607** from flipping
  one bit vs **0.192** from a 10° goal-bearing rotation) but the bit carries no
  direction, so it became two control modes keyed on one bit: sign flips on **39%**
  of states, mean signed effect ≈0. Blocked-line excess over the geometric floor
  got **worse** (+25.40 → +28.14 pp mean; median flat 14.28 → 14.61). The
  −8.01/episode tax bought a 5 pp cut in blocked decisions and no scored metric.
  A passability signal needs a *direction* — a first-vertex bearing or tangent
  bearings — which is what `nav_arcs` supplies.
- **Buffered tangents (`tangent_buffer_km=5.0`).** The hypothesis was that the
  policy over-avoids because the reported tangent grazes the edge, so the
  efficient line is the one that clips. Falsified on its own primary metric:
  paired on the 339 episodes clean under both, blocked-line excess over the
  geometric floor moved **+0.15 pp mean / +0.02 median (p=0.755)** — a
  statistical zero — while clean share fell **86.3% → 82.3%** (p=0.014, 65
  gained / 105 lost) and RA entries rose **0.142 → 0.221** (p=0.016). The cost
  side did work as designed (flights inside 1 km **14.4% → 6.4%**, p10 clearance
  0.74 → 1.51 km), which is what makes the null informative: the policy *can*
  fly a flyable tangent and still spends the information on margin, not
  distance. Mechanism for the loss is measured — the dilation **tripled the
  share of states whose nearest arc exceeds 150°** (3.76% → 11.22%; 10.8% →
  34.8% in the 5–10 km band), the known signature of the stuck regime, so it
  bought margin by destroying steering resolution close in. Caveat worth
  carrying: both arc runs are **n=1 at seed 0** and 4.0 pp is within two-seed
  noise, though the saturation mechanism reproduces on both policies'
  trajectories. What this isolates: the arcs gain came from **representing
  extent**, not from pre-applying margin to it — a dilated tangent is a monotone
  transform of a tangent the network already had. "Change the observation" is
  not the lever; "give the network a quantity it could not otherwise compute"
  is.
- **A visibility-graph route hint in the observation** (first-leg bearing +
  detour ratio). Ruled out **before training**, by a 200-episode probe of
  `sac_nav_arcs` `ckpt_400000` on seed 42 (23,824 states). The route does carry
  information relative to the goal bearing — on blocked states the two differ by
  a median **40.2°**, 83.9% by more than 10°, detour ratio median 1.154 — but
  the policy has already reconstructed it: on blocked clean states
  `|hdg − route|` is **22.3°** against `|hdg − goal|` **46.4°** (p=8e-261), its
  heading is closer to the route than the goal **75.8%** of the time, and where
  the two demand opposite turns it follows the route **60.6%**. The reason is
  structural: for a single convex obstacle the shortest path bends exactly at the
  tangent point, so `nav_arcs`'s tangent bearings **already are** the
  visibility-graph first leg. The residual 22° is **deliberate margin, not
  error** — the policy flies *wider* than the route **67.3%** of the time
  (median +13.1° wider, i.e. further off-straight than optimal, not cutting
  inside) — and it quantitatively accounts for the path excess: a persistent
  22.26° offset costs **8.05 pp** of path against a measured blocked-line excess
  of +10.08 pp median. **So the ~15 pp path excess is not an information gap, it
  is priced margin**, and it is the same margin that buys the clean-share
  advantage over the path-optimal tangent heuristic (86.3% vs 77.1% clean, 13.2 s
  vs 44.4 s RA time). Path efficiency and clean share are two points on one
  margin/efficiency frontier; the lever is the reward or the clearance band, not
  a new observation channel. Solver validated against every finite row of
  `experiments/reports/data/geometric_floors_seed42.csv` to **5.7e-14 km**.
- **Reward multiples to escape the wandering-timeout basin.** Three runs tried it.
  `w_reach` 10 → 50 shrank the class (7.8% → 2.6%) but not its character: 46.4%
  of steps still increase distance to goal, **0 of 51** ever reach the 5 km
  capture radius, 73% of traced timeouts integrate >360° of heading. A 20×
  deepening of the timeout penalty via `w_path_blocked` (−2.22 → −47.17 per
  drifting timeout) moved the class by **0.1 pp**. It is not a reward problem.

**Rejected on analysis before running.**

- **`gamma` 0.99 → 0.995.** With a terminal goal bonus, per-step urgency is
  `γ^T(1−γ)R`; the two values cross at **T = ln0.5/ln(0.99/0.995) ≈ 138**
  decision steps while the median success takes **~101** (the mean clean-goal
  flight time of 1,026 s is ≈103 steps). Raising gamma therefore *reduces*
  urgency across most of the state space.
- **A fixed ray-cast fan for free space.** **52%** of states have a free gap
  narrower than 22.5° (34% narrower than 11.25°), so a 16- or 32-ray fan misses
  the way through. The obstacle polygons are in memory — compute the extent
  exactly (`nav_arcs.py`) instead of sampling it.

## Standing facts — don't re-derive

| fact | number |
|---|---|
| Hold-course (zero action) is the baseline any policy must be argued against | 100.0% goal / 852 s / 129.91 s RA / 43.7% clean. The generator spawns the agent on the goal bearing, so zero action *is* straight-to-goal |
| Geometric ceiling on clean goals | **99.8%** (2 of 1000 seed-42 scenarios have no obstacle-free path at all: episode indices 269 and 391) |
| Convergence | all four runs converged at **~100–150k** of 1M steps (150k / 131k / 136k / 97–141k). Cap the next run accordingly |
| Final checkpoint | beaten by an earlier one in **every** run (460k / 800k / 700k / 500k). Never ship `model.zip` |
| Selecting a checkpoint on the episodes you then report | inflates reported goal rate by **+1.6 to +2.6 pp** — hence `eval_seed=43` for selection, seed 42 for reporting |
| This MDP is traffic-blind by construction | `total_reward` correlates **+0.23** with intrusion time; intrusions get worse purely from longer exposure. Do not read the intrusion metrics as a result here |

## Evaluation during training

`TrainingConfig.eval_freq` / `eval_episodes` / `eval_seed`
(`experiments/configs/base.py`) switch on
`experiments/trainers/callbacks.py::SubprocessEvalCallback`, which every
`eval_freq` steps saves a checkpoint and shells out to
`experiments/eval_checkpoint.py` for a seed-43 rollout, then copies the best by
clean-goal rate to `artifacts/<run>/best_model.zip`.

It is a subprocess rather than SB3's `EvalCallback` because **BlueSky is a
process-global singleton**: a second env built in the training process clobbers
the first. Verified — with two `NavHeadingEnv` instances alive, the training
aircraft's distance-to-goal jumped **12.3 km in a single 10 s decision** instead
of the expected 1.5 km, while training kept running and the logs still looked
fine.

## A contradiction in the record

`sac_nav_dh20.md` reports **43 of 43** traced sector exits never returning inside
the sector; `sac_nav_clearpath.md` measures **55 of 55** and **74 of 75**
returning and flags dh20's figure as a probable harness bug — the clearpath
author found and fixed an end-of-episode counting bug in their own first
implementation of the same statistic and could not audit dh20's throwaway
harness. Current understanding: **treat dh20's 43/0 as unverified.** Either way
it is not load-bearing — aggregate sector metrics are flat across both runs
(0.091 exits / 6.49 s vs 0.142 / 21.51 s), and both figures rest on 43–75 events
in 400–500 traced episodes, the smallest samples behind any claim in either report.

## Adding a new MDP

1. Copy `template_single_agent.py` (or `template_multi_agent.py`) to
   `<your_mdp_name>.py` and rename the class.
2. Implement the three hooks. Leave `_get_info` / `_update_metrics` alone —
   scored metrics are fixed on the base class.
3. Point a config's `env_class` at it:

   ```python
   env=EnvConfig(
       mode="single_agent",  # or "multi_agent"
       env_class="experiments.envs.mdps.<your_mdp_name>.<YourClass>",
   ),
   ```

4. Train / evaluate as usual:

   ```bash
   python -m experiments.train --config <your_config>
   python -m experiments.evaluate --config <your_config> --episodes 20
   ```

Multiple MDP files can exist side by side — pick which one runs by pointing a
config at it, rather than editing one file in place. An MDP that changes the
observation space invalidates every earlier checkpoint, so such a variant always
trains from scratch under its own name.
