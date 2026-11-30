"""Shared-policy multi-agent fine-tune of ``sac_joint_cpa_band25_tanh_af20`` ckpt 500k.

Gate 2 (``experiments/reports/gate2_seed42.md``) left two candidates for the
multi-agent track, each strong where the other is weak. Seed 42, 1000 episodes:

  * af20 500k zero-shot: the best traffic so far, 0.729 intrusions (hold 0.877,
    -0.147). Goal 96.8%, flight 1155 s.
  * ``sac_ma_tanh_ft`` (10 s cadence): goal 98.4-98.8%, flight 1024-1029 s, but
    only 0.83-0.87 intrusions. It plateaued by about 400k transitions: 1M more
    changed nothing but RA time.

af20's traffic gain comes from persistence: each turn is held 20 s, so the net
heading change per 30 s is 19 deg against tanh's 14 deg. Turn direction is still
chance. The tanh fine-tune's gains are goal rate and flight time, exactly af20's
weak points, and most came within the first 200-400k transitions. Starting from
af20 keeps the persistence.

One change from ``sac_ma_tanh_ft``: the init checkpoint and its MDP. The env is
af20's, ported per agent (``JointCpaMissZooEnv``): ``action_frequency`` 20,
``d_heading`` 40 deg, ``d_speed`` 38 kt. gamma 0.9801 comes with the loaded
model. Budget 400k transitions (each covers 20 simulated s, twice a 10 s
transition). Evals every 100k on seed 43, MA plus SA (af20's single-agent
MDP), with step 0 = the init checkpoint. Risk to watch: like the tanh
fine-tune, it may trade traffic for obstacles. af20 500k stays the fallback.
"""

import copy

from experiments.configs.sac_joint_cpa_band25_tanh_af import AF20
from experiments.configs.sac_ma_tanh_ft import CONFIG as FT

INIT = "artifacts/sac_joint_cpa_band25_tanh_af20/checkpoints/ckpt_500000_steps.zip"

CONFIG = copy.deepcopy(AF20)
CONFIG.name = "sac_ma_af20_ft"
CONFIG.trainer = FT.trainer
CONFIG.env.mode = FT.env.mode
CONFIG.env.env_class = FT.env.env_class
CONFIG.env.n_agents = FT.env.n_agents
CONFIG.training.init_from = {"model": INIT}
CONFIG.training.total_timesteps = 400_000
CONFIG.training.eval_freq = 100_000
CONFIG.training.eval_episodes = 100
CONFIG.training.eval_seed = 43
CONFIG.training.algo_kwargs.update(
    buffer_size=200_000,
    learning_starts=10_000,
    sa_eval_config="sac_joint_cpa_band25_tanh_af20",
    torch_threads=3,
    grad_steps_per_transition=1.0,
)
