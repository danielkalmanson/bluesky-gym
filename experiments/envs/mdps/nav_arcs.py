"""
Heading-only navigation, with obstacles represented as ARCS instead of points.

Identical to ``nav_heading.NavHeadingEnv`` in action space and reward — it
imports both from that module — and differs in exactly one respect: each
restricted area is described by the *angular interval* it occupies as seen from
the aircraft, not only by its nearest point.

Why
---
``PolygonObstacleObservation`` gives, per obstacle, the signed distance to the
nearest point on its edge plus the bearing to that point. Measured over real
in-sector states, the nearest obstacle subtends a **median 36 deg angular
half-width** (>20 deg on 80% of states, >45 deg on 38%). So an obstacle filling a
third of the forward view is encoded as a single bearing, and nothing in the
observation states how wide it is or where it ends.

That bearing is not merely incomplete, it can be actively misleading. In seed-42
scenario 2 the nearest obstacle reports bearing -70 deg while its right-hand edge
— the one that actually constrains the route — sits at -2 deg, essentially dead
ahead, 68 deg away from where the observation points.

The consequence is that a tangent is not computable from the observation, and
neither is a gap between two obstacles. Three runs of reward engineering on top
of this encoding produced lateral results (clean-goal share of the shipped
checkpoint 77.3% -> 77.0% -> 74.4%, never once improving), while a crude
one-step tangent heuristic beats the trained policy by
~21 pp of path on blocked-line scenarios (+6.90 pp over the geometric optimum
against the policy's +28.14 pp). The information is in the geometry and absent
from the input.

With an interval per obstacle, finding a gap becomes interval arithmetic: merge
the blocked arcs and whatever is left is free. In that same scenario the five
obstacles merge to one blocked arc of [-83 deg, +15 deg], so "turn right past
+15 deg" falls out of a union — a computation that is not expressible over
nearest-point bearings at any network size.

Why not a ray fan: sampling fixed bearings misses gaps narrower than the ray
spacing, and **52% of states have a free gap narrower than 22.5 deg** (34%
narrower than 11.25 deg). The obstacle polygons are in memory, so the extent is
computed exactly rather than sampled.

See ``experiments/reports/sac_nav_dh20.md`` and
``experiments/reports/sac_nav_clearpath.md`` for the measurements above.

Deliberately NOT changed
------------------------
The reward is ``nav_heading.reward`` unchanged, and the matching config uses the
``sac_nav_dh20`` weights exactly (``w_reach=50``, ``w_clearance=-0.2`` linear,
``clearance_band_km=5.0``, ``w_path_blocked=0``, ``d_heading=20``). This run is a
single-variable ablation of the observation against that baseline. Tangents are
taken on the **raw** polygon, not a safety-buffered one: this encodes where the
obstacle actually ends and leaves the margin for the policy to learn. Buffering
the tangents so they are directly flyable is the natural follow-up ("graze
angles"), and belongs in its own MDP.
"""

import numpy as np
import bluesky as bs
from gymnasium import spaces
from shapely.geometry import Point

import bluesky_gym.envs.common.functions as fn
from bluesky_gym.envs.competition_env import CompetitionEnv
from core.observations import _bound_angle
from experiments.configs.rewards import NavRewardConfig
from experiments.envs.mdps import nav_heading
from experiments.envs.mdps.nav_heading import (
    DEFAULT_REWARD, NM2KM, goal_dist_km, obstacle_polygons, reward,
)

# Observation keys this policy consumes. Spelled out rather than derived from
# ``nav_heading.OBS_KEYS`` for two reasons: this MDP must stay reproducible as
# that module evolves, and nav_heading currently also carries
# ``path_to_goal_clear`` from the sac_nav_clearpath experiment, which this
# ablation deliberately excludes (it measured worse — see
# experiments/reports/sac_nav_clearpath.md).
OBS_KEYS = (
    "cos_drift", "sin_drift", "waypoint_distance",
    "airspeed",
    "obstacle_signed_distance", "obstacle_cos_bearing",
    "obstacle_sin_bearing", "obstacle_inside",
    "sector_point_distance", "sector_point_cos_bearing",
    "sector_point_sin_bearing", "inside_sector",
    # --- the Option 1 addition: obstacles as arcs rather than points ---
    "obstacle_left_cos_bearing", "obstacle_left_sin_bearing",
    "obstacle_right_cos_bearing", "obstacle_right_sin_bearing",
    "obstacle_angular_width",
)


def obstacle_hulls(env):
    """Convex hulls of this episode's restricted areas, cached per episode.

    The hull is the right notion of angular extent for routing — you go around
    the hull, never into a concavity — and for a convex set that does not
    contain the viewpoint the subtended angle is guaranteed below 180 deg, which
    makes the left/right extremes well defined.
    """
    if getattr(env, "_hull_scenario", None) is not env.scenario:
        env._hull_cache = [p.convex_hull for p in obstacle_polygons(env)]
        env._hull_scenario = env.scenario
    return env._hull_cache


def _arc(own_nm, own_hdg, hull, ref_qdr, buffer_nm=0.0):
    """Angular interval ``hull`` occupies, as (left_rel, right_rel, width) in deg.

    ``ref_qdr`` is a compass bearing known to lie inside the interval (the
    bearing to the nearest point on the edge), used to unwrap the vertex
    bearings without a branch cut through the interval.

    With ``buffer_nm > 0`` the interval is that of ``hull`` dilated by a disc of
    that radius, i.e. the aircraft can aim at the returned tangent and expect to
    miss the obstacle by ``buffer_nm`` rather than graze it. Computed in closed
    form instead of via ``hull.buffer()``: for a convex hull the dilated region
    is the convex hull of discs at its vertices, so the extreme bearings are
    ``max/min`` over vertices of ``bearing(v) +/- asin(r / |P - v|)``. That is
    exact, costs one arcsin per vertex, and needs no per-step geometry
    construction.

    Returned angles use this repo's convention, ``own_hdg - qdr`` (see
    ``core/observations.py``), so a *negative* value is to the right of the nose.
    "left" is the counter-clockwise extreme in compass terms, "right" the
    clockwise one.
    """
    v = np.asarray(hull.exterior.coords[:-1])
    dx = v[:, 0] - own_nm[0]
    dy = v[:, 1] - own_nm[1]
    # local frame is x=north, y=east, so compass bearing = atan2(east, north)
    qdr = np.degrees(np.arctan2(dy, dx))
    off = ((qdr - ref_qdr + 180.0) % 360.0) - 180.0        # unwrapped, in (-180, 180]

    if buffer_nm > 0.0:
        # Callers clamp buffer_nm to the distance-to-edge, which never exceeds
        # the distance to any vertex, so the ratio stays inside asin's domain.
        half = np.degrees(np.arcsin(np.clip(buffer_nm / np.hypot(dx, dy), -1.0, 1.0)))
        lo, hi = (off - half).min(), (off + half).max()
    else:
        lo, hi = off.min(), off.max()
    if hi - lo >= 179.9:
        # Viewpoint sits inside the region (a concavity, or numerically on an
        # edge): the interval is the whole circle and has no extremes. Degenerate
        # to the nearest-point bearing rather than inventing a span. A merely
        # *wide* arc is not degenerate -- a dilated obstacle seen from close
        # range genuinely subtends most of the view, and that is real signal
        # (the nearest arc exceeds 150 deg on 35% of trapped-timeout steps).
        return 0.0, 0.0, 0.0

    left_rel = _bound_angle(own_hdg - (ref_qdr + lo))
    right_rel = _bound_angle(own_hdg - (ref_qdr + hi))
    return left_rel, right_rel, hi - lo


class ArcObstacleObservation(nav_heading.PolygonObstacleObservation):
    """``PolygonObstacleObservation`` plus the angular interval per obstacle.

    Adds, per obstacle slot (nearest first, same ordering as the base class):

      ``obstacle_left/right_cos_bearing``   the two tangent bearings, i.e. where
                                            the obstacle starts and stops
      ``obstacle_left/right_sin_bearing``
      ``obstacle_angular_width``            the subtended angle, /180

    ``angular_width`` is derivable from the two tangents, but only through a
    product of inputs (the cosine of their difference), which a linear readout
    cannot form — so the quantity the diagnosis identified as missing is
    supplied directly as well as implicitly.

    While inside an obstacle the interval is undefined; both tangents collapse
    onto the nearest-point bearing and the width is 0, so the escape direction
    the base class provides is preserved rather than overwritten.

    ``tangent_buffer_km`` dilates the obstacle before the tangents are taken, so
    the reported bearing is one the aircraft can actually fly: at 0.0 (the
    default, and what ``sac_nav_arcs`` trained with) the tangent grazes the true
    edge. The effective buffer is clamped to the current distance-to-edge, so it
    fades continuously to 0 on approach rather than going degenerate in the one
    regime that matters -- a fixed dilation would swallow the viewpoint as soon
    as the aircraft came within ``tangent_buffer_km`` of the obstacle.
    """

    def __init__(self, n, distance_norm=170.0, tangent_buffer_km=0.0):
        super().__init__(n=n, distance_norm=distance_norm)
        self.tangent_buffer_km = tangent_buffer_km
        self.tangent_buffer_nm = tangent_buffer_km / NM2KM

    def space(self):
        shape = (self.n,)
        s = super().space()
        s.update({
            "obstacle_left_cos_bearing": spaces.Box(-1.0, 1.0, shape=shape, dtype=np.float64),
            "obstacle_left_sin_bearing": spaces.Box(-1.0, 1.0, shape=shape, dtype=np.float64),
            "obstacle_right_cos_bearing": spaces.Box(-1.0, 1.0, shape=shape, dtype=np.float64),
            "obstacle_right_sin_bearing": spaces.Box(-1.0, 1.0, shape=shape, dtype=np.float64),
            "obstacle_angular_width": spaces.Box(0.0, 1.0, shape=shape, dtype=np.float64),
        })
        return s

    def observe(self, ac_id, polygons, center, hulls=None):
        # One pass rather than calling super() and reverse-engineering its slot
        # order: the base class sorts internally and does not expose the
        # permutation, and re-deriving it risks breaking ties differently.
        if hulls is None:
            hulls = [p.convex_hull for p in polygons]

        idx = bs.traf.id2idx(ac_id)
        own_nm = fn.latlong_to_nm(np.asarray(center),
                                  np.array([bs.traf.lat[idx], bs.traf.lon[idx]]))
        own_hdg = bs.traf.hdg[idx]
        point = Point(own_nm)

        rows = [(nav_heading._signed_distance_nm(point, p),)
                + nav_heading._nearest_xy(point, p) + (i,)
                for i, p in enumerate(polygons)]
        rows.sort(key=lambda r: r[0])

        signed = np.zeros(self.n)
        cos_b = np.zeros(self.n); sin_b = np.zeros(self.n)
        inside = np.zeros(self.n)
        lc = np.zeros(self.n); ls = np.zeros(self.n)
        rc = np.zeros(self.n); rs = np.zeros(self.n)
        width = np.zeros(self.n)

        for slot, (signed_nm, near_x, near_y, i) in enumerate(rows[:self.n]):
            # local frame is x=north, y=east, so compass bearing = atan2(east, north)
            ref_qdr = np.degrees(np.arctan2(near_y - own_nm[1], near_x - own_nm[0]))
            rel = np.deg2rad(_bound_angle(own_hdg - ref_qdr))
            signed[slot] = signed_nm * NM2KM / self.distance_norm
            cos_b[slot] = np.cos(rel)
            sin_b[slot] = np.sin(rel)
            inside[slot] = 1.0 if signed_nm < 0.0 else 0.0

            # Clamp the dilation against the distance to the HULL -- not to the
            # polygon edge, which is further away, since dilating by more than
            # the hull clearance would swallow the viewpoint and make the arc
            # degenerate in exactly the close-in regime that matters. The 0.9
            # keeps it strictly outside, and the clamp makes the dilation fade
            # continuously to 0 on approach.
            buf = 0.0
            if self.tangent_buffer_nm > 0.0 and not hulls[i].contains(point):
                # Half the hull clearance bounds the per-vertex widening at
                # asin(0.5) = 30 deg, which keeps the dilated arc well clear of
                # the 180 deg singularity. The full buffer therefore applies
                # whenever the hull is at least twice it away, and fades
                # continuously to 0 on approach -- honest, since "clear by 5 km"
                # is unachievable once already inside 5 km.
                buf = min(self.tangent_buffer_nm,
                          0.5 * hulls[i].exterior.distance(point))
            if signed_nm < 0.0:
                l_rel, r_rel, w = 0.0, 0.0, 0.0
            else:
                l_rel, r_rel, w = _arc(own_nm, own_hdg, hulls[i], ref_qdr,
                                       buffer_nm=buf)
                if w == 0.0 and buf > 0.0:
                    # dilated arc hit the 180 deg singularity; the RAW arc is
                    # still well defined and informative, so fall back to it
                    # rather than discarding the extent entirely
                    l_rel, r_rel, w = _arc(own_nm, own_hdg, hulls[i], ref_qdr)
            if w == 0.0:
                # inside the obstacle, or viewpoint inside its hull: no interval
                # exists, so collapse both tangents onto the nearest-point
                # bearing, preserving the escape direction.
                lc[slot] = rc[slot] = cos_b[slot]
                ls[slot] = rs[slot] = sin_b[slot]
            else:
                lc[slot] = np.cos(np.deg2rad(l_rel)); ls[slot] = np.sin(np.deg2rad(l_rel))
                rc[slot] = np.cos(np.deg2rad(r_rel)); rs[slot] = np.sin(np.deg2rad(r_rel))
            width[slot] = w / 180.0

        return {
            "obstacle_signed_distance": signed,
            "obstacle_cos_bearing": cos_b,
            "obstacle_sin_bearing": sin_b,
            "obstacle_inside": inside,
            "obstacle_left_cos_bearing": lc,
            "obstacle_left_sin_bearing": ls,
            "obstacle_right_cos_bearing": rc,
            "obstacle_right_sin_bearing": rs,
            "obstacle_angular_width": width,
        }


def make_obstacle_obs(n, tangent_buffer_km=0.0):
    """Arc-aware obstacle encoding."""
    return ArcObstacleObservation(n=n, tangent_buffer_km=tangent_buffer_km)


def observation_space(env):
    return spaces.Dict({
        **env.waypoint_obs.space(),
        **env.airspeed_obs.space(),
        **env.obstacle_obs.space(),
        **env.sector_obs.space(),
    })


def observe(env, ac_id):
    return {
        **env.waypoint_obs.observe(ac_id, [env.goal_lat], [env.goal_lon]),
        **env.airspeed_obs.observe(ac_id),
        **env.obstacle_obs.observe(ac_id, obstacle_polygons(env), env.scenario.center,
                                   hulls=obstacle_hulls(env)),
        **env.sector_obs.observe(ac_id, env.scenario.sector, not env._outside_sector),
    }


class NavArcsEnv(CompetitionEnv):
    """Heading-only MDP with obstacles encoded as angular intervals."""

    OBS_KEYS = OBS_KEYS

    def __init__(self, reward_config=None, tangent_buffer_km=0.0, **kwargs):
        super().__init__(**kwargs)
        self.nav_reward = reward_config or DEFAULT_REWARD

        self.obstacle_obs = make_obstacle_obs(self.obstacle_obs.n,
                                              tangent_buffer_km=tangent_buffer_km)
        self.observation_space = observation_space(self)
        assert set(self.observation_space.spaces) == set(self.OBS_KEYS), (
            "OBS_KEYS is out of sync with the observation space"
        )
        self.action_space = spaces.Box(-1.0, 1.0, shape=(1,), dtype=np.float64)
        self._prev_goal_km = None

    @classmethod
    def select_obs(cls, full_obs):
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
