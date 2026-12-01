"""Regression tests for weapon/stance movesets and weapon switching.

Run with:  py -m unittest discover -s tests -t .
"""

import os
import tempfile
import unittest

from shadowblade.core import combat
from shadowblade.core.movesets import (
    DEFAULT_TRAITS,
    MOVESETS,
    get_moveset,
    moveset_traits,
    net_safe_feint_limit,
    presentation_keys,
    technique_damage_bonus,
)
from shadowblade.core.run_state import RunState
from shadowblade.core.synergies import (
    WEAPON_ORDER,
    WEAPON_STANCE_COMPATIBILITY,
    compatibility_indicator,
    is_compatible,
)


class FixedRng:
    """Deterministic RNG: never roll a mini-boss."""

    def random(self):
        return 1.0

    def choice(self, items):
        return items[0]


def all_compatible_pairs():
    for weapon in WEAPON_ORDER:
        for stance in WEAPON_STANCE_COMPATIBILITY[weapon]:
            yield weapon, stance


class MovesetCoverageTests(unittest.TestCase):
    def test_every_compatible_pair_has_a_moveset(self):
        for pair in all_compatible_pairs():
            with self.subTest(pair=pair):
                self.assertIn(pair, MOVESETS)

    def test_incompatible_pairs_have_no_moveset(self):
        for weapon in WEAPON_ORDER:
            for stance in combat.STANCES:
                if stance in WEAPON_STANCE_COMPATIBILITY[weapon]:
                    continue
                with self.subTest(pair=(weapon, stance)):
                    self.assertIsNone(get_moveset(weapon, stance))
                    self.assertEqual(
                        moveset_traits(weapon, stance),
                        DEFAULT_TRAITS,
                    )

    def test_moveset_fields_are_complete(self):
        required = (
            "name", "basic", "combo", "special", "follow_up",
            "recovery", "defense", "technique", "traits",
        )
        for pair, moveset in MOVESETS.items():
            with self.subTest(pair=pair):
                for field in required:
                    self.assertIn(field, moveset)
                self.assertGreaterEqual(len(moveset["combo"]), 2)
                for field in ("name", "speed", "range", "pattern"):
                    self.assertIn(field, moveset["basic"])

    def test_presentation_keys_are_unique_per_pair(self):
        seen = set()
        for pair in MOVESETS:
            keys = presentation_keys(*pair)
            self.assertEqual(
                set(keys),
                {
                    "idle", "attack_1", "attack_2", "attack_3", "parry",
                    "block", "dodge", "special", "combo", "hit_effect",
                    "trail",
                },
            )
            for value in keys.values():
                self.assertNotIn(value, seen)
                seen.add(value)


class CompatibilityIndicatorTests(unittest.TestCase):
    def test_green_dot_for_compatible_pair(self):
        self.assertTrue(is_compatible("kage", "Chudan"))
        self.assertEqual(compatibility_indicator("kage", "Chudan"), "🟢")

    def test_red_dot_for_incompatible_pair(self):
        self.assertFalse(is_compatible("nodachi", "Chudan"))
        self.assertEqual(compatibility_indicator("nodachi", "Chudan"), "🔴")

    def test_indicator_changes_with_weapon_and_stance(self):
        self.assertEqual(compatibility_indicator("nodachi", "Jodan"), "🟢")
        self.assertEqual(compatibility_indicator("nodachi", "Chudan"), "🔴")
        self.assertEqual(compatibility_indicator("kage", "Chudan"), "🟢")
        self.assertEqual(compatibility_indicator("kage", "Kagebushi"), "🟢")


class StyleTraitTests(unittest.TestCase):
    def test_deflect_reduces_a_wrong_parry(self):
        baseline = combat.resolve_turn("Parry High", "low", "Chudan")
        deflected = combat.resolve_turn(
            "Parry High", "low", "Chudan", equipped_weapon="kage"
        )
        self.assertEqual(baseline["player_damage"], 5)
        self.assertEqual(deflected["player_damage"], 4)
        self.assertGreater(deflected["player_damage"], 0)

    def test_fast_style_evades_heavy_with_dash(self):
        evaded = combat.resolve_turn(
            "Dash Slash", "heavy", "Hasso", equipped_weapon="dual_blades"
        )
        normal = combat.resolve_turn(
            "Dash Slash", "heavy", "Hasso", equipped_weapon="kage"
        )
        self.assertEqual(evaded["player_damage"], 0)
        self.assertGreater(evaded["enemy_damage"], 0)
        self.assertGreater(normal["player_damage"], 0)

    def test_incompatible_pair_gets_no_evasion(self):
        result = combat.resolve_turn(
            "Dash Slash", "heavy", "Chudan", equipped_weapon="nodachi"
        )
        self.assertGreater(result["player_damage"], 0)

    def test_follow_up_adds_a_separate_strike(self):
        baseline = combat.resolve_turn(
            "Parry High", "high", "Hasso", equipped_weapon="kage"
        )
        follow_up = combat.resolve_turn(
            "Parry High", "high", "Hasso", equipped_weapon="dual_blades"
        )
        self.assertGreater(follow_up["enemy_damage"], baseline["enemy_damage"])
        self.assertTrue(
            any("follows the parry" in text for text, _ in follow_up["messages"])
        )

    def test_guarded_draw_reduces_unopened_iaido_cost(self):
        guarded = combat.resolve_turn(
            "Iaido Strike", "high", "Gogan", equipped_weapon="kage"
        )
        open_style = combat.resolve_turn(
            "Iaido Strike", "high", "Jodan", equipped_weapon="kage"
        )
        self.assertEqual(open_style["player_damage"], 3)
        self.assertEqual(guarded["player_damage"], 2)

    def test_technique_affinity_adds_damage(self):
        gogan = combat.resolve_turn(
            "Iron Reversal", "high", "Gogan", equipped_weapon="kage"
        )
        plain = combat.resolve_turn(
            "Iron Reversal", "high", "Jodan", equipped_weapon="kage"
        )
        self.assertEqual(
            gogan["enemy_damage"] - plain["enemy_damage"],
            technique_damage_bonus("kage", "Gogan", "Iron Reversal"),
        )
        self.assertEqual(technique_damage_bonus("kage", "Jodan", "Iron Reversal"), 0)

    def test_extra_safe_feint_is_reflected_in_limit(self):
        base = 1
        self.assertEqual(net_safe_feint_limit(base, "kage", "Chudan"), 1)
        self.assertEqual(net_safe_feint_limit(base, "kage", "Kagero"), 2)
        self.assertEqual(net_safe_feint_limit(base, "kusarigama", "Kagero"), 3)
        self.assertEqual(net_safe_feint_limit(base, "nodachi", "Chudan"), 1)


class ConsumableRegressionTests(unittest.TestCase):
    def test_healing_elixir_works_without_weapon_context(self):
        result = combat.apply_consumable(
            "healing_elixir",
            {"healing_elixir": 1},
            5,
            15,
            {},
        )
        self.assertTrue(result["used"])
        self.assertEqual(result["health"], 10)
        self.assertEqual(result["items"]["healing_elixir"], 0)

    def test_consumable_does_not_heal_at_full_health(self):
        result = combat.apply_consumable(
            "healing_elixir",
            {"healing_elixir": 1},
            15,
            15,
            {},
        )
        self.assertFalse(result["used"])
        self.assertEqual(result["health"], 15)


class WeaponCollectionTests(unittest.TestCase):
    def setUp(self):
        self._old_env = os.environ.get("SHADOWBLADE_PROGRESS_FILE")
        self._tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
        self._tmp.close()
        os.environ["SHADOWBLADE_PROGRESS_FILE"] = self._tmp.name
        self.state = RunState("Chudan", rng=FixedRng())

    def tearDown(self):
        if self._old_env is None:
            os.environ.pop("SHADOWBLADE_PROGRESS_FILE", None)
        else:
            os.environ["SHADOWBLADE_PROGRESS_FILE"] = self._old_env
        try:
            os.unlink(self._tmp.name)
        except OSError:
            pass

    def test_claiming_a_weapon_adds_it_without_equipping(self):
        result = self.state.grant_reward("nodachi")
        self.assertTrue(result["applied"])
        self.assertIn("nodachi", self.state.weapons)
        self.assertEqual(self.state.equipped_weapon, "kage")

    def test_claiming_the_same_weapon_twice_does_not_duplicate(self):
        self.state.grant_reward("nodachi")
        result = self.state.grant_reward("nodachi")
        self.assertFalse(result["applied"])
        self.assertEqual(self.state.weapons.count("nodachi"), 1)

    def test_switching_weapon_preserves_run_state(self):
        self.state.grant_weapon("nodachi")
        self.state.health = 9
        self.state.stage = 7
        self.state.unlock_technique("iron_reversal")
        self.state.techniques["iron_reversal"] = 1
        self.state.sharpened_edge = 2

        self.state.equip_weapon("nodachi")

        self.assertEqual(self.state.equipped_weapon, "nodachi")
        self.assertEqual(self.state.health, 9)
        self.assertEqual(self.state.stage, 7)
        self.assertEqual(self.state.techniques["iron_reversal"], 1)
        self.assertEqual(self.state.sharpened_edge, 2)

    def test_uncollected_weapon_cannot_be_equipped(self):
        self.assertFalse(self.state.equip_weapon("kusarigama"))
        self.assertEqual(self.state.equipped_weapon, "kage")


if __name__ == "__main__":
    unittest.main()
