"""Loads config.yaml into a plain Python dictionary.

Why this file exists
--------------------
Reading a YAML file is easy. The annoying part is what happens when a key is
missing (because you deleted a line, or because you are on an older config
file than the code). Instead of crashing, we keep a full set of DEFAULTS here
and "deep merge" your file on top of them.

Result: every key the code asks for is guaranteed to exist, and your config.yaml
only needs to contain the values you actually want to change.

Usage:
    from aircontrol.config import load_config
    cfg = load_config()
    print(cfg["camera"]["index"])
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

# The project root = the folder that contains the "aircontrol" package.
# __file__ is this file, .parent is aircontrol/, .parent.parent is the root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.yaml"

# Every setting the code may ask for, with a safe fallback value.
# Keep this in sync with config.yaml when you add new settings.
DEFAULTS: dict[str, Any] = {
    "camera": {
        "index": 0,
        "width": 1280,
        "height": 720,
        "mirror": True,
    },
    "hand_tracking": {
        "max_hands": 2,
        "min_detection_confidence": 0.6,
        "min_presence_confidence": 0.5,
        "min_tracking_confidence": 0.5,
        "model_path": "models/hand_landmarker.task",
        "auto_download_model": True,
    },
    "debug_window": {
        "show": True,
        "window_name": "AirControl - Debug",
        "draw_landmark_ids": False,
        "show_active_zone": True,
    },
    "control_zone": {
        "x_margin": 0.2,
        "y_margin": 0.2,
    },
}


def _deep_merge(base: dict, override: dict) -> dict:
    """Return a copy of `base` with `override` merged into it, recursively.

    Nested dictionaries are merged key-by-key rather than replaced wholesale,
    so a config.yaml containing only `camera: {index: 1}` still keeps the
    default width, height and mirror values.
    """
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Read config.yaml and return it merged on top of DEFAULTS.

    If the file does not exist, you simply get the defaults - the app still
    runs. If the file exists but contains invalid YAML, we raise a clear error
    instead of a confusing one, because a typo in YAML is the most likely
    problem you will hit while tuning.
    """
    config_path = Path(path) if path is not None else DEFAULT_CONFIG_PATH

    if not config_path.exists():
        print(f"[config] No config file at {config_path} - using built-in defaults.")
        return _deep_merge(DEFAULTS, {})

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            user_config = yaml.safe_load(f)  # safe_load = never executes code
    except yaml.YAMLError as exc:
        raise SystemExit(
            f"[config] Could not read {config_path}.\n"
            f"          YAML is picky about indentation - use spaces, not tabs.\n"
            f"          Details: {exc}"
        ) from exc

    # An empty file parses to None; treat that as "no overrides".
    if user_config is None:
        user_config = {}

    if not isinstance(user_config, dict):
        raise SystemExit(f"[config] {config_path} must contain a set of key: value settings.")

    return _deep_merge(DEFAULTS, user_config)
