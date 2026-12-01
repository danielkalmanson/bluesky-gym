"""SAC trainer for single-agent Gymnasium envs."""

import numpy as np
from stable_baselines3 import SAC

from experiments.configs.base import ExperimentConfig
from experiments.envs.factory import make_single_agent_env
from experiments.trainers.base import BaseTrainer


class SACTrainer(BaseTrainer):
    def __init__(self, config: ExperimentConfig):
        super().__init__(config)
        self.algo_kwargs = dict(
            learning_rate=config.training.learning_rate,
            verbose=config.training.verbose,
            **config.training.algo_kwargs,
        )

    def _make_training_env(self):
        return make_single_agent_env(self.config.env)

    def create_model(self, env):
        return SAC(
            self.config.policy,
            env,
            seed=self.config.training.seed,
            **self.algo_kwargs,
        )

    def load_model(self, path: str, env):
        return SAC.load(path, env=env)

    def rollout(self, model, n_episodes: int, seed: int | None = None) -> list[float]:
        env = make_single_agent_env(self.config.env)
        returns = []

        for ep in range(n_episodes):
            obs, _ = env.reset(seed=seed if ep == 0 else None)
            done = truncated = False
            total = 0.0
            while not (done or truncated):
                action, _ = model.predict(obs, deterministic=True)
                obs, reward, done, truncated, _ = env.step(action)
                total += reward
            returns.append(total)

        env.close()
        return returns


def build(config: ExperimentConfig) -> SACTrainer:
    return SACTrainer(config)
