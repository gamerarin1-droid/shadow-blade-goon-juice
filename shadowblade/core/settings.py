"""Small, separate settings file for presentation preferences.

Save data for permanent stance unlocks stays in progress.json. This file
only stores UI preferences, so changing it can never affect a run.
"""

import json
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SETTINGS_ENV = "SHADOWBLADE_SETTINGS_FILE"
DEFAULT_FILENAME = "settings.json"

DEFAULT_SETTINGS = {
    "animation_speed": "normal",
    "animations_enabled": True,
    "reduced_motion": False,
}

VALID_SPEEDS = ("cinematic", "normal", "fast", "instant")


def settings_path(path=None):
    if path is not None:
        return Path(path)
    override = os.environ.get(SETTINGS_ENV)
    if override:
        return Path(override)
    # Saved next to main.py at the project root, not inside the package.
    return PROJECT_ROOT / DEFAULT_FILENAME


def load_settings(path=None):
    """Read presentation settings. Broken or missing files use defaults."""
    save_file = settings_path(path)
    try:
        data = json.loads(save_file.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return dict(DEFAULT_SETTINGS)

    if not isinstance(data, dict):
        return dict(DEFAULT_SETTINGS)

    settings = dict(DEFAULT_SETTINGS)
    speed = data.get("animation_speed")
    if speed in VALID_SPEEDS:
        settings["animation_speed"] = speed
    for key in ("animations_enabled", "reduced_motion"):
        if isinstance(data.get(key), bool):
            settings[key] = data[key]
    return settings


def save_settings(settings, path=None):
    """Write presentation settings atomically. Returns True on success."""
    save_file = settings_path(path)
    payload = {
        "animation_speed": settings.get(
            "animation_speed", DEFAULT_SETTINGS["animation_speed"]
        ),
        "animations_enabled": bool(
            settings.get(
                "animations_enabled", DEFAULT_SETTINGS["animations_enabled"]
            )
        ),
        "reduced_motion": bool(
            settings.get("reduced_motion", DEFAULT_SETTINGS["reduced_motion"])
        ),
    }
    temp_file = save_file.with_name(save_file.name + ".tmp")
    try:
        save_file.parent.mkdir(parents=True, exist_ok=True)
        temp_file.write_text(
            json.dumps(payload, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(temp_file, save_file)
        return True
    except OSError:
        try:
            temp_file.unlink()
        except OSError:
            pass
        return False
