"""Stage 2b — the joint heading + speed MDP, warm-started from the heading policy.

Single-variable change against ``sac_joint_cpa``: **initialisation only**. The
observation (``JointCpaEnv``, 21 keys / 126 floats), the action (``Box(2)``
``[heading, speed]``, ``d_heading=20``, ``d_speed=19``), the reward (the
``sac_nav_arcs`` nav weights plus -0.5/s and -5/event for intrusions) and every
SAC hyperparameter are that config's, byte for byte. What changes is where the
weights start: instead of random, the run resumes from
``artifacts/sac_joint_cpa_warm_init/model.zip``, built by
``experiments/warmstart_joint_cpa.py`` from the current submission,
``sac_nav_arcs`` ``ckpt_400000``.

Why
---
``experiments/reports/sac_joint_cpa.md``: from scratch the joint policy lost
most of the navigation -- **88.3% goal / 55.4% clean** on the seed-42
first-1000 against arcs' **97.2% / 86.3%** -- and its nav plateau arrived at
~380-390k steps, 2.2x later than arcs'. A warm start begins *on* the arcs
policy: at step 0 its heading output equals arcs' on every state and its speed
output is exactly 0 (hold speed), so the nav metrics start at arcs' and the
question becomes whether training on the joint reward keeps them.

What the init is (details and measurements: ``experiments/handoffs/
joint-cpa-warmstart.md``)
--------------------------------------------------------------------------
- Arcs weights copied **by observation key**: SB3's ``CombinedExtractor``
  concatenates Dict keys in sorted order, so the four ``intruder_*`` keys land
  in the middle of the feature vector. Their input columns start at zero.
- Speed head: ``mu`` row zero (action tanh(0) = 0), ``log_std`` weights zero,
  bias ``ln 0.5`` -- see the handoff for why 0.5.
- Critics: the speed-action input column starts at zero, then 4k critic-only
  updates on 100k transitions from the frozen, stochastic converted actor
  (which also fill the replay buffer) move Q from the nav reward's level to the
  intrusion-priced one. Longer is worse: with no actor maximising, clipped
  double-Q underestimation compounds (held-out Q-MC -56 at 20k, -96 at 100k).
- ``log_ent_coef`` carried over from arcs; ``target_entropy`` -2 (SB3 "auto"
  for a 2-D action, as in ``sac_joint_cpa``). Actor and entropy optimizers
  start fresh; ``num_timesteps`` starts at 0, so ``ckpt_<N>_steps`` counts
  warm-run steps.

What a 10k-step probe already shows
-----------------------------------
Resumed for 10k steps and scored on 50 seed-7000 episodes, the init's
98% goal / 82% clean / 1138 s fell to 88% / 68% / 1667 s, with speed bang-bang
at the envelope edges (32.5% of decisions at vmin, 17.2% at vmax). That is the
from-scratch run's 1M-step end state (30.2% / 24.2%), already at 10k. With the speed output zeroed the
heading head alone scores 96% / 76% / 1358 s, so most of the damage is
speed. The warm start preserves navigation at step 0, not under this reward.
Judge the run on its first 50k eval before letting it continue.

What it cannot fix
------------------
The report's binding constraint is the **observation**: CPA, TCPA and the
current bearing are mirror-symmetric in which side an intruder will pass, so
turn direction relative to a conflict sat at chance (49.9%). Initialisation
does not add information; expect intrusions to stay near hold-course's 1.127
events at best.

Budget: 500k additional steps, eval every 50k (100 episodes, seed 43). The
report (recommendation 6) caps a joint run at 500k because its nav plateau
was ~400-500k from scratch; a warm start begins at the plateau arcs reached, so
500k is a ceiling, not a target, and the first 100k are the informative part.

Launch (after building the init; the warmstart module docstring has the
command):

    python -m experiments.train --config sac_joint_cpa_warm \\
        --resume artifacts/sac_joint_cpa_warm_init --timesteps 500000

Pass the *directory*: ``train.py`` checks that the ``--resume`` path exists
as written, so ``.../model`` (no ``.zip``) is rejected, and ``.../model.zip``
loads without its replay buffer (the buffer is looked up as
``<path>_replay_buffer.pkl``).

Hyperparameters on a resume come from the zip, not from ``algo_kwargs`` below;
they are listed here so the config records them, and the warmstart script
asserts they match the zip it writes.

Checkpoint selection caveat, as for ``sac_joint_cpa``: ``best_model.zip`` is
picked on clean-goal rate, which ignores intrusions. Choose from
``eval_log.csv`` and confirm on >=500 paired seed-42 episodes.
"""

from experiments.configs.base import EnvConfig, ExperimentConfig, TrainingConfig
from experiments.configs.rewards import JointRewardConfig

CONFIG = ExperimentConfig(
    name="sac_joint_cpa_warm",
    trainer="sac",
    policy="MultiInputPolicy",
    env=EnvConfig(
        mode="single_agent",
        env_class="experiments.envs.mdps.joint_cpa.JointCpaEnv",
        render_mode=None,
        env_kwargs=dict(
            d_heading=20.0,            # as sac_joint_cpa (and sac_nav_arcs)
            d_speed=19.0,              # as sac_joint_cpa
            action_frequency=10,
            tangent_buffer_km=0.0,     # as sac_joint_cpa (and sac_nav_arcs)
            cpa_sort_by="tcpa",
            reward_config=JointRewardConfig(
                w_reach=50.0,              # every weight as sac_joint_cpa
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
        total_timesteps=500_000,       # additional steps on top of the init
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
