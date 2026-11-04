"""
Evaluate one saved checkpoint and append its scored metrics to a CSV.

Exists as a standalone process on purpose. BlueSky is a process-global
singleton, so a second env in the training process silently corrupts the first
(verified: the training aircraft's distance-to-goal jumps by a whole step).
``SubprocessEvalCallback`` therefore shells out to this module instead of using
SB3's ``EvalCallback``, which would build that second env.

Examples:
    python -m experiments.eval_checkpoint --config sac_nav_arcs \\
        --model artifacts/sac_nav_arcs/checkpoints/ckpt_100000_steps.zip \\
        --episodes 100 --seed 43 --out artifacts/sac_nav_arcs/eval_log.csv
"""

import argparse
import csv
import os

import numpy as np

from experiments.configs import get_config
from experiments.envs.factory import make_single_agent_env

FIELDS = [
    "step", "model", "episodes", "seed",
    "goal_rate", "flight_time", "intrusion_events", "intrusion_time",
    "restricted_area_events", "time_in_restricted_area",
    "sector_exit_events", "time_outside_sector",
    "clean_goal_rate", "mean_return",
]


def parse_args():
    p = argparse.ArgumentParser(description="Evaluate one checkpoint's scored metrics.")
    p.add_argument("--config", required=True)
    p.add_argument("--model", required=True, help="Path to a saved .zip")
    p.add_argument("--episodes", type=int, default=100)
    p.add_argument("--seed", type=int, default=43,
                   help="Set on the first reset only, then the stream continues. "
                        "Use a seed other than 42 for model selection so that "
                        "reporting on the official seed-42 episodes stays unbiased.")
    p.add_argument("--out", default=None, help="CSV to append a row to")
    p.add_argument("--step", type=int, default=None,
                   help="Training step this checkpoint came from (for the CSV)")
    return p.parse_args()


def evaluate(config, model_path, episodes, seed):
    """Deterministic rollouts; returns the mean of each scored metric."""
    from experiments.trainers.registry import get_trainer

    env = make_single_agent_env(config.env)
    model = get_trainer(config).load_model(model_path, env)

    rows = []
    for ep in range(episodes):
        obs, _ = env.reset(seed=seed if ep == 0 else None)
        done = truncated = False
        info = {}
        while not (done or truncated):
            action, _ = model.predict(obs, deterministic=True)
            obs, _, done, truncated, info = env.step(action)
        rows.append(info)
    env.close()

    def mean(k):
        return float(np.mean([r[k] for r in rows]))

    clean = float(np.mean([
        r["waypoint_reached"] == 1
        and r["time_in_restricted_area"] == 0
        and r["time_outside_sector"] == 0
        for r in rows
    ]))
    return {
        "goal_rate": mean("waypoint_reached"),
        "flight_time": mean("flight_time"),
        "intrusion_events": mean("intrusion_events"),
        "intrusion_time": mean("intrusion_time"),
        "restricted_area_events": mean("restricted_area_events"),
        "time_in_restricted_area": mean("time_in_restricted_area"),
        "sector_exit_events": mean("sector_exit_events"),
        "time_outside_sector": mean("time_outside_sector"),
        "clean_goal_rate": clean,
        "mean_return": mean("total_reward"),
    }


def main():
    args = parse_args()
    config = get_config(args.config)
    metrics = evaluate(config, args.model, args.episodes, args.seed)

    row = {
        "step": args.step if args.step is not None else -1,
        "model": args.model,
        "episodes": args.episodes,
        "seed": args.seed,
        **metrics,
    }
    print(f"{args.model}: goal {metrics['goal_rate']*100:.1f}%  "
          f"clean {metrics['clean_goal_rate']*100:.1f}%  "
          f"flight {metrics['flight_time']:.0f}s  "
          f"RA {metrics['time_in_restricted_area']:.1f}s")

    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        new = not os.path.exists(args.out)
        with open(args.out, "a", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            if new:
                w.writeheader()
            w.writerow(row)


if __name__ == "__main__":
    main()
