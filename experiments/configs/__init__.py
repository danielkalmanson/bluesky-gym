"""Registry of named experiment configs."""

import copy

from experiments.configs import (
    concurrent_competition, ppo_competition, ppo_multi_agent,
    sac_competition, sac_nav, sac_nav_arcs, sac_nav_arcs_buf,
    sac_nav_clearpath, sac_nav_dh20,
    sac_joint_cpa, sac_joint_cpa_band, sac_joint_cpa_band25_tanh, sac_joint_cpa_band25_tanh_shape, sac_joint_cpa_band25_tanh_shape_scratch, sac_joint_cpa_band25_tanh_rev, sac_joint_cpa_band25_tanh_af, sac_joint_cpa_miss, sac_joint_cpa_warm, sac_ma_af20_ft, sac_ma_af20_ft_cont, sac_ma_af20_ft_dh10, sac_ma_af20_ft_dh20, sac_ma_tanh_ft, sac_ma_tanh_ft_cont, sac_speed,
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
    "sac_joint_cpa": sac_joint_cpa.CONFIG,
    "sac_joint_cpa_miss": sac_joint_cpa_miss.CONFIG,
    "sac_joint_cpa_band25": sac_joint_cpa_band.BAND25,
    "sac_joint_cpa_band50": sac_joint_cpa_band.BAND50,
    "sac_joint_cpa_band100": sac_joint_cpa_band.BAND100,
    "sac_joint_cpa_band25_tanh": sac_joint_cpa_band25_tanh.CONFIG,
    "sac_joint_cpa_band25_tanh_shape": sac_joint_cpa_band25_tanh_shape.CONFIG,
    "sac_joint_cpa_band25_tanh_shape_scratch": sac_joint_cpa_band25_tanh_shape_scratch.CONFIG,
    "sac_joint_cpa_band25_tanh_rev": sac_joint_cpa_band25_tanh_rev.CONFIG,
    "sac_joint_cpa_band25_tanh_af20": sac_joint_cpa_band25_tanh_af.AF20,
    "sac_joint_cpa_band25_tanh_af30": sac_joint_cpa_band25_tanh_af.AF30,
    "sac_joint_cpa_warm": sac_joint_cpa_warm.CONFIG,
    "sac_speed": sac_speed.CONFIG,
    "sac_ma_tanh_ft": sac_ma_tanh_ft.CONFIG,
    "sac_ma_tanh_ft_cont": sac_ma_tanh_ft_cont.CONFIG,
    "sac_ma_af20_ft": sac_ma_af20_ft.CONFIG,
    "sac_ma_af20_ft_cont": sac_ma_af20_ft_cont.CONFIG,
    "sac_ma_af20_ft_dh10": sac_ma_af20_ft_dh10.CONFIG,
    "sac_ma_af20_ft_dh20": sac_ma_af20_ft_dh20.CONFIG,
    "sac_joint_cpa_band25_tanh_af20_dh10": sac_ma_af20_ft_dh10.SA_DH10,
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
