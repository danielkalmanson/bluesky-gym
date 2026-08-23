"""
Template multi-agent MDP — copy this file to start a new variant.

Same hook contract as the single-agent template. Reward shaping does not
affect the official competition metrics in `info` — those stay fixed on the
base class. Do not override `_get_info` or `_update_metrics`.
"""

from bluesky_zoo.competition.competition import CompetitionZooEnv


class CustomCompetitionZooEnv(CompetitionZooEnv):
    """Your multi-agent competition MDP — implement the hooks marked TODO."""

    def _get_obs(self, ac_id):
        # TODO: customize observation (rebuild observation spaces in __init__ if changed)
        return super()._get_obs(ac_id)

    def _get_reward(self, ac_id):
        # TODO: customize reward shaping for training
        return super()._get_reward(ac_id)

    def _get_action(self, ac_id, action):
        # TODO: customize action mapping if needed (heading/speed scaling is usually enough)
        return super()._get_action(ac_id, action)
