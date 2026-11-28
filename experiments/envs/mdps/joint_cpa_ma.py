"""
Multi-agent port of the joint CPA MDP (``joint_cpa.JointCpaMissEnv``).

Same observation, action and reward as the single-agent MDP, computed per
agent on ``CompetitionZooEnv``. Every other agent fills one CPA slot, the
aircraft that the single-agent env treats as scripted intruders. The
observation space is identical, so a single-agent checkpoint (tanh, arcs, or
hold-course) can be evaluated here zero-shot, and a shared-policy fine-tune
can start from one.

How the single-agent code is reused
-----------------------------------
``nav_arcs.observe``, ``nav_heading.reward`` and ``joint_cpa.intrusion_reward``
read single-agent attributes: ``env.goal_lat/goal_lon``, ``env._outside_sector``
(a bool), ``env._reward_baseline`` and ``env._waypoint_reached`` (one dict / one
bool). The zoo env keeps those per agent. Instead of forking the functions,
each agent gets an ``AgentView``. It answers those attributes for one agent and
delegates everything else (``metrics``, ``scenario``, the observation blocks,
the obstacle-polygon caches) to the env. The functions then run unchanged.
Per-agent caches (``goal_nm``'s ``_goal_nm``) live on the view, and shared
ones (polygons, hulls) live on the env.

CPA slots
---------
``cpa_slots`` defaults to 10, the single-agent intruder count, so tanh / band25
checkpoints load as they are. With 10 agents, 9 slots are filled and the 10th is
always absent (``tcpa = -1``, ``cpa`` at the clip, bearing (0, 0), side 0). This
is the padding the single-agent policy already saw whenever an intruder had left
the sim. An agent that reaches its goal is deleted from BlueSky, so from the
next step it reads as absent to everyone else.

Actions
-------
A 2-vector is ``[heading, speed]``, as in ``JointCpaEnv`` (speed clipped into
``spd_band_kt``). A 1-vector is heading only, with no SPD command, as in
``NavArcsEnv``. So a heading-only checkpoint (arcs) runs on the same env.
``heading_only=True`` also makes the declared action space 1-D.

Scored metrics are the zoo env's own ``_update_metrics`` / ``_get_info``.
Nothing here overrides them. Intrusions are symmetric: one A-B conflict counts
once in each agent's record.
"""

import numpy as np
import bluesky as bs
from gymnasium import spaces

from bluesky_zoo.competition.competition import CompetitionZooEnv
from core.actions import MpS2Kt
from experiments.envs.mdps import nav_arcs
from experiments.envs.mdps.joint_cpa import (
    DEFAULT_REWARD, OBS_KEYS, CpaObservation, intrusion_reward,
)
from experiments.envs.mdps.nav_heading import goal_dist_km, reward as nav_reward


class AgentView:
    """One agent's view of a ``CompetitionZooEnv`` with the attribute names the
    single-agent MDP functions read. Reads and writes of anything else go to
    the env."""

    _LOCAL = frozenset({"ac_id", "goal_lat", "goal_lon", "scenario_ref",
                        "_goal_nm", "_goal_scenario"})

    def __init__(self, env, ac_id):
        object.__setattr__(self, "_env", env)
        self.ac_id = ac_id
        self.goal_lat, self.goal_lon = env._goal[ac_id]
        self.scenario_ref = env.scenario
        self._goal_nm = None             # nav_heading.goal_nm's per-agent cache
        self._goal_scenario = None

    def __getattr__(self, name):          # only reached when not found locally
        return getattr(object.__getattribute__(self, "_env"), name)

    def __setattr__(self, name, value):
        if name in self._LOCAL:
            object.__setattr__(self, name, value)
        else:
            setattr(self._env, name, value)

    @property
    def _outside_sector(self):
        return self._env._outside_sector[self.ac_id]

    @property
    def _waypoint_reached(self):
        return self._env._waypoint_reached[self.ac_id]

    @property
    def _reward_baseline(self):
        return self._env._reward_baseline[self.ac_id]


class JointCpaZooEnv(CompetitionZooEnv):
    """``JointCpaEnv`` per agent on the multi-agent env (see module docstring)."""

    OBS_KEYS = OBS_KEYS
    MISS_SIDE = False

    def __init__(self, reward_config=None, tangent_buffer_km=0.0,
                 cpa_sort_by="tcpa", tcpa_norm_s=600.0, tcpa_clip_s=3000.0,
                 cpa_norm_nm=50.0, cpa_clip_nm=250.0, spd_band_kt=None,
                 miss_side_encoding="linear", miss_side_scale_nm=5.0,
                 cpa_slots=10, heading_only=False, **kwargs):
        super().__init__(**kwargs)
        if spd_band_kt is None:
            self.spd_limits_kt = None
        else:
            lo, hi = spd_band_kt
            if not lo < 0 < hi:
                raise ValueError(f"spd_band_kt must straddle cruise, got {spd_band_kt}")
            cruise_kt = self.ac_spd * MpS2Kt
            self.spd_limits_kt = (cruise_kt + lo, cruise_kt + hi)
        self.nav_reward = reward_config or DEFAULT_REWARD

        self.obstacle_obs = nav_arcs.make_obstacle_obs(
            self.obstacle_obs.n, tangent_buffer_km=tangent_buffer_km)
        self.cpa_obs = CpaObservation(
            n=cpa_slots, sort_by=cpa_sort_by,
            tcpa_norm_s=tcpa_norm_s, tcpa_clip_s=tcpa_clip_s,
            cpa_norm_nm=cpa_norm_nm, cpa_clip_nm=cpa_clip_nm,
            miss_side=self.MISS_SIDE, miss_side_encoding=miss_side_encoding,
            miss_side_scale_nm=miss_side_scale_nm)

        obs_space = spaces.Dict({
            **nav_arcs.observation_space(self).spaces,
            **self.cpa_obs.space(),
        })
        assert set(obs_space.spaces) == set(self.OBS_KEYS), (
            "OBS_KEYS is out of sync with the observation space")
        act_space = spaces.Box(-1.0, 1.0, shape=(1 if heading_only else 2,),
                               dtype=np.float64)
        self.observation_spaces = {a: obs_space for a in self.possible_agents}
        self.action_spaces = {a: act_space for a in self.possible_agents}

        self._views = {}
        self._prev_goal_km = {}

    @classmethod
    def select_obs(cls, full_obs):
        return {k: full_obs[k] for k in cls.OBS_KEYS}

    def view(self, ac_id):
        v = self._views.get(ac_id)
        if v is None or v.scenario_ref is not self.scenario:
            v = self._views[ac_id] = AgentView(self, ac_id)
        return v

    def reset(self, seed=None, options=None):
        self._prev_goal_km = {}
        return super().reset(seed=seed, options=options)

    def _get_obs(self, ac_id):
        others = [a for a in self.possible_agents if a != ac_id]
        return {
            **nav_arcs.observe(self.view(ac_id), ac_id),
            **self.cpa_obs.observe(ac_id, others),
        }

    def _get_action(self, ac_id, action):
        action = np.asarray(action, dtype=float).reshape(-1)
        self._prev_goal_km[ac_id] = goal_dist_km(self.view(ac_id), ac_id)
        self.heading_action.execute(ac_id, action[0])
        if action.size < 2:
            return                       # heading-only policy: hold speed
        a_spd = float(np.clip(action[1], -1.0, 1.0))
        if self.spd_limits_kt is None:
            self.speed_action.execute(ac_id, a_spd)
        else:
            cas_kt = bs.traf.cas[bs.traf.id2idx(ac_id)] * MpS2Kt
            new_spd = cas_kt + a_spd * self.speed_action.d_speed
            bs.stack.stack(f"SPD {ac_id} {float(np.clip(new_spd, *self.spd_limits_kt))}")

    def _get_reward(self, ac_id):
        v = self.view(ac_id)
        r = nav_reward(v, ac_id, self._prev_goal_km.get(ac_id))
        # a NavRewardConfig (arcs) has no traffic terms: its reward is nav only,
        # as in NavArcsEnv
        if hasattr(self.nav_reward, "w_intrusion_time"):
            r += intrusion_reward(v, ac_id)
        return r


class JointCpaMissZooEnv(JointCpaZooEnv):
    """``JointCpaMissEnv`` per agent: adds ``intruder_miss_side`` (22 keys)."""

    OBS_KEYS = OBS_KEYS + ("intruder_miss_side",)
    MISS_SIDE = True
