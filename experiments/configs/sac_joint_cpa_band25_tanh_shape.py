"""``sac_joint_cpa_band25_tanh`` + potential-based CPA shaping -- one change.

Env class ``JointCpaMissEnv`` -> ``JointCpaShapedEnv``: same observation (22
keys / 136 floats), action and speed band; the reward gains

    w_cpa_shaping * (gamma * phi(s') - phi(s)),
    phi = -sum_i exp(-max(tcpa_i, 0) / 300 s) * max(0, 1 - cpa_i / 6 NM)

over every other aircraft (``experiments/envs/mdps/joint_cpa.py``,
``JointRewardConfig``). ``w_cpa_shaping = 5`` matches ``w_intrusion_event``:
fully resolving an imminent head-on conflict is worth one intrusion event.

Why: ``sac_joint_cpa_band25_tanh.md`` found turn direction at chance (51.5% at
600k) although the network reads the miss-side key with the right sign (72%):
the learned directional steering is <= 0.04 action units, buried in ~10 deg of
heading chatter, and the only traffic signal is the intrusion penalty ~35
decisions after the turn that mattered. A test-time turn-away override (not
used: hand-written action rules are out of bounds) measured ~0.17 intrusions
per episode of headroom from direction alone. The shaping credits a
CPA-opening turn on the decision that makes it.

Fine-tune, not from scratch: start from ``sac_joint_cpa_band25_tanh``
``ckpt_600000`` (the recommended checkpoint). Hyperparameters come from that
zip. The init (``experiments/finetune_init_joint_cpa.py``) prefills the buffer
with the frozen 600k actor under this reward and warms the critics before any
actor update, and resets the step counter, so checkpoints count fine-tune steps::

    python -m experiments.finetune_init_joint_cpa
    python -m experiments.train --config sac_joint_cpa_band25_tanh_shape \\
        --resume artifacts/sac_joint_cpa_band25_tanh_shape_init

Budget 300k, eval every 50k (100 episodes, seed 43). Leading indicator: turn
agreement on seed 42; if it is still < 55% at 200k the idea is not working.
Judge against tanh 600k and hold-course on 1000 paired seed-42 episodes.
"""

import copy
import dataclasses

from experiments.configs.sac_joint_cpa_band25_tanh import CONFIG as TANH

CONFIG = copy.deepcopy(TANH)
CONFIG.name = "sac_joint_cpa_band25_tanh_shape"
CONFIG.env.env_class = "experiments.envs.mdps.joint_cpa.JointCpaShapedEnv"
CONFIG.env.env_kwargs["reward_config"] = dataclasses.replace(
    CONFIG.env.env_kwargs["reward_config"],
    w_cpa_shaping=5.0,
    shaping_radius_nm=6.0,
    shaping_tau_s=300.0,
    shaping_gamma=CONFIG.training.algo_kwargs["gamma"],
)
CONFIG.training.total_timesteps = 300_000
CONFIG.training.eval_freq = 50_000
