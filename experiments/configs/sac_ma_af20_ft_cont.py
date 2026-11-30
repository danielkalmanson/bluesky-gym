"""``sac_ma_af20_ft`` continued from its final checkpoint -- one change: more budget.

At 400k transitions, the first run's seed-43 MA evals were still improving on
navigation with traffic held:

  * goal 95.9 -> 98.1%
  * clean 76.9 -> 84.1%
  * RA time 28 -> 11 s
  * flight 1201 -> 1115 s
  * intrusions 0.758 -> 0.704

Unlike ``sac_ma_tanh_ft``, it had not plateaued.

Everything is as in ``sac_ma_af20_ft`` except:

  * init: its ``ckpt_400000_steps`` (actor, critic, entropy coefficient and the
    three optimizer states). The replay buffer was not saved and refills: 10k
    transitions from the loaded stochastic policy before updates resume.
  * training seed 1 (was 0), so the scenario stream does not replay the first
    run's 720 episodes.
  * budget 600k transitions (cumulative 1M).

Eval steps in ``artifacts/sac_ma_af20_ft_cont/evals`` count from this run's
start: step N here is cumulative transition 400k + N. Step 0 re-evaluates the
init checkpoint, and should reproduce the first run's step 400000.
"""

import copy

from experiments.configs.sac_ma_af20_ft import CONFIG as FT

INIT = "artifacts/sac_ma_af20_ft/checkpoints/ckpt_400000_steps.zip"

CONFIG = copy.deepcopy(FT)
CONFIG.name = "sac_ma_af20_ft_cont"
CONFIG.training.init_from = {"model": INIT}
CONFIG.training.seed = 1
CONFIG.training.total_timesteps = 600_000
