"""
Shared-policy PPO for the multi-agent competition env.

Uses one underlying ParallelEnv with N agent views (required because BlueSky
is a process-global singleton).
"""

from stable_baselines3 import PPO

from experiments.configs.base import ExperimentConfig
from experiments.envs.factory import make_multi_agent_vec_env
from experiments.trainers.base import BaseTrainer


class PPOMultiAgentTrainer(BaseTrainer):
    def __init__(self, config: ExperimentConfig):
        super().__init__(config)
        self.algo_kwargs = dict(
            learning_rate=config.training.learning_rate,
            verbose=config.training.verbose,
            **config.training.algo_kwargs,
        )

    def _make_training_env(self):
        return make_multi_agent_vec_env(self.config.env)

    def create_model(self, env):
        return PPO(
            self.config.policy,
            env,
            seed=self.config.training.seed,
            **self.algo_kwargs,
        )

    def load_model(self, path: str, env):
        return PPO.load(path, env=env)

    def rollout(self, model, n_episodes: int, seed: int | None = None) -> list[float]:
        """Average per-agent episode return over completed sub-env episodes."""
        env = self._make_training_env()
        returns = []
        if seed is not None:
            env.seed(seed)
        obs = env.reset()

        while len(returns) < n_episodes:
            actions, _ = model.predict(obs, deterministic=True)
            obs, _, _, infos = env.step(actions)
            for info in infos:
                if "episode" in info:
                    returns.append(info["episode"]["r"])

        env.close()
        return returns


def build(config: ExperimentConfig) -> PPOMultiAgentTrainer:
    return PPOMultiAgentTrainer(config)
