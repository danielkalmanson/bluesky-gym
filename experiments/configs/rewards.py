"""Reward weights as configuration, one dataclass per MDP.

Weights live here rather than as module constants in ``envs/mdps/`` so that a
run's reward is recorded in its config file and dumped to
``artifacts/<run>/config.json`` by the trainer. Two runs that differ only in a
weight are then two config files, not two states of the same source file.

The defaults reproduce the ``sac_nav_polyobs`` run (see
``experiments/reports/sac_nav_polyobs.md``); override per config, never here.
"""

from dataclasses import dataclass


@dataclass
class NavRewardConfig:
    """Weights for ``envs/mdps/nav_heading.py``.

    Each ``w_*`` multiplies a metric delta over one env step, so the reward is
    invariant to ``action_frequency``.
    """

    w_reach: float = 10.0             # one-off, when the goal is captured
    w_progress: float = 0.05          # per km of progress toward the goal this step
    w_restricted_time: float = -0.5   # per second inside a restricted area
    w_restricted_event: float = -5.0  # per distinct entry
    w_sector_time: float = -0.5       # per second outside the sector
    w_sector_event: float = -5.0      # per distinct exit
    w_clearance: float = -0.2         # dense penalty for crowding an obstacle
    w_time: float = -0.001            # per simulated second

    # Width of the obstacle-proximity band, measured from the true polygon edge.
    # At 15 km (the pre-polygon value, applied outside a mean 29.5 NM enclosing
    # radius) the band covered 71% of the sector and acted as constant drag; at
    # 5 km it covers 25% and is a local gradient. The aircraft closes 1.5 km per
    # decision at the default cadence, so this is also the policy's lookahead in
    # decision steps -- widen it if turn authority (``d_heading``) is reduced.
    clearance_band_km: float = 5.0
