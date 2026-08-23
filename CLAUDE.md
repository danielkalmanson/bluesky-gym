# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

BlueSky-Gym is a Gymnasium-style RL library for air traffic management research, built on the
[BlueSky](https://github.com/TUDelft-CNS-ATM/bluesky) ATC simulator. This checkout is on the
**`AI4REAL-NET-Competition`** branch, which hosts a TU Delft / AI4REALNET RL competition: agents
control aircraft heading and speed to reach a goal while avoiding conflicts, static obstacles, and
sector exits, in a single-agent (`CompetitionEnv-v0`) and a multi-agent (`CompetitionZooEnv`,
PettingZoo `ParallelEnv`) environment. Read `docs/competition/COMPETITION.md` (rules/scoring) and
`docs/competition/GETTING_STARTED.md` (practical walkthrough) before making changes related to the
competition — they are the source of truth for what is fixed vs. competitor-tunable.

## Setup & commands

Managed with [uv](https://docs.astral.sh/uv/) (`uv.lock` present), but any virtualenv works.
Requires Python >= 3.10.

```bash
uv sync                              # create .venv from the lockfile
uv run python <script>.py            # or `.venv/bin/python <script>.py`
```

Two ways to run code depending on where it lives:
- Repo-root scripts (`test.py`, `test_zoo.py`, `train_zoo.py`): `python test.py`
- Anything under a package (`scripts/`, `experiments/`): run as a module from the repo root,
  e.g. `python -m scripts.evaluate_competition`, `python -m experiments.train --config sac_competition`

There is no automated test suite (no pytest config, no `tests/` dir). Correctness is checked via the
demo/eval scripts below — always exercise these manually after touching env/observation/action/scoring
code:

```bash
python test.py                                    # visual smoke test, single-agent competition env
python test_zoo.py                                 # visual smoke test, multi-agent competition env
SDL_VIDEODRIVER=dummy python test.py               # headless (no display)

python -m experiments.train --config sac_competition
python -m experiments.train --config ppo_multi_agent --timesteps 250000
python -m experiments.train --list                 # list available experiment configs

# official competition scoring (first 1000 episodes of seed 42)
python -m scripts.evaluate_competition --env sa
python -m scripts.evaluate_competition --env ma
python -m scripts.evaluate_competition --env sa --episodes 20   # quick check

python -m scripts.record_competition_gifs --env sa --seeds 1 2 3 4 5 --out reel.gif
```

## Architecture

### Layers

- **`core/`** — simulator-agnostic building blocks shared by both competition envs. No `bluesky_gym`
  imports (kept reusable by future packages).
  - `scenario.py` — `Scenario` dataclass (sector polygon, obstacles, agent start/goal, intruder
    routes) and `ScenarioGenerator`, which seeds a reproducible random episode from a
    `numpy.random.Generator`. Pure numpy/shapely, unit-testable without BlueSky. Generation math runs
    in a local flat-earth NM frame (x=north, y=east) around `center`, converted to lat/lon at the
    boundary.
  - `observations.py` — reusable observation-building blocks (`WaypointObservation`,
    `OwnAirspeedObservation`, `IntruderObservation`, `ObstacleObservation`,
    `SectorBoundaryObservation`) that read live BlueSky (`bs.traf`) state.
  - `actions.py` — maps normalized action vectors to BlueSky heading/speed commands
    (`HeadingAction`, `SpeedAction`, `combine_action_spaces`); supports both continuous and discrete
    action spaces.
  - `tools.py` — a **deliberate pure-Python copy** of BlueSky's `kwikqdrdist`. BlueSky silently swaps
    in compiled C geo functions when available, which don't match bit-for-bit. All *scored metric*
    computations (intrusions, distance-to-goal) must route through this copy for cross-machine
    reproducibility; competitor-owned observation code may use `bs.tools.geo` directly instead.
  - `rendering.py` — pygame-based top-down rendering shared by both envs.

- **`bluesky_gym/`** — the installable package (`envs/`, `wrappers/`, `utils/`).
  - `envs/competition_env.py` — `CompetitionEnv(gym.Env)`, the single-agent competition env.
  - `envs/*.py` (other files) — earlier, independent benchmark environments (`DescentEnv-v0`,
    `HorizontalCREnv-v0`, `VerticalCREnv-v0`, `SectorCREnv-v0`, `StaticObstacleEnv-v0`,
    `MergeEnv-v0`, `PlanWaypointEnv-v0`) — see `bluesky_gym/envs/README.md` for what each studies.
    These predate `core/` and are largely self-contained per-file.
  - `envs/common/functions.py` — shared geo helpers for the non-competition envs (e.g.
    `nm_to_latlong`).
  - `__init__.py` — `register_envs()` registers all Gymnasium env IDs; must be called once before
    `gym.make(...)`.
  - `wrappers/` — standard gym wrappers (`wind.py`, `uncertainty.py`) demonstrating how to layer
    behavior without subclassing.

- **`bluesky_zoo/`** — PettingZoo package. `competition/competition.py` defines
  `CompetitionZooEnv(ParallelEnv)`, the multi-agent counterpart to `CompetitionEnv`: every aircraft
  is an independently-controlled agent (no scripted intruders); an agent leaves `self.agents` (and
  its BlueSky aircraft is deleted) once it reaches its goal.

- **`experiments/`** — a gitignored-artifact, personal workspace for building on top of the library
  (kept separate from `bluesky_gym/` library code). `configs/` (one dataclass-based file per
  experiment) → `envs/factory.py` (builds the env + wrapper stack) → `trainers/` (one file per
  algorithm, all subclassing `trainers/base.py`, registered in `trainers/registry.py`) →
  `train.py` / `evaluate.py` as the CLI entry points. Artifacts land in `artifacts/<config_name>/`
  and `logs/<config_name>/` (both gitignored). To add an algorithm: subclass `BaseTrainer`, register
  it, and add a config pointing at it. To add a config: copy an existing one in `configs/`, rename,
  register in `configs/__init__.py`.

- **`scripts/`** — example training loops for the pre-competition benchmark envs, plus the two
  competition-facing entry points used for official deliverables:
  `evaluate_competition.py` (metrics over seed-42 episodes) and `record_competition_gifs.py`
  (submission video reel). Both have two clearly marked edit points (env builder, policy loader) —
  plug a custom env subclass/wrappers and trained model in there.

### The competition MDP contract

Both `CompetitionEnv` and `CompetitionZooEnv` expose the same three overridable hooks, each taking
an aircraft id so the same subclass logic works in both single- and multi-agent versions:

- `_get_obs(ac_id)` — observation `Dict`; rebuild `self.observation_space` in a subclass `__init__`
  if changed (horizontal information only — no altitude).
- `_get_reward(ac_id)` — reward is a pure training signal; it never affects scored metrics or
  termination.
- `_get_action(ac_id, action)` — maps policy output to heading/speed BlueSky commands; **heading +
  speed only**, no vertical/altitude actions (2-D is a hard competition constraint).

`_update_metrics` / `_get_info` (the objective score written to `info`) are **fixed and must not be
overridden** — see the metrics table in `docs/competition/COMPETITION.md`.

### Key invariants

- **BlueSky is a process-global singleton** — only one BlueSky-backed env can be active per process.
  This is why multi-agent training vectorizes via `pettingzoo_env_to_vec_env_v1` (one underlying
  `ParallelEnv`, N agent views), never `concat_vec_envs_v1` (which would spin up multiple envs
  against the same BlueSky instance). It also means tools that interleave two env instances (e.g.
  `pettingzoo.test.parallel_seed_test`) don't work here.
- Episode length is measured in **simulated time**, not env steps (`episode_time_limit`, default
  3000s; metric sampling fixed at 1s). This is why competition envs carry no `max_episode_steps`
  `TimeLimit` wrapper — changing `action_frequency` changes decision cadence without touching scoring
  resolution or the time budget.
- Evaluation is always on the **original scenario distribution** (`core/scenario.py`) at **seed 42**
  with fixed sizes (single-agent `n_intruders=10, n_obstacles=5`; multi-agent `n_agents=10,
  n_obstacles=5`) — training may use a custom/subclassed distribution, but reported metrics must come
  from the official generator via `scripts/evaluate_competition.py`.
