"""Shared-policy multi-agent fine-tune of ``sac_joint_cpa_band25_tanh`` ckpt 600k.

Plan C of the 2026-11-27 strategy doc, started because gate 1 passed
(``experiments/reports/ma_zeroshot.md``). Zero-shot on the multi-agent env,
tanh 600k has 0.825 intrusions against arcs 400k at 1.262 and hold-course at
0.877. That is the first network to beat hold on events, by only 6%.
Clean goal is 67% (arcs 87%) and RA time 43 s.

One change from zero-shot: keep training the same actor/critic, now on
``CompetitionZooEnv`` with every agent running the policy (``trainers/sac_ma.py``).
The MDP is the tanh one, ported per agent (``envs/mdps/joint_cpa_ma.py``):
22-key observation, ``[heading, speed]`` action, band25, the same
``JointRewardConfig``. The other 9 agents fill CPA slots in place of the
scripted intruders, and the 10th slot is always absent. The question is
whether learning against reactive copies of itself turns the 6% edge into a
real one. Single-agent intruders never react; here both sides of every
conflict do.

Intrusions are symmetric in the zoo env: one A-B conflict charges both
agents' rewards, so both sides of a conflict are penalized for it.

Budget 600k transitions (one per live agent per decision, about 550
episodes), 1 gradient step per transition as in single-agent, buffer 200k.
Updates start after 10k transitions from the loaded stochastic policy, so the
first updates do not overfit a near-empty buffer. Every 100k: MA eval on
seed 43 (100 episodes = 1000 agent-episodes) and SA eval on seed 43 (100
episodes, tanh's single-agent MDP), so that the single-agent track can see any
regression. The init checkpoint is evaluated the same way as step 0. Confirm
any pick on seed 42 (``experiments/eval_ma.py``, 1000 episodes).
"""

import copy

from experiments.configs.sac_joint_cpa_band25_tanh import CONFIG as TANH

INIT = "artifacts/sac_joint_cpa_band25_tanh/checkpoints/ckpt_600000_steps.zip"

CONFIG = copy.deepcopy(TANH)
CONFIG.name = "sac_ma_tanh_ft"
CONFIG.trainer = "sac_ma"
CONFIG.env.mode = "multi_agent"
CONFIG.env.env_class = "experiments.envs.mdps.joint_cpa_ma.JointCpaMissZooEnv"
CONFIG.env.n_agents = 10
CONFIG.training.init_from = {"model": INIT}
CONFIG.training.total_timesteps = 600_000
CONFIG.training.eval_freq = 100_000
CONFIG.training.eval_episodes = 100
CONFIG.training.eval_seed = 43
CONFIG.training.algo_kwargs.update(
    buffer_size=200_000,
    learning_starts=10_000,
    sa_eval_config="sac_joint_cpa_band25_tanh",
    torch_threads=3,
    grad_steps_per_transition=1.0,
)
