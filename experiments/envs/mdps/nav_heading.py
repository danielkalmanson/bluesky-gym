"""
Heading-only path planning MDP.

Sees *static geometry only*: goal waypoint, restricted areas, sector boundary.
No intruder information at all. Speed is left untouched, so the aircraft cruises
at the scenario speed for the whole episode.

The job of this policy: get to the goal, stay out of restricted areas, stay
inside the sector, don't waste time.

Obstacles are encoded by **signed distance to the true polygon**, not by the
core ``ObstacleObservation``'s centroid + enclosing-radius disc. The disc aliases
legal and illegal positions: measured over 1,500 generated obstacles it averages
3,060 NM^2 against a 659 NM^2 polygon, so 77% of what the policy saw as
"obstacle" was actually safe airspace, and a policy cutting discs indiscriminately
violates ~23% of the time. The 1M-step run plateaued at a 24-33% violation rate
that no amount of further training moved — see experiments/reports/sac_nav_1M.md.

The reward is exposed as a module-level function so the shared-rollout env
(``multi_policy.py``) can reuse it without subclassing this env. Its weights
and the clearance band come from a ``NavRewardConfig`` supplied by the run's
config (``experiments/configs/rewards.py``), so they are recorded per run.
"""

import numpy as np
import bluesky as bs
from gymnasium import spaces
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

import bluesky_gym.envs.common.functions as fn
from bluesky_gym.envs.competition_env import CompetitionEnv
from experiments.configs.rewards import NavRewardConfig
from core.observations import _bound_angle
from core.tools import kwikqdrdist

NM2KM = 1.852

# Reward weights and the clearance band are configuration, not constants --
# see experiments/configs/rewards.py. A config's env_kwargs supplies a
# NavRewardConfig; DEFAULT_REWARD applies when one is constructed bare.
DEFAULT_REWARD = NavRewardConfig()

# Observation keys this policy consumes.
OBS_KEYS = (
    "cos_drift", "sin_drift", "waypoint_distance",
    "airspeed",
    "obstacle_signed_distance", "obstacle_cos_bearing",
    "obstacle_sin_bearing", "obstacle_inside",
    "sector_point_distance", "sector_point_cos_bearing",
    "sector_point_sin_bearing", "inside_sector",
    "path_to_goal_clear",
)


class PolygonObstacleObservation:
    """Signed distance and bearing to each restricted area's true polygon.

    Per obstacle, nearest first:
      ``obstacle_signed_distance``  km to the polygon edge, negative when inside
      ``obstacle_cos/sin_bearing``  bearing to the closest point on that edge,
                                    relative to own heading (so when inside, it
                                    points at the shortest way out)
      ``obstacle_inside``           1.0 while the aircraft is in the polygon

    This is the fix for the aliasing described in the module docstring: signed
    distance separates "inside the restricted area" from "inside the enclosing
    disc but legal", which the disc encoding cannot express.
    """

    def __init__(self, n, distance_norm=170.0):
        self.n = n
        self.distance_norm = distance_norm

    def space(self):
        shape = (self.n,)
        return {
            "obstacle_signed_distance": spaces.Box(-np.inf, np.inf, shape=shape,
                                                   dtype=np.float64),
            "obstacle_cos_bearing": spaces.Box(-1.0, 1.0, shape=shape, dtype=np.float64),
            "obstacle_sin_bearing": spaces.Box(-1.0, 1.0, shape=shape, dtype=np.float64),
            "obstacle_inside": spaces.Box(0.0, 1.0, shape=shape, dtype=np.float64),
        }

    def observe(self, ac_id, polygons, center):
        idx = bs.traf.id2idx(ac_id)
        own_nm = fn.latlong_to_nm(np.asarray(center),
                                  np.array([bs.traf.lat[idx], bs.traf.lon[idx]]))
        own_hdg = bs.traf.hdg[idx]
        point = Point(own_nm)

        rows = [(_signed_distance_nm(point, poly),) + _nearest_xy(point, poly)
                for poly in polygons]
        rows.sort(key=lambda r: r[0])

        signed = np.zeros(self.n)
        cos_b = np.zeros(self.n)
        sin_b = np.zeros(self.n)
        inside = np.zeros(self.n)

        for slot, (signed_nm, near_x, near_y) in enumerate(rows[:self.n]):
            # local frame is x=north, y=east, so compass bearing = atan2(east, north)
            qdr = np.degrees(np.arctan2(near_y - own_nm[1], near_x - own_nm[0]))
            rel = np.deg2rad(_bound_angle(own_hdg - qdr))
            signed[slot] = signed_nm * NM2KM / self.distance_norm
            cos_b[slot] = np.cos(rel)
            sin_b[slot] = np.sin(rel)
            inside[slot] = 1.0 if signed_nm < 0.0 else 0.0

        return {
            "obstacle_signed_distance": signed,
            "obstacle_cos_bearing": cos_b,
            "obstacle_sin_bearing": sin_b,
            "obstacle_inside": inside,
        }


def make_obstacle_obs(n):
    """Polygon-aware obstacle encoding, replacing the base env's disc encoding."""
    return PolygonObstacleObservation(n=n)


def _signed_distance_nm(point, poly):
    """Distance to the polygon edge in NM, negative inside."""
    d = poly.exterior.distance(point)
    return -d if poly.contains(point) else d


def _nearest_xy(point, poly):
    return tuple(nearest_points(point, poly.exterior)[1].coords[0])


def obstacle_polygons(env):
    """This episode's restricted areas as shapely polygons in the flat NM frame.

    Cached per episode — the scenario object is rebuilt on every reset, so
    identity comparison is enough to detect a new one.
    """
    if getattr(env, "_poly_scenario", None) is not env.scenario:
        centre = np.array(env.scenario.center)
        env._poly_cache = [
            Polygon([fn.latlong_to_nm(centre, np.array(v)) for v in o.vertices])
            for o in env.scenario.obstacles
        ]
        env._poly_scenario = env.scenario
    return env._poly_cache


def goal_nm(env):
    """This episode's goal in the flat NM frame. Cached — it does not move."""
    if getattr(env, "_goal_scenario", None) is not env.scenario:
        env._goal_nm = fn.latlong_to_nm(np.array(env.scenario.center),
                                        np.array([env.goal_lat, env.goal_lon]))
        env._goal_scenario = env.scenario
    return env._goal_nm


def path_to_goal_clear(env, ac_id):
    """1.0 when the straight line to the goal misses every restricted area.

    The one thing the per-obstacle distance/bearing slots do not express: whether
    a corridor is passable. Inferring it from five (distance, bearing) pairs is
    hard -- the obstacles merge into multi-part blobs on ~30% of scenarios -- and
    a policy that cannot infer it substitutes a veer-away-when-near reflex, which
    is what the shipped policy does. Only obstacles are tested: the sector is
    convex on every generated scenario, so a line from inside it to an interior
    goal stays inside.
    """
    idx = bs.traf.id2idx(ac_id)
    own_nm = fn.latlong_to_nm(np.array(env.scenario.center),
                              np.array([bs.traf.lat[idx], bs.traf.lon[idx]]))
    line = LineString([own_nm, goal_nm(env)])
    return 0.0 if any(poly.intersects(line) for poly in obstacle_polygons(env)) else 1.0


def observation_space(env):
    """The slice of a competition env's observation this policy needs."""
    return spaces.Dict({
        **env.waypoint_obs.space(),
        **env.airspeed_obs.space(),
        **env.obstacle_obs.space(),
        **env.sector_obs.space(),
        "path_to_goal_clear": spaces.Box(0.0, 1.0, shape=(1,), dtype=np.float64),
    })


def observe(env, ac_id):
    return {
        **env.waypoint_obs.observe(ac_id, [env.goal_lat], [env.goal_lon]),
        **env.airspeed_obs.observe(ac_id),
        **env.obstacle_obs.observe(ac_id, obstacle_polygons(env), env.scenario.center),
        **env.sector_obs.observe(ac_id, env.scenario.sector, not env._outside_sector),
        "path_to_goal_clear": np.array([path_to_goal_clear(env, ac_id)]),
    }


def goal_dist_km(env, ac_id):
    idx = bs.traf.id2idx(ac_id)
    _, d_nm = kwikqdrdist(bs.traf.lat[idx], bs.traf.lon[idx], env.goal_lat, env.goal_lon)
    return d_nm * NM2KM


def clearance_cost(env, ac_id):
    """Rises from 0 to 1 per obstacle as the aircraft closes on the polygon edge.

    Gives a gradient *before* a restricted-area entry, which the sparse
    event/time metrics alone do not — they only fire once already inside.
    Measured from the true edge, so the band tracks the shape of the area
    instead of a circle drawn around it. ``clearance_exponent`` shapes the ramp;
    see ``NavRewardConfig``.
    """
    w = nav_reward_config(env)
    band_km, exponent = w.clearance_band_km, w.clearance_exponent

    idx = bs.traf.id2idx(ac_id)
    own_nm = fn.latlong_to_nm(np.array(env.scenario.center),
                              np.array([bs.traf.lat[idx], bs.traf.lon[idx]]))
    point = Point(own_nm)

    cost = 0.0
    for poly in obstacle_polygons(env):
        clearance_km = _signed_distance_nm(point, poly) * NM2KM
        if clearance_km < band_km:
            cost += (1.0 - max(clearance_km, 0.0) / band_km) ** exponent
    return cost


def nav_reward_config(env):
    """The ``NavRewardConfig`` in force for ``env``.

    Falls back to ``DEFAULT_REWARD`` so any competition env can be passed to
    ``reward()`` / ``clearance_cost()`` without being a nav env itself.
    """
    return getattr(env, "nav_reward", DEFAULT_REWARD)


def reward(env, ac_id, prev_goal_km):
    """Metric deltas over this env step, so the reward is action_frequency-invariant."""
    w = nav_reward_config(env)
    m = env.metrics[ac_id]
    base = env._reward_baseline

    progress = 0.0 if prev_goal_km is None else prev_goal_km - goal_dist_km(env, ac_id)

    return (
        w.w_reach * (m["waypoint_reached"] - base["waypoint_reached"])
        + w.w_progress * progress
        + w.w_restricted_time * (m["time_in_restricted_area"] - base["time_in_restricted_area"])
        + w.w_restricted_event * (m["restricted_area_events"] - base["restricted_area_events"])
        + w.w_sector_time * (m["time_outside_sector"] - base["time_outside_sector"])
        + w.w_sector_event * (m["sector_exit_events"] - base["sector_exit_events"])
        + w.w_clearance * clearance_cost(env, ac_id)
        + w.w_path_blocked * (1.0 - path_to_goal_clear(env, ac_id))
        + w.w_time * (m["flight_time"] - base["flight_time"])
    )


class NavHeadingEnv(CompetitionEnv):
    """Standalone heading-only MDP (for pretraining this head on its own)."""

    OBS_KEYS = OBS_KEYS

    def __init__(self, reward_config=None, **kwargs):
        # d_heading / action_frequency stay base-env kwargs, set from the config
        # so a run's turn authority is recorded alongside its reward weights.
        super().__init__(**kwargs)
        self.nav_reward = reward_config or DEFAULT_REWARD

        # swap the base env's disc encoding for the polygon one
        self.obstacle_obs = make_obstacle_obs(self.obstacle_obs.n)
        self.observation_space = observation_space(self)
        assert set(self.observation_space.spaces) == set(self.OBS_KEYS), (
            "OBS_KEYS is out of sync with the observation space"
        )
        self.action_space = spaces.Box(-1.0, 1.0, shape=(1,), dtype=np.float64)
        self._prev_goal_km = None

    @classmethod
    def select_obs(cls, full_obs):
        """Slice a full observation down to this policy's keys."""
        return {k: full_obs[k] for k in cls.OBS_KEYS}

    def _get_obs(self, ac_id):
        return observe(self, ac_id)

    def _get_action(self, ac_id, action):
        # runs before the sim advances — stash the "before" distance for shaping
        self._prev_goal_km = goal_dist_km(self, ac_id)
        self.heading_action.execute(ac_id, action[0])
        # no SPD command: the aircraft holds its scenario cruise speed

    def _get_reward(self, ac_id):
        return reward(self, ac_id, self._prev_goal_km)
