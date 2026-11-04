"""Stage 1d — obstacles as ARCS: a single-variable ablation of the observation.

Variant of ``sac_nav_dh20``, which remains the best model produced so far
(94.9% goal, 1224 s, 77.0% clean on the official seed-42 first-1000). The reward
and the action mapping are byte-for-byte that run's: ``d_heading=20``,
``w_reach=50``, ``w_clearance=-0.2`` *linear*, ``clearance_band_km=5.0``,
``w_path_blocked=0``. The only thing that changes is the observation.

Why this and not more reward engineering
----------------------------------------
Three consecutive runs changed the reward and went sideways on the metric that
matters — clean-goal share 77.3% -> 77.0% -> 74.4%. The diagnosis for why is
measured, not guessed: ``PolygonObstacleObservation`` encodes each restricted
area as its *nearest point*, while the nearest obstacle subtends a median 36 deg
half-width. A tangent is therefore not computable from the observation, and
neither is a gap between two obstacles.

The headroom is large and it is not geometric. Against a visibility-graph
optimum the shipped policy carries **+28.14 pp** of excess path on blocked-line
scenarios, while a crude one-step tangent heuristic carries **+6.90 pp** — a
heuristic beats four runs of training by ~21 pp because it can see obstacle
extent and the policy cannot. The geometric ceiling on clean goals is 99.8%
against the current 77.0%.

``NavArcsEnv`` adds five keys (25 floats): the two tangent bearings per obstacle
as cos/sin, plus the subtended angle. Obstacles become intervals, so locating a
gap becomes a union over blocked arcs — a computation that is not expressible
over nearest-point bearings at any network size. See
``experiments/envs/mdps/nav_arcs.py`` for the derivation and the rejected
alternatives (a fixed ray fan misses gaps narrower than its spacing, and 52% of
states have a gap narrower than 22.5 deg).

Evaluation during training
--------------------------
``eval_freq=100_000`` evaluates every checkpoint on 100 episodes of **seed 43**
in a subprocess, and copies the winner to ``artifacts/sac_nav_arcs/best_model.zip``.
Seed 43 rather than 42 because selecting on the episodes you then report
inflates the reported goal rate by +1.6 to +2.6 pp (measured on sac_nav_dh20,
where the 200-episode selection sweep turned out to be the first 200 episodes of
the 1000-episode confirmation run). Report on seed 42 separately.

The observation space differs from every previous run, so no earlier checkpoint
loads against this config — it trains from scratch.
"""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig
from experiments.configs.rewards import NavRewardConfig

CONFIG = ExperimentConfig(
    name="sac_nav_arcs",
    trainer="sac",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_class="experiments.envs.mdps.nav_arcs.NavArcsEnv",
        render_mode=None,
        env_kwargs=dict(
            d_heading=20.0,          # as sac_nav_dh20
            action_frequency=10,
            reward_config=NavRewardConfig(
                w_reach=50.0,            # as sac_nav_dh20
                clearance_band_km=5.0,   # as sac_nav_dh20
                w_clearance=-0.2,        # back to dh20's LINEAR ramp
                clearance_exponent=1.0,  # (sac_nav_clearpath's 2.0 measured worse)
                w_path_blocked=0.0,      # (its binary bit measured worse too)
            ),
        ),
    ),
    training=TrainingConfig(
        total_timesteps=1_000_000,
        seed=0,
        learning_rate=3e-4,
        eval_freq=100_000,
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
