"""
Train an experiment config.

Examples:
    python -m experiments.train --config sac_competition
    python -m experiments.train --config ppo_multi_agent --timesteps 250000
    python -m experiments.train --list
"""

import argparse
import os

from experiments.configs import CONFIGS, get_config
from experiments.trainers.registry import get_trainer


def parse_args():
    parser = argparse.ArgumentParser(description="Train a BlueSky-Gym experiment.")
    parser.add_argument(
        "--config",
        type=str,
        help="Config name (see experiments/configs/).",
    )
    parser.add_argument(
        "--timesteps",
        type=int,
        default=None,
        help="Override total_timesteps from the config.",
    )
    parser.add_argument(
        "--name",
        type=str,
        default=None,
        metavar="RUN",
        help="Override the run name. Artifacts and logs go to artifacts/<RUN>/ "
             "and logs/<RUN>/, so a retrained variant does not overwrite the "
             "existing run.",
    )
    parser.add_argument(
        "--resume",
        nargs="?",
        const=True,
        default=None,
        metavar="PATH",
        help="Continue training a saved model rather than starting fresh. Bare "
             "--resume picks up this config's own artifacts/<name>/; pass a path "
             "to resume from another run. --timesteps then means additional steps.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available configs and exit.",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    if args.list:
        print("Available configs:")
        for name in sorted(CONFIGS):
            cfg = CONFIGS[name]
            print(f"  {name:20s}  trainer={cfg.trainer}  env={cfg.env.mode}")
        return

    if not args.config:
        raise SystemExit("Pass --config <name> or --list. See experiments/README.md.")

    config = get_config(args.config)
    # Applied before --resume so that flag targets the renamed run's directory.
    if args.name:
        config.name = args.name
    if args.timesteps is not None:
        config.training.total_timesteps = args.timesteps

    if args.resume is not None:
        run_dir = f"{config.artifacts_dir}/{config.name}"
        path = run_dir if args.resume is True else args.resume
        # The trainer wants a run directory or a model path *without* .zip:
        # SB3 appends .zip on load, and the replay buffer is looked up as
        # <path>_replay_buffer.pkl, so a "model.zip" path would silently
        # resume without its buffer.
        if path.endswith(".zip"):
            path = path[:-len(".zip")]
        if not (os.path.isdir(path) or os.path.exists(path + ".zip")):
            raise SystemExit(f"Nothing to resume: neither {path}/ nor {path}.zip "
                             "exists. Train the config first.")
        config.training.resume_from = path

    trainer = get_trainer(config)
    verb = "Resuming" if config.training.resume_from else "Training"
    print(f"{verb} {config.name} for {config.training.total_timesteps:,} steps …")
    trainer.train()


if __name__ == "__main__":
    main()
