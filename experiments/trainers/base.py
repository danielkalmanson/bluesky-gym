"""Shared training utilities."""

import dataclasses
import json
import os
import subprocess
from abc import ABC, abstractmethod
from datetime import datetime, timezone

import numpy as np
import torch
from stable_baselines3.common.callbacks import CheckpointCallback

from bluesky_gym.utils.logger import CSVLoggerCallback
from experiments.trainers.callbacks import SubprocessEvalCallback
from experiments.configs.base import ExperimentConfig


def replay_buffer_path(model_path: str) -> str:
    """Companion file for a model's replay buffer — SB3 stores it separately."""
    return f"{model_path}_replay_buffer.pkl"


def save_replay_buffer(model, model_path: str) -> None:
    """Persist an off-policy model's replay buffer; no-op for on-policy ones."""
    if hasattr(model, "save_replay_buffer") and model.replay_buffer is not None:
        model.save_replay_buffer(replay_buffer_path(model_path))


def load_replay_buffer(model, model_path: str) -> bool:
    """Restore the buffer saved beside ``model_path``. True if one was found.

    Without it an off-policy resume starts against an almost-empty buffer and
    spends its first updates overfitting a handful of transitions.
    """
    path = replay_buffer_path(model_path)
    if hasattr(model, "load_replay_buffer") and os.path.exists(path):
        model.load_replay_buffer(path)
        return True
    return False


def _git_commit() -> str | None:
    """Short SHA of the working tree, or None outside a repo."""
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip() or None if out.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def dump_run_config(config: ExperimentConfig, path: str) -> None:
    """Write the resolved config to ``path`` as JSON.

    Written per run, after CLI overrides are applied, so ``artifacts/<run>/``
    records the exact reward weights, env kwargs and hyperparameters it was
    produced with -- the source files will have moved on by the time the run is
    analysed. Values that are not JSON-serialisable are stringified rather than
    dropped, so the record is never silently incomplete.
    """
    record = {
        "run": config.name,
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git_commit": _git_commit(),
        "config": dataclasses.asdict(config),
    }
    with open(path, "w") as fh:
        json.dump(record, fh, indent=2, sort_keys=True, default=repr)


def resolve_checkpoint(path: str, filename: str = "model") -> str:
    """Accept either a run directory or a full model path."""
    return os.path.join(path, filename) if os.path.isdir(path) else path


class BaseTrainer(ABC):
    """Common train / save / load flow for all algorithms."""

    def __init__(self, config: ExperimentConfig):
        self.config = config
        # CSVLoggerCallback truncates its file on open, so a resumed run writes
        # its own log rather than erasing the history it is continuing.
        self.log_filename = "training.csv"

    @abstractmethod
    def create_model(self, env):
        """Instantiate the SB3 model."""

    def build_callbacks(self):
        cfg = self.config
        os.makedirs(cfg.artifacts_dir + f"/{cfg.name}", exist_ok=True)
        os.makedirs(cfg.logs_dir + f"/{cfg.name}", exist_ok=True)

        # A resume keeps the original record; the model's hyperparameters come
        # from the checkpoint, not from this config (see resume()).
        config_path = cfg.artifact_path("config.json")
        if not (cfg.training.resume_from and os.path.exists(config_path)):
            dump_run_config(cfg, config_path)

        callbacks = [
            CSVLoggerCallback(cfg.logs_dir + f"/{cfg.name}/", self.log_filename),
            CheckpointCallback(
                save_freq=max(cfg.training.total_timesteps // 10, 10_000),
                save_path=cfg.artifact_path("checkpoints"),
                name_prefix="ckpt",
            ),
        ]
        if cfg.training.eval_freq:
            callbacks.append(SubprocessEvalCallback(
                cfg,
                eval_freq=cfg.training.eval_freq,
                n_episodes=cfg.training.eval_episodes,
                seed=cfg.training.eval_seed,
            ))
        return callbacks

    def train(self):
        cfg = self.config
        np.random.seed(cfg.training.seed)
        torch.manual_seed(cfg.training.seed)

        env = self._make_training_env()
        resume_from = cfg.training.resume_from
        model = self.resume(resume_from, env) if resume_from else self.create_model(env)
        callbacks = self.build_callbacks()

        try:
            model.learn(
                total_timesteps=cfg.training.total_timesteps,
                callback=callbacks,
                progress_bar=False,
                # On a resume SB3 adds num_timesteps to this total, so the value
                # means "train this many *more* steps"; keeping the counter also
                # keeps learning-rate schedules and logs continuous.
                reset_num_timesteps=not resume_from,
            )
        except KeyboardInterrupt:
            print("\nTraining interrupted — saving partial model.")

        model.save(cfg.artifact_path())
        save_replay_buffer(model, cfg.artifact_path())
        env.close()
        print(f"Saved model to {cfg.artifact_path()}.zip")
        return cfg.artifact_path()

    def resume(self, path: str, env):
        """Load a saved model to keep training it.

        Hyperparameters come from the checkpoint, not the config — SB3 stores
        them in the zip. Change of architecture means a fresh run.
        """
        path = resolve_checkpoint(path)
        model = self.load_model(path, env)

        if load_replay_buffer(model, path):
            note = f"{model.replay_buffer.size():,} buffered transitions"
        else:
            note = "no replay buffer found, refilling from scratch"
        self.log_filename = f"training_from_{model.num_timesteps}.csv"
        print(f"Resuming {path} at {model.num_timesteps:,} steps ({note})")
        return model

    @abstractmethod
    def _make_training_env(self):
        """Return the env (or VecEnv) passed to SB3."""

    def load(self, path: str | None = None):
        path = path or self.config.artifact_path()
        env = self._make_training_env()
        return self.load_model(path, env)

    @abstractmethod
    def load_model(self, path: str, env):
        """Load a saved SB3 model."""

    def evaluate(self, n_episodes: int = 10, render_mode: str | None = None, model=None,
                 seed: int | None = None):
        """Roll out a trained or supplied model and return per-episode returns.

        ``seed`` seeds the first reset only; later episodes continue that RNG
        stream, as in the official harness (seed 42 = the scored scenarios).
        """
        cfg = self.config
        if render_mode is not None:
            cfg.env.render_mode = render_mode

        if model is None:
            model = self.load()

        return self.rollout(model, n_episodes, seed=seed)

    @abstractmethod
    def rollout(self, model, n_episodes: int, seed: int | None = None) -> list[float]:
        """Run episodes and collect returns."""
