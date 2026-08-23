"""Stage 1a — SAC on the heading-only navigation MDP.

Baseline. This is the run analysed in ``experiments/reports/sac_nav_polyobs.md``
(polygon obstacle observation, 1M steps): 90.2% goal / 1309 s / 19.9 s restricted
at ``ckpt_800000``. Every value it depends on is written out below, so the run
stays reproducible as the MDP source evolves.

Variants live in their own config file rather than as edits here — see
``sac_nav_dh20``.
"""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig
from experiments.configs.rewards import NavRewardConfig

CONFIG = ExperimentConfig(
    name="sac_nav",
    trainer="sac",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_class="experiments.envs.mdps.nav_heading.NavHeadingEnv",
        render_mode=None,
        env_kwargs=dict(
            d_heading=45.0,        # base-env default; degrees per decision
            action_frequency=10,   # decisions every 10 simulated seconds
            reward_config=NavRewardConfig(
                w_reach=10.0,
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
