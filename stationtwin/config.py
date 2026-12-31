"""Loads configuration. Every limit carries its source and a cited/assumed label."""

import os
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


@lru_cache
def station_cfg():
    """The station in use. STATION_FILE selects another layout, for example configs/station_large.yaml."""
    return yaml.safe_load((ROOT / os.environ.get("STATION_FILE", "configs/station.yaml")).read_text())


@lru_cache
def limits_table():
    return yaml.safe_load((ROOT / "configs/limits.yaml").read_text())


def limit(name):
    return limits_table()[name]["value"]
