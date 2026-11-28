"""Map trainer names to builder functions."""

from experiments.configs.base import ExperimentConfig
from experiments.trainers import concurrent_sac, ppo, ppo_multi_agent, sac, sac_ma

TRAINERS = {
    "sac": sac.build,
    "ppo": ppo.build,
    "ppo_multi_agent": ppo_multi_agent.build,
    "concurrent_sac": concurrent_sac.build,
    "sac_ma": sac_ma.build,
}


def get_trainer(config: ExperimentConfig):
    if config.trainer not in TRAINERS:
        available = ", ".join(sorted(TRAINERS))
        raise KeyError(f"Unknown trainer {config.trainer!r}. Available: {available}")
    return TRAINERS[config.trainer](config)
