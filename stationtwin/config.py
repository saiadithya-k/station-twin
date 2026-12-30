"""Loads configuration. Every limit carries its source and a cited/assumed label."""
from functools import lru_cache
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent


@lru_cache
def station_cfg():
    return yaml.safe_load((ROOT / "configs/station.yaml").read_text())


@lru_cache
def limits_table():
    return yaml.safe_load((ROOT / "configs/limits.yaml").read_text())


def limit(name):
    return limits_table()[name]["value"]
