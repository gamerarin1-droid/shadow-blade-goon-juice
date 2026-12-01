"""Run state for Shadow Blade.

Keeps everything that must survive between stages: health, stance,
items, techniques and the fixed mini-boss rolls for each region. All
methods are plain Python and contain no terminal code, so they are easy
to test.

The Ashen Province roll (Stage 5) keeps its original attribute name so
existing saves, tests and the developer panel continue to work.
"""

import random

from shadowblade.core.content import (
    BONUSES,
    BONUS_ORDER,
    ITEMS,
    MINIBOSS_REGION,
    MINIBOSSES,
    MINIBOSS_RELIC_ORDERS,
    REGION_BOSS_REWARDS,
    REGION_MINIBOSSES,
    REGIONS,
    REWARD_POOLS,
    STAGES,
    TECHNIQUES,
    WEAPON_REWARD_POOL,
    region_for_stage,
)
from shadowblade.core import styles as style_data
from shadowblade.core.synergies import weapon_family
from shadowblade.core.tactics import DEFAULT_STATS, MAX_STAT, STAT_KEYS, empty_injuries

PLAYER_MAX_HEALTH = 15
MINIBOSS_CHANCE = 0.20


class RunState:
    """One complete attempt through every unlocked region."""

    def __init__(self, stance=None, rng=None, style=None):
        """Start a run with a martial arts style (or a legacy stance name).

        RunState(style="plum_blossom_sword") is the normal way. A bare
        stance name such as RunState("Chudan") still works for old code and
        tests: it fights with that stance's rules and no style bonuses.
        """
        if rng is None:
            rng = random
        if style is None and stance in style_data.STYLES:
            style, stance = stance, None

        self.style = style
        self.styles = [style] if style else []   # learned style keys
        self.stance = style_data.base_stance(style) if style else (stance or "Chudan")
        self.max_health = PLAYER_MAX_HEALTH + (style_data.hp_bonus(style) if style else 0)
        self.health = self.max_health
        self.stage = 1
        self.items = {}        # item key -> count
        self.weapons = ["kage"]  # collected weapon keys (KAGE is standard)
        self.equipped_weapon = "kage"
        if style:
            starter = style_data.starter_weapon(style)
            if starter not in self.weapons:
                self.weapons.append(starter)
            self.equipped_weapon = starter
        self.techniques = {}   # technique key -> charges
        self.sharpened_edge = 0  # banked +2 attack bonuses
        self.completed = False
        # Martial stats (tactics.py) and wounds that last between duels.
        self.stats = dict(DEFAULT_STATS)
        self.injuries = empty_injuries()

        # One fixed mini-boss roll per region, made once per run. The
        # developer panel never rerolls these.
        self.miniboss_rolls = {}
        for region in REGIONS:
            key = region["key"]
            roll = None
            if rng.random() < MINIBOSS_CHANCE:
                pool = REGION_MINIBOSSES[key]
                pick = rng.choice(list(pool))
                # Keep a custom test RNG from selecting outside the pool.
                if pick not in pool:
                    pick = pool[0]
                roll = pick
            self.miniboss_rolls[key] = roll

        # Original Ashen Province attribute, kept as the source of truth
        # for Stage 5 and for compatibility with older code and tests.
        self.stage5_miniboss = self.miniboss_rolls["ashen"]
        self.stage15_miniboss = self.miniboss_rolls["mistveil"]

    # --- Region, stage and enemy -------------------------------------
    def current_region(self):
        """Region metadata for the stage the player is on."""
        return region_for_stage(self.stage)

    def current_region_key(self):
        return self.current_region()["key"]

    def current_enemy(self):
        """Return the enemy profile for the current stage."""
        region = self.current_region()
        if self.stage == region["miniboss_stage"]:
            key = self.region_miniboss(self.current_region_key())
            if key:
                enemy = dict(MINIBOSSES[key])
                enemy["profile_key"] = key
                return enemy
        return dict(STAGES[self.stage - 1])

    def region_miniboss(self, region_key):
        """The rolled mini-boss key for one region, or None."""
        if region_key == "ashen":
            return self.stage5_miniboss
        return self.miniboss_rolls.get(region_key)

    def set_miniboss_encounter(self, region_key, key):
        """Force a regional mini-boss (or None) for the current run."""
        if region_key == "ashen":
            self.stage5_miniboss = key
        else:
            self.miniboss_rolls[region_key] = key
            if region_key == "mistveil":
                self.stage15_miniboss = key

    def advance_stage(self):
        """Move to the next stage after a victory."""
        self.stage += 1
        if self.stage > len(STAGES):
            self.stage = len(STAGES)
            self.completed = True

    # --- Items --------------------------------------------------------
    def item_count(self, key):
        return self.items.get(key, 0)

    def has_item(self, key):
        return self.item_count(key) > 0

    def add_item(self, key):
        """Add one item, respecting its stack limit. Returns True if added."""
        item = ITEMS[key]
        maximum = item.get("max_stack", 1)
        if self.item_count(key) >= maximum:
            return False
        self.items[key] = self.item_count(key) + 1
        return True

    def item_available(self, key):
        """Can this item be granted or used right now?"""
        item = ITEMS[key]
        if self.item_count(key) >= item.get("max_stack", 1):
            return False
        if key == "spirit_elixir" and not self.techniques_needing_charge():
            return False
        return True

    # --- Small combat bonuses -----------------------------------------
    def add_sharpened_edge(self, amount=1):
        """Bank Sharpened Edge uses. Returns how many were added."""
        maximum = BONUSES["sharpened_edge"]["max_stack"]
        added = min(amount, maximum - self.sharpened_edge)
        self.sharpened_edge += added
        return added

    def apply_bonus(self, key):
        """Apply one small combat bonus. Returns (applied, message)."""
        if key == "sharpened_edge":
            if self.sharpened_edge < BONUSES[key]["max_stack"]:
                self.add_sharpened_edge(1)
                return True, (
                    f"Sharpened Edge banks +2 damage "
                    f"({self.sharpened_edge}/{BONUSES[key]['max_stack']})."
                )
            healed = min(1, self.max_health - self.health)
            self.health += healed
            return True, f"Sharpened Edge is full; you recover {healed} HP instead."

        if key == "iron_will":
            healed = min(2, self.max_health - self.health)
            if healed > 0:
                self.health += healed
                return True, f"Iron Will restores {healed} HP."
            if self.add_sharpened_edge(1):
                return True, "Already at full health; Iron Will banks a Sharpened Edge use."
            healed = min(1, self.max_health - self.health)
            self.health += healed
            return True, f"Iron Will has no wound to close; you recover {healed} HP."

        if key == "focused_mind":
            needs_charge = self.techniques_needing_charge()
            if needs_charge:
                technique_key = needs_charge[0]
                self.techniques[technique_key] += 1
                name = TECHNIQUES[technique_key]["name"]
                return True, f"Focused Mind restores one charge of {name}."
            if self.add_sharpened_edge(1):
                return True, "All charges are full; Focused Mind banks a Sharpened Edge use."
            healed = min(1, self.max_health - self.health)
            self.health += healed
            return True, f"All charges are full; Focused Mind restores {healed} HP instead."

        return False, "That bonus is not recognised."

    def grant_reward(self, key):
        """Grant one item or bonus. Returns a result dictionary."""
        if key in ITEMS:
            if ITEMS[key].get("kind") == "blade":
                return self.grant_weapon(key)
            if self.add_item(key):
                return {
                    "key": key,
                    "applied": True,
                    "message": f"You gain {ITEMS[key]['name']}.",
                }
            return {
                "key": key,
                "applied": False,
                "message": f"Your pack is full for {ITEMS[key]['name']}.",
            }

        applied, message = self.apply_bonus(key)
        return {"key": key, "applied": applied, "message": message}

    def grant_weapon(self, key):
        """Claim a collectible weapon. It is not auto-equipped."""
        if key in self.weapons:
            return {
                "key": key,
                "applied": False,
                "message": f"You already carry {ITEMS[key]['name']}.",
            }
        if not self.add_item(key):
            return {
                "key": key,
                "applied": False,
                "message": f"Your pack is full for {ITEMS[key]['name']}.",
            }
        self.weapons.append(key)
        return {
            "key": key,
            "applied": True,
            "message": (
                f"You claim {ITEMS[key]['name']}. "
                "Equip it between duels to change your fighting style."
            ),
        }

    def techniques_needing_charge(self):
        """Keys of unlocked techniques below their charge cap."""
        return [
            key for key, charges in self.techniques.items()
            if charges < TECHNIQUES[key]["max_charges"]
        ]

    # --- Techniques ---------------------------------------------------
    def unlock_technique(self, key):
        """Unlock a technique at full charges. Returns True if it is new."""
        if key in self.techniques:
            return False
        self.techniques[key] = TECHNIQUES[key]["max_charges"]
        return True

    def grant_ash_gate_katana(self):
        """Award the Stage 10 legendary blade. Returns True if newly added."""
        return self.add_item("ash_gate_katana")

    def equip_weapon(self, key):
        """Equip a collected boss weapon. Returns True if equipped."""
        if key not in self.weapons:
            return False
        self.equipped_weapon = key
        return True

    # --- Styles ---------------------------------------------------------
    def learn_style(self, key):
        """Add a style scroll to the run. Returns True if it is new."""
        if key not in style_data.STYLES or key in self.styles:
            return False
        self.styles.append(key)
        return True

    def switch_style(self, key):
        """Fight with another learned style. Weapon and HP follow the style."""
        if key not in self.styles:
            return False
        old_bonus = style_data.hp_bonus(self.style) if self.style else 0
        new_bonus = style_data.hp_bonus(key)
        self.style = key
        self.stance = style_data.base_stance(key)
        self.max_health = max(1, self.max_health - old_bonus + new_bonus)
        if new_bonus > old_bonus:
            self.health += new_bonus - old_bonus
        self.health = max(1, min(self.health, self.max_health))
        self.equip_style_weapon()
        return True

    def equip_style_weapon(self):
        """Equip the best owned weapon of the style's family (or its starter)."""
        if not self.style:
            return self.equipped_weapon
        family = style_data.get_style(self.style)["weapon"]
        if weapon_family(self.equipped_weapon) == family:
            return self.equipped_weapon
        owned = [w for w in self.weapons if weapon_family(w) == family]
        # Prefer boss relic blades (listed later) over the starter.
        choice = owned[-1] if owned else style_data.starter_weapon(self.style)
        if choice not in self.weapons:
            self.weapons.append(choice)
        self.equipped_weapon = choice
        return choice

    def style_weapons(self):
        """Owned weapons that the current style can wield."""
        if not self.style:
            return list(self.weapons)
        family = style_data.get_style(self.style)["weapon"]
        return [w for w in self.weapons if weapon_family(w) == family]

    def effective_stats(self):
        """Trained stats plus the current style's rarity bonuses."""
        stats = dict(self.stats)
        if self.style:
            for key, bonus in style_data.stat_bonuses(self.style).items():
                stats[key] = stats.get(key, 1) + bonus
        return stats

    def train_stat(self, key):
        """Raise one martial stat by 1. Returns True if it changed."""
        if key not in STAT_KEYS or self.stats.get(key, 1) >= MAX_STAT:
            return False
        self.stats[key] = self.stats.get(key, 1) + 1
        return True

    def trainable_stats(self):
        """Stats that are not yet at their cap."""
        return [key for key in STAT_KEYS if self.stats.get(key, 1) < MAX_STAT]

    def rest_wounds(self):
        """A boss victory gives time to bind every wound."""
        had_wounds = any(self.injuries.values())
        self.injuries = empty_injuries()
        return had_wounds

    def grant_boss_reward(self, region_key=None):
        """Award the major-boss blade for a region and equip it."""
        if region_key is None:
            region_key = self.current_region_key()
        key = REGION_BOSS_REWARDS[region_key]
        newly_added = self.add_item(key)
        if key not in self.weapons:
            self.weapons.append(key)
        # Relic blades are swords: only equip if the style wields one.
        if not self.style or weapon_family(key) == style_data.get_style(self.style)["weapon"]:
            self.equipped_weapon = key
        return newly_added

    def grant_miniboss_rewards(self, miniboss_key):
        """Grant the mini-boss technique and a useful reward, never nothing.

        The intended relic is preferred. If the player already owns it,
        another unowned relic from the same region, a consumable, or a
        small bonus is granted instead. Unique relics are never duplicated.
        """
        profile = MINIBOSSES[miniboss_key]
        region_key = MINIBOSS_REGION[miniboss_key]
        technique_key = profile["technique"]
        technique_new = self.unlock_technique(technique_key)
        if not technique_new:
            # Already known: refresh its charges instead of duplicating it.
            self.techniques[technique_key] = TECHNIQUES[technique_key]["max_charges"]

        item_key = self.choose_miniboss_item(profile["power_item"], region_key)
        item_result = self.grant_reward(item_key)
        return {
            "technique": technique_key,
            "technique_new": technique_new,
            "item": item_key,
            "item_applied": item_result["applied"],
            "item_message": item_result["message"],
        }

    def choose_miniboss_item(self, intended_relic, region_key="ashen"):
        """Pick a guaranteed useful mini-boss reward."""
        relic_order = [intended_relic]
        for key in MINIBOSS_RELIC_ORDERS[region_key]:
            if key not in relic_order:
                relic_order.append(key)

        for key in relic_order:
            if not self.has_item(key):
                return key

        for key in ("healing_elixir", "spirit_elixir", "mist_tonic"):
            if self.item_available(key):
                return key

        if self.sharpened_edge < BONUSES["sharpened_edge"]["max_stack"]:
            return "sharpened_edge"
        if self.techniques_needing_charge():
            return "focused_mind"
        return "iron_will"

    # --- Rewards ------------------------------------------------------
    def reward_choices(self):
        """Return three distinct, usable reward keys for a regular victory."""
        pool = REWARD_POOLS[self.current_region_key()]
        candidates = []

        for consumable in ("healing_elixir", "spirit_elixir", "mist_tonic"):
            if consumable not in pool:
                continue
            if self.item_available(consumable):
                candidates.append(consumable)

        for key in pool:
            if key in ("healing_elixir", "spirit_elixir", "mist_tonic"):
                continue
            if not self.has_item(key):
                candidates.append(key)

        # Uncollected secondary weapons can appear as a reward. They are
        # offered alongside the existing pool, never silently equipped.
        for key in WEAPON_REWARD_POOL:
            if key not in self.weapons:
                candidates.append(key)

        # Small bonuses always have an overflow effect, so they stay
        # useful even when one of their primary effects is maxed out.
        candidates.extend(BONUS_ORDER)

        # Remove duplicates while keeping the pool order.
        candidates = list(dict.fromkeys(candidates))

        if len(candidates) > 3:
            return random.sample(candidates, 3)
        return candidates[:3]

    # --- Combat bridge ------------------------------------------------
    def player_combat_state(self):
        """Data handed to combat.play_fight for one duel."""
        return {
            "health": self.health,
            "max_health": self.max_health,
            "techniques": dict(self.techniques),
            "items": dict(self.items),
            "sharpened_edge": self.sharpened_edge,
            "jade_protection": self.has_item("jade_protection"),
            "warrior_resolve": self.has_item("warrior_resolve"),
            "mask_focus": self.has_item("mask_focus"),
            "equipped_weapon": self.equipped_weapon,
            "ash_gate_katana": self.equipped_weapon == "ash_gate_katana",
            "reed_sandals": self.has_item("reed_sandals"),
            "bell_charm": self.has_item("bell_charm"),
            "tidebound_tachi": self.equipped_weapon == "tidebound_tachi",
            "stats": self.effective_stats(),
            "style": self.style,
            "injuries": dict(self.injuries),
        }

    def apply_combat_result(self, result):
        """Store health, techniques, items and Sharpened Edge after a duel."""
        self.health = max(0, result.get("health", self.health))
        self.techniques = dict(result.get("techniques", self.techniques))
        self.items = {
            key: count
            for key, count in result.get("items", self.items).items()
            if count > 0
        }
        self.sharpened_edge = max(
            0, result.get("sharpened_edge", self.sharpened_edge)
        )
        self.injuries = dict(result.get("injuries", self.injuries))

    def heal_after_victory(self):
        """Ashen Heart recovery. Returns the HP actually healed."""
        if not self.has_item("ashen_heart") or self.health <= 0:
            return 0
        healed = min(2, self.max_health - self.health)
        self.health += healed
        return healed
