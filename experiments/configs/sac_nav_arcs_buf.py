"""Stage 1e — buffered tangents: make the efficient route also the safe route.

Variant of ``sac_nav_arcs``, the current best model (97.2% goal / 86.3% clean /
1158 s / 13.22 s RA on the official seed-42 first-1000). Reward and action
mapping are unchanged from it, and therefore still byte-for-byte
``sac_nav_dh20``'s. The only change is one env kwarg:
``tangent_buffer_km=0.0 -> 5.0``.

Why
---
``sac_nav_arcs`` reports each obstacle's tangent bearings on the **raw** polygon,
so "aim at the tangent" means "graze the edge". The run's own numbers say the
policy understood that and declined the offer:

- it halved restricted-area entries (0.289 -> 0.142 per episode) and lifted
  clean-goal share 77.0% -> 86.3%, but
- blocked-line excess over the geometric floor barely moved, +25.40 -> +23.15 pp
  mean, while a flown one-step tangent heuristic reaches +0.83 pp -- at the cost
  of 44.39 s of restricted-area time and 45% of flights inside 1 km.

So the policy has the extent information and is spending it on margin rather
than distance. It is choosing safety over path because, with raw tangents, those
are the only two options on offer: the efficient line is the one that clips.

Buffering the tangent by the clearance band removes the choice -- the reported
bearing is now one the aircraft can fly and still clear the band the reward
stops penalising at. 5.0 km is chosen to equal ``clearance_band_km``, so the
observation and the reward agree on what "clear" means.

Implementation notes (see ``nav_arcs.py``)
-----------------------------------------
The dilated interval is computed in closed form -- for a convex hull the dilated
region is the hull of discs at its vertices, so the extreme bearings are
``max/min`` of ``bearing(v) +/- asin(r/|P-v|)``. Verified against
``hull.buffer()`` to a max error of **0.0011 deg** over 2,572 slot observations.
The effective dilation is capped at half the hull clearance, which bounds the
per-vertex widening at 30 deg and keeps the arc away from the 180 deg
singularity; it therefore fades continuously to 0 on approach, which is honest
since "clear by 5 km" is unachievable once already inside 5 km. Measured against
the raw tangents on matched trajectories: median widening **+6.2 deg**, p90
+13.2 deg, and **no additional degenerate arcs** (0.11% at both settings, all of
it the pre-existing concave-notch case). ``tangent_buffer_km=0.0`` reproduces
``sac_nav_arcs``'s encoding bit-for-bit, so this is a true single-variable
ablation.

Budget
------
500k steps, not 1M. Five consecutive runs converged by 100-175k and the final
checkpoint lost to an earlier one every time; in ``sac_nav_arcs`` the peak was
400k and the post-200k clean-share slope was **-1.05 pp/100k (p<1e-4)**, so the
last ~500k was actively harmful. ``eval_freq=50_000`` doubles the selection
resolution, which that run needed -- its 300k/400k/500k checkpoints were a
statistically tied plateau.
"""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig
from experiments.configs.rewards import NavRewardConfig

CONFIG = ExperimentConfig(
    name="sac_nav_arcs_buf",
    trainer="sac",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_class="experiments.envs.mdps.nav_arcs.NavArcsEnv",
        render_mode=None,
        env_kwargs=dict(
            d_heading=20.0,            # as sac_nav_dh20 / sac_nav_arcs
            action_frequency=10,
            tangent_buffer_km=5.0,     # THE CHANGE (sac_nav_arcs used 0.0)
            reward_config=NavRewardConfig(
                w_reach=50.0,              # unchanged since dh20
                clearance_band_km=5.0,     # the buffer is set to match this
                w_clearance=-0.2,
                clearance_exponent=1.0,
                w_path_blocked=0.0,
            ),
        ),
    ),
    training=TrainingConfig(
        total_timesteps=500_000,
        seed=0,
        learning_rate=3e-4,
        eval_freq=50_000,
        eval_episodes=100,
        eval_seed=43,
        algo_kwargs=dict(
            buffer_size=100_000,
            batch_size=256,
            gamma=0.99,
            tau=0.005,
        ),
    ),
)
