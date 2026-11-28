"""``sac_ma_tanh_ft`` continued from its final checkpoint -- one change: more budget.

At 600k the first run's seed-43 MA evals were still improving on obstacles:
clean goal 63 -> 69 -> 75 -> 74 -> 77 -> 79 -> 81%, RA time 46 -> 22 s (levelling
off). Traffic was not improving: intrusions 0.86 -> 0.84 -> 0.91 -> 0.94 -> 0.99 ->
0.98 -> 0.89, intrusion time 67 -> 75 s. This run asks whether more training is
still improving clean goal, and whether intrusions recover once the obstacle
terms saturate.

Everything is as in ``sac_ma_tanh_ft`` except:
  * init: its ``ckpt_600000_steps`` (actor, critic, entropy coefficient and all
    three optimizer states are in the zip). The replay buffer was not saved,
    so it refills: 10k transitions from the loaded stochastic policy before
    updates resume. The 200k buffer only ever held the last ~200k anyway.
  * training seed 1 (was 0), so the scenario stream does not replay the first
    run's 564 episodes.
  * budget 1M transitions (cumulative 1.6M).

Eval steps in ``artifacts/sac_ma_tanh_ft_cont/evals`` count from this run's
start: step N here is cumulative transition 600k + N. Step 0 re-evaluates the
init checkpoint (same as the first run's step 600000).
"""

import copy

from experiments.configs.sac_ma_tanh_ft import CONFIG as FT

INIT = "artifacts/sac_ma_tanh_ft/checkpoints/ckpt_600000_steps.zip"

CONFIG = copy.deepcopy(FT)
CONFIG.name = "sac_ma_tanh_ft_cont"
CONFIG.training.init_from = {"model": INIT}
CONFIG.training.seed = 1
CONFIG.training.total_timesteps = 1_000_000
