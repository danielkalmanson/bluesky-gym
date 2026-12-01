"""Shared-policy SAC on the multi-agent competition env.

One SAC policy controls every agent. Each live agent's transition is one
replay-buffer entry, and after every env step the trainer runs one gradient
step per transition collected (the single-agent runs' update-to-data ratio).

Why a hand-written collection loop instead of ``model.learn`` on a SuperSuit
VecEnv: the zoo env removes an agent when it reaches its goal. SuperSuit's
``black_death`` keeps the slot alive with zero observations and zero reward.
That is harmless on-policy (PPO), but an off-policy buffer would fill with
fabricated transitions. Here a finished agent simply stops adding any.

Transitions:
  * ``done`` = terminated (goal reached), where the final obs is snapshotted
    before the aircraft is deleted.
  * Time-limit truncation is stored with ``done = False`` and its real next
    observation, so the critic bootstraps through it.

Initialization:
  * ``training.init_from["model"]`` loads a single-agent checkpoint (actor,
    critic, entropy coefficient) for a fine-tune. Otherwise the run starts
    fresh.
  * The buffer always starts empty, sized by ``algo_kwargs["buffer_size"]``.
  * Gradient updates begin after ``learning_starts`` transitions, collected by
    the loaded (stochastic) policy.

Every ``eval_freq`` transitions the model is checkpointed and two subprocess
evaluations start (BlueSky is a process-global singleton):
  * Multi-agent: ``experiments.eval_ma`` on ``eval_seed``.
  * Single-agent: ``experiments.eval_checkpoint`` with ``sa_eval_config``, so
    the fine-tune's effect on the single-agent track is tracked too.
The initial model is evaluated the same way as step 0.
"""

import csv
import os
import subprocess
import sys
import time

import gymnasium as gym
import numpy as np
import torch
from stable_baselines3 import SAC
from stable_baselines3.common.buffers import DictReplayBuffer
from stable_baselines3.common.logger import configure

from experiments.configs.base import ExperimentConfig
from experiments.envs.factory import import_object
from experiments.trainers.base import BaseTrainer, dump_run_config

# algo_kwargs keys this trainer consumes itself (never passed to SAC)
OWN_KEYS = ("sa_eval_config", "torch_threads", "grad_steps_per_transition")


class _SpaceStub(gym.Env):
    """Carries the per-agent spaces so SB3 can build / load the policy."""

    def __init__(self, observation_space, action_space):
        self.observation_space = observation_space
        self.action_space = action_space

    def reset(self, seed=None, options=None):
        raise RuntimeError("stub env: the trainer drives the zoo env itself")

    def step(self, action):
        raise RuntimeError("stub env: the trainer drives the zoo env itself")


def _one(obs):
    """A single agent's dict observation as an n_envs=1 batch."""
    return {k: np.asarray(v)[None] for k, v in obs.items()}


class SACMultiAgentTrainer(BaseTrainer):
    def __init__(self, config: ExperimentConfig):
        super().__init__(config)
        kw = dict(config.training.algo_kwargs)
        self.own = {k: kw.pop(k) for k in OWN_KEYS if k in kw}
        self.sac_kwargs = kw

    # ------------------------------------------------------------ plumbing
    def _make_training_env(self):
        cfg = self.config.env
        cls = import_object(cfg.env_class)
        return cls(render_mode=cfg.render_mode, n_agents=cfg.n_agents, **cfg.env_kwargs)

    def _stub(self, env):
        a = env.possible_agents[0]
        return _SpaceStub(env.observation_space(a), env.action_space(a))

    def create_model(self, env):
        return SAC(self.config.policy, self._stub(env), seed=self.config.training.seed,
                   learning_rate=self.config.training.learning_rate,
                   verbose=self.config.training.verbose, device="cpu", **self.sac_kwargs)

    def load_model(self, path: str, env):
        return SAC.load(path, env=self._stub(env), device="cpu")

    def rollout(self, model, n_episodes: int, seed: int | None = None) -> list[float]:
        raise NotImplementedError("use experiments.eval_ma")

    # ---------------------------------------------------------------- evals
    def _launch_evals(self, model_path, step):
        cfg = self.config
        out_dir = cfg.artifact_path("evals")
        os.makedirs(out_dir, exist_ok=True)
        env = dict(os.environ, OMP_NUM_THREADS="1")
        procs = []
        ma_csv = f"{out_dir}/ma_s{cfg.training.eval_seed}_{step}.csv"
        cmd = [sys.executable, "-m", "experiments.eval_ma",
               "--config", cfg.source_key or cfg.name, "--model", model_path,
               "--episodes", str(cfg.training.eval_episodes),
               "--seed", str(cfg.training.eval_seed), "--out", ma_csv]
        log = open(f"{out_dir}/ma_{step}.log", "w")
        procs.append(subprocess.Popen(cmd, stdout=log, stderr=log, env=env))
        sa_cfg = self.own.get("sa_eval_config")
        if sa_cfg:
            cmd = [sys.executable, "-m", "experiments.eval_checkpoint",
                   "--config", sa_cfg, "--model", model_path,
                   "--episodes", str(cfg.training.eval_episodes),
                   "--seed", str(cfg.training.eval_seed),
                   "--out", f"{out_dir}/sa_eval_log.csv", "--step", str(step)]
            log = open(f"{out_dir}/sa_{step}.log", "w")
            procs.append(subprocess.Popen(cmd, stdout=log, stderr=log, env=env))
        print(f"[eval] step {step}: launched MA + SA evals of {model_path}", flush=True)
        return procs

    # ---------------------------------------------------------------- train
    def train(self):
        cfg = self.config
        tc = cfg.training
        torch.set_num_threads(int(self.own.get("torch_threads", 2)))
        np.random.seed(tc.seed)
        torch.manual_seed(tc.seed)

        os.makedirs(cfg.artifact_path("checkpoints"), exist_ok=True)
        os.makedirs(f"{cfg.logs_dir}/{cfg.name}", exist_ok=True)
        dump_run_config(cfg, cfg.artifact_path("config.json"))

        env = self._make_training_env()
        init = tc.init_from.get("model")
        if init:
            model = self.load_model(init, env)
            print(f"Initialized from {init} (trained {model.num_timesteps:,} steps)")
        else:
            model = self.create_model(env)
        model.set_logger(configure(f"{cfg.logs_dir}/{cfg.name}/sb3", ["stdout", "csv"]))

        buffer_size = int(self.sac_kwargs.get("buffer_size", 200_000))
        batch_size = int(self.sac_kwargs.get("batch_size", model.batch_size))
        learning_starts = int(self.sac_kwargs.get("learning_starts", 10_000))
        ratio = float(self.own.get("grad_steps_per_transition", 1.0))
        stub = self._stub(env)
        rb = DictReplayBuffer(buffer_size, stub.observation_space, stub.action_space,
                              device="cpu", n_envs=1, handle_timeout_termination=False)
        model.replay_buffer = rb

        total = tc.total_timesteps
        procs = self._launch_evals(init, 0) if init and tc.eval_freq else []

        ep_log = open(f"{cfg.logs_dir}/{cfg.name}/training.csv", "w", newline="")
        ep_w = csv.writer(ep_log)
        ep_w.writerow(["transitions", "episode", "sim_time", "n_agents", "goal", "clean",
                       "intrusion_events", "intrusion_time", "time_in_restricted_area",
                       "time_outside_sector", "flight_time", "mean_return"])

        n_trans, episode, next_ckpt = 0, 0, tc.eval_freq or max(total // 10, 10_000)
        grad_debt = 0.0
        t0 = time.time()
        obs, _ = env.reset(seed=tc.seed)
        finals = []
        try:
            while n_trans < total:
                agents = list(env.agents)
                batch = {k: np.stack([obs[a][k] for a in agents]) for k in obs[agents[0]]}
                acts, _ = model.predict(batch, deterministic=False)
                acts = np.asarray(acts).reshape(len(agents), -1)
                nxt, rew, term, trunc, infos = env.step(dict(zip(agents, acts)))
                for i, a in enumerate(agents):
                    rb.add(_one(obs[a]), _one(nxt[a]), acts[i][None],
                           np.array([rew[a]], dtype=np.float32),
                           np.array([bool(term[a])]), [{}])
                    if term[a] or trunc[a]:
                        finals.append(infos[a])
                n_trans += len(agents)
                model.num_timesteps = n_trans
                obs = nxt

                if not env.agents:
                    episode += 1
                    self._log_episode(ep_w, n_trans, episode, env, finals)
                    finals = []
                    obs, _ = env.reset()

                if n_trans >= learning_starts:
                    grad_debt += len(agents) * ratio
                    steps = int(grad_debt)
                    if steps:
                        grad_debt -= steps
                        model._current_progress_remaining = 1.0 - n_trans / total
                        model.train(gradient_steps=steps, batch_size=batch_size)

                if n_trans >= next_ckpt:
                    path = cfg.artifact_path(f"checkpoints/ckpt_{next_ckpt}_steps")
                    model.save(path)
                    fps = n_trans / (time.time() - t0)
                    print(f"[ckpt] {n_trans:,} transitions, {episode} episodes, "
                          f"{fps:.0f} transitions/s", flush=True)
                    model.logger.record("time/transitions_per_s", fps)
                    model.logger.dump(n_trans)
                    if tc.eval_freq:
                        procs += self._launch_evals(path + ".zip", next_ckpt)
                    next_ckpt += tc.eval_freq or max(total // 10, 10_000)
                    ep_log.flush()
        except KeyboardInterrupt:
            print("\nTraining interrupted -- saving partial model.")

        model.save(cfg.artifact_path())
        ep_log.close()
        env.close()
        print(f"Saved model to {cfg.artifact_path()}.zip; waiting for evals", flush=True)
        for p in procs:
            p.wait()
        return cfg.artifact_path()

    @staticmethod
    def _log_episode(w, n_trans, episode, env, finals):
        if not finals:
            return
        f = lambda k: float(np.mean([r[k] for r in finals]))
        clean = float(np.mean([r["waypoint_reached"] == 1 and r["time_in_restricted_area"] == 0
                               and r["time_outside_sector"] == 0 for r in finals]))
        w.writerow([n_trans, episode, env.sim_time, len(finals), f("waypoint_reached"), clean,
                    f("intrusion_events"), f("intrusion_time"), f("time_in_restricted_area"),
                    f("time_outside_sector"), f("flight_time"), f("total_reward")])


def build(config: ExperimentConfig) -> SACMultiAgentTrainer:
    return SACMultiAgentTrainer(config)
