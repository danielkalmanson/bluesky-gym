# Handoff — review the action-domain split strategy

**For:** a separate agent/session. Self-contained; assume no prior context.
**Written:** 2026-11-04. Competition deadline **2026-11-30 (26 days)**.
**Scope boundary:** this is a *review and feasibility study*. Another session owns
the heading MDPs and is actively training them — see "Do not touch" below.

---

## The question

The competition controller is being built as a **decomposed** controller:

- a **heading** policy that plans against static geometry only (goal, restricted
  areas, sector boundary) — traffic-blind by construction;
- a **speed** policy used *solely* for collision avoidance with other aircraft.

The stated plan is: master single-agent heading-only first, then add the velocity
action and train multi-agent, **with the expectation that velocity changes will
do most of the inter-agent avoidance.**

**Is that expectation sound?** Specifically:

1. Can ±`d_speed` of speed authority actually resolve the conflicts this policy
   gets into, or is lateral (heading) deviation required?
2. If speed alone is insufficient, what is the cheapest change that fixes it —
   give the heading head intruder information, let a conflict module override
   heading, raise `d_speed`, or something else?
3. Is the sequencing right given 26 days, when the speed head has **never been
   trained** and multi-agent has **never been run**?

Push back if the premise is wrong. A clean negative result is the deliverable.

---

## Why this is being asked now

The heading policy is good and getting better, and **its traffic metrics are
getting worse**. Measured on the official protocol (seed 42, first 1000
episodes, `deterministic=True`), best heading policy vs. the trivial
fly-straight baseline:

| | intrusion events | intrusion time | flight time |
|---|---:|---:|---:|
| `sac_nav_arcs` `ckpt_400000` | **1.593** | **140.6 s** | 1158 s |
| hold-course (zero action) | 1.127 | 96.3 s | 852 s |

The trained policy is **41% worse on intrusion events and 46% worse on intrusion
time than flying straight at the goal**, and essentially all of it is extra
exposure: it flies 306 s longer to avoid restricted areas, while blind to
traffic. `total_reward` correlates *positively* with intrusion time
(Spearman +0.12), because the reward cannot see traffic at all.

So every heading-side improvement that buys airspace safety with flight time
hands the speed head a harder problem. That is the tension to evaluate.

---

## What you need to know about the environment

Read `CLAUDE.md` first, then `docs/competition/COMPETITION.md` (rules and
scoring — the source of truth for what is fixed vs. tunable).

**Hard facts:**

- The environment is **2-D**. One shared altitude, no vertical actions. Ever.
- An **intrusion** is any two aircraft within **5 NM laterally**. Separation is
  purely a lateral quantity — this is the crux of the question.
- Cruise speed is `ac_spd=150.0` m/s ≈ **291.6 kt**.
- `d_speed = 20/3` per decision. **The unit is knots**, so ±**6.67 kt** per
  decision ≈ ±2.3% of cruise. Verify this yourself: `core/actions.py`
  `SpeedAction.execute` reads `bs.traf.cas` (m/s), adds
  `action * d_speed / MpS2Kt`, then converts back — self-consistent with knots.
  **Note the source contradicts itself**: the class docstring (`core/actions.py`
  ~line 85) says "(m/s) is added", the parameter doc (~line 90) says knots. The
  code matches knots. Flag this in your report; it is a latent trap.
- `action_frequency=10`, so a decision every 10 simulated seconds; 3000 s budget
  → max 300 decisions. Changing `action_frequency` is explicitly allowed and
  does not affect scoring resolution.
- A320 performance limits apply (OpenAP). The reachable speed envelope is
  bounded — find the actual bounds, do not assume ±unlimited ramping.
- **Single-agent** (`CompetitionEnv-v0`): 10 **scripted** intruders on fixed
  routes from `core/scenario.py`. Their trajectories are **independent of
  ownship actions** — this is what makes the counterfactual below tractable.
- **Multi-agent** (`CompetitionZooEnv`): 10 learning agents, **no** scripted
  intruders. Traffic reacts. `COMPETITION.md` states the multi-agent env is
  **the main scoring goal** and single-agent is "the main testing ground".
- **BlueSky is a process-global singleton.** Only one env per process — two live
  envs corrupt each other (verified: an aircraft's distance-to-goal jumped
  12.3 km in a single 10 s decision). Evaluate one model per process.
- Scored-metric geometry must route through `core/tools.py::kwikqdrdist` (a
  deliberate pure-Python copy) for cross-machine reproducibility.

**What exists in the repo:**

- `experiments/envs/mdps/speed_avoid.py` — the speed MDP. Contains a **scripted
  "fly direct to goal" heading** as a training scaffold. The submitted
  controller must be RL-based end to end, so that scaffold cannot ship.
- `experiments/envs/mdps/multi_policy.py` — `MultiPolicyCompetitionEnv`, the
  shared-rollout env where both heads act on one aircraft. Never exercised.
- Configs `sac_speed` and `concurrent_competition` exist and have **never been
  trained** — there are no `artifacts/sac_speed/` or
  `artifacts/concurrent_competition/` directories. Stage 2 is entirely unbuilt.
- `experiments/envs/mdps/README.md` — the heading-side lineage and a
  "already tried, don't repeat" list. Read it so you don't re-propose dead ideas.
- `core/observations.py::IntruderObservation` — the ready-made intruder encoding
  (n slots, sort by distance/tcpa/dcpa, body or global frame). Note it supports
  TCPA/DCPA sorting, which matters for conflict work.

---

## The test I recommend you run first

It needs **no training** and should take well under an hour. It converts the
strategy question into a geometry question.

**Claim to test:** for the intrusions the current heading policy actually
incurs, could a feasible speed schedule alone have prevented them?

**Method — path-velocity decomposition** (the classic Kant & Zucker 1986
formulation; speed-only avoidance is exactly a velocity-tuning problem):

1. Roll out the best heading policy on seed-42 episodes, recording **per
   simulated second**: ownship position, and the positions of all 10 intruders.
   Use `artifacts/sac_nav_arcs/checkpoints/ckpt_400000_steps.zip` with config
   `sac_nav_arcs` (see `artifacts/sac_nav_arcs/config.json` for the exact env
   kwargs). A newer run, `sac_nav_arcs_buf`, may have finished by the time you
   read this — check `experiments/reports/` for `sac_nav_arcs_buf.md` and prefer
   whatever that report names as best. ~200 episodes is plenty.
2. Hold the ownship **path** (the geometric curve) fixed and treat speed as a
   reparametrization along arc length. Intruder trajectories are fixed and
   known, so for each intruder you can map out the **forbidden region** in the
   (time, arc-length) plane: the set of (t, s) where ownship at arc-length s at
   time t would be within 5 NM of that intruder.
3. Ask whether a monotone, feasibility-respecting curve s(t) exists from start
   to goal that misses every forbidden region, subject to:
   - speed within the A320 envelope around 291.6 kt,
   - **|Δspeed| ≤ 6.67 kt per 10 s decision** (the real authority constraint),
   - arrival within the 3000 s budget.
4. Report: **what fraction of intrusions are avoidable by speed alone**, what
   fraction are not, and for the latter, *why* (typically: the forbidden region
   spans the whole reachable speed range, which is the head-on / near-
   perpendicular geometry where timing cannot help).
5. **Sweep the authority.** What `d_speed` would make 50% / 80% / 95% of
   intrusions speed-avoidable? If the answer is 40 kt, that is a strong argument
   the knob is simply too small and `d_speed` should be raised (it is explicitly
   competitor-tunable).
6. **Give the comparison that actually decides the design.** Run the same
   counterfactual for a small *heading* deviation — e.g. what fraction of the
   same intrusions would a ±10° or ±20° heading offset held for N decisions have
   avoided? Speed-vs-heading efficacy on the same conflicts is the number that
   answers the strategy question.

**State your approximations.** Holding the path fixed is the clean abstraction,
but note that in the real closed loop a speed change alters the state the
heading policy sees, so the realized path would differ. Say so; do not overclaim.

**Multi-agent caveat to carry:** scripted intruders do not react, so the
single-agent result is not directly an upper or lower bound for multi-agent —
mutual avoidance could help (both aircraft contribute) or hurt (symmetric
oscillation, with no coordination mechanism). Say which way you think it goes
and why, and flag it as untested either way.

---

## Secondary questions, if time allows

- **Is the decomposition's reward separable?** The heading reward has no
  intrusion term and the speed reward has no goal/obstacle term. When composed in
  `multi_policy.py` the scalar sum is returned. Does either head have an
  incentive to sabotage the other?
- **Composition mechanics.** `multi_policy.py` runs both heads on one aircraft in
  one rollout. Does anything there assume the heading head was trained in the
  same observation space it will see at composition time? The heading
  observation space has changed **four times** across runs (12 → 13 → 17 keys),
  so this is a live breakage risk.
- **What does real ATC do?** Vectoring (heading) is the primary tactical
  conflict-resolution tool; speed control is used mainly for sequencing and
  metering, typically in-trail. If the decomposition inverts that, say so — and
  say whether the in-trail geometry this scenario generator produces is the
  exception where speed genuinely works.

---

## Deliverable

Write `experiments/reports/action_split_review.md` with:

- a **verdict** in the first paragraph — is the "velocity does most of the
  avoidance" expectation sound, and what should change if not;
- the speed-vs-heading avoidability numbers and the `d_speed` sweep;
- a concrete recommendation ranked by cost, with the cheapest option first;
- method, approximations, and anything you could not settle.

Match the house style of the existing reports in `experiments/reports/` — dense,
every claim carrying its number, explicit about protocol caveats. Publishing a
charted Artifact alongside is welcome but optional; the markdown is the
deliverable.

---

## Do not touch

Another session is actively training and evaluating the heading MDPs. To avoid
collisions:

- **Do not modify** `experiments/envs/mdps/nav_heading.py`, `nav_arcs.py`, or any
  `experiments/configs/sac_nav*.py`, or `experiments/trainers/*`.
- **Do not start or kill any training run.** A `sac_nav_arcs_buf` run may be in
  progress; `pkill`-ing python or saturating the CPU will corrupt it. Check
  `ps` before launching anything heavy, and keep parallelism modest.
- **Do not write to** `experiments/reports/sac_nav_*.md` or
  `experiments/reports/data/sac_nav_*/`.
- Reading anything is fine. Reuse
  `experiments/reports/data/geometric_floors_seed42.csv` (per-scenario shortest
  obstacle-free path lengths, already validated) if it helps.
- Put scratch work in a scratchpad directory, not the repo.

If you need a heading-side change to answer the question, **write the request
into your report** rather than making it.

---

## Two process notes that cost the other session real time

- **Long foreground commands get an agent killed.** A watchdog ends a session
  after ~600 s with no output, and a 1000-episode evaluation takes ~11 minutes.
  Background anything long (`nohup CMD > log 2>&1 < /dev/null &`; `setsid` does
  not exist on macOS) and poll with short sleeps that print progress.
- **Measure throughput with the machine quiet.** Roughly fifteen minutes went
  into chasing a phantom 2× slowdown that turned out to be contention from
  leftover processes and concurrent probes.
