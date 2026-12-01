"""Export every game number and content table to JSON for Godot.

    py tools/export_godot_data.py

Writes one file per core module into data/godot/, e.g.
data/godot/combat.json, data/godot/content.json, data/godot/tactics.json.

Godot loads them with:
    var data = JSON.parse_string(FileAccess.get_file_as_string("res://data/combat.json"))

Python stays the source of truth: change numbers in shadowblade/core,
re-run this script, copy data/godot/ into the Godot project.
"""

import ast
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

MODULES = [
    "combat",
    "content",
    "late_content",
    "movesets",
    "synergies",
    "tactics",
    "run_state",
    "styles",
]
OUT_DIR = ROOT / "data" / "godot"


def to_json(value):
    """Convert tuples/sets and nested values into JSON-friendly types."""
    if isinstance(value, dict):
        return {str(key): to_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_json(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return sorted(to_json(item) for item in value)
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    raise TypeError(type(value).__name__)


def defined_names(module):
    """UPPER_CASE names assigned in the module itself (not imported)."""
    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    names = set()
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else (
            [node.target] if isinstance(node, ast.AnnAssign) else []
        )
        for target in targets:
            if isinstance(target, ast.Name) and target.id.isupper():
                names.add(target.id)
    return names


def export_module(name):
    module = importlib.import_module(f"shadowblade.core.{name}")
    table = {}
    for attr in sorted(defined_names(module)):
        if attr.startswith("_"):
            continue
        value = getattr(module, attr)
        try:
            table[attr] = to_json(value)
        except TypeError:
            continue
    return table


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total = 0
    for name in MODULES:
        table = export_module(name)
        path = OUT_DIR / f"{name}.json"
        path.write_text(json.dumps(table, indent=2, ensure_ascii=False), encoding="utf-8")
        total += len(table)
        print(f"{path.relative_to(ROOT)}: {len(table)} tables")
    print(f"Exported {total} tables.")


if __name__ == "__main__":
    main()
