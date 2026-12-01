"""Permanent Shadow Blade progression.

Only unlocks that must survive a run live here. RunState, health, items
and techniques are deliberately not stored in this file. The save is a
small JSON file so it is easy to inspect and back up.

Tests can point SHADOWBLADE_PROGRESS_FILE at a temporary file.
"""

import json
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROGRESS_ENV = "SHADOWBLADE_PROGRESS_FILE"
DEFAULT_FILENAME = "progress.json"


def progress_path(path=None):
    """Return the save-file path, allowing tests to override it."""
    if path is not None:
        return Path(path)
    override = os.environ.get(PROGRESS_ENV)
    if override:
        return Path(override)
    # Saved next to main.py at the project root, not inside the package.
    return PROJECT_ROOT / DEFAULT_FILENAME


def load_unlocked_stances(path=None):
    """Read permanent stance unlocks. Missing or broken files mean none."""
    save_file = progress_path(path)
    try:
        data = json.loads(save_file.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return set()

    if not isinstance(data, dict):
        return set()
    stances = data.get("stances", [])
    if not isinstance(stances, list):
        return set()
    return {key for key in stances if isinstance(key, str)}


def save_unlocked_stances(stances, path=None):
    """Write unlocks safely. Returns True only if the file was saved."""
    save_file = progress_path(path)
    payload = {"stances": sorted(set(stances))}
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


def unlock_stance(key, path=None):
    """Unlock one stance permanently.

    Returns (newly_unlocked, saved). A duplicate unlock returns
    (False, True) and never writes a second copy.
    """
    if not isinstance(key, str) or not key:
        return False, False

    unlocked = load_unlocked_stances(path)
    if key in unlocked:
        return False, True

    unlocked.add(key)
    saved = save_unlocked_stances(unlocked, path)
    return True, saved
