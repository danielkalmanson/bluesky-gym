"""``sac_joint_cpa_band25_tanh`` with a longer decision interval -- one change.

``action_frequency`` 10 -> 30 s (``_af30``) and 20 s (``_af20``). Everything that
is a *per-decision* quantity is rescaled so that the per-second physics and
time preference stay those of the 10 s run:

  ``d_heading``  20 deg x (af / 10)   -> 60 / 40 deg per decision
  ``d_speed``    19 kt  x (af / 10)   -> 57 / 38 kt per decision (the band,
                                         266.6-316.6 kt, still clips the SPD)
  ``gamma``      0.99 ** (af / 10)    -> 0.9703 / 0.9801 per decision

Without the rescale a 30 s decision could turn at most 20 deg, a third of what
the 10 s policy can do in the same 30 s, and the discount horizon would triple
(100 decisions = 3000 s = the whole episode). Either would confound "the
policy is forced to commit" with "the policy is weaker / more far-sighted".

Why: four attempts to get turn direction above chance at 10 s all failed
(miss key, CPA shaping fine-tune and from scratch, reversal penalty). Every
probe pointed at persistence: a held 30 s turn is worth -12 to -14 pp of LoS at
every checkpoint tested, while the policy reverses its heading on 60-67% of
decisions and undoes any single turn. A 30 s cadence makes persistence
structural -- a turn cannot be undone for 30 s -- and cuts the decisions between
first warning and LoS by 3x (credit assignment). See
``experiments/reports/sac_joint_cpa_band25_tanh_rev.md``, "Next single change".
Competitor-tunable MDP choice: metrics still sample at 1 s, the episode is
still 3000 simulated s, and no action is overridden.

Reward weights are per *metric delta* (s in LoS, events, km of progress), so
they are interval-invariant and unchanged.

Budget 500k decisions (at 30 s that is 15M simulated s, 1.5x the 10 s run's
1M), eval every 50k on seed 43 (100 episodes). Judge on (a) turn agreement
above ~52% and mean |dheading| per 30 s, and (b) paired seed-42 intrusions vs
hold-course (1.127) and clean / RA vs tanh ``ckpt_600000``. Pick checkpoints
from the eval CSV / seed 42, not ``best_model.zip`` (clean-goal only).

Same observation (22 keys) and action shape as tanh, but the action means
something else, so this trains from scratch.
"""

import copy

from experiments.configs.sac_joint_cpa_band25_tanh import CONFIG as TANH

BASE_AF = 10


def make(af):
    k = af / BASE_AF
    cfg = copy.deepcopy(TANH)
    cfg.name = f"sac_joint_cpa_band25_tanh_af{af}"
    kw = cfg.env.env_kwargs
    kw["action_frequency"] = af
    kw["d_heading"] = TANH.env.env_kwargs["d_heading"] * k
    kw["d_speed"] = TANH.env.env_kwargs["d_speed"] * k
    cfg.training.algo_kwargs["gamma"] = TANH.training.algo_kwargs["gamma"] ** k
    cfg.training.total_timesteps = 500_000
    cfg.training.eval_freq = 50_000
    return cfg


AF20 = make(20)
AF30 = make(30)
