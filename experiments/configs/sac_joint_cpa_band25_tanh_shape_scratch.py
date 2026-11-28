"""``sac_joint_cpa_band25_tanh_shape`` trained from scratch -- the control run.

Same env (``JointCpaShapedEnv``), reward (potential-based CPA shaping, w=5,
R=6 NM, tau=300 s), observation, action and hyperparameters as the fine-tune,
and the same ``seed=0`` as ``sac_joint_cpa_band25_tanh``. So against that run
the reward is the only difference, and against the fine-tune the only difference
is the start (random weights vs tanh ``ckpt_600000``).

Why: the fine-tune (``experiments/reports/sac_joint_cpa_band25_tanh_shape.md``)
left turn agreement at chance (49-52%) and every checkpoint worse than its
start. It traced the failure to the decision structure: one 20 deg opening turn is
undone by the next decisions, and potential-based shaping cannot change the optimal policy. The
open question this run answers: does a policy that learns with the shaping from
step 0 avoid the heading chatter that undoes the turn? Expected: probably not.

Budget 1M, eval every 50k (100 episodes, seed 43). Judge on 1000 paired seed-42
episodes against tanh 600k, hold-course and arcs ``ckpt_400000``; leading
indicator is turn agreement on seed 42. ``best_model.zip`` is picked on
clean-goal rate only.
"""

import copy

from experiments.configs.sac_joint_cpa_band25_tanh_shape import CONFIG as SHAPE

CONFIG = copy.deepcopy(SHAPE)
CONFIG.name = "sac_joint_cpa_band25_tanh_shape_scratch"
CONFIG.training.total_timesteps = 1_000_000
CONFIG.training.eval_freq = 50_000
CONFIG.training.resume_from = None
