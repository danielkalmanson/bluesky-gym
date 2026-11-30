"""Eval-only: ``sac_ma_af20_ft``'s MDP with 20 deg turns -- one change: ``d_heading`` 40 -> 20.

The deployment setting for ``artifacts/sac_ma_af20_ft/checkpoints/ckpt_400000_steps.zip``.
The model is not retrained. ``d_heading`` is the action mapping's maximum relative
heading change per 20 s decision; at 40 the policy over-corrects and swings left-right
(lag-1 heading-action autocorrelation -0.61), at 20 the swing is gone (-0.01).
Seed 42, first 1000 episodes, paired vs 40 deg: intrusions -0.018 [-0.038, +0.002],
goal +0.6 pp, flight -27 s, RA time +4.9 s, clean -1.4 pp
(experiments/reports/sac_ma_af20_ft_dh10.md).

    python -m experiments.eval_ma --config sac_ma_af20_ft_dh20 \\
        --model artifacts/sac_ma_af20_ft/checkpoints/ckpt_400000_steps.zip --episodes 3 --render human
"""

import copy

from experiments.configs.sac_ma_af20_ft import CONFIG as FT

MODEL = "artifacts/sac_ma_af20_ft/checkpoints/ckpt_400000_steps.zip"

CONFIG = copy.deepcopy(FT)
CONFIG.name = "sac_ma_af20_ft_dh20"
CONFIG.env.env_kwargs["d_heading"] = 20.0
