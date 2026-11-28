"""
Fine-tune init for a reward change on an existing joint-CPA checkpoint.

Builds ``artifacts/<config>_init/`` for ``python -m experiments.train
--config <config> --resume artifacts/<config>_init``. Default: the 600k
``sac_joint_cpa_band25_tanh`` checkpoint under ``sac_joint_cpa_band25_tanh_shape``
(same observation and action, new reward)::

    python -m experiments.finetune_init_joint_cpa
    python -m experiments.train --config sac_joint_cpa_band25_tanh_shape \\
        --resume artifacts/sac_joint_cpa_band25_tanh_shape_init

Why an init instead of a bare ``--resume`` of the checkpoint:

- A checkpoint zip has no replay buffer, and its ``num_timesteps`` (600k) is far
  past ``learning_starts``, so SB3 would start gradient steps on a buffer of a
  few transitions. The init prefills ``--prefill-steps`` transitions from the
  frozen, *stochastic* source actor under the *new* reward.
- The critics were fit to the old reward. ``--critic-steps`` critic-only SAC
  updates (actor and entropy coefficient frozen; ``critic_warmup`` from
  ``warmstart_joint_cpa``, which keeps the warm-up short for the reason given
  there) recalibrate them before the actor sees a gradient.
- ``num_timesteps`` is reset to 0 so checkpoints and evals count fine-tune steps.

Seeds: prefill from ``--seed`` (default 1000), held-out from ``--seed + 1000``,
disjoint from 42 (reporting) and 43 (training-time eval). Writes
``model.zip``, ``model_replay_buffer.pkl`` and ``finetune_init.json``.
"""

import argparse
import json
import os
import time

import torch

from experiments.configs import get_config
from experiments.trainers.registry import get_trainer
from experiments.warmstart_joint_cpa import (
    Rollouts, _held_out_tensors, critic_stats, critic_warmup, summarise_episodes,
)

SOURCE = "artifacts/sac_joint_cpa_band25_tanh/checkpoints/ckpt_600000_steps"
CONFIG = "sac_joint_cpa_band25_tanh_shape"


def parse_args():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--source", default=SOURCE, help="checkpoint, with or without .zip")
    p.add_argument("--config", default=CONFIG)
    p.add_argument("--out", default=None, help="default artifacts/<config>_init")
    p.add_argument("--prefill-steps", type=int, default=20_000)
    p.add_argument("--heldout-steps", type=int, default=4_000)
    p.add_argument("--critic-steps", type=int, default=4_000)
    p.add_argument("--log-every", type=int, default=1_000)
    p.add_argument("--seed", type=int, default=1000)
    p.add_argument("--threads", type=int, default=2)
    return p.parse_args()


def main():
    a = parse_args()
    torch.set_num_threads(a.threads)
    source = a.source[:-4] if a.source.endswith(".zip") else a.source
    cfg = get_config(a.config)
    out = a.out or f"{cfg.artifacts_dir}/{cfg.name}_init"
    os.makedirs(out, exist_ok=True)

    trainer = get_trainer(cfg)
    env = trainer._make_training_env()
    model = trainer.load_model(source, env)
    print(f"loaded {source} at {model.num_timesteps:,} steps into {cfg.env.env_class}", flush=True)
    assert model.replay_buffer.size() == 0
    record = {"source": source, "config": a.config, "env_class": cfg.env.env_class,
              "source_num_timesteps": int(model.num_timesteps), "args": vars(a)}

    roll = Rollouts(model)
    t0 = time.time()
    print(f"held-out: {a.heldout_steps:,} steps, seed {a.seed + 1000}", flush=True)
    held_run = roll.run(a.heldout_steps, a.seed + 1000, into_buffer=False)
    held = _held_out_tensors(model, held_run["transitions"], model.gamma)
    print(f"prefill: {a.prefill_steps:,} steps, seed {a.seed}", flush=True)
    fill = roll.run(a.prefill_steps, a.seed, into_buffer=True)
    record["prefill"] = {"buffer_size": int(model.replay_buffer.size()),
                         "steps_per_s": fill["steps_per_s"],
                         "episodes": summarise_episodes(fill["episodes"], fill["cas_kt"])}
    record["heldout_episodes"] = summarise_episodes(held_run["episodes"], held_run["cas_kt"])
    print(f"collected in {time.time() - t0:.0f}s: {record['prefill']['episodes']}", flush=True)

    record["critic_curve"] = critic_warmup(model, a.critic_steps, held, log_every=a.log_every)

    model.num_timesteps = 0
    model._episode_num = 0
    model.save(f"{out}/model")
    model.save_replay_buffer(f"{out}/model_replay_buffer.pkl")
    with open(f"{out}/finetune_init.json", "w") as fh:
        json.dump(record, fh, indent=2, default=float)
    env.close()
    print(f"saved {out}/model.zip + replay buffer ({model.replay_buffer.size():,}); "
          f"{time.time() - t0:.0f}s total", flush=True)


if __name__ == "__main__":
    main()
