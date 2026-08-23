"""Stage 1b — SAC on the speed-only collision-avoidance MDP."""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig

CONFIG = ExperimentConfig(
    name="sac_speed",
    trainer="sac",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_class="experiments.envs.mdps.speed_avoid.SpeedAvoidEnv",
        render_mode=None,
        env_kwargs=dict(n_conflict_slots=5),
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
