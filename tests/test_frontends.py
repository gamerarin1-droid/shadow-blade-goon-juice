"""Architecture and frontend tests.

- shadowblade.core must stay free of screen libraries (Godot port rule).
- The frontend port routes print/select/text to whichever frontend is set.
- The Textual app can be driven by mouse clicks from title to a duel.
"""

import ast
import asyncio
import json
import os
import tempfile
import unittest
from pathlib import Path

from shadowblade.ui import port

ROOT = Path(__file__).resolve().parents[1]
SCREEN_LIBRARIES = {"rich", "questionary", "textual"}


class CoreIsPureTests(unittest.TestCase):
    def test_core_never_imports_screen_code(self):
        for path in (ROOT / "shadowblade" / "core").glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                else:
                    continue
                for name in names:
                    top = name.split(".")[0]
                    self.assertNotIn(top, SCREEN_LIBRARIES, f"{path.name} imports {name}")
                    self.assertFalse(
                        name.startswith(("shadowblade.ui", "shadowblade.frontends", "shadowblade.game")),
                        f"{path.name} imports {name}",
                    )


class RecordingFrontend(port.Frontend):
    def __init__(self, answers):
        self.answers = list(answers)
        self.printed = []
        self.asked = []
        self.status = None

    def print(self, *objects, **kwargs):
        self.printed.append(objects)

    def select(self, message, choices, default=None):
        self.asked.append((message, choices))
        return self.answers.pop(0)

    def text(self, message, default=""):
        return self.answers.pop(0)

    def show_status(self, renderable, inline=True):
        self.status = renderable


class PortTests(unittest.TestCase):
    def tearDown(self):
        port.set_frontend(port.NullFrontend())

    def test_port_routes_to_current_frontend(self):
        frontend = port.set_frontend(RecordingFrontend(["B", "typed"]))
        port.console.print("hello")
        self.assertEqual(port.select("Pick", ["A", "B"]), "B")
        self.assertEqual(port.text("Say"), "typed")
        port.show_status("panel", inline=False)
        self.assertEqual(frontend.printed, [("hello",)])
        self.assertEqual(frontend.asked, [("Pick", ["A", "B"])])
        self.assertEqual(frontend.status, "panel")

    def test_null_frontend_refuses_questions(self):
        port.set_frontend(port.NullFrontend())
        with self.assertRaises(RuntimeError):
            port.select("Pick", ["A"])


try:
    import textual  # noqa: F401
    HAVE_TEXTUAL = True
except ImportError:
    HAVE_TEXTUAL = False


@unittest.skipUnless(HAVE_TEXTUAL, "textual not installed")
class TextualAppTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.env = {
            "SHADOWBLADE_PROGRESS_FILE": os.path.join(self.tmp, "progress.json"),
            "SHADOWBLADE_SETTINGS_FILE": os.path.join(self.tmp, "settings.json"),
        }
        self.old = {key: os.environ.get(key) for key in self.env}
        os.environ.update(self.env)
        Path(self.env["SHADOWBLADE_SETTINGS_FILE"]).write_text(json.dumps({
            "animation_speed": "instant", "animations_enabled": False,
            "reduced_motion": True,
        }))

    def tearDown(self):
        for key, value in self.old.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        port.set_frontend(port.NullFrontend())

    def test_mouse_clicks_reach_a_duel(self):
        from textual.widgets import Button

        from shadowblade.frontends.textual_app import ShadowBladeApp
        from shadowblade.game import run_game

        async def scenario():
            app = ShadowBladeApp(game_main=run_game)
            seen = []
            async with app.run_test(size=(140, 45)) as pilot:
                for _ in range(200):
                    await pilot.pause(0.05)
                    if app._deliver is None or not app._choice_values:
                        continue
                    title = app.query_one("#choices").border_title
                    seen.append(title)
                    if title.startswith("Choose your action"):
                        break
                    button = app.query(Button).filter(
                        f"#choice-{app._choice_serial}-0"
                    ).first()
                    button.scroll_visible(animate=False)
                    await pilot.pause(0.02)
                    await pilot.click(button)
                await pilot.press("ctrl+q")
            return seen

        seen = asyncio.run(scenario())
        self.assertTrue(any(t.startswith("Take up which art") for t in seen), seen)
        self.assertTrue(seen and seen[-1].startswith("Choose your action"), seen)


if __name__ == "__main__":
    unittest.main()
