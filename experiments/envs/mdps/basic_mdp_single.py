"""
Template single-agent MDP — copy this file to start a new variant.

Reward shaping does not affect the official competition metrics in `info` —
those stay fixed on the base class. Do not override `_get_info` or
`_update_metrics`.
"""

from bluesky_gym.envs.competition_env import CompetitionEnv


class CustomCompetitionEnv(CompetitionEnv):
    """Your competition MDP — implement the hooks marked TODO."""

    def _get_obs(self, ac_id):
        # TODO: customize observation (rebuild self.observation_space in __init__ if changed)
        self.observation_space
        inside = not self._outside_sector
        return {
            **self.waypoint_obs.observe(ac_id, [self.goal_lat], [self.goal_lon]),
            **self.airspeed_obs.observe(ac_id),
            **self.intruder_obs.observe(ac_id),
            **self.obstacle_obs.observe(ac_id, self.obstacle_centre_lat,
                                        self.obstacle_centre_lon, self.obstacle_radius),
            **self.sector_obs.observe(ac_id, self.scenario.sector, inside),
        }

    def _get_reward(self, ac_id):
        # TODO: customize reward shaping for training
        return super()._get_reward(ac_id)

    def _get_action(self, ac_id, action):
        # TODO: customize action mapping if needed (heading/speed scaling is usually enough)
        return super()._get_action(ac_id, action)
