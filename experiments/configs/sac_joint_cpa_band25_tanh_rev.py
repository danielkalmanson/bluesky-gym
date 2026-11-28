"""``sac_joint_cpa_band25_tanh`` + a heading-reversal penalty -- one change.

Env class ``JointCpaMissEnv`` -> ``JointCpaReversalEnv``
(``experiments/envs/mdps/joint_cpa_rev.py``). Per decision the reward gains
``w_heading_reversal * max(0, -a_h * a_h_prev)``, and the observation gains the
``prev_heading_action`` it depends on (23 keys / 137 floats). Without that key the
penalty could not be learned. No CPA shaping.
Same action, speed band, intrusion terms, nav weights and ``seed=0`` as tanh.

Why: the CPA-shaping report (``experiments/reports/sac_joint_cpa_band25_tanh_shape.md``)
traced chance-level turn direction to persistence. A single 20 deg opening
turn is undone by the following decisions, so LoS does not change. Held 30 s it
cuts LoS by 8.4 pp, held 60 s by 19 pp. The tanh policy reverses heading on 62.5%
of decisions (arcs: 43%).

Weight ``-0.5``, calibrated on recorded seed-42 actions (summed
``max(0, -a_h * a_h_prev)`` per episode):

  tanh 600k  28.2  -> -14.1 per episode at this weight
  arcs 400k   9.4  ->  -4.7
  progress reward per episode is ~6.4, w_reach 50, an intrusion event -5 plus LoS time.

So cutting tanh's chatter to arcs' level earns ~+9.4 per episode, more than the
whole progress reward, while a real avoidance (one full swing away and back) costs
at most 0.5, a tenth of an intrusion event.

From scratch, because the observation changed. Budget 1M, eval every 50k (100
episodes, seed 43). Leading indicators on seed 42: reversal share and size, and
turn agreement. Judge on 1000 paired episodes against tanh 600k, hold-course and
arcs ``ckpt_400000``. ``best_model.zip`` is picked on clean-goal rate only.
"""

import copy
import dataclasses

from experiments.configs.sac_joint_cpa_band25_tanh import CONFIG as TANH

CONFIG = copy.deepcopy(TANH)
CONFIG.name = "sac_joint_cpa_band25_tanh_rev"
CONFIG.env.env_class = "experiments.envs.mdps.joint_cpa_rev.JointCpaReversalEnv"
CONFIG.env.env_kwargs["reward_config"] = dataclasses.replace(
    CONFIG.env.env_kwargs["reward_config"],
    w_heading_reversal=-0.5,
)
CONFIG.training.total_timesteps = 1_000_000
CONFIG.training.eval_freq = 50_000
