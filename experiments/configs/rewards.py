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


@dataclass
class JointRewardConfig(NavRewardConfig):
    """Weights for ``envs/mdps/joint_cpa.py``: the nav reward plus traffic.

    Inherits every nav weight (so ``nav_heading.reward`` reads it unchanged) and
    adds the two loss-of-separation terms. The defaults price an intrusion
    exactly like a restricted-area violation (-0.5 per second, -5 per event):
    both are scored metrics of equal standing in COMPETITION.md, so neither is
    given priority by default.
    """

    w_intrusion_time: float = -0.5    # per second within 5 NM of another aircraft
    w_intrusion_event: float = -5.0   # per distinct loss of separation

    # Potential-based CPA shaping, read only by ``JointCpaShapedEnv``
    # (``envs/mdps/joint_cpa.py``); 0.0 disables it. Per decision the reward
    # gains ``w_cpa_shaping * (shaping_gamma * phi' - phi)`` with
    #   phi = -sum_i exp(-max(tcpa_i, 0) / shaping_tau_s)
    #               * max(0, 1 - cpa_i / shaping_radius_nm)
    # over every other aircraft (straight-line CPA from the true sim state).
    # Imminent, deep conflicts dominate; distant or resolved ones contribute ~0.
    # Potential-based (Ng et al. 1999), so the optimal policy is unchanged and
    # left-right chatter nets ~0; ``shaping_gamma`` must equal SAC's gamma.
    w_cpa_shaping: float = 0.0
    shaping_radius_nm: float = 6.0    # 5 NM separation + 1 NM margin
    shaping_tau_s: float = 300.0      # urgency decay; median first warning ~350 s out
    shaping_gamma: float = 0.99

    # Heading-reversal penalty, read only by ``JointCpaReversalEnv``
    # (``envs/mdps/joint_cpa_rev.py``); 0.0 disables it. Per decision the reward
    # gains ``w_heading_reversal * max(0, -a_h * a_h_prev)`` (normalized heading
    # actions in [-1, 1]): zero unless the turn changes side, and then the product
    # of the two deflections, so small wiggles near 0 cost ~nothing and a full
    # left-to-right swing costs the whole weight. Not potential-based: it changes
    # the optimal policy, which is the point (persistence, not just faster credit).
    w_heading_reversal: float = 0.0
