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

    # Per decision step during which the straight line to the goal is blocked by
    # an obstacle. Pressure to *resolve* a blockage promptly rather than veer
    # around it indefinitely: the shipped policy detours 4.5x more than the
    # geometric optimum on blocked scenarios (32.5% against a 7.2% floor) and
    # deadlocks entirely on 4.8% of episodes. 0.0 disables the term.
    w_path_blocked: float = 0.0

    # Shape of the clearance ramp inside the band: cost = (1 - d/band) ** exp.
    # 1.0 is the original linear ramp. Raising it concentrates the penalty at the
    # edge, where the policy clips obstacles (entries are grazes at ~0.4 km),
    # while leaving the 4-5 km regime alone, where it already over-avoids. At
    # exp=2 with w_clearance=-1.0 the profile is cost-neutral at 4 km, cheaper
    # beyond it, and 5x steeper at the edge than the shipped linear w=-0.2.
    clearance_exponent: float = 1.0

    # Width of the obstacle-proximity band, measured from the true polygon edge.
    # At 15 km (the pre-polygon value, applied outside a mean 29.5 NM enclosing
    # radius) the band covered 71% of the sector and acted as constant drag; at
    # 5 km it covers 25% and is a local gradient. The aircraft closes 1.5 km per
    # decision at the default cadence, so this is also the policy's lookahead in
    # decision steps -- widen it if turn authority (``d_heading``) is reduced.
    clearance_band_km: float = 5.0
