"""Shared configuration dataclasses for all experiments."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class EnvConfig:
    """How to build the training environment."""

    # "single_agent" | "multi_agent"
    mode: str = "single_agent"

    # Gymnasium env id when mode == "single_agent"
    env_id: str = "CompetitionEnv-v0"

    # Import path to your custom MDP class (see envs/mdps/), or None for the
    # registered base env.
    # Example: "experiments.envs.mdps.template_single_agent.CustomCompetitionEnv"
    env_class: str | None = None

    render_mode: str | None = None

    # Optional gymnasium wrappers applied in order (import paths).
    # Example: ["gymnasium.wrappers.FlattenObservation"]
    wrappers: list[str] = field(default_factory=list)

    # Passed to CompetitionZooEnv when mode == "multi_agent"
    n_agents: int = 10

    # Extra kwargs forwarded to the env constructor
    env_kwargs: dict[str, Any] = field(default_factory=dict)


@dataclass
class TrainingConfig:
    """Algorithm-agnostic training settings."""

    total_timesteps: int = 1_000_000
    seed: int = 0
    learning_rate: float = 3e-4
    verbose: int = 1

    # Algorithm-specific kwargs (network size, batch size, …)
    algo_kwargs: dict[str, Any] = field(default_factory=dict)

    # Periodic evaluation during training. 0 disables it. Each evaluation runs
    # in a SUBPROCESS (BlueSky is a process-global singleton, so SB3's
    # EvalCallback would corrupt the training env) and the best checkpoint is
    # copied to artifacts/<name>/best_model.zip at the end.
    # eval_seed is deliberately not 42: selecting on the episodes you then
    # report inflates the reported score (+1.6 to +2.6 pp, measured).
    eval_freq: int = 0
    eval_episodes: int = 100
    eval_seed: int = 43

    # Continue training from a saved model instead of starting fresh.
    # Either a run directory ("artifacts/sac_nav") or a model path
    # ("artifacts/sac_nav/model"). Usually set via `train.py --resume`.
    # total_timesteps then counts *additional* steps.
    resume_from: str | None = None

    # Warm start for multi-head trainers: {head name: saved model path}.
    # Heads not listed here start from scratch. Unlike resume_from this is for
    # composing heads trained in *different* runs (e.g. pretrained nav + speed).
    # Example: {"nav": "artifacts/sac_nav/model"}
    init_from: dict[str, str] = field(default_factory=dict)


@dataclass
class ExperimentConfig:
    """Full experiment definition — one instance per config file."""

    # Unique run name; used for artifact and log directories
    name: str

    # Key registered in trainers/registry.py
    trainer: str

    env: EnvConfig = field(default_factory=EnvConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)

    # SB3 policy class: "MlpPolicy" | "MultiInputPolicy"
    policy: str = "MultiInputPolicy"

    # Registry key this config was loaded under (see configs/__init__.py).
    # ``--name`` rewrites ``name`` so artifacts land elsewhere, but the key
    # stays put -- subprocesses that need to rebuild this config must look it up
    # by the key, not by the run name.
    source_key: str = ""

    # Relative to repo root
    artifacts_dir: str = "artifacts"
    logs_dir: str = "logs"

    def artifact_path(self, filename: str = "model") -> str:
        return f"{self.artifacts_dir}/{self.name}/{filename}"

    def log_path(self, filename: str = "training.csv") -> str:
        return f"{self.logs_dir}/{self.name}/{filename}"
