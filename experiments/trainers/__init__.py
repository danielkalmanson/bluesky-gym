"""Trainer implementations — one module per algorithm."""

from experiments.trainers.registry import TRAINERS, get_trainer

__all__ = ["TRAINERS", "get_trainer"]
