"""Stage 1c — quadratic clearance ramp plus a clear-path-to-goal signal.

Variant of ``sac_nav_dh20`` (its `d_heading=20` / `w_reach=50` are kept). Two
changes, both aimed at the same defect: the shipped policy has learned a
veer-away-when-an-obstacle-is-near reflex instead of a route. Joining the
per-scenario geometric floor (visibility graph) to the per-episode paths of
``ckpt_700000`` over 1000 seed-42 episodes:

    clean flights, clear line  (n=421)   detour   3.66%  vs floor  -4.01%   +7.7 pp
    clean flights, blocked line(n=349)   detour  32.54%  vs floor   7.15%  +25.4 pp

It routes 4.5x wider than the optimum around a blocked line, deadlocks entirely
on 4.8% of episodes (clearing the obstacle channels at those states restores
goal-seeking from 54.5% to 88.6%), and still clips edges on 17.9%. Over- and
under-avoidance are the same defect.

``w_clearance`` -0.2 -> -1.0 with ``clearance_exponent`` 1.0 -> 2.0
    Reshapes rather than strengthens the ramp. Against the shipped linear
    profile the new one is *cheaper* beyond 4 km -- where the policy already
    over-avoids -- crosses over at 4 km, and is 4.6x steeper at 0.4 km, which is
    where entries actually happen (mean reported margin one decision before
    entry: 0.38 km, 100% of entries inside 1.5 km). A 10-decision skim at 0.4 km
    goes -1.84 -> -8.46 against a -46.9 cost for entering; a clean episode pays
    -0.9, against the -12.24 that made the 15 km band drag in the first run.

``w_path_blocked`` 0.0 -> -0.15, with ``path_to_goal_clear`` added to the
observation
    The observation had no way to express whether a corridor is passable, only
    where five obstacles are; the obstacles merge into multi-part blobs on ~30%
    of scenarios, so passability is genuinely hard to infer from distance and
    bearing alone. The reward term charges per decision spent with the direct
    line blocked, so the pressure is to *resolve* a blockage promptly rather
    than veer around it indefinitely. Weight anchored to the measured blockage
    length: hold-course sits blocked for a median 56 decisions, so -0.15 puts a
    typical blocked episode at about -8, comparable to the progress signal
    (+6.23) and to the mean restricted-area penalty (-13.6), and well under the
    +50 goal bonus. Near an edge the clearance term dominates it 5.6x, so it
    should not buy speed by cutting corners.

Note this is not potential-based: it biases the policy toward clearing the line
early, which is the intent, not a neutral shaping term.

The added observation key changes the observation space, so ``sac_nav_dh20``
checkpoints cannot be loaded against this config -- it trains from scratch.
"""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig
from experiments.configs.rewards import NavRewardConfig

CONFIG = ExperimentConfig(
    name="sac_nav_clearpath",
    trainer="sac",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_class="experiments.envs.mdps.nav_heading.NavHeadingEnv",
        render_mode=None,
        env_kwargs=dict(
            d_heading=20.0,          # as sac_nav_dh20
            action_frequency=10,
            reward_config=NavRewardConfig(
                w_reach=50.0,        # as sac_nav_dh20
                clearance_band_km=5.0,
                w_clearance=-1.0,        # changed from -0.2
                clearance_exponent=2.0,  # changed from 1.0 (linear)
                w_path_blocked=-0.15,    # new term
            ),
        ),
    ),
    training=TrainingConfig(
        total_timesteps=1_000_000,
        seed=0,
        learning_rate=3e-4,
        algo_kwargs=dict(
            buffer_size=100_000,
            batch_size=256,
            gamma=0.99,
            tau=0.005,
        ),
    ),
)
