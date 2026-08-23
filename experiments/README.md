# Experiments

Your personal workspace for custom MDPs, training runs, and evaluation.
This folder is intentionally separate from the library code in `bluesky_gym/`.

## Layout

```
experiments/
├── configs/          # One file per experiment (hyperparameters, env choice)
├── envs/
│   ├── factory.py    # Builds single-/multi-agent envs from an EnvConfig
│   └── mdps/         # One file per custom MDP variant (see mdps/README.md)
├── trainers/         # One file per algorithm (SAC, PPO, multi-agent PPO, …)
├── train.py          # Train:  python -m experiments.train --config sac_competition
└── evaluate.py       # Eval:   python -m experiments.evaluate --config sac_competition
```

Artifacts (checkpoints, logs) are written outside this folder:

- `artifacts/<config_name>/` — saved models
- `logs/<config_name>/` — CSV training logs

Both paths are gitignored.

## Quick start

1. Copy a template in `envs/mdps/` (single- or multi-agent) to a new file and
   implement the hooks (override `_get_obs`, `_get_reward`, …). See
   `envs/mdps/README.md` — each MDP variant is its own file, never overwritten.
2. Point a config's `env.env_class` at your new MDP class.
3. Duplicate a config in `configs/` if you need new hyperparameters.
4. Train:

```bash
python -m experiments.train --config sac_competition
python -m experiments.train --config ppo_multi_agent --timesteps 250000
```

5. Evaluate:

```bash
python -m experiments.evaluate --config sac_competition --episodes 20
python -m experiments.evaluate --config sac_competition --episodes 1000 --render human
```

6. For official competition scoring, wire the same env/model into
   `scripts/evaluate_competition.py` (see that file's EDIT block).

## What a run records

Every run writes `artifacts/<name>/config.json` before the first step: the
resolved config after CLI overrides, plus a UTC timestamp and the git commit.
That file is the answer to "what were the weights on this run?" months later —
read it rather than the MDP source, which will have moved on. A `--resume` keeps
the original record instead of overwriting it, since SB3 takes hyperparameters
from the checkpoint.

For this to mean anything, **anything that changes the MDP belongs in a config,
not in a module constant**. Reward weights and the clearance band live in
`configs/rewards.py` as dataclasses; env knobs like `d_heading` and
`action_frequency` go in `EnvConfig.env_kwargs`:

```python
env_kwargs=dict(
    d_heading=20.0,
    action_frequency=10,
    reward_config=NavRewardConfig(w_reach=50.0, clearance_band_km=5.0),
),
```

`sac_nav` (baseline) and `sac_nav_dh20` (reduced turn authority, stronger goal
bonus) differ only in that block — a diff between two config files, not two
states of `nav_heading.py`.

## Retraining a variant under a new name

For a throwaway probe, override the run name — no new config file needed:

```bash
python -m experiments.train --config sac_nav --name sac_nav_probe
```

Artifacts and logs go to `artifacts/sac_nav_probe/` and `logs/sac_nav_probe/`;
the original `sac_nav` run is left untouched. `--name` composes with the other
flags, and `--resume` then targets the renamed run.

Write a real config file once a variant is worth keeping. `--name` relabels the
output and `config.json` captures the config, but neither records *why* you
changed it — that belongs in the config file's docstring.

## Continuing a run

`--resume` picks a saved model back up instead of starting from scratch.
`--timesteps` then means *additional* steps, and the step counter, learning-rate
schedule and replay buffer all carry over:

```bash
python -m experiments.train --config sac_nav --timesteps 200000   # first 200k
python -m experiments.train --config sac_nav --resume --timesteps 200000  # 200k more
```

Bare `--resume` reuses the config's own `artifacts/<name>/`; pass a path to
continue someone else's run (`--resume artifacts/sac_nav_v1`). Equivalent to
setting `resume_from` in the config.

Two things matter for off-policy algorithms (SAC):

- The **replay buffer is saved beside the model** as
  `<model>_replay_buffer.pkl`, because SB3 does not put it in the zip. Resuming
  without it means the first updates run against a nearly empty buffer, which
  usually undoes the progress you were trying to keep. Delete the file only if
  you *want* fresh data (e.g. after changing the reward).
- **Hyperparameters come from the checkpoint**, not the config — SB3 stores them
  in the zip. Changing `net_arch` or the observation keys means a new run, not a
  resume.

The old log is never overwritten: a resumed run writes
`logs/<name>/training_from_<step>.csv` alongside the original `training.csv`.

`--resume` also works for `concurrent_competition`, restoring every head from
`artifacts/<name>/<head>.zip` plus its buffer. That is different from
`init_from`, which pulls individual heads out of *separate* runs; `init_from`
wins where both name the same head.

## Concurrent multi-policy training

`envs/mdps/multi_policy.py` runs a **heading policy and a speed policy on the
same aircraft in one shared rollout** — each sees its own observation slice and
earns its own reward, but both learn from the same sim steps. Because BlueSky is
a process-global singleton, rollout throughput is the bottleneck no matter what,
so sharing one rollout between two learners roughly halves the sim time and
removes the train/eval distribution shift you get from training the heads
separately.

Each head can also be trained **on its own first**, which is the easiest way to
see how one control axis behaves in isolation:

| Config | Learns | Other axis is… |
| --- | --- | --- |
| `sac_nav` | heading | uncontrolled — holds scenario cruise speed |
| `sac_speed` | speed | scripted "fly direct to the goal" heading |
| `concurrent_competition` | both | the other learning policy |

```bash
python -m experiments.train --config sac_nav --timesteps 200000
python -m experiments.evaluate --config sac_nav --episodes 20 --render human

python -m experiments.train --config sac_speed --timesteps 200000
python -m experiments.evaluate --config sac_speed --episodes 20

python -m experiments.train --config concurrent_competition       # both, one rollout
python -m experiments.evaluate --config concurrent_competition --episodes 20
```

The scored metrics in `info` are the same fixed set in all three envs, so
`intrusion_events` from a `sac_speed` run is directly comparable to the same
number from a concurrent run.

To carry the pretrained heads into the concurrent run, set `init_from` in the
config — each head's replay buffer is restored too when one was saved beside it
(heads left out start from scratch):

```python
training=TrainingConfig(
    init_from={"nav": "artifacts/sac_nav/model",
               "speed": "artifacts/sac_speed/model"},
)
```

Each head is saved separately as `artifacts/<config_name>/<head>.zip`. To add a
third control head: give it an MDP module exposing `OBS_KEYS` / `select_obs` /
`reward`, add it to `MultiPolicyCompetitionEnv.HEADS` (insertion order defines
the action-vector layout), and widen `_get_action`.

## Adding a new algorithm

1. Add `trainers/my_algorithm.py` with a class that subclasses `BaseTrainer`.
2. Register it in `trainers/registry.py`.
3. Add `configs/my_algorithm_competition.py` pointing at the new trainer.

## Adding a new experiment config

Copy an existing file in `configs/`, change `name` and hyperparameters, and
register it in `configs/__init__.py`.
