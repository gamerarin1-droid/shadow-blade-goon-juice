"""Tests for the reusable presentation/animation layer.

Run with:  py -m unittest discover -s tests -t .
"""

import io
import os
import tempfile
import unittest
from types import SimpleNamespace

from rich.console import Console

from shadowblade.ui.animation import Animator, terminal_safe
from shadowblade.core.settings import (
    DEFAULT_SETTINGS,
    load_settings,
    save_settings,
    settings_path,
)


def make_console(width=40):
    return Console(
        file=io.StringIO(),
        width=width,
        force_terminal=False,
        color_system=None,
        legacy_windows=False,
    )


def console_text(console):
    return console.file.getvalue()


class FakeClock:
    def __init__(self):
        self.delays = []

    def __call__(self, seconds):
        self.delays.append(seconds)


class AnimatorTimingTests(unittest.TestCase):
    def test_instant_mode_never_sleeps(self):
        clock = FakeClock()
        animator = Animator(
            {"animation_speed": "instant"},
            sleep_fn=clock,
            key_reader=lambda: False,
            key_consumer=lambda: None,
        )
        console = make_console()
        animator.separator(console, "━", "red")
        animator.type_line(console, "The blade waits.")
        animator.beat(1.0)
        self.assertEqual(clock.delays, [])
        self.assertIn("The blade waits.", console_text(console))

    def test_reduced_motion_never_sleeps(self):
        clock = FakeClock()
        animator = Animator(
            {"animation_speed": "cinematic", "reduced_motion": True},
            sleep_fn=clock,
            key_reader=lambda: False,
            key_consumer=lambda: None,
        )
        console = make_console()
        animator.type_line(console, "No motion here.")
        animator.separator(console, "─", "cyan")
        self.assertEqual(clock.delays, [])
        self.assertIn("No motion here.", console_text(console))

    def test_animations_disabled_never_sleeps(self):
        clock = FakeClock()
        animator = Animator(
            {"animation_speed": "cinematic", "animations_enabled": False},
            sleep_fn=clock,
            key_reader=lambda: False,
            key_consumer=lambda: None,
        )
        console = make_console()
        animator.type_line(console, "Silent steel.")
        self.assertEqual(clock.delays, [])
        self.assertIn("Silent steel.", console_text(console))

    def test_normal_speed_animates_and_outputs_full_text(self):
        clock = FakeClock()
        animator = Animator(
            {"animation_speed": "normal"},
            sleep_fn=clock,
            key_reader=lambda: False,
            key_consumer=lambda: None,
        )
        console = make_console()
        animator.type_line(console, "Read the tell before you move.")
        self.assertGreater(len(clock.delays), 0)
        self.assertIn("Read the tell before you move.", console_text(console))


class AnimatorSkipTests(unittest.TestCase):
    def test_any_key_skips_the_rest_of_an_introduction(self):
        clock = FakeClock()
        consumed = []

        def one_key_then_none():
            return not consumed

        animator = Animator(
            {"animation_speed": "cinematic"},
            sleep_fn=clock,
            key_reader=one_key_then_none,
            key_consumer=lambda: consumed.append(True),
        )
        console = make_console(width=120)
        gate = animator.intro_gate()
        animator.type_line(
            console,
            "This introduction is long enough to be skipped.",
            gate=gate,
        )
        self.assertTrue(gate["skip"])
        self.assertTrue(consumed)
        self.assertIn("long enough to be skipped.", console_text(console))

    def test_skipped_gate_prints_without_delays(self):
        clock = FakeClock()
        animator = Animator(
            {"animation_speed": "cinematic"},
            sleep_fn=clock,
            key_reader=lambda: False,
            key_consumer=lambda: None,
        )
        console = make_console()
        gate = {"skip": True}
        animator.type_line(console, "The rest of the scene.", gate=gate)
        animator.separator(console, "━", "red", gate=gate)
        self.assertEqual(clock.delays, [])


class AnimatorStructureTests(unittest.TestCase):
    def test_separator_respects_width(self):
        animator = Animator({"animation_speed": "instant"})
        console = make_console(width=20)
        animator.separator(console, "-", "red", width=12)
        line = console_text(console).strip()
        self.assertEqual(line, "-" * 12)

    def test_terminal_safe_replaces_unencodable_characters(self):
        fake_console = SimpleNamespace(
            file=SimpleNamespace(encoding="cp1252"),
        )
        text = terminal_safe("🟢 sword 🔴", fake_console)
        self.assertNotIn("🟢", text)
        self.assertNotIn("🔴", text)
        self.assertIn("sword", text)

    def test_combat_beat_does_not_change_the_result(self):
        animator = Animator({"animation_speed": "instant"})
        console = make_console()
        result = {
            "player_damage": 0,
            "enemy_damage": 9,
            "parry_success": True,
            "messages": [("Clean parry!", "green")],
        }
        before = {key: value for key, value in result.items()}
        animator.combat_beat(console, "Parry High", result, intent="high")
        self.assertEqual(result, before)
        self.assertIn("PARRY", console_text(console))


class SettingsTests(unittest.TestCase):
    def setUp(self):
        handle, self.path = tempfile.mkstemp(suffix=".json")
        os.close(handle)

    def tearDown(self):
        try:
            os.unlink(self.path)
        except OSError:
            pass

    def test_missing_file_uses_defaults(self):
        os.unlink(self.path)
        self.assertEqual(load_settings(self.path), DEFAULT_SETTINGS)

    def test_round_trip(self):
        settings = {
            "animation_speed": "fast",
            "animations_enabled": False,
            "reduced_motion": True,
        }
        self.assertTrue(save_settings(settings, self.path))
        self.assertEqual(load_settings(self.path), settings)

    def test_invalid_values_are_ignored(self):
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(
                '{"animation_speed": "warp", "animations_enabled": "yes"}'
            )
        loaded = load_settings(self.path)
        self.assertEqual(
            loaded["animation_speed"], DEFAULT_SETTINGS["animation_speed"]
        )
        self.assertIs(
            loaded["animations_enabled"],
            DEFAULT_SETTINGS["animations_enabled"],
        )

    def test_settings_path_uses_environment_override(self):
        old = os.environ.get("SHADOWBLADE_SETTINGS_FILE")
        os.environ["SHADOWBLADE_SETTINGS_FILE"] = self.path
        try:
            self.assertEqual(str(settings_path()), self.path)
        finally:
            if old is None:
                os.environ.pop("SHADOWBLADE_SETTINGS_FILE", None)
            else:
                os.environ["SHADOWBLADE_SETTINGS_FILE"] = old


if __name__ == "__main__":
    unittest.main()
