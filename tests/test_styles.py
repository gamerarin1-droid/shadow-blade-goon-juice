"""Tests for martial arts styles (shadowblade/core/styles.py) and their hooks."""

import collections
import random
import unittest

from shadowblade.core import combat
from shadowblade.core import styles as S
from shadowblade.core import tactics as tx
from shadowblade.core.duel import Duel, QuietUI
from shadowblade.core.run_state import PLAYER_MAX_HEALTH, RunState
from shadowblade.core.synergies import WEAPONS, weapon_family


def enemy(**overrides):
    data = {"name": "Test Ronin", "hp": 20, "kind": "regular", "fighter": "balanced",
            "weights": {"high": 4, "low": 3, "heavy": 3}}
    data.update(overrides)
    return data


def duel_for(style_key, **ps_overrides):
    state = RunState(style=style_key, rng=random.Random(1))
    ps = state.player_combat_state()
    ps.update(ps_overrides)
    return Duel(enemy(), state.stance, ps, rng=random.Random(2), ui=QuietUI())


class RosterTests(unittest.TestCase):
    def test_exactly_111_styles(self):
        self.assertEqual(len(S.STYLES), 111)
        self.assertEqual(len(S.STYLE_ORDER), len(set(S.STYLE_ORDER)))

    def test_rarity_counts(self):
        counts = collections.Counter(s["rarity"] for s in S.STYLES.values())
        self.assertEqual(counts["common"], 30)
        self.assertEqual(counts["legendary"], 10)
        self.assertEqual(counts["demon_king"] + counts["asura"], 8)
        self.assertEqual(sum(counts.values()), 111)

    def test_demon_king_and_asura_share_a_tier(self):
        self.assertEqual(S.RARITIES["demon_king"]["tier"], S.RARITIES["asura"]["tier"])
        self.assertGreater(S.RARITIES["asura"]["tier"], S.RARITIES["legendary"]["tier"])

    def test_signature_styles_requested(self):
        self.assertEqual(S.STYLES["plum_blossom_sword"]["rarity"], "legendary")
        self.assertEqual(S.STYLES["diamond_body"]["rarity"], "legendary")
        self.assertEqual(S.STYLES["diamond_body"]["weapon"], "fist")

    def test_every_style_is_complete(self):
        for key, style in S.STYLES.items():
            self.assertIn(style["rarity"], S.RARITIES, key)
            self.assertIn(style["class"], S.CLASSES, key)
            self.assertIn(style["weapon"], S.WEAPON_FAMILIES, key)
            self.assertIn(style["signature"], S.SIGNATURES, key)
            self.assertIn(S.base_stance(key), combat.STANCES, key)
            self.assertIn(S.starter_weapon(key), WEAPONS, key)
            self.assertEqual(weapon_family(S.starter_weapon(key)), style["weapon"], key)
            self.assertTrue(S.describe(key)["signature_text"])

    def test_every_class_is_used(self):
        used = {s["class"] for s in S.STYLES.values()}
        self.assertEqual(used, set(S.CLASS_ORDER))


class RollTests(unittest.TestCase):
    def test_roll_three_distinct(self):
        for seed in range(50):
            keys = S.roll_styles(3, rng=random.Random(seed))
            self.assertEqual(len(keys), 3)
            self.assertEqual(len(set(keys)), 3)

    def test_start_roll_mostly_low_rarity(self):
        rng = random.Random(7)
        counts = collections.Counter(
            S.STYLES[k]["rarity"] for _ in range(2000) for k in S.roll_styles(3, rng=rng)
        )
        self.assertGreater(counts["common"], counts["rare"])
        self.assertGreater(counts["rare"], counts["legendary"])

    def test_boss_roll_never_common(self):
        rng = random.Random(3)
        for _ in range(200):
            for key in S.roll_styles(3, S.BOSS_WEIGHTS, rng):
                self.assertNotIn(S.STYLES[key]["rarity"], ("common", "uncommon"))

    def test_exclude_owned(self):
        owned = S.STYLE_ORDER[:100]
        keys = S.roll_styles(3, S.START_WEIGHTS, random.Random(1), exclude=owned)
        self.assertFalse(set(keys) & set(owned))


class RunStateStyleTests(unittest.TestCase):
    def test_style_sets_stance_weapon_hp(self):
        state = RunState(style="diamond_body")
        self.assertEqual(state.stance, "Gogan")
        self.assertEqual(state.equipped_weapon, "fists")
        self.assertEqual(state.max_health, PLAYER_MAX_HEALTH + S.hp_bonus("diamond_body"))
        self.assertEqual(state.health, state.max_health)

    def test_legacy_stance_still_works(self):
        state = RunState("Chudan")
        self.assertIsNone(state.style)
        self.assertEqual(state.stance, "Chudan")
        self.assertEqual(state.max_health, PLAYER_MAX_HEALTH)

    def test_effective_stats_include_style(self):
        state = RunState(style="heavenly_demon")
        effective = state.effective_stats()
        self.assertEqual(sum(effective.values()), 3 + S.RARITIES["demon_king"]["stat_points"])
        self.assertEqual(state.player_combat_state()["style"], "heavenly_demon")

    def test_learn_and_switch_style(self):
        state = RunState(style="street_boxing")
        self.assertTrue(state.learn_style("plum_blossom_sword"))
        self.assertFalse(state.learn_style("plum_blossom_sword"))
        self.assertTrue(state.switch_style("plum_blossom_sword"))
        self.assertEqual(state.style, "plum_blossom_sword")
        self.assertEqual(weapon_family(state.equipped_weapon), "sword")
        self.assertEqual(state.stance, S.base_stance("plum_blossom_sword"))

    def test_cannot_switch_to_unlearned(self):
        state = RunState(style="street_boxing")
        self.assertFalse(state.switch_style("diamond_body"))

    def test_boss_blade_not_forced_on_fist_style(self):
        state = RunState(style="street_boxing")
        state.grant_boss_reward("ashen")
        self.assertEqual(state.equipped_weapon, "fists")
        state2 = RunState(style="basic_swordsmanship")
        state2.grant_boss_reward("ashen")
        self.assertEqual(weapon_family(state2.equipped_weapon), "sword")


class SignatureTests(unittest.TestCase):
    def test_bloom_every_third_hit(self):
        duel = duel_for("plum_blossom_sword")
        p = S.power("plum_blossom_sword")
        base = S.style_mods("plum_blossom_sword")["attack"]
        hits = [duel._style_bonus(5, {"messages": []}, "strike") for _ in range(3)]
        self.assertEqual(hits[0], 5 + base)
        self.assertEqual(hits[2], 5 + base + 2 * p)

    def test_iron_body_absorbs_first_blows(self):
        duel = duel_for("diamond_body")
        p = S.power("diamond_body")
        guard = S.style_mods("diamond_body")["guard"]
        result = {"player_damage": 8, "messages": []}
        duel._mitigate(result)
        self.assertEqual(result["player_damage"], max(0, 8 - guard - p))

    def test_first_strike_takes_initiative(self):
        duel = duel_for("sword_saint")
        self.assertEqual(duel.initiative, "player")
        self.assertGreater(duel.enemy_posture, 0)

    def test_dominion_shortens_his_posture_and_costs_you(self):
        plain = duel_for("street_boxing")
        demon = duel_for("heavenly_demon")
        self.assertLess(demon.enemy_posture_max, plain.enemy_posture_max)
        result = {"player_damage": 5, "messages": []}
        demon._mitigate(result)
        self.assertEqual(result["player_damage"], 5 + 1)

    def test_asura_stacks_from_wounds(self):
        duel = duel_for("six_armed_asura")
        for _ in range(3):
            duel._mitigate({"player_damage": 4, "messages": []})
        self.assertEqual(duel.asura_stacks, 3)
        plain = duel._style_bonus(5, {"messages": []}, "strike")
        self.assertGreaterEqual(plain, 5 + 3)

    def test_rage_below_half_hp(self):
        duel = duel_for("tavern_brawling")
        calm = duel._style_bonus(5, {"messages": []}, "strike")
        duel.player_health = 1
        angry = duel._style_bonus(5, {"messages": []}, "strike")
        self.assertGreater(angry, calm)

    def test_insight_raises_read_margin(self):
        plain = duel_for("street_boxing")
        seer = duel_for("big_dipper_fist")
        self.assertGreater(seer._margin(), plain._margin())

    def test_tank_posture_and_qi_master_pool(self):
        tank = duel_for("diamond_body")
        qi = duel_for("taiji_sword")
        plain = duel_for("street_boxing")
        self.assertGreater(tank.player_posture_max, plain.player_posture_max)
        self.assertGreater(qi.qi_cap, plain.qi_cap)

    def test_every_style_can_finish_a_duel(self):
        from shadowblade.core.content import STAGES
        for index, key in enumerate(S.STYLE_ORDER):
            rng = random.Random(index)
            state = RunState(style=key, rng=rng)
            ui = QuietUI(actions=[lambda c, r=rng: r.choice(c)] * 400)
            result = combat.play_fight(STAGES[index % len(STAGES)], state.stance,
                                       state.player_combat_state(), rng=rng, ui=ui)
            self.assertIn(result["outcome"], ("victory", "defeat"), key)


if __name__ == "__main__":
    unittest.main()
