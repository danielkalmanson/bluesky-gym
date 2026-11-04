"""Registry of named experiment configs."""

import copy

from experiments.configs import (
    concurrent_competition, ppo_competition, ppo_multi_agent,
    sac_competition, sac_nav, sac_nav_arcs, sac_nav_arcs_buf,
    sac_nav_clearpath, sac_nav_dh20,
    sac_speed,
)
from experiments.configs.base import ExperimentConfig

CONFIGS: dict[str, ExperimentConfig] = {
    "sac_competition": sac_competition.CONFIG,
    "ppo_competition": ppo_competition.CONFIG,
    "ppo_multi_agent": ppo_multi_agent.CONFIG,
    "sac_nav": sac_nav.CONFIG,
    "sac_nav_dh20": sac_nav_dh20.CONFIG,
    "sac_nav_clearpath": sac_nav_clearpath.CONFIG,
    "sac_nav_arcs": sac_nav_arcs.CONFIG,
    "sac_nav_arcs_buf": sac_nav_arcs_buf.CONFIG,
    "sac_speed": sac_speed.CONFIG,
    "concurrent_competition": concurrent_competition.CONFIG,
}


def get_config(name: str) -> ExperimentConfig:
    """Fresh copy of a registered config.

    Copied so CLI overrides (run name, timesteps, resume) can't leak into the
    module-level CONFIG object and affect anything else in the process.
    """
    if name not in CONFIGS:
        available = ", ".join(sorted(CONFIGS))
        raise KeyError(f"Unknown config {name!r}. Available: {available}")
    cfg = copy.deepcopy(CONFIGS[name])
    cfg.source_key = name
    return cfg
