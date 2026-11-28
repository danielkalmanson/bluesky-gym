"""
Joint heading + speed MDP that sees traffic as CPA / TCPA per other aircraft.

Everything ``nav_arcs.NavArcsEnv`` observes (17 keys: goal, airspeed, polygon
obstacles as arcs, sector boundary), plus two keys with one slot per other
aircraft:

  ``intruder_tcpa``  time to the closest point of approach, s / ``tcpa_norm_s``,
                     clipped at ``tcpa_clip_s``. **-1 when the pair is
                     diverging** (the CPA lies in the past).
  ``intruder_cpa``   predicted miss distance at that CPA, NM / ``cpa_norm_nm``,
                     clipped at ``cpa_clip_nm``. When diverging, the **current**
                     distance, since that is the closest the pair will now get.
  ``intruder_cos_bearing``  bearing to the other aircraft relative to own
  ``intruder_sin_bearing``  current heading, as cos/sin of ``own_hdg - qdr``
                            (the nav obs convention: sin < 0 is right of the
                            nose, cos < 0 is behind). (0, 0) for absent slots.

All four are recomputed every decision from each aircraft's *current* ground
velocity (``bs.traf.gsnorth/gseast``), i.e. a straight-line extrapolation of
where everybody is going right now. Mid-turn that is the instantaneous
velocity, not the commanded heading.

The action is the base env's two-dimensional ``[heading, speed]`` Box, both
relative to the current state (``d_heading`` deg, ``d_speed`` kt per decision).

Why
---
``experiments/reports/action_split_review.md``: speed alone resolves at most
~50-57% of the conflicts the traffic-blind heading policy incurs, against
84-90% for a small heading dogleg, so avoidance has to be able to steer. That
requires one policy that both sees traffic and owns both actuators -- this MDP.

Why the bearing
---------------
CPA and TCPA are scalars: they say *whether* and *when* a conflict happens,
not *where* the other aircraft is, so on their own they cannot tell the policy
which way to turn to open the miss distance (and the MLP has no memory to infer
it from how ``intruder_cpa`` responds to its own turns). The relative bearing
supplies the direction. It is the *current* bearing, not the bearing at CPA;
the CPA's own direction still has to be inferred from the bearing plus the
closing geometry.

Slot order
----------
``sort_by="tcpa"`` (default): converging aircraft first by ascending TCPA, then
diverging ones by ascending current distance, then absent ones -- the most
imminent encounter is always slot 0, as in ``speed_avoid.py``. ``"distance"``
sorts by current range; ``"fixed"`` keeps the env's id order (slot i is always
intruder i, which carries no meaning across episodes). An absent aircraft
(``id2idx < 0``) is padded as diverging at the clip distance: ``tcpa=-1``,
``cpa = cpa_clip_nm / cpa_norm_nm``.

Geometry routes through ``core.tools.kwikqdrdist`` (the deterministic pure-
Python copy), so the observation is bit-identical across machines; it is the
same flat-earth approximation ``core.observations._cpa`` uses.

Reward
------
``nav_heading.reward`` unchanged (the ``sac_nav_arcs`` weights come from the
config) plus two intrusion terms, ``w_intrusion_time`` per second in loss of
separation and ``w_intrusion_event`` per new one -- see
``experiments/configs/rewards.py::JointRewardConfig``. Without them the traffic
keys carry no incentive and the policy would have no reason to read them.

Miss side (``JointCpaMissEnv``)
-------------------------------
``sac_joint_cpa`` turned the way that opens the miss distance on only 49.9% of
107k conflict decisions -- chance. The four keys above are mirror-symmetric in
the miss side: CPA and TCPA are unsigned, and the *current* bearing does not
say on which side the other aircraft will pass. ``JointCpaMissEnv`` adds one
key per slot (same order as the others):

  ``intruder_miss_side``  the other aircraft's position relative to own at the
                          CPA, projected on own heading's **right** axis, in NM
                          / ``cpa_norm_nm``, clipped to +-``cpa_clip_nm``.
                          **> 0: it passes on our right**, < 0: on our left.
                          Diverging: its current position (the CPA is now).
                          Absent slots: 0.

Its magnitude is at most ``intruder_cpa`` (equal when the miss is purely
sideways). Note the sign is the opposite of ``intruder_sin_bearing``'s
(sin < 0 is right of the nose): positive-right reads naturally and the network
does not care.

``miss_side_encoding`` (default ``"linear"``, the encoding above) picks how the
signed sideways miss ``x`` (NM) is scaled:

  ``"linear"``  ``x / cpa_norm_nm`` clipped to +-``cpa_clip_nm / cpa_norm_nm``;
               diverging slots carry their current sideways position.
  ``"tanh"``    ``tanh(x / miss_side_scale_nm)`` (default 5 NM, the separation
               minimum) for **converging** slots only; diverging and absent
               slots are 0. Range [-1, 1].

Why ``"tanh"``: ``sac_joint_cpa_miss`` (linear) carried the key but never steered
by it -- flipping slot 0 changed the heading sign in 0.47% of conflict states.
In real conflicts the miss is ~1.5 NM, i.e. 0.03 linear units, while distant
diverging traffic (median 44 NM) spread the key over 1-2 units. Under tanh a
1.5 NM miss reads 0.29, and anything past ~15 NM saturates at +-1 (not a
conflict; ``intruder_cpa`` still says how far).

Speed band (``spd_band_kt``)
----------------------------
Optional clamp on the commanded CAS, as ``(lo, hi)`` knots *relative to the
scenario cruise speed* (``ac_spd``, 291.6 kt), e.g. ``(-25, 25)`` -> 266.6 to
316.6 kt. The action is unchanged (current CAS + ``action * d_speed``); only
the SPD command is clipped into the band. ``None`` (default) leaves the full
OpenAP envelope (130.2-316.8 kt), where ``sac_joint_cpa`` spent 30% of its
decisions at vmin and timed out loitering there. The upper edge is already
vmax: the A320 has only ~25 kt above cruise.

CPA shaping (``JointCpaShapedEnv``)
----------------------------------
Every joint run turned the CPA-opening way ~50% of the time, even with the
tanh key read with the right sign: the only traffic signal was the intrusion
penalty, arriving ~35 decisions after the turn that mattered. The shaped env
adds a potential-based term on the predicted miss distance, weighted by how
imminent each conflict is; see the class docstring and ``JointRewardConfig``.

Single-agent only. The CPA block takes a list of other aircraft ids, so it is
reusable in a ``CompetitionZooEnv`` subclass, but the nav observation and
reward functions read single-agent attributes (``env.goal_lat``,
``env._outside_sector``) and would need per-agent versions first.
"""

import numpy as np
import bluesky as bs
from gymnasium import spaces

from core.actions import MpS2Kt

from bluesky_gym.envs.competition_env import CompetitionEnv
from core.observations import _bound_angle
from core.tools import kwikqdrdist
from experiments.configs.rewards import JointRewardConfig
from experiments.envs.mdps import nav_arcs
from experiments.envs.mdps.nav_heading import goal_dist_km, reward as nav_reward

NM2M = 1852.0

DEFAULT_REWARD = JointRewardConfig()

# Spelled out rather than derived from ``nav_arcs.OBS_KEYS`` so this MDP stays
# reproducible if that module changes; the assert in __init__ catches drift.
OBS_KEYS = (
    "cos_drift", "sin_drift", "waypoint_distance",
    "airspeed",
    "obstacle_signed_distance", "obstacle_cos_bearing",
    "obstacle_sin_bearing", "obstacle_inside",
    "sector_point_distance", "sector_point_cos_bearing",
    "sector_point_sin_bearing", "inside_sector",
    "obstacle_left_cos_bearing", "obstacle_left_sin_bearing",
    "obstacle_right_cos_bearing", "obstacle_right_sin_bearing",
    "obstacle_angular_width",
    # --- the addition: traffic, one slot per other aircraft ---
    "intruder_tcpa", "intruder_cpa",
    "intruder_cos_bearing", "intruder_sin_bearing",
)


def cpa_tcpa(own_idx, other_idx, return_vector=False):
    """Straight-line CPA of ``own_idx`` against each of ``other_idx``.

    Returns ``(tcpa_s, cpa_nm, dist_nm, qdr_deg)`` arrays, ``qdr_deg`` being
    the compass bearing from own aircraft to each other one. ``tcpa_s`` is the *signed*
    time of closest approach -- negative when the pair is already diverging --
    and ``cpa_nm`` is the miss distance at ``max(tcpa, 0)``, i.e. the current
    distance when diverging. A pair with no relative motion keeps its current
    distance for ever, so it gets ``tcpa=0`` (closest is now).

    ``return_vector=True`` appends ``(miss_n_nm, miss_e_nm)``: the other
    aircraft's position relative to own at that CPA, north / east.
    """
    other_idx = np.asarray(other_idx, dtype=int)
    if other_idx.size == 0:
        z = np.zeros(0)
        return (z, z, z, z, z, z) if return_vector else (z, z, z, z)
    lat0 = np.full(other_idx.size, bs.traf.lat[own_idx])
    lon0 = np.full(other_idx.size, bs.traf.lon[own_idx])
    qdr, dist_nm = kwikqdrdist(lat0, lon0, bs.traf.lat[other_idx], bs.traf.lon[other_idx])
    dist_nm = np.asarray(dist_nm, dtype=float)

    # relative position (other - own) and relative ground velocity, metres / m/s
    q = np.radians(qdr)
    dn = dist_nm * NM2M * np.cos(q)
    de = dist_nm * NM2M * np.sin(q)
    vn = bs.traf.gsnorth[other_idx] - bs.traf.gsnorth[own_idx]
    ve = bs.traf.gseast[other_idx] - bs.traf.gseast[own_idx]
    v2 = vn * vn + ve * ve

    moving = v2 > 1e-6
    tcpa = np.zeros(other_idx.size)
    tcpa[moving] = -(dn[moving] * vn[moving] + de[moving] * ve[moving]) / v2[moving]
    t = np.maximum(tcpa, 0.0)
    miss_n = (dn + t * vn) / NM2M
    miss_e = (de + t * ve) / NM2M
    cpa_nm = np.hypot(miss_n, miss_e)
    if return_vector:
        return tcpa, cpa_nm, dist_nm, np.asarray(qdr, dtype=float), miss_n, miss_e
    return tcpa, cpa_nm, dist_nm, np.asarray(qdr, dtype=float)


class CpaObservation:
    """TCPA, CPA distance and relative bearing per other aircraft, plus the
    signed miss side when ``miss_side=True`` (see module docstring). All keys
    share one slot order."""

    SORTS = ("tcpa", "distance", "fixed")

    def __init__(self, n, sort_by="tcpa", tcpa_norm_s=600.0, tcpa_clip_s=3000.0,
                 cpa_norm_nm=50.0, cpa_clip_nm=250.0, miss_side=False,
                 miss_side_encoding="linear", miss_side_scale_nm=5.0):
        if sort_by not in self.SORTS:
            raise ValueError(f"unknown sort_by: {sort_by!r}, choices: {self.SORTS}")
        self.n = n
        self.sort_by = sort_by
        self.tcpa_norm_s = tcpa_norm_s
        self.tcpa_clip_s = tcpa_clip_s
        self.cpa_norm_nm = cpa_norm_nm
        self.cpa_clip_nm = cpa_clip_nm
        self.miss_side = miss_side
        if miss_side_encoding not in ("linear", "tanh"):
            raise ValueError(f"unknown miss_side_encoding: {miss_side_encoding!r}")
        self.miss_side_encoding = miss_side_encoding
        self.miss_side_scale_nm = miss_side_scale_nm

    def space(self):
        shape = (self.n,)
        out = {
            "intruder_tcpa": spaces.Box(-1.0, self.tcpa_clip_s / self.tcpa_norm_s,
                                        shape=shape, dtype=np.float64),
            "intruder_cpa": spaces.Box(0.0, self.cpa_clip_nm / self.cpa_norm_nm,
                                       shape=shape, dtype=np.float64),
            "intruder_cos_bearing": spaces.Box(-1.0, 1.0, shape=shape, dtype=np.float64),
            "intruder_sin_bearing": spaces.Box(-1.0, 1.0, shape=shape, dtype=np.float64),
        }
        if self.miss_side:
            lim = 1.0 if self.miss_side_encoding == "tanh" else self.cpa_clip_nm / self.cpa_norm_nm
            out["intruder_miss_side"] = spaces.Box(-lim, lim, shape=shape, dtype=np.float64)
        return out

    def observe(self, ac_id, other_ids):
        own = bs.traf.id2idx(ac_id)
        idx = np.array([bs.traf.id2idx(o) for o in other_ids], dtype=int)
        present = idx >= 0

        tcpa_obs = np.full(len(idx), -1.0)
        cpa_obs = np.full(len(idx), self.cpa_clip_nm / self.cpa_norm_nm)
        dist = np.full(len(idx), np.inf)
        cos_b = np.zeros(len(idx))     # absent: (0, 0), not a valid direction
        sin_b = np.zeros(len(idx))
        side = np.zeros(len(idx))      # absent: 0

        tcpa, cpa_nm, dist_nm, qdr, miss_n, miss_e = cpa_tcpa(
            own, idx[present], return_vector=True)
        converging = tcpa >= 0.0
        t_p = np.where(converging, np.minimum(tcpa, self.tcpa_clip_s) / self.tcpa_norm_s, -1.0)
        tcpa_obs[present] = t_p
        cpa_obs[present] = np.minimum(cpa_nm, self.cpa_clip_nm) / self.cpa_norm_nm
        dist[present] = dist_nm
        # bearing relative to own *current* heading, in the convention the nav
        # obs uses (``own_hdg - qdr``): sin < 0 means right of the nose
        rel = np.radians(_bound_angle(bs.traf.hdg[own] - qdr))
        cos_b[present] = np.cos(rel)
        sin_b[present] = np.sin(rel)
        # miss vector on own heading's right axis (h=0 -> east): > 0 passes right
        h = np.radians(bs.traf.hdg[own])
        cross_nm = -miss_n * np.sin(h) + miss_e * np.cos(h)
        if self.miss_side_encoding == "tanh":
            side[present] = np.where(converging, np.tanh(cross_nm / self.miss_side_scale_nm), 0.0)
        else:
            lim = self.cpa_clip_nm / self.cpa_norm_nm
            side[present] = np.clip(cross_nm / self.cpa_norm_nm, -lim, lim)

        if self.sort_by == "tcpa":
            # converging by TCPA, then diverging by range, then absent
            group = np.where(~present, 2, np.where(tcpa_obs >= 0.0, 0, 1))
            key2 = np.where(group == 0, tcpa_obs, dist)
            order = np.lexsort((key2, group))
        elif self.sort_by == "distance":
            order = np.argsort(dist, kind="stable")
        else:
            order = np.arange(len(idx))
        order = order[:self.n]

        out_t = np.full(self.n, -1.0)
        out_c = np.full(self.n, self.cpa_clip_nm / self.cpa_norm_nm)
        out_cos = np.zeros(self.n)
        out_sin = np.zeros(self.n)
        out_t[:len(order)] = tcpa_obs[order]
        out_c[:len(order)] = cpa_obs[order]
        out_cos[:len(order)] = cos_b[order]
        out_sin[:len(order)] = sin_b[order]
        out = {"intruder_tcpa": out_t, "intruder_cpa": out_c,
               "intruder_cos_bearing": out_cos, "intruder_sin_bearing": out_sin}
        if self.miss_side:
            out_side = np.zeros(self.n)
            out_side[:len(order)] = side[order]
            out["intruder_miss_side"] = out_side
        return out


def intrusion_reward(env, ac_id):
    w = getattr(env, "nav_reward", DEFAULT_REWARD)
    m = env.metrics[ac_id]
    base = env._reward_baseline
    return (w.w_intrusion_time * (m["intrusion_time"] - base["intrusion_time"])
            + w.w_intrusion_event * (m["intrusion_events"] - base["intrusion_events"]))


class JointCpaEnv(CompetitionEnv):
    """Heading + speed, arc obstacles, CPA/TCPA traffic (see module docstring)."""

    OBS_KEYS = OBS_KEYS
    MISS_SIDE = False   # JointCpaMissEnv turns on ``intruder_miss_side``

    def __init__(self, reward_config=None, tangent_buffer_km=0.0,
                 cpa_sort_by="tcpa", tcpa_norm_s=600.0, tcpa_clip_s=3000.0,
                 cpa_norm_nm=50.0, cpa_clip_nm=250.0, spd_band_kt=None,
                 miss_side_encoding="linear", miss_side_scale_nm=5.0, **kwargs):
        super().__init__(**kwargs)
        if spd_band_kt is None:
            self.spd_limits_kt = None
        else:
            lo, hi = spd_band_kt
            if not lo < 0 < hi:
                raise ValueError(f"spd_band_kt must straddle cruise, got {spd_band_kt}")
            cruise_kt = self.ac_spd * MpS2Kt
            self.spd_limits_kt = (cruise_kt + lo, cruise_kt + hi)
        # ``nav_reward`` is the attribute nav_heading.reward() reads its weights from
        self.nav_reward = reward_config or DEFAULT_REWARD

        self.obstacle_obs = nav_arcs.make_obstacle_obs(
            self.obstacle_obs.n, tangent_buffer_km=tangent_buffer_km)
        self.cpa_obs = CpaObservation(
            n=self.n_intruders, sort_by=cpa_sort_by,
            tcpa_norm_s=tcpa_norm_s, tcpa_clip_s=tcpa_clip_s,
            cpa_norm_nm=cpa_norm_nm, cpa_clip_nm=cpa_clip_nm,
            miss_side=self.MISS_SIDE, miss_side_encoding=miss_side_encoding,
            miss_side_scale_nm=miss_side_scale_nm)

        self.observation_space = spaces.Dict({
            **nav_arcs.observation_space(self).spaces,
            **self.cpa_obs.space(),
            **self._extra_obs_space(),
        })
        assert set(self.observation_space.spaces) == set(self.OBS_KEYS), (
            "OBS_KEYS is out of sync with the observation space"
        )
        # action space stays the base env's Box(-1, 1, (2,)): [heading, speed]
        self._prev_goal_km = None

    def _extra_obs_space(self):
        """Observation keys a subclass adds (list them in its ``OBS_KEYS`` too).
        Called from ``__init__`` before subclass state exists; static spaces only."""
        return {}

    @classmethod
    def select_obs(cls, full_obs):
        return {k: full_obs[k] for k in cls.OBS_KEYS}

    def _get_obs(self, ac_id):
        return {
            **nav_arcs.observe(self, ac_id),
            **self.cpa_obs.observe(ac_id, self.intruder_ids),
        }

    def _get_action(self, ac_id, action):
        # runs before the sim advances -- stash the "before" distance for shaping
        self._prev_goal_km = goal_dist_km(self, ac_id)
        self.heading_action.execute(ac_id, action[0])
        if self.spd_limits_kt is None:
            self.speed_action.execute(ac_id, action[1])
        else:
            # SpeedAction.execute, with the command clipped into the band
            cas_kt = bs.traf.cas[bs.traf.id2idx(ac_id)] * MpS2Kt
            new_spd = cas_kt + float(np.clip(action[1], -1.0, 1.0)) * self.speed_action.d_speed
            bs.stack.stack(f"SPD {ac_id} {float(np.clip(new_spd, *self.spd_limits_kt))}")

    def _get_reward(self, ac_id):
        return nav_reward(self, ac_id, self._prev_goal_km) + intrusion_reward(self, ac_id)


class JointCpaMissEnv(JointCpaEnv):
    """``JointCpaEnv`` plus ``intruder_miss_side`` (22 keys): which side each
    other aircraft passes on at its CPA. Everything else -- action, reward,
    slot order -- is identical, so a run on this env differs from
    ``sac_joint_cpa`` by the observation alone."""

    OBS_KEYS = OBS_KEYS + ("intruder_miss_side",)
    MISS_SIDE = True


def cpa_potential(env, ac_id):
    """Unscaled shaping potential of the current sim state (<= 0).

    ``-sum_i exp(-max(tcpa_i, 0) / tau) * max(0, 1 - cpa_i / R)`` over every
    other aircraft still in the sim. Continuous through the CPA: once a pair
    diverges ``cpa_i`` is its current distance, which grows past ``R``, so a
    passing intruder fades out rather than dropping out. Reads the true state,
    never the observation.
    """
    w = env.nav_reward
    i = bs.traf.id2idx(ac_id)
    idx = [j for j in (bs.traf.id2idx(x) for x in env.intruder_ids) if j >= 0]
    if i < 0 or not idx:
        return 0.0
    tcpa, cpa_nm, _, _ = cpa_tcpa(i, idx)
    severity = np.clip(1.0 - cpa_nm / w.shaping_radius_nm, 0.0, 1.0)
    urgency = np.exp(-np.maximum(tcpa, 0.0) / w.shaping_tau_s)
    return -float(np.sum(urgency * severity))


class JointCpaShapedEnv(JointCpaMissEnv):
    """``JointCpaMissEnv`` plus a potential-based CPA shaping term in the reward.

    Every decision adds ``w_cpa_shaping * (shaping_gamma * phi(s') - phi(s))``,
    ``phi`` from ``cpa_potential`` (weights: ``JointRewardConfig``). A turn or
    speed change that widens an imminent predicted miss is rewarded on the same
    decision, instead of only through an intrusion penalty ~35 decisions later;
    the TCPA weighting makes the most imminent conflict count most.
    ``phi(terminal) = 0`` on goal capture (time-limit truncation bootstraps, so
    it keeps the real ``phi``). Observation and action are unchanged, so a
    ``JointCpaMissEnv`` checkpoint loads and fine-tunes as is.
    ``last_shaping`` holds the most recent term, for analysis.
    """

    def reset(self, seed=None, options=None):
        obs, info = super().reset(seed=seed, options=options)
        self._phi = cpa_potential(self, self.agent)
        self.last_shaping = 0.0
        return obs, info

    def _get_reward(self, ac_id):
        w = self.nav_reward
        phi_new = cpa_potential(self, ac_id)
        phi_next = 0.0 if self._waypoint_reached else phi_new
        shaping = w.w_cpa_shaping * (w.shaping_gamma * phi_next - self._phi)
        self._phi = phi_new
        self.last_shaping = shaping
        return super()._get_reward(ac_id) + shaping
