"""Tests for the nine tactical combat systems (tactics.py + duel.py).

Run with:  py -m unittest discover -s tests -t .
"""

import random
import unittest

from shadowblade.core import combat
from shadowblade.core import tactics as tx
from shadowblade.core.duel import Duel, QuietUI
from shadowblade.core.run_state import RunState


class ScriptRng:
    """random.Random with a controllable .random() sequence."""

    def __init__(self, randoms=None, seed=1):
        self._inner = random.Random(seed)
        self._randoms = list(randoms or [])

    def random(self):
        if self._randoms:
            return self._randoms.pop(0)
        return self._inner.random()

    def __getattr__(self, name):
        return getattr(self._inner, name)


def simple_enemy(**overrides):
    enemy = {
        "name": "Test Ronin", "hp": 20, "kind": "regular", "fighter": "balanced",
        "weights": {"high": 4, "low": 3, "heavy": 3},
    }
    enemy.update(overrides)
    return enemy


def player_state(**overrides):
    state = {"health": 15, "max_health": 15, "techniques": {}, "items": {},
             "equipped_weapon": "kage"}
    state.update(overrides)
    return state


def make_duel(enemy=None, ps=None, rng=None, ui=None, stance="Chudan"):
    return Duel(enemy or simple_enemy(), stance, ps or player_state(),
                rng=rng or random.Random(3), ui=ui or QuietUI())


# ---------------------------------------------------------------------
# 1. Initiative
# ---------------------------------------------------------------------
class InitiativeTests(unittest.TestCase):
    def test_wrong_line_guard_lets_strike_land_and_keep_tempo(self):
        result = tx.resolve_offence(tx.STRIKE_HIGH, "guard_low")
        self.assertEqual(result["enemy_damage"], tx.STRIKE_DAMAGE[tx.STRIKE_HIGH])
        self.assertTrue(result["keep_initiative"])

    def test_correct_guard_blocks_and_takes_tempo(self):
        result = tx.resolve_offence(tx.STRIKE_LOW, "guard_low")
        self.assertEqual(result["enemy_damage"], 0)
        self.assertFalse(result["keep_initiative"])

    def test_clean_parry_hands_player_the_initiative(self):
        duel = make_duel()
        duel._exchange("Parry High", "high", {"attack": "high"})
        self.assertEqual(duel.initiative, "player")

    def test_wrong_read_keeps_initiative_with_enemy(self):
        duel = make_duel()
        duel._exchange("Parry High", "low", {"attack": "low"})
        self.assertEqual(duel.initiative, "enemy")

    def test_offence_chain_is_capped(self):
        duel = make_duel(ui=QuietUI(actions=[tx.STRIKE_HIGH] * 5))
        duel.initiative = "player"
        duel.rng = ScriptRng()
        # Force every reaction onto the wrong line.
        original = tx.choose_reaction
        tx.choose_reaction = lambda weights, rng=None: "guard_low"
        try:
            for _ in range(tx.MAX_OFFENCE_CHAIN):
                duel._offence_turn()
        finally:
            tx.choose_reaction = original
        self.assertEqual(duel.initiative, "enemy")

    def test_ambush_starts_with_player_initiative(self):
        duel = make_duel(ps=player_state(encounter="ambush"))
        self.assertEqual(duel.initiative, "player")
        self.assertGreater(duel.enemy_posture, 0)


# ---------------------------------------------------------------------
# 2. Posture
# ---------------------------------------------------------------------
class PostureTests(unittest.TestCase):
    def test_parry_builds_enemy_posture(self):
        gain_player, gain_enemy = tx.defence_posture(
            "Parry High", "high", {"parry_success": True},
        )
        self.assertEqual((gain_player, gain_enemy), (0, 3))

    def test_wrong_read_on_heavy_builds_player_posture(self):
        gain_player, _ = tx.defence_posture(
            "Parry High", "heavy", {"defensive_failure": True},
        )
        self.assertEqual(gain_player, 3)

    def test_broken_enemy_offers_execution_which_resets_posture(self):
        ui = QuietUI(actions=[tx.EXECUTION_ACTION])
        duel = make_duel(ui=ui)
        duel.enemy_posture = duel.enemy_posture_max
        duel._end_turn(False, True)  # triggers the break
        self.assertTrue(duel.enemy_broken)
        self.assertEqual(duel.initiative, "player")
        before = duel.enemy_health
        duel._offence_turn()
        self.assertIn(tx.EXECUTION_ACTION, ui.offered[0])
        self.assertEqual(before - duel.enemy_health, tx.execution_damage(duel.stats))
        self.assertEqual(duel.enemy_posture, 0)

    def test_player_posture_break_staggers_and_hides_clue(self):
        duel = make_duel()
        duel.player_posture = tx.PLAYER_POSTURE_MAX
        duel._end_turn(True, False)
        self.assertTrue(duel.player_staggered)
        seen = tx.read_clue(
            {"attack": "high", "tell": "reliable", "clue": "x", "candidates": ("high",)},
            0, (combat.RELIABLE_CLUES, combat.AMBIGUOUS_CLUES), staggered=True,
        )
        self.assertNotEqual(seen["clue"], "x")

    def test_unpressured_posture_recovers(self):
        self.assertEqual(tx.recover_posture(4, False), 3)
        self.assertEqual(tx.recover_posture(4, True), 4)


# ---------------------------------------------------------------------
# 3. Qi
# ---------------------------------------------------------------------
class QiTests(unittest.TestCase):
    def test_spirit_deepens_qi_pool(self):
        self.assertGreater(tx.qi_max({"spirit": 3}), tx.qi_max({"spirit": 1}))

    def test_surge_with_enough_qi_is_safe(self):
        result = tx.qi_surge(4, {"spirit": 1}, ScriptRng([0.0]))
        self.assertEqual(result["qi"], 4 - tx.QI_SURGE_COST)
        self.assertFalse(result["deviation"])

    def test_forced_surge_can_deviate(self):
        result = tx.qi_surge(0, {"spirit": 1}, ScriptRng([0.0]))
        self.assertTrue(result["deviation"])
        self.assertEqual(result["backlash"], tx.DEVIATION_BACKLASH)

    def test_spirit_lowers_deviation_chance(self):
        self.assertLess(tx.deviation_chance({"spirit": 3}), tx.deviation_chance({"spirit": 1}))

    def test_surge_empowers_next_landing_hit(self):
        duel = make_duel()
        duel.surge_ready = True
        result = {"messages": []}
        self.assertEqual(duel._empower(5, result), 5 + tx.QI_SURGE_DAMAGE)
        self.assertFalse(duel.surge_ready)

    def test_regulate_breath_restores_but_leaves_you_open(self):
        result = tx.regulate_breath("high", 5)
        self.assertEqual(result["player_damage"], 5)
        self.assertEqual(result["qi_gain"], tx.BREATH_QI)
        self.assertEqual(tx.regulate_breath("feint", 5)["player_damage"], 0)


# ---------------------------------------------------------------------
# 4. Adaptation
# ---------------------------------------------------------------------
class AdaptationTests(unittest.TestCase):
    def test_repeated_parry_is_detected(self):
        habits = ["Parry High", "Parry High", "Dash Slash", "Parry High"]
        self.assertEqual(tx.dominant_habit(habits, 1), "Parry High")

    def test_varied_play_is_not_a_habit(self):
        habits = ["Parry High", "Parry Low", "Dash Slash", "Feint"]
        self.assertIsNone(tx.dominant_habit(habits, 3))

    def test_bosses_notice_sooner(self):
        habits = ["Parry Low", "Dash Slash", "Parry Low", "Feint"]
        self.assertIsNone(tx.dominant_habit(habits, 1))
        self.assertEqual(tx.dominant_habit(habits, 3), "Parry Low")

    def test_weights_shift_toward_the_punish(self):
        base = {"high": 4, "low": 3, "heavy": 3, "feint": 1}
        shifted = tx.adapted_weights(base, "Parry High", 2)
        self.assertGreater(shifted["low"], base["low"])
        self.assertGreater(shifted["feint"], base["feint"])
        self.assertEqual(shifted["high"], base["high"])

    def test_duel_rerolls_attack_against_a_habit(self):
        duel = make_duel(rng=ScriptRng([0.0]))
        duel.defence_habits = ["Parry High"] * 4
        turn = {"attack": "high", "tell": "reliable", "clue": "c", "candidates": ("high",)}
        _, note = duel._maybe_adapt(turn)
        self.assertEqual(note, tx.HABIT_NOTES["Parry High"])


# ---------------------------------------------------------------------
# 5. Range
# ---------------------------------------------------------------------
class RangeTests(unittest.TestCase):
    def test_weapon_bands(self):
        self.assertEqual(tx.weapon_band("dual_blades"), "close")
        self.assertEqual(tx.weapon_band("kage"), "mid")
        self.assertEqual(tx.weapon_band("nodachi"), "far")
        self.assertIsNone(tx.weapon_band("kusarigama"))

    def test_range_modifier(self):
        self.assertEqual(tx.player_range_modifier("close", "dual_blades"), 1)
        self.assertEqual(tx.player_range_modifier("far", "dual_blades"), -2)
        self.assertEqual(tx.player_range_modifier("far", "kusarigama"), 0)

    def test_dash_closes_and_step_back_opens(self):
        duel = make_duel()
        duel._exchange("Dash Slash", "high", {"attack": "high"})
        self.assertEqual(duel.band, "close")
        duel._exchange(tx.STEP_BACK_ACTION, "low", {"attack": "low"})
        self.assertEqual(duel.band, "mid")

    def test_step_back_slips_light_but_not_heavy(self):
        self.assertEqual(tx.step_back("high")["player_damage"], 0)
        self.assertEqual(tx.step_back("heavy")["player_damage"], tx.STEP_BACK_HEAVY_DAMAGE)

    def test_enemy_hits_harder_at_his_band(self):
        spear = simple_enemy(fighter="distance")
        self.assertEqual(tx.enemy_range_modifier("far", spear), 1)
        self.assertEqual(tx.enemy_range_modifier("close", spear), 0)


# ---------------------------------------------------------------------
# 6. Strings
# ---------------------------------------------------------------------
class StringTests(unittest.TestCase):
    def test_no_string_in_opening_turns(self):
        self.assertEqual(tx.string_length(simple_enemy(kind="boss"), 1, ScriptRng([0.0])), 0)

    def test_string_rolls(self):
        self.assertEqual(tx.string_length(simple_enemy(), 5, ScriptRng([0.0])), 2)
        self.assertEqual(tx.string_length(simple_enemy(kind="boss"), 5, ScriptRng([0.0, 0.0])), 3)
        self.assertEqual(tx.string_length(simple_enemy(), 5, ScriptRng([0.99])), 0)

    def test_clean_string_gives_tempo_and_posture(self):
        ui = QuietUI(actions=["Parry High", "Parry Low"])
        duel = make_duel(ui=ui)
        original = tx.string_followups
        tx.string_followups = lambda count, first, rng=None: ["low"]
        try:
            first = {"attack": "high", "tell": "reliable", "clue": "c", "candidates": ("high",)}
            duel._run_string(first, first, 2)
        finally:
            tx.string_followups = original
        self.assertEqual(duel.player_health, 15)
        self.assertEqual(duel.initiative, "player")
        self.assertGreaterEqual(duel.enemy_posture, tx.STRING_CLEAN_POSTURE)

    def test_string_offers_only_defences(self):
        ui = QuietUI(actions=["Parry High", "Parry High"])
        duel = make_duel(ui=ui)
        first = {"attack": "high", "tell": "reliable", "clue": "c", "candidates": ("high",)}
        duel._run_string(first, first, 2)
        self.assertEqual(ui.offered[0], tx.STRING_DEFENCES)


# ---------------------------------------------------------------------
# 7. Reading clues
# ---------------------------------------------------------------------
class ReadingTests(unittest.TestCase):
    tables = (combat.RELIABLE_CLUES, combat.AMBIGUOUS_CLUES)

    def test_deception_by_fighter_and_kind(self):
        self.assertEqual(tx.enemy_deception(simple_enemy()), 1)
        self.assertEqual(tx.enemy_deception(simple_enemy(fighter="trickster")), 2)
        self.assertEqual(tx.enemy_deception(simple_enemy(kind="miniboss", fighter="bell_widow")), 3)

    def test_low_perception_blurs_reliable_clues(self):
        turn = {"attack": "high", "tell": "reliable", "clue": "x", "candidates": ("high",)}
        seen = tx.read_clue(turn, -1, self.tables, random.Random(1))
        self.assertGreater(len(seen["candidates"]), 1)
        self.assertIn("high", seen["candidates"])

    def test_very_low_perception_can_lie_and_warns(self):
        turn = {"attack": "high", "tell": "reliable", "clue": "x", "candidates": ("high",)}
        seen = tx.read_clue(turn, -2, self.tables, ScriptRng([0.0]))
        self.assertTrue(seen["uncertain"])
        self.assertTrue(seen.get("false_clue"))
        self.assertNotIn("high", seen["candidates"])

    def test_high_perception_gives_insight(self):
        turn = {"attack": "high", "tell": "ambiguous", "clue": "x", "candidates": ("high", "low")}
        seen = tx.read_clue(turn, 2, self.tables, random.Random(1))
        self.assertIn("not the low", seen["insight"])

    def test_specials_are_never_altered(self):
        turn = {"attack": "heavy", "tell": "reliable", "clue": "S", "candidates": ("heavy",),
                "special": {"name": "X"}}
        self.assertEqual(tx.read_clue(turn, -3, self.tables, ScriptRng([0.0]))["clue"], "S")

    def test_guard_read_needs_perception(self):
        weights = {"guard_high": 9, "guard_low": 1, "evade": 1, "counter": 1}
        self.assertIn("cannot", tx.guard_read(weights, -1))
        self.assertIn("high guard", tx.guard_read(weights, 1))


# ---------------------------------------------------------------------
# 8. Injuries
# ---------------------------------------------------------------------
class InjuryTests(unittest.TestCase):
    def test_strikes_wound_matching_limb(self):
        self.assertEqual(tx.resolve_offence(tx.STRIKE_HIGH, "guard_low")["enemy_injury"], "arm")
        self.assertEqual(tx.resolve_offence(tx.STRIKE_LOW, "guard_high")["enemy_injury"], "leg")

    def test_enemy_arm_wound_weakens_his_hits(self):
        duel = make_duel()
        duel.enemy_injuries = {"arm": 2, "leg": 0}
        duel._exchange("Parry High", "low", {"attack": "low"})
        self.assertEqual(duel.player_health, 15 - (combat.LIGHT_ATTACK_DAMAGE - 2))

    def test_heavy_hit_wounds_player_arm_and_persists(self):
        duel = make_duel()
        duel._exchange("Parry High", "heavy", {"attack": "heavy"})
        self.assertEqual(duel.injuries["arm"], 1)
        self.assertEqual(duel._result("victory")["injuries"]["arm"], 1)

    def test_leg_wound_breaks_dash_evasion(self):
        duel = make_duel(ps=player_state(injuries={"arm": 0, "leg": 1}))
        duel._exchange("Dash Slash", "high", {"attack": "high"})
        self.assertLess(duel.player_health, 15)

    def test_enemy_leg_wound_removes_evasion(self):
        weights = tx.reaction_weights(simple_enemy(fighter="distance"), None, 1, leg_wounds=2)
        self.assertEqual(weights["evade"], 0)

    def test_run_state_carries_and_rests_wounds(self):
        state = RunState("Chudan")
        state.apply_combat_result({"health": 10, "injuries": {"arm": 1, "leg": 0}})
        self.assertEqual(state.player_combat_state()["injuries"]["arm"], 1)
        self.assertTrue(state.rest_wounds())
        self.assertEqual(state.injuries, {"arm": 0, "leg": 0})

    def test_healing_closes_one_wound(self):
        injuries, part = tx.heal_one_injury({"arm": 1, "leg": 1})
        self.assertEqual(part, "leg")
        self.assertEqual(injuries, {"arm": 1, "leg": 0})


# ---------------------------------------------------------------------
# 9. Clashes
# ---------------------------------------------------------------------
class ClashTests(unittest.TestCase):
    def test_rock_paper_scissors(self):
        self.assertEqual(tx.resolve_clash("Push", "Slip", 2, 2), "win")
        self.assertEqual(tx.resolve_clash("Slip", "Yield", 2, 2), "win")
        self.assertEqual(tx.resolve_clash("Yield", "Push", 2, 2), "win")
        self.assertEqual(tx.resolve_clash("Push", "Yield", 2, 2), "lose")

    def test_tie_goes_to_power(self):
        rng = ScriptRng()
        rng.randint = lambda a, b: 0
        self.assertEqual(tx.resolve_clash("Push", "Push", 5, 2, rng), "win")
        self.assertEqual(tx.resolve_clash("Push", "Push", 2, 5, rng), "lose")
        self.assertEqual(tx.resolve_clash("Push", "Push", 3, 3, rng), "bind")

    def test_unopened_iaido_into_a_cut_becomes_a_clash(self):
        ui = QuietUI(clashes=["Push"])
        duel = make_duel(ui=ui)
        original = tx.choose_enemy_clash
        tx.choose_enemy_clash = lambda *a, **k: "Slip"
        try:
            duel._exchange("Iaido Strike", "high", {"attack": "high"})
        finally:
            tx.choose_enemy_clash = original
        self.assertEqual(duel.player_health, 15)
        self.assertLess(duel.enemy_health, 20)
        self.assertEqual(duel.initiative, "player")

    def test_counter_reaction_triggers_offence_clash(self):
        self.assertTrue(tx.resolve_offence(tx.STRIKE_HIGH, "counter")["clash"])
        lost = tx.resolve_clash_outcome(tx.STRIKE_HIGH, "lose")
        self.assertEqual(lost["player_damage"], tx.CLASH_COUNTER_DAMAGE)


# ---------------------------------------------------------------------
# Stats and full duels
# ---------------------------------------------------------------------
class StatAndDuelTests(unittest.TestCase):
    def test_train_stat_and_cap(self):
        state = RunState("Chudan")
        self.assertTrue(state.train_stat("strength"))
        self.assertEqual(state.stats["strength"], 2)
        state.stats["strength"] = tx.MAX_STAT
        self.assertFalse(state.train_stat("strength"))
        self.assertNotIn("strength", state.trainable_stats())

    def test_strength_raises_strike_damage(self):
        weak = tx.resolve_offence(tx.STRIKE_HIGH, "guard_low", {"strength": 1})
        strong = tx.resolve_offence(tx.STRIKE_HIGH, "guard_low", {"strength": 3})
        self.assertEqual(strong["enemy_damage"] - weak["enemy_damage"], 2)

    def test_full_duels_finish_for_every_enemy(self):
        from shadowblade.core.content import MINIBOSSES, STAGES
        enemies = list(STAGES) + [dict(v, profile_key=k) for k, v in MINIBOSSES.items()]
        for index, enemy in enumerate(enemies):
            rng = random.Random(index)
            ui = QuietUI(actions=[lambda c, r=rng: r.choice(c)] * 400)
            result = combat.play_fight(enemy, "Chudan", player_state(), rng=rng, ui=ui)
            self.assertIn(result["outcome"], ("victory", "defeat"), enemy["name"])
            self.assertIn("injuries", result)

    def test_abandon_returns_abandoned(self):
        result = combat.play_fight(simple_enemy(), "Chudan", player_state(),
                                   rng=random.Random(1), ui=QuietUI(actions=[None]))
        self.assertEqual(result["outcome"], "abandoned")


if __name__ == "__main__":
    unittest.main()
