"""Stage 2 — one traffic-aware policy owning both actuators.

``JointCpaEnv`` (``experiments/envs/mdps/joint_cpa.py``): the ``sac_nav_arcs``
observation (17 keys) plus ``intruder_tcpa`` / ``intruder_cpa`` and the
bearing relative to own heading (``intruder_cos/sin_bearing``) per scripted
intruder (10 slots each), and the base env's ``[heading, speed]`` action.
Option 2 of ``experiments/reports/action_split_review.md``, which measured that
speed alone cannot carry the avoidance.

Kept from ``sac_nav_arcs`` so the nav side starts from the measured best:
``d_heading=20``, raw tangents (``tangent_buffer_km=0.0`` -- the 5 km buffer
lost, see ``sac_nav_arcs_buf.md``), and every nav reward weight.

Changed
-------
- ``d_speed`` 6.67 -> 19 kt/decision. BlueSky accelerates the A320 at ~1.9 kt/s,
  so 19 kt is exactly what one 10 s decision can realise; anything above it is
  clipped by the plant, anything below wastes authority (review, "d_speed sweep").
- Intrusion terms in the reward, priced like a restricted-area violation
  (``JointRewardConfig`` defaults: -0.5/s, -5/event).

Budget: 1M steps, eval every 50k (100 episodes, seed 43). Every nav run
converged by 100-175k and its final checkpoint lost to an earlier one, so the
long budget is there to see the full learning curve of the traffic terms, not
because the last checkpoint is expected to win.

Checkpoint selection caveat: ``SubprocessEvalCallback`` picks
``best_model.zip`` by *clean-goal rate*, which ignores intrusions. The eval CSV
records ``intrusion_events`` / ``intrusion_time`` per checkpoint -- choose from
those, not from ``best_model.zip``.

The observation space is new, so this trains from scratch.
"""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig
from experiments.configs.rewards import JointRewardConfig

CONFIG = ExperimentConfig(
    name="sac_joint_cpa",
    trainer="sac",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_class="experiments.envs.mdps.joint_cpa.JointCpaEnv",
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
