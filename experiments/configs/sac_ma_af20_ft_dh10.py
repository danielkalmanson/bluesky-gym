"""``sac_ma_af20_ft`` ckpt 400k fine-tuned with 10 deg turns -- one change: ``d_heading`` 40 -> 10.

Why: the 400k policy swings left-right on 82% of decisions (lag-1 action
autocorrelation -0.61, about 21 deg per 20 s decision, the same in free flight
and in conflicts). Each aircraft turns about 1100 deg per episode for about 50
deg net. Step 0 (zero-shot, first 100 seed-42 MA episodes, no training) showed
the swing is over-correction, i.e. too much loop gain. Shrinking the turn
removes it with no loss on the scored metrics:

  d_heading      40      30      25      20
  reversal       82%     75%     66%     55%
  lag-1 autocorr -0.61   -0.47   -0.25   -0.04
  intrusions     0.658   0.594   0.612   0.608
  goal           98.8%   98.6%   98.3%   99.2%

This run goes further: 10 deg per 20 s decision (0.5 deg/s), and trains at
that turn size so the policy can re-learn its avoidance gains for it. Risk:
much less turning room, since a 90 deg avoidance takes 3 minutes. Step 0 of
this run is the zero-shot 10 deg number on seed 43.

Everything else as ``sac_ma_af20_ft``: the per-agent JointCpaMissZooEnv,
20 s cadence, d_speed 38 kt, band25, gamma 0.9801 (from the loaded model),
the same reward. Training seed 2, so the scenarios are new. Budget 400k
transitions, eval every 100k on seed 43. The SA eval uses
``sac_joint_cpa_band25_tanh_af20_dh10`` (af20's single-agent MDP with the same
10 deg turn), so both tracks are measured with the action this run trains with.
"""

import copy

from experiments.configs.sac_joint_cpa_band25_tanh_af import AF20
from experiments.configs.sac_ma_af20_ft import CONFIG as FT

INIT = "artifacts/sac_ma_af20_ft/checkpoints/ckpt_400000_steps.zip"
D_HEADING = 10.0

# single-agent eval twin: af20 with the same turn size
SA_DH10 = copy.deepcopy(AF20)
SA_DH10.name = "sac_joint_cpa_band25_tanh_af20_dh10"
SA_DH10.env.env_kwargs["d_heading"] = D_HEADING

CONFIG = copy.deepcopy(FT)
CONFIG.name = "sac_ma_af20_ft_dh10"
CONFIG.env.env_kwargs["d_heading"] = D_HEADING
CONFIG.training.init_from = {"model": INIT}
CONFIG.training.seed = 2
CONFIG.training.total_timesteps = 400_000
CONFIG.training.algo_kwargs["sa_eval_config"] = SA_DH10.name
