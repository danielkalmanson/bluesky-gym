# Competition MDP reference

Working notes on the API surface of `CompetitionEnv` / `CompetitionZooEnv` —
what the hooks actually receive and what they are allowed to do.

## `ac_id` — a BlueSky callsign string

`ac_id` is **not** an action id. It is the aircraft callsign string BlueSky uses
to index its traffic arrays:

- Controlled agents: `"KL001"`, `"KL002"`, … (`core/scenario.py:87-93`,
  `agent_callsigns`).
- Scripted intruders (single-agent only): `"AC1"`, `"AC2"`, …
  (`core/scenario.py:348`). They never pass through the MDP hooks.
- `bs.traf.id2idx(ac_id)` converts it to the integer row index used to slice
  `bs.traf.lat[idx]`, `bs.traf.hdg[idx]`, `bs.traf.cas[idx]`, … Every
  observation/action/reward helper starts with this lookup.

Single-agent: hooks are called once per step with the one ego callsign
(`self.agent`). Multi-agent: `ac_id` **is** the PettingZoo agent id — the same
string is the dict key in `actions`/`observations`/`rewards`, the entry in
`self.agents`, and the BlueSky callsign.

## `action` — normalized `[-1, 1]` deltas

Default action space is `Box(-1.0, 1.0, shape=(2,), dtype=float64)`, built by
`combine_action_spaces([HeadingAction, SpeedAction])` (`core/actions.py:25-42`).

| Index | Meaning | Mapping (`core/actions.py`) |
| --- | --- | --- |
| `action[0]` | heading | `new_hdg = hdg + a * d_heading` (default 45°) → `HDG <ac_id> <hdg>` |
| `action[1]` | speed | `new_spd = cas + a * d_speed` (default ≈6.67 kt) → `SPD <ac_id> <spd>` |

Both are **relative deltas off the current state**, not absolute targets —
`[0, 0]` means "hold heading and speed".

`core/actions.py` also ships `n_discrete=N` on every action class
(→ `Discrete(2N+1)`, index `N` = no change, `MultiDiscrete` when combined), but
neither competition env wires it up — as shipped both are continuous Box only.

## `_get_action(ac_id, action) -> None`

Called **once per `step()`, before the sim advances** (`competition_env.py:245`).
Its return value is discarded — the hook exists purely for the side effect of
pushing commands into BlueSky. If it issues no command, the aircraft keeps
flying on whatever it was last told.

After it returns, `step()` runs `action_frequency` × 1 s sim steps, calling the
(fixed) `_update_metrics` on each, then builds obs/reward.

## `observation_space` — a `spaces.Dict`

Assembled at `competition_env.py:125-131` by merging the `.space()` dicts of five
components from `core/observations.py`. With competition sizes
(`n_intruders=10`, `n_obstacles=5`) the 19 keys are:

| Key | Shape | Source component |
| --- | --- | --- |
| `cos_drift`, `sin_drift`, `waypoint_distance` | (1,) | `WaypointObservation` |
| `airspeed` | (1,) | `OwnAirspeedObservation` |
| `x_r`, `y_r`, `vx_r`, `vy_r`, `cos_track`, `sin_track`, `intruder_distance` | (10,) | `IntruderObservation` |
| `obstacle_distance`, `obstacle_cos_bearing`, `obstacle_sin_bearing`, `obstacle_radius` | (5,) | `ObstacleObservation` |
| `sector_point_distance`, `sector_point_cos_bearing`, `sector_point_sin_bearing` | (12,) | `SectorBoundaryObservation` |
| `inside_sector` | (1,) | `SectorBoundaryObservation` |

Flattened: 61 static-geometry dims + 70 intruder dims = 131.

The base `_get_obs` does **no feature engineering of its own** — it just calls
the five components and merges their dicts. All the sorting (by distance / tcpa
/ dcpa), zero-padding to fixed slots, normalization, body-frame rotation and
cos/sin encoding happens inside each component's `observe()`.

Change the observation → rebuild `self.observation_space` in your subclass
`__init__`. Same rule for `action_space` if you change the action shape.

## Metrics and the reward baseline

`_update_metrics` maintains `self.metrics[ac_id]` with these keys — this is the
**fixed, scored** layer, do not override it or `_get_info`:

```
total_reward, flight_time, waypoint_reached,
intrusion_events, intrusion_time,
sector_exit_events, time_outside_sector,
restricted_area_events, time_in_restricted_area
```

`step()` snapshots `self._reward_baseline = dict(self.metrics[agent])` **before**
the sim loop, so `_get_reward` can compute per-step metric deltas
(`m[k] - base[k]`). Using deltas rather than absolute values is what makes a
reward **`action_frequency`-invariant** — copy that pattern.

Terminal conditions (also fixed): `terminated = waypoint_reached` (within 5 km),
`truncated = flight_time >= episode_time_limit` (3000 simulated seconds).

## Hook call order

```
reset():  _init_metrics → _update_metrics(dt=0) → _get_obs → _get_info
step():   _get_action → [sim step × action_frequency → _update_metrics] →
          _get_obs → _get_reward → _get_info
```

`_get_action` always precedes `_get_reward` inside a step — useful for stashing
"before" quantities (e.g. distance to goal) for progress-based shaping.
