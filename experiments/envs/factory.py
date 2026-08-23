"""Central env factory — the single place to wire env class + wrappers."""

import importlib

import bluesky_gym
import gymnasium as gym

from experiments.configs.base import EnvConfig


def import_object(dotted_path: str):
    module_path, _, attr = dotted_path.rpartition(".")
    module = importlib.import_module(module_path)
    return getattr(module, attr)


def make_single_agent_env(cfg: EnvConfig):
    """Build a Gymnasium env for single-agent training or evaluation."""
    bluesky_gym.register_envs()

    if cfg.env_class:
        env_cls = import_object(cfg.env_class)
        env = env_cls(render_mode=cfg.render_mode, **cfg.env_kwargs)
    else:
        env = gym.make(cfg.env_id, render_mode=cfg.render_mode, **cfg.env_kwargs)

    for wrapper_path in cfg.wrappers:
        wrapper_cls = import_object(wrapper_path)
        env = wrapper_cls(env)

    return env


def make_multi_agent_vec_env(cfg: EnvConfig):
    """Build the SuperSuit vector env used by multi-agent trainers."""
    import supersuit as ss
    from gymnasium import spaces
    from pettingzoo.utils import BaseParallelWrapper
    from stable_baselines3.common.vec_env import VecMonitor
    from supersuit.vector.sb3_vector_wrapper import SB3VecEnvWrapper

    class FlattenObs(BaseParallelWrapper):
        """Flatten each agent's Dict observation into a 1-D Box."""

        def __init__(self, env):
            super().__init__(env)
            self._flat = {
                agent: spaces.flatten_space(env.observation_space(agent))
                for agent in env.possible_agents
            }

        def observation_space(self, agent):
            return self._flat[agent]

        def _flatten(self, observations):
            return {
                agent: spaces.flatten(self.env.observation_space(agent), obs)
                for agent, obs in observations.items()
            }

        def reset(self, seed=None, options=None):
            observations, infos = self.env.reset(seed=seed, options=options)
            return self._flatten(observations), infos

        def step(self, actions):
            observations, rewards, terminations, truncations, infos = self.env.step(actions)
            return self._flatten(observations), rewards, terminations, truncations, infos

    if cfg.env_class:
        env_cls = import_object(cfg.env_class)
        env = env_cls(render_mode=cfg.render_mode, n_agents=cfg.n_agents, **cfg.env_kwargs)
    else:
        from bluesky_zoo.competition_v0 import CompetitionZooEnv

        env = CompetitionZooEnv(render_mode=cfg.render_mode, n_agents=cfg.n_agents, **cfg.env_kwargs)

    env = FlattenObs(env)
    env = ss.black_death_v3(env)
    env = ss.pettingzoo_env_to_vec_env_v1(env)
    env = SB3VecEnvWrapper(env)
    return VecMonitor(env)


def make_env(cfg: EnvConfig):
    if cfg.mode == "single_agent":
        return make_single_agent_env(cfg)
    if cfg.mode == "multi_agent":
        return make_multi_agent_vec_env(cfg)
    raise ValueError(f"Unknown env mode: {cfg.mode!r}")
