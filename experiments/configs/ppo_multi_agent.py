"""Shared-policy PPO on multi-agent CompetitionZooEnv — template config."""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig

CONFIG = ExperimentConfig(
    name="ppo_multi_agent",
    trainer="ppo_multi_agent",
    policy="MlpPolicy",
    env=EnvConfig(
        mode="multi_agent",
        n_agents=10,
        # env_class="experiments.envs.mdps.template_multi_agent.CustomCompetitionZooEnv",
        render_mode=None,
    ),
    training=TrainingConfig(
        total_timesteps=250_000,
        seed=0,
        learning_rate=3e-4,
        algo_kwargs=dict(
            n_steps=512,
            batch_size=128,
            gamma=0.99,
            gae_lambda=0.95,
            ent_coef=0.0,
            policy_kwargs=dict(net_arch=[64, 64]),
        ),
    ),
)
