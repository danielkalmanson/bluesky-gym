"""
Speed-only collision avoidance MDP.

Sees *traffic only*: the N most urgent intruders (sorted by time-to-CPA), own
airspeed, and a minimal goal signal so it knows that slowing down has a cost.

When trained standalone, heading is driven by a scripted "fly direct to the
goal" reference. That reference is a *training scaffold*, not part of the
submitted controller — under ``multi_policy.py`` the heading comes from the
NavHeading policy instead.

The job of this policy: use speed alone to keep 5 NM separation, without
crawling to a halt.

The reward is exposed as a module-level function so the shared-rollout env
(``multi_policy.py``) can reuse it without subclassing this env.
"""

import numpy as np
import bluesky as bs
from gymnasium import spaces

from bluesky_gym.envs.competition_env import CompetitionEnv
from core.observations import IntruderObservation, _cpa
from core.tools import kwikqdrdist

NM2KM = 1.852

# ----------------------------------------------------------- reward weights
W_INTRUSION_TIME = -1.0    # per second in loss of separation
W_INTRUSION_EVENT = -10.0  # per distinct loss of separation
W_RISK = -0.5              # dense penalty on predicted closest-point-of-approach
W_SLOW = -0.5              # per unit of normalized speed deficit
W_REACH = 10.0             # one-off, when the goal is captured
W_TIME = -0.01             # per simulated second (stronger than nav: anti-stall)

RISK_HORIZON_S = 300.0     # only conflicts predicted within this window count
N_CONFLICT_SLOTS = 5       # intruder slots; must match between training and eval

# Observation keys this policy consumes.
OBS_KEYS = (
    "cos_drift", "sin_drift", "waypoint_distance",
    "airspeed",
    "x_r", "y_r", "vx_r", "vy_r",
    "cos_track", "sin_track", "intruder_distance",
)


def make_intruder_obs(n=N_CONFLICT_SLOTS):
    """Sort by time-to-CPA, not raw distance: a far but fast-closing intruder
    matters more for speed control than a near diverging one."""
    return IntruderObservation(n=n, sort_by="tcpa", frame="body")


def observation_space(env):
    """The slice of a competition env's observation this policy needs."""
    return spaces.Dict({
        **env.waypoint_obs.space(),
        **env.airspeed_obs.space(),
        **env.intruder_obs.space(),
    })


def observe(env, ac_id):
    return {
        **env.waypoint_obs.observe(ac_id, [env.goal_lat], [env.goal_lon]),
        **env.airspeed_obs.observe(ac_id),
        **env.intruder_obs.observe(ac_id),
    }


def conflict_risk(env, ac_id):
    """Predicted-conflict pressure, summed over intruders.

    Each intruder whose closest point of approach is predicted to breach the
    separation minimum within RISK_HORIZON_S contributes a term that grows as
    the predicted miss distance shrinks and as the encounter gets nearer in
    time. This is the signal that lets the policy act *early*, while a few knots
    of speed change can still change the outcome.
    """
    idx = bs.traf.id2idx(ac_id)
    risk = 0.0

    for int_id in env.intruder_ids:
        j = bs.traf.id2idx(int_id)
        if j < 0:
            continue
        tcpa, dcpa = _cpa(idx, j)
        if not np.isfinite(tcpa) or tcpa > RISK_HORIZON_S:
            continue
        dcpa_nm = dcpa / (NM2KM * 1000.0)
        if dcpa_nm < env.intrusion_distance:
            severity = 1.0 - dcpa_nm / env.intrusion_distance
            urgency = 1.0 - tcpa / RISK_HORIZON_S
            risk += severity * urgency
    return risk


def reward(env, ac_id):
    """Metric deltas over this env step, so the reward is action_frequency-invariant."""
    m = env.metrics[ac_id]
    base = env._reward_baseline
    idx = bs.traf.id2idx(ac_id)

    # Speed deficit relative to nominal cruise — the anti-stall term. Without
    # it the policy learns that flying very slowly means fewer encounters, and
    # never reaches the goal.
    deficit = max(0.0, (env.ac_spd - bs.traf.tas[idx]) / env.ac_spd)

    return (
        W_INTRUSION_TIME * (m["intrusion_time"] - base["intrusion_time"])
        + W_INTRUSION_EVENT * (m["intrusion_events"] - base["intrusion_events"])
        + W_RISK * conflict_risk(env, ac_id)
        + W_SLOW * deficit
        + W_REACH * (m["waypoint_reached"] - base["waypoint_reached"])
        + W_TIME * (m["flight_time"] - base["flight_time"])
    )


class SpeedAvoidEnv(CompetitionEnv):
    """Standalone speed-only MDP (for pretraining this head on its own)."""

    OBS_KEYS = OBS_KEYS

    def __init__(self, n_conflict_slots=N_CONFLICT_SLOTS, **kwargs):
        super().__init__(**kwargs)
        self.intruder_obs = make_intruder_obs(n_conflict_slots)
        self.observation_space = observation_space(self)
        self.action_space = spaces.Box(-1.0, 1.0, shape=(1,), dtype=np.float64)

    @classmethod
    def select_obs(cls, full_obs):
        """Slice a full observation down to this policy's keys.

        Only valid when the env built its IntruderObservation with the same
        n / sort_by this policy was trained with.
        """
        return {k: full_obs[k] for k in cls.OBS_KEYS}

    def _get_obs(self, ac_id):
        return observe(self, ac_id)

    def _get_action(self, ac_id, action):
        # scripted reference heading: point straight at the goal (training only)
        idx = bs.traf.id2idx(ac_id)
        qdr, _ = kwikqdrdist(bs.traf.lat[idx], bs.traf.lon[idx],
                             self.goal_lat, self.goal_lon)
        bs.stack.stack(f"HDG {ac_id} {qdr}")

        self.speed_action.execute(ac_id, action[0])

    def _get_reward(self, ac_id):
        return reward(self, ac_id)
