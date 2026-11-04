# Action-split review — can speed do the inter-agent avoidance?

**Verdict.** No. The expectation that "velocity changes will do most of the inter-agent
avoidance" fails on geometry, not on training. On the 280 conflicts that the shipped heading
policy (`sac_nav_arcs` `ckpt_400000`) actually incurs on seed-42 episodes 0–199, holding
its path fixed and giving speed **perfect foresight, unlimited warning and an optimal
schedule**, speed alone cleanly resolves **50.0%** of them. A crude ±10–30° heading dogleg
resolves **83.6%**. With a realistic **120 s** of warning the gap is **10.0% vs 76.4%**.
Per episode, an exact joint search over every feasible speed schedule makes **31.0%** of
the policy's conflict episodes intrusion-free. No `d_speed` fixes this. The knob saturates
at **19 kt/decision**, where BlueSky's 1.9 kt/s acceleration takes over, and the A320
envelope allows only **+25 kt** above cruise. Even *instantaneous* speed changes cap at
**57.1%**. 80% and 95% are out of reach at any authority. The multi-agent geometry (the env
that decides the competition) gives the same picture: **57.0% vs 89.5%** at any warning,
**21.9% vs 77.9%** at 120 s. **What should change:** give heading traffic awareness. The
cheapest working version is one policy with a joint [heading, speed] action over the arcs
observation plus an intruder observation, and an intrusion reward term. Keep speed as a
secondary actuator for shallow/in-trail conflicts and flight time, not the primary avoider.
Separately, the stage-2 composition path is **broken in three ways today** and would
**destabilise the heading head** the moment speed varies (below). Either finding alone
argues against spending the remaining 26 days on the decomposed plan.

## Conclusions

- **Speed cannot reach most of these conflicts at all.** Upper bounds over 280 policy
  conflicts (perfect foresight; "clean" = no new intrusion with any other intruder):
  `d_speed`=6.67 → **50.0%**, 10 → 51.8%, 13.3 → 54.3%, 19 (accel cap) → **55.7%**,
  instantaneous → **57.1%**, d=19 with a hypothetical 400 kt vmax → 61.1%. The heading
  dogleg family, which is deliberately restricted and also required to add no restricted-area or
  sector time, reaches **83.6%**. Speed-only wins on **3.2%** of conflicts; both fail on
  **13.2%**, mostly spawn-time conflicts (18 of 280 start *at* t=0, 29 within 60 s).
- **Speed needs warning that this system will not have.** Of the conflicts speed can
  solve, it needs a median **240 s** (p75 420 s) of lead at d=6.67; heading needs a median
  **45 s** (p75 90 s). At 60 s of lead: speed **5.0%**, heading **57.5%**.
- **The heading policy's own turns destroy the predictability speed control relies on.** A
  straight-line CPA predictor (what `speed_avoid.py` uses via `_cpa`) flags only **37.5%**
  of the policy's conflicts 300 s ahead, against **91.0%** on straight hold-course paths.
  Counting only conflicts that are both speed-resolvable and detectable in time, speed
  drops to **28.9%** (d=6.67) / **38.2%** (d=19). Heading drops only to **79.3%**. The speed
  head cannot fix this, because it would need the heading head's *future* path, which it
  does not observe.
- **Geometry decides it, and the generator builds the wrong geometry for speed.** With
  unlimited warning, speed matches or beats heading only below 90° crossing angle (0–45°:
  62.9% vs 60.0%; 45–90°: 66.7% vs 59.3%). Those bins are **22.1%** of the policy's
  conflicts. With 120 s of warning, heading wins every bin, including 0–45° (42.9% vs
  37.1%). **62.1%** are steeper than 135° (near head-on),
  where speed with full foresight gets 33.7–53.2% and with 120 s of warning **0.0–3.8%**,
  against heading's 84–95%. The policy's detours make this worse: hold-course has only 41.2%
  of conflicts above 135°.
- **Speed is expensive when it works.** The minimum-time feasible speed schedule (joint DP)
  delays arrival by a median **120 s** (p90 349 s) on the policy's conflict episodes.
  Successful heading doglegs cost a median **16.8 s** of along-track lag. Flight time is a
  scored metric.
- **`d_speed` is a rate, not a bound, and the handoff's "±2.3% of cruise" framing
  understates it.** ±6.67 kt per decision accumulates to ±66.7 kt over 100 s. The real
  limits are the rate cap (min(`d_speed`, 19 kt) per 10 s) and the asymmetric envelope:
  **+25.3 / −161.4 kt** around 291.6 kt CAS. Raising `d_speed` 6.67 → 19 is free and lifts
  the 120 s-lead number from 10.0% to 22.9%. That is worth doing for any speed head, and it
  is not a fix.
- **Multi-agent does not rescue speed, and probably favours heading more** (untested; argued
  below). On MA hold-course geometry, **34.3%** of conflicts are within 20° of head-on.
  Speed resolves **19.9%** of those and heading **97.0%**.
- **Composition is broken today, and a working speed head would upset the heading head.**
  `multi_policy.py` composes `NavHeadingEnv` (13 keys), not `NavArcsEnv` (17 keys): loading
  `ckpt_400000` as the nav head raises `ValueError: Observation spaces do not match`. The
  `concurrent_competition` config also falls back to `d_heading=45` (the head was trained
  at 20) and `w_reach=10` (trained at 50). Separately, the nav head saw `airspeed` = **0.1202**
  on every training state. Feeding it the airspeed a speed head would produce moves its
  action by **0.235** at 231.6 kt (80% of a 10° goal-bearing rotation's **0.292**) and
  **0.382** at 180 kt, more than the goal rotation.

## The speed knob, measured

Probed in BlueSky (`data/action_split_review/scripts/probe_perf.py`), A320 at the competition's 350 m / 150 m/s CAS:

| quantity | value | note |
|---|---:|---|
| cruise CAS / TAS | 291.6 kt / 296.2 kt | TAS/CAS = 1.016 at 350 m |
| OpenAP `vmin` / `vmax` (CAS) | **130.2 / 316.8 kt** | headroom **+25.3 kt (+8.7%)**, −161.4 kt (−55%) |
| longitudinal accel/decel near cruise | **≈1.9 kt/s** | measured 1.87–2.05 kt/s decel; ~2.8 kt/s accel from low speed |
| turn rate | **1.58°/s** | a 20° heading change completes in ~13 s |
| `d_speed` = 6.67 kt | reached in **~3.5 s** of a 10 s decision | so `d_speed`, not physics, limits the rate |
| `d_speed` saturation | **19 kt/decision** at `action_frequency=10` | `SpeedAction` re-bases on *current* CAS, so a larger `d_speed` only sets a target the plant can't reach before the next decision re-bases. Changing `action_frequency` doesn't lift the 1.9 kt/s cap |

**Docstring trap (flagged as requested).** `core/actions.py:85` says "``action * d_speed``
(m/s) is added"; `core/actions.py:91` says "Maximum speed change in knots". The code
(`new_spd = (cas + a·d/MpS2Kt)·MpS2Kt`, issued as `SPD <kt>`) adds **knots**. Anyone who
believes line 85 will reason about a knob 1.94× stronger than it is.

## Speed vs heading on the same conflicts

Fraction of conflict pairs (episode, intruder) cleanly resolvable with at most *L* seconds
between the first permitted manoeuvre and the nominal start of the intrusion. Lead is
capped by the time available since spawn.

**Single-agent, `sac_nav_arcs` `ckpt_400000`** (280 conflicts, 190 goal-reaching episodes of 200):

| control | L≤30 | L≤60 | L≤120 | L≤180 | L≤300 | L≤600 | any |
|---|---:|---:|---:|---:|---:|---:|---:|
| speed d=6.67 (current) | 0.018 | 0.050 | 0.100 | 0.214 | 0.343 | 0.471 | **0.500** |
| speed d=10 | 0.029 | 0.054 | 0.157 | 0.254 | 0.393 | 0.489 | 0.518 |
| speed d=13.3 | 0.039 | 0.075 | 0.211 | 0.282 | 0.411 | 0.514 | 0.543 |
| speed d=19 (= accel cap) | 0.046 | 0.089 | 0.229 | 0.314 | 0.429 | 0.529 | **0.557** |
| speed d=19, vmax 400 kt (hypothetical) | 0.068 | 0.139 | 0.282 | 0.382 | 0.500 | 0.589 | 0.611 |
| speed instantaneous, real envelope | 0.096 | 0.200 | 0.279 | 0.364 | 0.450 | 0.543 | **0.571** |
| **heading dogleg ±10/20/30°** | **0.343** | **0.575** | **0.764** | **0.793** | **0.829** | **0.836** | **0.836** |

**Single-agent hold-course** (226 conflicts): speed d=6.67 any-lead **0.544**, d=19 0.602,
instantaneous 0.611. Heading **0.788**. At L≤120: 0.150 / 0.288 / 0.345 vs **0.752**.

**Multi-agent hold-course** (484 one-sided conflict views over 60 scenarios × 10 agents):
speed d=6.67 any-lead **0.570**, d=19 0.638, instantaneous 0.680. Heading **0.895**. At
L≤120: 0.219 / 0.372 / 0.448 vs **0.779**.

### The `d_speed` sweep the handoff asked for

| target share of conflicts | speed-only `d_speed` needed (SA policy) | (MA hold-course) |
|---|---|---|
| 50% | 6.67 kt, but only with perfect foresight from spawn; at L≤300 s, none within the real envelope (d=19: 42.9%) | 10 kt at L≤300 s (51.2%) |
| 80% | **unreachable**; instantaneous control tops out at 57.1% | **unreachable** (68.0%) |
| 95% | **unreachable** | **unreachable** |

Heading crosses 80% at **L≤300 s** in the SA policy set (82.9%) and at **L≤180 s** in MA
(85.3%).

### Why: crossing angle

| crossing angle | share of conflicts (policy / MA) | speed d=6.67, any lead (policy / MA) | speed d=6.67, L≤120 (policy) | heading, any lead (policy / MA) | heading, L≤120 (policy) |
|---|---:|---:|---:|---:|---:|
| 0–45° (in-trail, overtake) | 12.5% / 17.4% | **62.9% / 100%** | 37.1% | 60.0% / 83.3% | 42.9% |
| 45–90° | 9.6% / 18.2% | 66.7% / 70.5% | 29.6% | 59.3% / 70.5% | 51.9% |
| 90–135° | 15.7% / 14.9% | 59.1% / 73.6% | 9.1% | 79.5% / 95.8% | 77.3% |
| 135–160° | 28.2% / 15.3% | 53.2% / 59.5% | 3.8% | 91.1% / 95.9% | 89.9% |
| 160–180° (near head-on) | **33.9% / 34.3%** | **33.7% / 19.9%** | **0.0%** | **94.7% / 97.0%** | 84.2% |

This is the textbook result. A speed change moves *when* the ownship reaches a point on its
path, not *where* it passes the intruder. In a near-collinear encounter the 5 NM disc sweeps
the whole path, so every arrival time is forbidden. The few head-on conflicts speed does
"solve" need minutes of lead and depend on curvature or the intruder leaving the sector.
The generator produces crossing traffic by construction: intruder routes must pass within
15 NM of the agent's start→goal line and enter and exit ≥25% of the sector perimeter apart
(`core/scenario.py:301`, `:325`). Shallow geometry (<90°), the exception where speed
genuinely works, is a minority: 22% of policy conflicts and 36% in MA.

## Episode level: exact joint speed search

`data/action_split_review/scripts/dp.py` runs reachability over (10 s decision, speed level in d/2 steps, path
progress in 0.25 s bins). It checks every 1 s against all intruders, with an accel-limited
plant and the real envelope. The question: does *any* speed schedule reach the end of the
recorded path within 3000 s with zero intrusions?

| set | episodes with ≥1 intrusion | made intrusion-free by speed, d=6.67 | d=19 | min-time delay when feasible (median / p90) |
|---|---:|---:|---:|---:|
| SA `ckpt_400000` | 145 / 190 | **31.0%** | 34.5% | **120 s / 349 s** |
| SA hold-course | 130 / 200 | 38.5% | 44.6% | 69.5 s / 168 s |

Cross-check: the per-conflict method (every conflict individually resolvable) agrees with
the DP on **97.2%** (policy) and **97.7%** (hold-course) of conflict episodes. The
heading-dogleg analogue of that per-conflict proxy is **73.8%** for the policy set. It is not
a joint search, so it is a proxy, not a bound. Every zero-intrusion episode is DP-feasible,
as it must be.

## Multi-agent: which way does mutual avoidance cut?

Untested in closed loop. Nothing multi-agent has ever been run, and **no zoo variant of any
nav MDP exists**. My expectation is that it **helps heading and hurts speed**, for three
reasons:

1. **Head-on is the largest MA bin (34.3%), and there speed is useless for both aircraft.**
   Two aircraft adjusting speed still meet on the same line. Under parameter sharing, a
   body-frame "turn right when the threat is ahead" rule is symmetric *and cooperative*:
   both lateral offsets add. That is the rules-of-the-air convention, and a shared policy
   can find it.
2. **Speed effectively has one direction.** With +25 kt above cruise against −161 kt below,
   nearly all speed resolution is "slow down". If both aircraft in a crossing slow down,
   their timing shifts cancel. Breaking the symmetry needs a learned give-way rule keyed on
   relative bearing. That is learnable, but nothing in the current speed reward encourages it.
3. **Every MA agent turns.** On the SA policy, curvature cut 300 s detectability from 91% to
   37.5% (above). In MA the "intruder" also runs a heading policy, so linear prediction
   degrades from both ends.

The one MA factor that favours speed: **17.4%** of MA conflicts are shallow, often agents
converging on nearby goals, and there speed resolves 100% with enough lead. That is a
reason to *keep* the speed actuator, not to make it primary. Also, MA hold-course has
**0.81** events per agent and no spawn conflicts, because starts are ≥10 NM apart.

## Secondary questions

**Is the reward separable?** Mechanically yes: `concurrent_sac.py:184` trains each head on
`env.head_rewards[name]`. The summed scalar only feeds the stock eval harness, so neither
head gets a gradient from the other's terms. Incentive-wise there are two problems:
- **The nav head cannot explain its own reward.** `w_progress` pays per km. When the speed
  head slows the aircraft, nav's per-step progress reward drops. Nav's only clue is the
  `airspeed` input it has never seen vary, so it will learn to condition heading on speed.
  That is the OOD sensitivity measured above, made permanent by training.
- **The speed head is blamed for conflicts it cannot fix.** About half of the conflicts the
  traffic-blind nav head generates are speed-unresolvable (above). `W_INTRUSION_EVENT=-10`
  then lands as unavoidable noise. Speed's cheapest response is to cut exposure by
  shortening the flight, i.e. sit near vmax (−63 s median on conflict-free episodes in the
  DP). That is not a stall, but not avoidance either. Neither head gets an incentive to
  sabotage the other. They get a credit-assignment mismatch.

**Composition mechanics.** Verified in `data/action_split_review/scripts/compose_check.py`:
1. `MultiPolicyCompetitionEnv.HEADS["nav"]` is `NavHeadingEnv`, and the env builds its
   obstacle observation with `nav_heading.make_obstacle_obs`. The five arc keys are
   absent, so `init_from={"nav": ckpt_400000}` fails in `SAC.load` with an observation-space
   mismatch. An arcs-composing env needs `NavArcsEnv` in `HEADS` plus `nav_arcs.observe` /
   `make_obstacle_obs`.
2. `concurrent_competition.py` passes neither `d_heading` nor `reward_config`, so the
   composed env runs `d_heading=45.0` and `NavRewardConfig()` (`w_reach=10.0`). The arcs
   head was trained at 20° and `w_reach=50`. The config docstring warns about this; the
   config does not apply it.
3. `airspeed` OOD, as measured. Mean |Δa| over 2,330 on-policy seed-43 states, by CAS:
   130 kt **0.466**, 180 kt 0.382, 232 kt 0.235, 262 kt 0.125, 282/302 kt 0.043, 317 kt 0.106.
   The reference 10° goal rotation is 0.292, and the mean |a| is 0.260.

**What does real ATC do?** Tactical conflict resolution is vectoring (heading), plus altitude,
which this env forbids. Speed control is used for sequencing and metering, mostly in-trail on
converging arrival streams. Research on "subliminal" en-route speed control (e.g.
EUROCONTROL's ERASMUS work, cited from memory) only works with long look-ahead, many minutes
rather than seconds. The decomposition as stated inverts tactical practice. The measured
numbers say practice is right for this generator too: speed is competitive only below 90°,
and only with long warning.

## Recommendation, cheapest first

1. **Free — re-scope the speed actuator.** Stop planning on speed as the primary avoider. If
   any speed head trains, set `d_speed=19` (the physical cap; explicitly competitor-tunable).
   That lifts the 120 s number from 10.0% to 22.9%. Above 19 nothing changes. Keep speed for
   what it is good at: shallow/in-trail conflicts and flight time. The DP reaches the goal a
   median **63 s** earlier on conflict-free episodes just by flying near vmax. That is
   untested as a policy behaviour and could change intrusion geometry.
2. **Cheapest change that works — a single traffic-aware policy with a joint
   [heading, speed] action.** Use the `nav_arcs` observation plus `IntruderObservation`
   (TCPA-sorted, body frame, about 5 slots, so the *same* observation space fits MA with 9
   others), the existing `w_*` nav reward, plus intrusion terms (`speed_avoid.reward`'s
   event/time/`conflict_risk` pieces are ready-made). It needs one from-scratch SAC run
   (observation change). The lineage converges at 100–150k steps, so cap it at ~300k. It
   needs **no** composition code, **no** `multi_policy.py` fixes, and has no airspeed-OOD
   problem, because speed variation is in-distribution from step 0. It ports to
   `CompetitionZooEnv` through the same three hooks. Risk: traffic inputs may dilute nav
   learning. Measure clean-goal share against 86.3%. The lineage lesson "every gain came
   from the observation" points this way.
3. **More expensive — residual heading-avoid head.** Freeze nav. A second RL head sees
   traffic plus nav's intended heading and outputs a bounded heading offset (say ±30°),
   learning to output 0 when clear. That keeps the decomposition's modularity with heading
   authority where it is needed. It requires items 1–2 of "Composition mechanics" fixed
   first, a new MDP, and the never-run concurrent trainer. Do it only if option 2 measurably
   hurts nav.
4. **Not recommended — the plan as written** (traffic-blind heading + speed-only avoidance).
   Expected ceiling **29–50%** of SA policy conflicts, at roughly 2 minutes of flight time
   per resolved episode. It has four unbuilt or broken stages between here and an MA number.

**Sequencing for 26 days.** The highest-value missing number is *any* multi-agent result.
`COMPETITION.md` calls MA "the main scoring goal" (line 46) and "effectively decisive"
(line 166), though its own table header labels it "stretch" (line 8), a contradiction worth
knowing. Suggested order:
- **Week 1:** a zoo subclass running the current nav head traffic-blind (first MA baseline;
  flushes out integration bugs). In parallel, the option-2 SA run.
- **Week 2:** port option 2 to MA with parameter sharing, initialised from the SA checkpoint
  (hence the fixed-slot intruder obs).
- **Weeks 3–4:** tune, run the seed-42 evaluation and record GIFs.

The decomposed plan front-loads four never-run components before the first MA number exists.

## Requests to the heading session (not made here, per the handoff)

- For any future nav MDP that will be composed with a speed actuator: drop `airspeed` from
  `OBS_KEYS` or pin it to the training constant 0.1202. As it stands, the nav head reacts to
  speed changes it was never trained on.
- Whether to build the option-2 MDP (`nav_arcs` + intruder slots + intrusion reward) is the
  heading session's call. It would replace, not follow, stage 2.

## Method and approximations

- **Data.** `data/action_split_review/scripts/record.py` rolls out `ckpt_400000` (config `sac_nav_arcs`,
  `deterministic=True`) and hold-course on seed-42 episodes **0–199** (`reset(seed=42)`
  then unseeded, as in the official protocol). It records ownship and all 10 intruders at
  every 1 s sim step, the same states `_update_metrics` sees. Intruders are recorded on to
  3300 s, since their routes do not depend on the ownship. This subset has 1.50 events per
  episode for the policy (1.593 on the full 1000) and 1.125 for hold-course (1.127).
  `sac_nav_arcs_buf` was at 100k steps with no report, so the arcs checkpoint the README
  ships was used.
- **Validation.** Intrusions recomputed in the flat NM frame match the scored
  `intrusion_events` in **199/200** episodes of each set; each set has one off-by-one
  episode, a 5.0 NM boundary graze. The speed model replays the nominal cruise profile with
  identical event counts and arrival to the second. The path is parameterised by nominal
  time rather than flat-frame arc length, which drifts up to 17 s from longitude scaling.
- **Speed.** The path is held fixed and speed reparametrises it (Kant & Zucker
  path-velocity decomposition). Each decision moves the CAS target by ±`d_speed` within
  [130.2, 316.8] kt, and the plant follows at 1.9 kt/s. Per conflict: earliest-start
  max-accelerate / max-decelerate profiles with a release grid, then return to cruise.
  Pointwise-extremal profiles are exact when the forbidden set is one interval of path
  per second; that is confirmed by the 97–98% DP agreement. The per-conflict delays are for
  the first schedule found, so the DP's minimum-time delays are the ones quoted.
- **Heading.** A symmetric dogleg: ramp at 1.58°/s to ±10/20/30°, hold for 20–300 s,
  mirror back for the same time, then the nominal path with the residual offset. It must
  add no intrusion with any other intruder, no restricted-area seconds and no outside-sector
  seconds. 30° takes two decisions at `d_heading=20`. This is a deliberately small family
  that ignores how the heading policy would react afterwards.
- **Bias direction.** Speed gets perfect foresight and an optimal schedule (an upper bound).
  Heading gets a restricted family (a lower bound). The comparison is tilted toward speed,
  so the gap is conservative.
- **Closed loop not modelled.** In reality a speed change alters the heading policy's state.
  With the measured airspeed sensitivity it would also alter the heading, so the realised
  path would differ.
- **MA.** Straight start→goal lines at cruise TAS from `ScenarioGenerator(n_agents=10,
  n_intruders=0, n_obstacles=5)` seeded like the zoo env (`seeding.np_random(42)`), with
  agents removed at 5 km capture. Only one aircraft manoeuvres per conflict view.
  Cooperative manoeuvres and learning agents are not modelled; 60 scenarios.

## Could not settle

- How far a *learned* speed head falls below these bounds. It has never been trained.
  Detectability alone says roughly 29% of policy conflicts.
- MA closed-loop dynamics: symmetric oscillation, give-way emergence. The argument above
  is a prediction.
- Whether traffic inputs cost the heading policy nav performance (option 2's main risk).
- Whether a "fly near vmax" speed default helps or hurts intrusion metrics.

## Reproduce

Scripts and per-conflict CSVs are in `experiments/reports/data/action_split_review/`.
Recording (~10 min per 200 episodes, one process per policy because of the BlueSky
singleton) writes per-episode `.npz` files to a scratch directory. Run `run_cf.py <dir>
<out.csv> 2` (about 1 min) for the per-conflict analysis, `dp.py <dir> <out.csv> 1 <d_speed>`
(about 20 min) for the joint DP, and `detect.py` for detectability. `gen_ma.py` builds the
MA geometry without BlueSky. `summary_avoidability.csv` holds every lead-time number quoted
above.
