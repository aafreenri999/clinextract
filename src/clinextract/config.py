"""Configuration loading and deterministic seeding utilities."""

from __future__ import annotations

import os
import random
from pathlib import Path
from typing import Any

import yaml

DEFAULT_SEED = 42


def load_config(path: str | Path) -> dict[str, Any]:
    """Load a YAML configuration file and return it as a dictionary."""
    config_path = Path(path)
    if not config_path.is_file():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if data is None:
        return {}
    if not isinstance(data, dict):
        msg = f"Expected mapping at top level of {config_path}, got {type(data).__name__}"
        raise ValueError(msg)
    return data


def set_seed(seed: int = DEFAULT_SEED) -> int:
    """Set deterministic random seeds across standard library and optional ML backends."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:
        pass
    try:
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass
    return seed
