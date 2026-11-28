"""Joint CPA MDP plus a heading-reversal penalty (``JointCpaReversalEnv``).

Why: every joint policy chatters. In ``sac_joint_cpa_band25_tanh`` the heading
action changes sign on 60-65% of decisions, at ~10 deg each (arcs: 45%, ~5 deg).
The CPA-shaping fine-tune (``experiments/reports/sac_joint_cpa_band25_tanh_shape.md``)
showed what this costs. A single 20 deg turn toward the CPA-opening side is undone
by the following decisions, so the predicted miss is +5.1 NM after one decision
but +0.26 NM after six, and loss of separation does not change. Held for 30 s,
the same turn cuts LoS with that intruder by 8.4 pp; held for 60 s, by 19 pp.
Persistence carries the value, and a potential-based term cannot reward it.

The change: ``JointCpaMissEnv`` (observation, action, speed band, intrusion
reward as ``sac_joint_cpa_band25_tanh``) plus

  reward  += w_heading_reversal * max(0, -a_h * a_h_prev)
  obs     += ``prev_heading_action``  the previous decision's heading action,
                                      clipped to [-1, 1]; 0 after reset.

The observation key is what makes the penalty learnable. Without it the reward
depends on an action the policy cannot see, so the policy could not avoid
reversing. It would only learn to make every turn smaller, which costs turn
authority instead of buying persistence. The two are one change: the penalty and
the state it needs.

Cost of a real avoidance: turning away and back is at most one reversal per side
change, at most ``|w|`` each, against ~-5 per intrusion event plus -0.5/s in
LoS. So the penalty prices chatter, not manoeuvres. Weights live in
``experiments/configs/rewards.py::JointRewardConfig``.

``last_reversal`` holds the latest unweighted ``max(0, -a_h * a_h_prev)``, for analysis.
"""

import numpy as np
from gymnasium import spaces

from experiments.envs.mdps.joint_cpa import JointCpaMissEnv


class JointCpaReversalEnv(JointCpaMissEnv):
    """``JointCpaMissEnv`` + heading-reversal penalty + ``prev_heading_action``."""

    OBS_KEYS = JointCpaMissEnv.OBS_KEYS + ("prev_heading_action",)

    def _extra_obs_space(self):
        return {"prev_heading_action": spaces.Box(-1.0, 1.0, shape=(1,), dtype=np.float64)}

    def reset(self, seed=None, options=None):
        # set before super().reset(), which builds the first observation
        self._prev_heading = 0.0
        self.last_reversal = 0.0
        return super().reset(seed=seed, options=options)

    def _get_action(self, ac_id, action):
        a_h = float(np.clip(action[0], -1.0, 1.0))
        self.last_reversal = max(0.0, -a_h * self._prev_heading)
        self._prev_heading = a_h
        super()._get_action(ac_id, action)

    def _get_obs(self, ac_id):
        return {**super()._get_obs(ac_id),
                "prev_heading_action": np.array([self._prev_heading], dtype=np.float64)}

    def _get_reward(self, ac_id):
        return (super()._get_reward(ac_id)
                + self.nav_reward.w_heading_reversal * self.last_reversal)
