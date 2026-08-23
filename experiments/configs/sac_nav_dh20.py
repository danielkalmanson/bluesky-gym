"""Stage 1b — nav MDP with reduced turn authority and a stronger goal bonus.

Variant of ``sac_nav``. Two changes, each aimed at a failure the polyobs report
(``experiments/reports/sac_nav_polyobs.md``) measured on the baseline:

``d_heading`` 45 -> 20
    The baseline chatters: heading-action sign flips on 71.2% of consecutive
    decisions (worse than a coin flip) and 12.34 deg/step of heading change,
    costing a 16.9% detour on *successful* flights. Halving the per-decision
    turn makes a saturated action a smaller mistake. Report recommendation 3(b).

``w_reach`` 10 -> 50
    13.6% of baseline episodes are a wandering local minimum -- 47.3% of their
    steps increase distance to goal and none ever reach the 5 km capture radius.
    This widens the goal-vs-timeout return gap from ~18 to ~58, a direct pull
    out of that basin. It does *not* make cutting a restricted area more
    attractive than detouring around it: the bonus applies to both outcomes,
    while an entry still costs ~-32 against a detour's ~-0.5.

``clearance_band_km`` stays at 5.0. It is the policy's obstacle lookahead --
about 3 decisions at 1.5 km of track per decision -- and with turn authority
halved the baseline's grazing entries (0.29 km reported margin one step before
entry) need at least as much warning, not less.
"""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig
from experiments.configs.rewards import NavRewardConfig

CONFIG = ExperimentConfig(
    name="sac_nav_dh20",
    trainer="sac",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_class="experiments.envs.mdps.nav_heading.NavHeadingEnv",
        render_mode=None,
        env_kwargs=dict(
            d_heading=20.0,        # changed from the sac_nav baseline's 45.0
            action_frequency=10,
            reward_config=NavRewardConfig(
                w_reach=50.0,      # changed from the baseline's 10.0
                clearance_band_km=5.0,
            ),
        ),
    ),
    training=TrainingConfig(
        total_timesteps=1_000_000,
        seed=0,
        learning_rate=3e-4,
        algo_kwargs=dict(
            buffer_size=100_000,
            batch_size=256,
            gamma=0.99,
            tau=0.005,
        ),
    ),
)
