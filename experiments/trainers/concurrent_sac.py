"""
Concurrent SAC — one shared rollout, one independent SAC per control head.

Each head gets its own observation slice, its own reward and its own replay
buffer; they act together on one env, so both learn from the same sim steps.
SAC is off-policy, which is what makes this simple: we drive the rollout
ourselves, hand each head its transition, and call ``model.train()`` directly
instead of using SB3's ``learn()`` loop.
"""

import csv
import os

import gymnasium as gym
import numpy as np
import torch
from gymnasium import spaces
from stable_baselines3 import SAC

from experiments.configs.base import ExperimentConfig
from experiments.envs.factory import import_object, make_single_agent_env
from experiments.trainers.base import (
    BaseTrainer, load_replay_buffer, save_replay_buffer,
)

HEAD_ACTION_SPACE = spaces.Box(-1.0, 1.0, shape=(1,), dtype=np.float64)

CSV_METRICS = ("waypoint_reached", "flight_time", "intrusion_events",
               "intrusion_time", "restricted_area_events", "sector_exit_events")


def _zeros_obs(space):
    return {k: np.zeros(s.shape, dtype=s.dtype) for k, s in space.spaces.items()}


def _batch(obs):
    """Add the n_envs axis SB3's replay buffer expects."""
    return {k: v[None, ...] for k, v in obs.items()}


class _SpaceOnlyEnv(gym.Env):
    """Minimal env exposing one head's spaces.

    SB3 cannot build a model from bare spaces — it needs an env. This one is
    never stepped: the real rollout is driven by the trainer.
    """

    def __init__(self, observation_space, action_space):
        self.observation_space = observation_space
        self.action_space = action_space

    def reset(self, *, seed=None, options=None):
        return _zeros_obs(self.observation_space), {}

    def step(self, action):
        return _zeros_obs(self.observation_space), 0.0, False, False, {}


class ConcurrentSACTrainer(BaseTrainer):
    """Independent SAC learners sharing one environment rollout."""

    def __init__(self, config: ExperimentConfig):
        super().__init__(config)
        # dict literal, not dict(): lets algo_kwargs override a default
        # instead of raising on a duplicate keyword
        self.algo_kwargs = {
            "learning_rate": config.training.learning_rate,
            "verbose": config.training.verbose,
            **config.training.algo_kwargs,
        }

    @property
    def heads(self):
        """{head name: MDP class}, resolved without constructing the env."""
        return import_object(self.config.env.env_class).HEADS

    def _make_training_env(self):
        return make_single_agent_env(self.config.env)

    def _checkpoints(self) -> dict[str, str]:
        """{head: checkpoint} to start from.

        ``resume_from`` names a run directory holding one zip per head and
        continues that same run; ``init_from`` picks individual heads out of
        *other* runs (e.g. separately pretrained nav and speed) and takes
        precedence. Either way heads left unnamed start from scratch.
        """
        resume = self.config.training.resume_from
        paths = {}
        if resume:
            if not os.path.isdir(resume):
                raise ValueError(
                    f"Resuming {self.config.trainer!r} needs the run directory "
                    f"holding one zip per head, got {resume!r}")
            paths = {name: os.path.join(resume, name) for name in self.heads}
        return {**paths, **self.config.training.init_from}

    def create_model(self, env):
        """One SAC per head, each over that head's observation slice.

        A head with a checkpoint is restored along with its replay buffer when
        one was saved beside it, so an off-policy resume keeps its experience
        instead of relearning from an empty buffer.
        """
        full_space = env.observation_space
        checkpoints = self._checkpoints()
        models = {}

        for name, mdp in self.heads.items():
            head_space = spaces.Dict({k: full_space[k] for k in mdp.OBS_KEYS})
            stub = _SpaceOnlyEnv(head_space, HEAD_ACTION_SPACE)
            checkpoint = checkpoints.get(name)

            if checkpoint:
                model = SAC.load(checkpoint, env=stub)
                # follow this run's warmup, not the pretraining run's
                if "learning_starts" in self.algo_kwargs:
                    model.learning_starts = self.algo_kwargs["learning_starts"]
                restored = load_replay_buffer(model, checkpoint)
                note = (f"{model.replay_buffer.size():,} buffered transitions"
                        if restored else "no replay buffer found")
                print(f"head {name!r}: loaded {checkpoint} at "
                      f"{model.num_timesteps:,} steps ({note})")
            else:
                model = SAC("MultiInputPolicy", stub,
                            seed=self.config.training.seed, **self.algo_kwargs)
            models[name] = model

        return models

    def load_model(self, path: str, env=None):
        return SAC.load(path)

    def load(self, path: str | None = None):
        directory = path or f"{self.config.artifacts_dir}/{self.config.name}"
        return {name: self.load_model(os.path.join(directory, name))
                for name in self.heads}

    # ------------------------------------------------------------- rollout
    def _act(self, models, obs, deterministic, explore=False):
        """One action per head, assembled into the env's action vector.

        Warmup is gated on how much experience a head actually holds, not on
        the step index, so a resumed head with a restored buffer goes straight
        back to acting on-policy.
        """
        actions = {}
        for name, model in models.items():
            head_obs = self.heads[name].select_obs(obs)
            if explore and model.replay_buffer.size() <= model.learning_starts:
                actions[name] = model.action_space.sample()
            else:
                actions[name], _ = model.predict(head_obs, deterministic=deterministic)
        return actions

    def train(self):
        cfg = self.config
        np.random.seed(cfg.training.seed)
        torch.manual_seed(cfg.training.seed)

        env = self._make_training_env()
        env_cls = import_object(cfg.env.env_class)
        models = self.models = self.create_model(env)

        # Initializes each model's logger and counters; required before train().
        # On a resume the step counter carries over instead of restarting at 0.
        for model in models.values():
            model._setup_learn(cfg.training.total_timesteps,
                               reset_num_timesteps=not cfg.training.resume_from)

        os.makedirs(f"{cfg.artifacts_dir}/{cfg.name}", exist_ok=True)
        os.makedirs(f"{cfg.logs_dir}/{cfg.name}", exist_ok=True)

        obs, _ = env.reset(seed=cfg.training.seed)
        ep_returns = {name: 0.0 for name in models}
        ep_steps = 0
        episodes = []

        try:
            for step in range(1, cfg.training.total_timesteps + 1):
                actions = self._act(models, obs, deterministic=False, explore=True)
                next_obs, _, terminated, truncated, info = env.step(
                    env_cls.compose_action(actions))
                rewards = env.head_rewards
                ep_steps += 1

                for name, model in models.items():
                    mdp = self.heads[name]
                    # Action space is already [-1, 1], so SB3's scale_action is
                    # the identity — the raw action is what the buffer wants.
                    model.replay_buffer.add(
                        _batch(mdp.select_obs(obs)),
                        _batch(mdp.select_obs(next_obs)),
                        np.asarray(actions[name]).reshape(1, -1),
                        np.array([rewards[name]]),
                        np.array([terminated]),
                        [{"TimeLimit.truncated": truncated and not terminated}],
                    )
                    model.num_timesteps += 1
                    ep_returns[name] += rewards[name]

                    if model.replay_buffer.size() > model.learning_starts:
                        model.train(gradient_steps=model.gradient_steps,
                                    batch_size=model.batch_size)

                obs = next_obs
                if terminated or truncated:
                    episodes.append({
                        "episode": len(episodes),
                        "steps": ep_steps,
                        **{f"reward_{n}": r for n, r in ep_returns.items()},
                        **{k: info[k] for k in CSV_METRICS},
                    })
                    print(f"[ep {len(episodes):4d}] step {step:6d}  "
                          + "  ".join(f"{n}={r:8.2f}" for n, r in ep_returns.items())
                          + f"  reached={info['waypoint_reached']}"
                          f"  intrusions={info['intrusion_events']}")
                    obs, _ = env.reset()
                    ep_returns = {name: 0.0 for name in models}
                    ep_steps = 0
        except KeyboardInterrupt:
            print("\nTraining interrupted — saving partial models.")

        for name, model in models.items():
            path = f"{cfg.artifacts_dir}/{cfg.name}/{name}"
            model.save(path)
            save_replay_buffer(model, path)
        self._write_log(episodes)
        env.close()
        print(f"Saved {len(models)} head models to {cfg.artifacts_dir}/{cfg.name}/")
        return f"{cfg.artifacts_dir}/{cfg.name}"

    def rollout(self, models, n_episodes: int, seed: int | None = None) -> list[float]:
        """Roll out the composite policy; returns the summed per-episode reward."""
        env = self._make_training_env()
        env_cls = import_object(self.config.env.env_class)
        returns = []

        for ep in range(n_episodes):
            obs, _ = env.reset(seed=seed if ep == 0 else None)
            terminated = truncated = False
            total = 0.0
            while not (terminated or truncated):
                actions = self._act(models, obs, deterministic=True)
                obs, r, terminated, truncated, _ = env.step(
                    env_cls.compose_action(actions))
                total += r
            returns.append(total)

        env.close()
        return returns

    def _write_log(self, episodes):
        if not episodes:
            return
        path = f"{self.config.logs_dir}/{self.config.name}/training.csv"
        # a resume appends to the run's history rather than truncating it
        appending = bool(self.config.training.resume_from) and os.path.exists(path)
        with open(path, "a" if appending else "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(episodes[0]))
            if not appending:
                writer.writeheader()
            writer.writerows(episodes)
        print(f"wrote {len(episodes)} episodes to {path}")


def build(config: ExperimentConfig) -> ConcurrentSACTrainer:
    return ConcurrentSACTrainer(config)
