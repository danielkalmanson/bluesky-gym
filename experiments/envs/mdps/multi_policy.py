"""
Shared-rollout MDP: one environment, one aircraft, two independent policies.

The heading policy (``nav``) and the speed policy (``speed``) act on the same
aircraft at the same time, each seeing its own slice of the observation and
earning its own reward. This is Independent Learners MARL where an "agent" is a
*control axis* rather than an aircraft.

Why this over training the two heads separately: BlueSky is a process-global
singleton, so rollout throughput is the bottleneck no matter what — sharing one
rollout between both learners halves the sim time, and both policies learn on
the state distribution the *joint* policy actually induces, which is what
evaluation will use.

This env stays a valid single-agent Gymnasium env: ``_get_reward`` returns the
scalar sum so the stock eval harness still works. The per-head rewards are
published on ``head_rewards`` — not in ``info``, which is the fixed scoring
channel and must not be touched.
"""

import numpy as np
from gymnasium import spaces

from bluesky_gym.envs.competition_env import CompetitionEnv
from experiments.envs.mdps import nav_heading, speed_avoid
from experiments.envs.mdps.nav_heading import NavHeadingEnv
from experiments.envs.mdps.speed_avoid import SpeedAvoidEnv


class MultiPolicyCompetitionEnv(CompetitionEnv):
    """Two control heads acting on one aircraft in one shared rollout."""

    # name -> MDP class supplying OBS_KEYS / select_obs.
    # Insertion order defines the action-vector layout: [heading, speed].
    HEADS = {"nav": NavHeadingEnv, "speed": SpeedAvoidEnv}

    def __init__(self, n_conflict_slots=speed_avoid.N_CONFLICT_SLOTS,
                 reward_config=None, **kwargs):
        super().__init__(**kwargs)

        # Same nav reward as a standalone NavHeadingEnv run, so a nav head
        # pretrained under one config composes against the reward it learned.
        # d_heading must likewise match that run -- pass it via env_kwargs.
        self.nav_reward = reward_config or nav_heading.DEFAULT_REWARD

        # Match each head's encoding so its select_obs stays valid.
        self.intruder_obs = speed_avoid.make_intruder_obs(n_conflict_slots)
        self.obstacle_obs = nav_heading.make_obstacle_obs(self.obstacle_obs.n)

        # Observation is the union of both heads' keys.
        self.observation_space = spaces.Dict({
            **nav_heading.observation_space(self).spaces,
            **speed_avoid.observation_space(self).spaces,
        })
        expected = set(NavHeadingEnv.OBS_KEYS) | set(SpeedAvoidEnv.OBS_KEYS)
        assert set(self.observation_space.spaces) == expected, (
            "observation space is not the union of the heads' OBS_KEYS"
        )

        # action_space stays the base Box(-1, 1, (2,)): [heading, speed]
        self._prev_goal_km = None
        self.head_rewards = {name: 0.0 for name in self.HEADS}

    def _get_obs(self, ac_id):
        return {
            **nav_heading.observe(self, ac_id),
            **speed_avoid.observe(self, ac_id),
        }

    def _get_action(self, ac_id, action):
        # runs before the sim advances — stash the "before" distance for shaping
        self._prev_goal_km = nav_heading.goal_dist_km(self, ac_id)
        self.heading_action.execute(ac_id, action[0])
        self.speed_action.execute(ac_id, action[1])

    def _get_reward(self, ac_id):
        self.head_rewards = {
            "nav": nav_heading.reward(self, ac_id, self._prev_goal_km),
            "speed": speed_avoid.reward(self, ac_id),
        }
        return float(sum(self.head_rewards.values()))

    @classmethod
    def compose_action(cls, head_actions):
        """Assemble the env action vector from per-head actions."""
        return np.concatenate([np.asarray(head_actions[name]).ravel()
                               for name in cls.HEADS])
