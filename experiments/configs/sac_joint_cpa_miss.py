"""``sac_joint_cpa`` + the miss-side observation -- one change.

``JointCpaMissEnv`` (``experiments/envs/mdps/joint_cpa.py``) adds
``intruder_miss_side`` per slot: where the other aircraft will be at the CPA,
on own heading's right axis (> 0: passes on our right). ``sac_joint_cpa``
turned the miss-opening way on only 49.9% of conflict decisions because its
four traffic keys are mirror-symmetric in the miss side; every report since
(``sac_joint_cpa.md``, ``sac_joint_cpa_2m.md``, the warm-start handoff) names
this as the blocker. Checked before training: on 234 seed-42 encounters the
predicted side matched the side actually observed at closest approach 99.1%.

Everything else is ``sac_joint_cpa``: action (+-19 kt / +-20 deg per 10 s,
full 130-317 kt envelope), reward, nav weights, budget (1M), eval cadence.
The speed band is the *next* run, on top of this one.

One confound, not a design change: ``core/actions.py`` now uses BlueSky's own
knot (1/0.514444) instead of 1.94384, so hold-speed commands no longer bleed
~0.001 kt. ``sac_joint_cpa`` trained with the old constant.

Checkpoint selection: ``best_model.zip`` is picked on clean-goal rate only --
choose from the eval CSV's intrusion columns, then confirm on >= 1000 seed-42
episodes.

New observation space (22 keys / 136 floats), so this trains from scratch.
"""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig
from experiments.configs.rewards import JointRewardConfig

CONFIG = ExperimentConfig(
    name="sac_joint_cpa_miss",
    trainer="sac",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_class="experiments.envs.mdps.joint_cpa.JointCpaMissEnv",
        render_mode=None,
        env_kwargs=dict(
            d_heading=20.0,            # as sac_nav_arcs
            d_speed=19.0,              # acceleration-limited authority per 10 s
            action_frequency=10,
            tangent_buffer_km=0.0,     # as sac_nav_arcs
            cpa_sort_by="tcpa",
            reward_config=JointRewardConfig(
                w_reach=50.0,              # nav weights as sac_nav_arcs
                clearance_band_km=5.0,
                w_clearance=-0.2,
                clearance_exponent=1.0,
                w_path_blocked=0.0,
                w_intrusion_time=-0.5,
                w_intrusion_event=-5.0,
            ),
        ),
    ),
    training=TrainingConfig(
        total_timesteps=1_000_000,
        seed=0,
        learning_rate=3e-4,
        eval_freq=50_000,
        eval_episodes=100,
        eval_seed=43,
        algo_kwargs=dict(
            buffer_size=100_000,
            batch_size=256,
            gamma=0.99,
            tau=0.005,
        ),
    ),
)
