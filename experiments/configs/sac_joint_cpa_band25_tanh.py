"""``sac_joint_cpa_band25`` + the miss-side key re-encoded -- one change.

``intruder_miss_side`` switches from ``"linear"`` (NM / 50, diverging slots
filled) to ``"tanh"``: ``tanh(side / 5 NM)`` for converging slots, 0 for
diverging and absent ones (see ``experiments/envs/mdps/joint_cpa.py``).

Why: ``sac_joint_cpa_miss.md`` found the linear key correct (turning away from
it opens the CPA in 98.9% of conflicts) but unused -- flipping slot 0 changed
the heading sign in 0.47% of conflict states -- because a typical 1.5 NM
conflict miss read 0.03 while diverging far-field traffic spread the key over
1-2 units. Every joint run so far turns the CPA-opening way ~50% of the time
(chance), and none beats hold-course on intrusions.

Base: ``sac_joint_cpa_band25`` (speed clamped to 266.6-316.6 kt), the best joint
run on seed 42 at 500k: goal 98.6%, clean 63.2%, flight 1143 s, intrusions
1.330, RA time 55 s. Same env class, reward, nav weights, ``d_speed`` 19.

Budget 1M, eval every 50k (100 episodes, seed 43). Compare against band25 at
500k on >= 1000 paired seed-42 episodes, and check turn agreement / slot-0 flip
sensitivity at ~150-200k (``experiments/reports/data/sac_joint_cpa_miss/scripts/probe_miss.py``).
``best_model.zip`` is picked on clean-goal rate only.

Same observation shape as band25 (22 keys / 136 floats), but the key's meaning
changed, so this trains from scratch.
"""

import copy

from experiments.configs.sac_joint_cpa_band import BAND25

CONFIG = copy.deepcopy(BAND25)
CONFIG.name = "sac_joint_cpa_band25_tanh"
CONFIG.env.env_kwargs["miss_side_encoding"] = "tanh"
CONFIG.env.env_kwargs["miss_side_scale_nm"] = 5.0
CONFIG.training.total_timesteps = 1_000_000
CONFIG.training.eval_freq = 50_000
