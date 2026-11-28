"""``sac_joint_cpa_miss`` + a speed band -- the sweep after the miss-side run.

Same env (``JointCpaMissEnv``), reward, nav weights and ``d_speed`` (19 kt per
10 s decision) as ``sac_joint_cpa_miss``; the one change is ``spd_band_kt``,
which clips the commanded CAS to ``cruise + (lo, hi)`` (cruise = 291.6 kt).

Why: ``sac_joint_cpa`` used the full 130-317 kt envelope bang-bang (27-39% of
decisions at vmin, 25-36% at vmax, 1-2% near cruise); its timeouts were vmin
loiters (59% of their steps at 130 kt), and in the warm-start probes the speed
action alone took nav from 98/82 to 88/68 in 10k steps. A band removes the
slow-loiter mode while keeping some speed authority for conflicts.

The upper edge is ``+25`` in every variant because that is already OpenAP's
vmax (316.8 kt); only the lower edge is swept:

  ``sac_joint_cpa_band25``   266.6-316.6 kt
  ``sac_joint_cpa_band50``   241.6-316.6 kt
  ``sac_joint_cpa_band100``  191.6-316.6 kt

Budget 500k (the from-scratch joint run plateaued by ~1.0-1.3M on nav, much
earlier on intrusions). Compare each against ``sac_joint_cpa_miss`` at its
500k checkpoint, on >= 1000 paired seed-42 episodes; ``best_model.zip`` is
picked on clean-goal rate only.
"""

import copy

from experiments.configs.sac_joint_cpa_miss import CONFIG as MISS


def make(lo_kt, hi_kt=25.0):
    cfg = copy.deepcopy(MISS)
    cfg.name = f"sac_joint_cpa_band{int(-lo_kt)}"
    cfg.env.env_kwargs["spd_band_kt"] = (float(lo_kt), float(hi_kt))
    cfg.training.total_timesteps = 500_000
    return cfg


BAND25 = make(-25.0)
BAND50 = make(-50.0)
BAND100 = make(-100.0)
