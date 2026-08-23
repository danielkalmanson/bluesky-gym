"""SAC on single-agent CompetitionEnv — template config."""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig

CONFIG = ExperimentConfig(
    name="sac_competition",
    trainer="sac",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_id="CompetitionEnv-v0",
        # env_class="experiments.envs.mdps.template_single_agent.CustomCompetitionEnv",
        render_mode=None,
        # wrappers=["gymnasium.wrappers.FlattenObservation"],
        # policy becomes "MlpPolicy" when using FlattenObservation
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
