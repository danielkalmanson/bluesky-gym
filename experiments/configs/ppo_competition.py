"""PPO on single-agent CompetitionEnv — template config."""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig

CONFIG = ExperimentConfig(
    name="ppo_competition",
    trainer="ppo",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_id="CompetitionEnv-v0",
        # env_class="experiments.envs.mdps.template_single_agent.CustomCompetitionEnv",
        render_mode=None,
    ),
    training=TrainingConfig(
        total_timesteps=1_000_000,
        seed=0,
        learning_rate=3e-4,
        algo_kwargs=dict(
            n_steps=2048,
            batch_size=64,
            gamma=0.99,
            gae_lambda=0.95,
            ent_coef=0.0,
            policy_kwargs=dict(net_arch=[256, 256]),
        ),
    ),
)
