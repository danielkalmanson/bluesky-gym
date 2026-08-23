"""Concurrent SAC — heading and speed policies sharing one rollout.

The nav head runs on ``NavRewardConfig`` defaults (``sac_nav`` baseline). To
compose a head pretrained under a variant, copy that config's ``d_heading`` and
``reward_config`` into ``env_kwargs`` below — a head trained at 20 deg/decision
sees a different action scale at 45.
"""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig

CONFIG = ExperimentConfig(
    name="concurrent_competition",
    trainer="concurrent_sac",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_class="experiments.envs.mdps.multi_policy.MultiPolicyCompetitionEnv",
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
            learning_starts=1_000,
            gamma=0.99,
            tau=0.005,
        ),
    ),
)
