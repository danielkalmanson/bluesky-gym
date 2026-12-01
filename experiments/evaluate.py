"""
Evaluate a trained experiment.

Examples:
    python -m experiments.evaluate --config sac_competition --episodes 20
    python -m experiments.evaluate --config ppo_multi_agent --episodes 12
    # watch the first 3 official scoring scenarios (seed 42)
    python -m experiments.evaluate --config sac_joint_cpa_band25_tanh_af20 \
        --model artifacts/sac_joint_cpa_band25_tanh_af20/checkpoints/ckpt_500000_steps.zip \
        --episodes 3 --seed 42 --render human
"""

import argparse

import numpy as np

from experiments.configs import get_config
from experiments.trainers.registry import get_trainer


def parse_args():
    parser = argparse.ArgumentParser(description="Evaluate a trained experiment.")
    parser.add_argument("--config", type=str, required=True)
    parser.add_argument("--episodes", type=int, default=10)
    parser.add_argument(
        "--render",
        type=str,
        default=None,
        choices=["human", "rgb_array"],
        help="Set render_mode for rollout (single-agent only).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Seed the first reset (later episodes continue its stream; 42 = the official "
             "scoring scenarios). Default: unseeded.",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Path to saved model (default: artifacts/<config_name>/model).",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    config = get_config(args.config)
    trainer = get_trainer(config)

    model = trainer.load(args.model)
    returns = trainer.evaluate(
        n_episodes=args.episodes,
        render_mode=args.render,
        model=model,
        seed=args.seed,
    )

    seed = "unseeded" if args.seed is None else f"seed {args.seed}"
    print(f"\n{config.name} — {args.episodes} episodes ({seed})")
    print(f"  mean return: {np.mean(returns):.2f} +/- {np.std(returns):.2f}")
    print(f"  min / max:   {np.min(returns):.2f} / {np.max(returns):.2f}")


if __name__ == "__main__":
    main()
