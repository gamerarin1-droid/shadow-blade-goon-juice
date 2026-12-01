"""The duel loop: one fight from first clue to last cut.

combat.py keeps the exchange rules (resolve_turn), clue text and display
helpers. tactics.py holds the nine tactical systems. This module ties
them together turn by turn.

All input and output goes through a small UI object, so a whole duel can
be scripted and tested without a terminal (see QuietUI and the tests).
The real on-screen adapter is shadowblade.ui.combat_view.DuelView; a
future Godot frontend implements the same handful of methods.
"""

import random

from shadowblade.core import combat
from shadowblade.core import styles as style_data
from shadowblade.core import tactics as tx
from shadowblade.core.movesets import net_safe_feint_limit


# =====================================================================
# UI adapters
# =====================================================================
class QuietUI:
    """Scripted, silent UI for tests and simulations.

    actions is a list of action names (or callables taking the offered
    choices and returning one). clashes is a list of clash choices.
    """

    def __init__(self, actions=None, clashes=None, fallback="Parry High"):
        self.actions = list(actions or [])
        self.clashes = list(clashes or [])
        self.fallback = fallback
        self.log = []
        self.offered = []

    def choose(self, prompt, choices):
        self.offered.append(list(choices))
        if self.actions:
            pick = self.actions.pop(0)
            if callable(pick):
                pick = pick(choices)
            return pick
        if self.fallback in choices:
            return self.fallback
        return choices[0]

    def choose_clash(self):
        return self.clashes.pop(0) if self.clashes else "Push"

    def ask_consumable(self, items, health, max_health, techniques):
        usable = combat.usable_consumables(items, health, max_health, techniques)
        if not usable:
            return None
        return combat.apply_consumable(usable[0], items, health, max_health, techniques)

    def note(self, text, color="white"):
        self.log.append(text)

    def phase(self, enemy, phase, opening):
        self.log.append(f"PHASE {phase.get('name')}")

    def enemy_panel(self, *args, **kwargs):
        pass

    def offence_panel(self, *args, **kwargs):
        pass

    def string_panel(self, *args, **kwargs):
        pass

    def player_panel(self, *args, **kwargs):
        pass

    def exchange(self, turn, action, result, intent):
        self.log.extend(text for text, _ in result["messages"])


# =====================================================================
# The duel
# =====================================================================
def _defaults(result):
    """Fill the flags the bookkeeping expects on every exchange result."""
    for key in (
        "parry_success", "defensive_failure", "opening_granted", "opening_used",
        "feint_failed", "counter_success", "baited",
    ):
        result.setdefault(key, False)
    result.setdefault("technique_used", None)
    result.setdefault("player_damage", 0)
    result.setdefault("enemy_damage", 0)
    result.setdefault("messages", [])
    return result


class Duel:
    """One fight. Create it, then call run()."""

    def __init__(self, enemy, stance, player_state, rng=None, ui=None):
        self.rng = rng or random
        if ui is None:
            raise ValueError("Duel needs a ui adapter (DuelView, QuietUI, ...)")
        self.ui = ui
        self.enemy = dict(enemy)
        self.stance = stance
        ps = player_state

        # --- Original duel state ---
        self.max_health = ps.get("max_health", combat.PLAYER_MAX_HEALTH)
        self.player_health = ps.get("health", self.max_health)
        self.enemy_max = self.enemy.get("hp", combat.ENEMY_MAX_HEALTH)
        self.enemy_health = self.enemy_max
        self.techniques = dict(ps.get("techniques", {}))
        self.sharpened_edge = ps.get("sharpened_edge", 0)
        self.items = dict(ps.get("items", {}))
        self.weapon = ps.get("equipped_weapon")
        self.katana_bonus = combat.KATANA_DASH_BONUS if ps.get("ash_gate_katana") else 0
        self.tachi_bonus = combat.TACHI_IAIDO_BONUS if ps.get("tidebound_tachi") else 0
        self.jade_active = ps.get("jade_protection", False)
        self.warrior_active = ps.get("warrior_resolve", False)
        self.mask_active = ps.get("mask_focus", False)
        self.reed_sandals_active = ps.get("reed_sandals", False)
        self.bell_charm_active = ps.get("bell_charm", False)
        self.feint_bonus_extra = self.enemy.get("feint_bonus_extra", 0)

        self.history = []
        self.chudan_heal_used = False
        self.gedan_guard = True
        self.opening_ready = False
        self.feint_streak = 0
        self.iaido_streak = 0
        self.consumable_used = False
        self.feint_openings = 0
        limit = (
            combat.KAGERO_SAFE_FEINTS if stance in ("Kagero", "Kagebushi")
            else combat.FEINT_SAFE_OPENINGS
        )
        limit = net_safe_feint_limit(limit, self.weapon, stance)
        self.safe_feint_limit = max(0, limit + self.enemy.get("feint_limit_delta", 0))
        self.reed_sandals_used = False
        self.enemy_advantage = False
        self.last_action = None
        self.last_feint_succeeded = False
        self.last_iaido_from_feint = False
        self.turn = 1
        self.abandoned = False

        # --- Enemy attack plan ---
        self.phases = self.enemy.get("phases") or []
        if self.phases:
            self.phase_turns = combat.build_phase_turns(self.enemy, self.rng)
            self.phase_counters = {0: 0}
            self.phase_index = 0
            self.ui.phase(self.enemy, self.phases[0], True)
            self.enemy_turns = None
        else:
            self.phase_turns = None
            self.enemy_turns = combat.build_enemy_turns(
                20, self.rng, self.enemy.get("weights"),
                self.enemy.get("tell_schedule"), self.enemy.get("weights_cycle"),
            )
            combat.apply_special_turns(self.enemy_turns, self.enemy.get("special"))

        # --- Tactical state (tactics.py) ---
        self.stats = dict(tx.DEFAULT_STATS)
        self.stats.update(ps.get("stats") or {})
        self.level = tx.adapt_level(self.enemy)
        self.initiative = "enemy"
        self.offence_chain = 0
        self.player_posture = 0
        self.enemy_posture = 0
        self.enemy_posture_max = tx.enemy_posture_max(self.enemy)
        self.enemy_broken = 0
        self.player_staggered = False
        # --- Martial arts style (styles.py) ---
        self.style_key = ps.get("style")
        if self.style_key:
            self.mods = style_data.style_mods(self.style_key)
            self.style_name = style_data.get_style(self.style_key)["name"]
            self.art_name = style_data.get_style(self.style_key)["art"]
        else:
            self.mods = {name: 0 for name in (
                "attack", "counter", "dash", "heavy", "guard", "poise", "posture",
                "qi", "surge", "tempo", "evasion", "read",
            )}
            self.mods.update({"signature": None, "power": 0})
            self.style_name = self.art_name = None
        self.sig = self.mods["signature"]
        self.sig_power = self.mods["power"]
        self.player_posture_max = tx.PLAYER_POSTURE_MAX + self.mods["poise"]
        if self.sig == "fortress":
            self.player_posture_max += 2 * self.sig_power
        if self.sig == "dominion":
            self.enemy_posture_max = max(4, (self.enemy_posture_max * 2) // 3)
        self.max_chain = max(1, tx.MAX_OFFENCE_CHAIN + self.mods["tempo"])
        self.hits_landed = 0
        self.chain_hits = 0
        self.blows_absorbed = 0
        self.asura_stacks = 0

        self.qi_cap = tx.qi_max(self.stats) + self.mods["qi"]
        self.qi = (self.qi_cap + 1) // 2
        self.surge_ready = False
        self.band = ps.get("range", "mid")
        self.injuries = dict(tx.empty_injuries())
        self.injuries.update(ps.get("injuries") or {})
        self.enemy_injuries = tx.empty_injuries()
        self.defence_habits = []
        self.offence_habits = []
        self.clash_history = []
        self._apply_encounter(ps.get("encounter"))
        if self.sig == "first_strike":
            self.initiative = "player"
            self.enemy_posture += self.sig_power + 1
            self.ui.note(
                f"{self.art_name}! You move first — the tempo is yours.", "bold green",
            )

    # ------------------------------------------------------------------
    # Setup helpers
    # ------------------------------------------------------------------
    def _apply_encounter(self, encounter):
        """Open-world approach: how you reached him decides how it starts."""
        if encounter == "ambush":
            self.initiative = "player"
            self.enemy_posture = 3
            self.ui.note("You strike from his blind side. The tempo is yours.", "green")
        elif encounter == "caught":
            self.player_posture = 3
            preferred = tx.weapon_band(self.weapon) or "mid"
            self.band = "far" if preferred == "close" else "close"
            self.ui.note("He catches you off guard, at the wrong distance.", "red")

    def _current_weights(self):
        if self.phase_turns is not None:
            phase = self.phases[self.phase_index]
            return phase.get("weights") or self.enemy.get("weights") or combat.ATTACK_WEIGHTS
        return self.enemy.get("weights") or combat.ATTACK_WEIGHTS

    def _next_enemy_turn(self):
        if self.phase_turns is not None:
            index = combat.phase_index_for_health(
                self.enemy_health, self.enemy_max, self.phases,
            )
            if index != self.phase_index:
                self.phase_index = index
                self.phase_counters.setdefault(index, 0)
                self.ui.phase(self.enemy, self.phases[index], False)
            step = self.phase_counters[self.phase_index]
            self.phase_counters[self.phase_index] += 1
            turns = self.phase_turns[self.phase_index]
            return turns[step % len(turns)]
        return self.enemy_turns[(self.turn - 1) % len(self.enemy_turns)]

    def _margin(self):
        bonus = self.mods["read"] + (self.sig_power if self.sig == "insight" else 0)
        return tx.read_margin(self.stats, self.enemy) + bonus

    def _hit_damage(self, intent):
        if intent == "heavy":
            return combat.HEAVY_ATTACK_DAMAGE
        if intent == "feint":
            return 0
        return combat.LIGHT_ATTACK_DAMAGE

    # ------------------------------------------------------------------
    # Status text
    # ------------------------------------------------------------------
    def _tactical_lines(self):
        injuries = []
        for part, label in (("arm", "arm"), ("leg", "leg")):
            if self.injuries.get(part):
                injuries.append(f"{label} x{self.injuries[part]}")
        lines = [
            f"Posture {self._bar(self.player_posture, self.player_posture_max, 'yellow')} "
            f"{self.player_posture}/{self.player_posture_max}",
            f"Qi      {self._bar(self.qi, self.qi_cap, 'magenta')} {self.qi}/{self.qi_cap}",
            f"Range: {tx.BAND_LABELS[self.band]}  (your weapon wants "
            f"{tx.BAND_LABELS.get(tx.weapon_band(self.weapon), 'ANY')})",
        ]
        if self.surge_ready:
            lines.append("[magenta]Qi Surge charged — your next hit carries it.[/magenta]")
        if injuries:
            lines.append("[red]Wounds: " + ", ".join(injuries) + "[/red]")
        if self.player_staggered:
            lines.append("[bold red]STAGGERED — your guard is broken this turn.[/bold red]")
        return "\n".join(lines)

    def _enemy_lines(self):
        lines = [
            f"Posture {self._bar(self.enemy_posture, self.enemy_posture_max, 'yellow')} "
            f"{self.enemy_posture}/{self.enemy_posture_max}   "
            f"Prefers: {tx.BAND_LABELS[tx.enemy_band(self.enemy)]} range",
        ]
        wounds = [f"{p} x{n}" for p, n in self.enemy_injuries.items() if n]
        if wounds:
            lines.append("[green]His wounds: " + ", ".join(wounds) + "[/green]")
        if self.enemy_broken:
            lines.append("[bold green]HIS GUARD IS SHATTERED — execute him![/bold green]")
        return lines

    @staticmethod
    def _bar(value, maximum, color, width=10):
        maximum = max(1, maximum)
        filled = max(0, min(width, round(width * value / maximum)))
        return f"[{color}]{'▮' * filled}[/{color}][grey37]{'▯' * (width - filled)}[/grey37]"

    def _show_player(self):
        usable = combat.usable_consumables(
            self.items, self.player_health, self.max_health, self.techniques,
        )
        if self.consumable_used:
            status = "Consumable: already used this duel."
        elif usable:
            status = "Consumable: ready (one per duel)."
        else:
            status = "Consumable: none usable."
        self.ui.player_panel(
            self.player_health, self.max_health, self.stance, self.opening_ready,
            self.techniques, self.sharpened_edge, status, self._tactical_lines(),
        )
        return usable

    # ------------------------------------------------------------------
    # Shared menu handling (consumables, qi surge, execution)
    # ------------------------------------------------------------------
    def _common_actions(self, usable):
        actions = []
        if not self.surge_ready:
            if self.qi >= tx.QI_SURGE_COST:
                actions.append(tx.QI_SURGE_ACTION)
            else:
                actions.append(tx.QI_FORCE_ACTION)
        actions.append(combat.consumable_menu_label(self.consumable_used, usable))
        return actions

    def _handle_free_action(self, action, usable):
        """Actions that do not pass the turn. Returns True if handled."""
        consumable_label = combat.consumable_menu_label(self.consumable_used, usable)
        if action == consumable_label:
            if self.consumable_used:
                self.ui.note("You have already used a consumable this duel.", "yellow")
                return True
            if not usable:
                self.ui.note("Nothing in your pack can be used right now.", "dim")
                return True
            result = self.ui.ask_consumable(
                self.items, self.player_health, self.max_health, self.techniques,
            )
            if result is None:
                return True
            if result["used"]:
                self.consumable_used = True
                healed_hp = result["health"] > self.player_health
                self.player_health = result["health"]
                self.techniques = result["techniques"]
                self.items = result["items"]
                self.ui.note(result["message"], "green")
                if healed_hp:
                    self.injuries, part = tx.heal_one_injury(self.injuries)
                    if part:
                        self.ui.note(f"The remedy also closes your {part} wound.", "green")
                self.ui.note("Using an item does not pass the turn.", "dim")
            else:
                self.ui.note(result["message"], "yellow")
            return True

        if action in (tx.QI_SURGE_ACTION, tx.QI_FORCE_ACTION):
            surge = tx.qi_surge(self.qi, self.stats, self.rng)
            self.qi = surge["qi"]
            self.surge_ready = True
            if surge["deviation"]:
                self.player_health = max(0, self.player_health - surge["backlash"])
                self.qi_cap = max(2, self.qi_cap - surge["qi_scar"])
            for text, color in surge["messages"]:
                self.ui.note(text, color)
            return True
        return False

    def _execute(self):
        """Finish a shattered guard. Passes the turn; he cannot attack."""
        bonus_notes = {"messages": []}
        damage = self._empower(tx.execution_damage(self.stats), bonus_notes, "finisher")
        if self.sig in ("drain", "asura_frenzy"):
            self._style_heal(self.sig_power, f"{self.art_name} feeds on the kill", bonus_notes)
        messages = [(
            f"EXECUTION. You step through his shattered guard and cut for {damage}.",
            "bold green",
        )] + bonus_notes["messages"]
        self.enemy_health = max(0, self.enemy_health - damage)
        self.enemy_posture = 0
        self.enemy_broken = 0
        self.enemy_injuries = tx.add_injury(self.enemy_injuries, "arm")
        self.initiative = "player"
        self.offence_chain = 0
        result = _defaults({"enemy_damage": damage, "messages": messages,
                            "counter_success": True})
        self.ui.exchange(self.turn, "Execution", result, None)

    def _empower(self, damage, result, kind=None):
        """Apply style, Sharpened Edge and a charged Qi Surge to a landing hit.

        kind: "dash", "counter", "heavy", "strike", "clash", "finisher",
        "feint" or None. It decides which style bonuses apply.
        """
        if damage <= 0:
            if kind in ("strike", "heavy"):
                self.chain_hits = 0
            return damage
        damage = self._style_bonus(damage, result, kind)
        if self.sharpened_edge > 0:
            damage += combat.SHARPENED_EDGE_BONUS
            self.sharpened_edge -= 1
            result["messages"].append((
                f"Sharpened Edge adds {combat.SHARPENED_EDGE_BONUS} damage.", "cyan",
            ))
        if self.surge_ready:
            surge = tx.QI_SURGE_DAMAGE + self.mods["surge"]
            if self.sig == "flow":
                surge += self.sig_power
            damage += surge
            self.enemy_posture += tx.QI_SURGE_POSTURE
            self.surge_ready = False
            result["messages"].append((
                f"Your qi surge erupts through the blade: +{surge}.",
                "magenta",
            ))
        return damage

    def _style_bonus(self, damage, result, kind):
        """Class modifiers and signature arts on a hit that lands."""
        if not self.style_key:
            return damage
        p = self.sig_power
        bonus = self.mods["attack"]
        notes = []
        if kind == "dash":
            bonus += self.mods["dash"]
        elif kind == "heavy":
            bonus += self.mods["heavy"]
        elif kind == "counter":
            bonus += self.mods["counter"]
            if self.sig == "counter_storm":
                bonus += p
                self.enemy_posture += 1
        posture = self.mods["posture"]
        if self.sig == "crusher" and kind in ("heavy", "counter"):
            posture += 2 * p
        self.enemy_posture += posture

        self.hits_landed += 1
        if self.sig == "bloom" and self.hits_landed % 3 == 0:
            bonus += 2 * p
            notes.append(f"{self.art_name} — the blossoms open (+{2 * p})")
        if self.sig == "rage" and self.player_health * 2 < self.max_health:
            bonus += p + 1
            notes.append(f"{self.art_name} — fury below half HP (+{p + 1})")
        if self.sig == "momentum" and kind in ("strike", "heavy"):
            self.chain_hits += 1
            extra = min(self.chain_hits, p + 1)
            bonus += extra
            if extra > 1:
                notes.append(f"{self.art_name} — momentum x{extra}")
        if self.sig == "clash_master" and kind == "clash":
            bonus += p + 1
        if self.sig == "dominion":
            bonus += p
        if self.sig == "asura_frenzy" and self.asura_stacks:
            bonus += self.asura_stacks
            notes.append(f"{self.art_name} — {self.asura_stacks} wounds burn (+{self.asura_stacks})")

        damage = max(1, damage + bonus)
        if bonus > 0 and not notes:
            notes.append(f"{self.style_name} (+{bonus})")
        for note in notes:
            result["messages"].append((note + ".", "bold magenta"))
        return damage

    def _mitigate(self, result, action=None, intent=None):
        """Style defences against a blow that lands on you."""
        damage = result["player_damage"]
        if damage <= 0 or not self.style_key:
            return
        p = self.sig_power
        if self.mods["evasion"] and intent == "heavy" and action in (
            "Dash Slash", tx.STEP_BACK_ACTION,
        ):
            damage = max(0, damage - self.mods["evasion"])
        if self.mods["guard"] and damage > 0:
            damage = max(1, damage - self.mods["guard"])
        if self.sig == "iron_body" and damage > 0 and self.blows_absorbed < p:
            self.blows_absorbed += 1
            damage = max(0, damage - p)
            result["messages"].append((
                f"{self.art_name} — the blow breaks on your body (-{p}).", "bold cyan",
            ))
        if self.sig == "dominion" and damage > 0:
            damage += 1
        if self.sig == "asura_frenzy" and damage > 0:
            self.asura_stacks = min(p + 2, self.asura_stacks + 1)
        result["player_damage"] = damage

    def _style_heal(self, amount, reason, result):
        healed = min(amount, self.max_health - self.player_health)
        if healed > 0:
            self.player_health += healed
            result["messages"].append((f"{reason} (+{healed} HP).", "green"))

    def _range_and_wounds(self, result, enemy_attacked=True):
        """Distance and injury modifiers on both sides of an exchange."""
        if result["enemy_damage"] > 0:
            mod = tx.player_range_modifier(self.band, self.weapon)
            if mod:
                result["enemy_damage"] = max(1, result["enemy_damage"] + mod)
                word = "perfect" if mod > 0 else "wrong"
                result["messages"].append((
                    f"{tx.BAND_LABELS[self.band]} range is {word} for your weapon "
                    f"({mod:+d}).",
                    "cyan" if mod > 0 else "yellow",
                ))
            if self.injuries.get("arm"):
                result["enemy_damage"] = tx.apply_arm_injury(
                    result["enemy_damage"], self.injuries["arm"],
                )
                result["messages"].append(("Your wounded arm weakens the cut.", "yellow"))
        if result["player_damage"] > 0 and enemy_attacked:
            mod = tx.enemy_range_modifier(self.band, self.enemy)
            if mod:
                result["player_damage"] += mod
                result["messages"].append((
                    f"He fights at his favoured range (+{mod}).", "red",
                ))
            if self.enemy_injuries.get("arm"):
                result["player_damage"] = tx.apply_arm_injury(
                    result["player_damage"], self.enemy_injuries["arm"],
                )
                result["messages"].append(("His wounded arm weakens his blow.", "green"))

    def _check_breaks(self):
        if self.enemy_posture >= self.enemy_posture_max and not self.enemy_broken:
            self.enemy_posture = self.enemy_posture_max
            self.enemy_broken = 2  # this turn's end and the whole next turn
            self.initiative = "player"
            self.ui.note("━━ HIS POSTURE BREAKS. His guard is shattered. ━━", "bold green")
        if self.player_posture >= self.player_posture_max:
            self.player_posture = 0
            self.player_staggered = True
            self.initiative = "enemy"
            self.offence_chain = 0
            self.opening_ready = False
            self.ui.note("━━ YOUR POSTURE BREAKS. You stagger. ━━", "bold red")

    def _end_turn(self, player_pressured, enemy_pressured):
        self.player_posture = tx.recover_posture(self.player_posture, player_pressured)
        if self.sig == "fortress" and not player_pressured:
            self.player_posture = max(0, self.player_posture - 1)
        if not self.enemy_broken:
            self.enemy_posture = tx.recover_posture(self.enemy_posture, enemy_pressured)
        self._check_breaks()
        if self.enemy_broken:
            self.enemy_broken -= 1
            if not self.enemy_broken:
                self.enemy_posture = self.enemy_posture_max // 2
                self.ui.note("He forces his guard back together.", "yellow")
        self.turn += 1

    # ------------------------------------------------------------------
    # Defence turn: he has the initiative, you read his clue
    # ------------------------------------------------------------------
    def _maybe_adapt(self, enemy_turn):
        if enemy_turn.get("special"):
            return enemy_turn, None
        habit = tx.dominant_habit(self.defence_habits, self.level)
        if not habit or habit not in tx.DEFENCE_HABIT_COUNTERS:
            return enemy_turn, None
        if not tx.adaptation_triggers(self.level, self.rng):
            return enemy_turn, None
        weights = tx.adapted_weights(self._current_weights(), habit, self.level)
        attack = combat.choose_next_attack([a for _, a in self.history], self.rng, weights)
        tell = "reliable" if attack == "feint" else enemy_turn.get("tell", "reliable")
        clue, candidates = combat.choose_clue(attack, tell, self.rng)
        adapted = {"attack": attack, "tell": tell, "clue": clue, "candidates": candidates}
        return adapted, tx.HABIT_NOTES.get(habit)

    def _defence_turn(self, enemy_turn):
        enemy_turn, adapt_note = self._maybe_adapt(enemy_turn)
        staggered = self.player_staggered
        seen = tx.read_clue(
            enemy_turn, self._margin(),
            (combat.RELIABLE_CLUES, combat.AMBIGUOUS_CLUES), self.rng, staggered,
        )
        extra = self._enemy_lines()
        if adapt_note:
            extra.append(f"[yellow]{adapt_note}[/yellow]")
        if seen.get("insight"):
            extra.append(f"[cyan]{seen['insight']}[/cyan]")
        if seen.get("uncertain"):
            extra.append("[magenta]He is hard to read. Your read feels uncertain.[/magenta]")

        beats = 0
        if not staggered and not self.enemy_broken:
            beats = tx.string_length(self.enemy, self.turn, self.rng)
            if enemy_turn.get("special") or enemy_turn["attack"] == "feint":
                beats = 0
        if beats:
            extra.append(f"[bold red]He flows into a {beats}-strike string![/bold red]")

        self.ui.enemy_panel(
            self.turn, self.enemy, self.enemy_health, seen, self.history,
            self.feint_streak, self.enemy_advantage, "\n".join(extra),
        )

        if beats:
            self._run_string(enemy_turn, seen, beats)
            self.player_staggered = False
            return

        while True:
            usable = self._show_player()
            actions = []
            if self.enemy_broken:
                actions.append(tx.EXECUTION_ACTION)
            techniques = {} if staggered else self.techniques
            base = combat.available_actions(techniques)
            actions.extend(base[:5])
            actions.append(tx.STEP_BACK_ACTION)
            actions.extend(base[5:])
            actions.append(tx.BREATH_ACTION)
            actions.extend(self._common_actions(usable))

            action = self.ui.choose("Choose your action:", actions)
            if action is None:
                self.abandoned = True
                return
            if self._handle_free_action(action, usable):
                if self.player_health <= 0:
                    return
                continue
            if action == tx.EXECUTION_ACTION:
                self._execute()
                self._end_turn(False, True)
                return
            technique_key = combat.TECHNIQUE_ACTIONS.get(action)
            if technique_key and self.techniques.get(technique_key, 0) <= 0:
                self.ui.note("You have no charges of that technique left.", "yellow")
                continue
            break

        self.player_staggered = False
        pressured = self._exchange(action, enemy_turn["attack"], enemy_turn)
        self._end_turn(*pressured)

    def _run_string(self, first_turn, first_seen, beats):
        attacks = [first_turn["attack"]] + tx.string_followups(
            beats - 1, first_turn["attack"], self.rng,
        )
        clean = True
        any_player_pressure = False
        for index, attack in enumerate(attacks):
            if index == 0:
                beat_turn, seen = first_turn, first_seen
            else:
                clue, candidates = combat.choose_clue(attack, "ambiguous", self.rng)
                beat_turn = {"attack": attack, "tell": "ambiguous",
                             "clue": clue, "candidates": candidates}
                seen = tx.read_clue(
                    beat_turn, self._margin(),
                    (combat.RELIABLE_CLUES, combat.AMBIGUOUS_CLUES), self.rng,
                )
            self.ui.string_panel(index + 1, beats, seen)
            self._show_player()
            action = self.ui.choose("Answer the strike:", list(tx.STRING_DEFENCES))
            if action is None:
                self.abandoned = True
                return
            before = self.player_health
            player_pressured, _ = self._exchange(action, attack, beat_turn, in_string=True)
            any_player_pressure = any_player_pressure or player_pressured
            if self.player_health < before:
                clean = False
            if self.player_health <= 0 or self.enemy_health <= 0:
                break
        if clean and self.player_health > 0 and self.enemy_health > 0:
            self.enemy_posture += tx.STRING_CLEAN_POSTURE
            self.qi = min(self.qi_cap, self.qi + 1)
            self.initiative = "player"
            self.ui.note(
                "You weather the entire string untouched. His rhythm is spent — "
                "the tempo is yours.",
                "bold green",
            )
        self._end_turn(any_player_pressure, True)

    def _exchange(self, action, intent, enemy_turn, in_string=False):
        """Resolve one defensive exchange with every system applied.

        Returns (player_pressured, enemy_pressured) for posture recovery.
        """
        clash_won = False
        if action == tx.STEP_BACK_ACTION:
            result = _defaults(tx.step_back(intent, self.injuries.get("leg", 0)))
        elif action == tx.BREATH_ACTION:
            result = _defaults(tx.regulate_breath(intent, self._hit_damage(intent)))
        else:
            result, clash_won = self._classic_exchange(action, intent, enemy_turn)

        # A wounded leg cannot slip a cut cleanly.
        if (
            action == "Dash Slash" and intent in ("high", "low")
            and self.injuries.get("leg")
        ):
            extra = 2 * self.injuries["leg"]
            result["player_damage"] += extra
            result["messages"].append((
                f"Your wounded leg is slow; his cut clips you for {extra}.", "red",
            ))

        # Shadow feint: a feint that opens him also cuts.
        if (
            self.sig == "shadow_feint" and action == "Feint"
            and result["opening_granted"] and result["enemy_damage"] <= 0
        ):
            result["enemy_damage"] = self.sig_power + 1
            result["messages"].append((
                f"{self.art_name} — the feint was never empty.", "bold magenta",
            ))

        self._range_and_wounds(result)
        if action == "Dash Slash":
            kind = "dash"
        elif result["parry_success"] or result["counter_success"]:
            kind = "counter"
        elif action == "Iaido Strike":
            kind = "finisher"
        elif action == "Feint":
            kind = "feint"
        else:
            kind = None
        result["enemy_damage"] = self._empower(result["enemy_damage"], result, kind)
        self._mitigate(result, action, intent)

        # Posture.
        player_gain, enemy_gain = tx.defence_posture(action, intent, result)
        if clash_won:
            enemy_gain += 2
        self.player_posture += player_gain
        self.enemy_posture += enemy_gain
        if action == tx.BREATH_ACTION:
            self.player_posture = max(0, self.player_posture - tx.BREATH_POSTURE)

        # Qi.
        if action == tx.BREATH_ACTION:
            self.qi = min(self.qi_cap, self.qi + tx.BREATH_QI)
        elif result["parry_success"] or result["counter_success"] or clash_won:
            self.qi = min(self.qi_cap, self.qi + 1)
            if self.sig == "flow" and result["parry_success"]:
                self.qi = min(self.qi_cap, self.qi + 1)
        if (
            self.sig == "drain" and result["enemy_damage"] > 0
            and (result["parry_success"] or result["counter_success"])
        ):
            self._style_heal(self.sig_power, f"{self.art_name} drinks his force", result)

        # Wounds left on you.
        part = tx.player_injury_from_hit(intent, result["player_damage"])
        if part and self.injuries.get(part, 0) < tx.INJURY_CAP:
            self.injuries = tx.add_injury(self.injuries, part)
            result["messages"].append((
                f"The blow leaves a wound in your {part}.", "red",
            ))

        # Range.
        if action == "Dash Slash":
            self.band = tx.shift_band(self.band, -1)
        elif action == tx.STEP_BACK_ACTION:
            self.band = tx.shift_band(self.band, 1)
        if intent in ("feint", "heavy") and not self.enemy_injuries.get("leg"):
            self.band = tx.toward(self.band, tx.enemy_band(self.enemy))

        # Initiative: win the exchange, take the tempo.
        if not in_string and (
            result["counter_success"] or result["opening_granted"] or clash_won
        ):
            self.initiative = "player"
            self.offence_chain = 0
            result["messages"].append(("You seize the initiative.", "bold green"))

        self.player_health = max(0, self.player_health - result["player_damage"])
        self.enemy_health = max(0, self.enemy_health - result["enemy_damage"])

        self._bookkeeping(action, result)
        if action in tx.DEFENCE_HABIT_COUNTERS:
            self.defence_habits.append(action)
        self.history.append((self.turn, intent))
        self.ui.exchange(self.turn, action, result, intent)
        return player_gain > 0, enemy_gain > 0

    def _classic_exchange(self, action, intent, enemy_turn):
        """The original Shadow Blade exchange, item effects included."""
        counter_bonus = 0
        if self.warrior_active:
            counter_bonus += combat.WARRIOR_RESOLVE_BONUS
        if self.mask_active:
            counter_bonus += combat.MASK_FOCUS_BONUS

        alternating = (
            action == "Feint" and self.last_action == "Iaido Strike"
            and self.last_iaido_from_feint
        )
        feint_adapted = action == "Feint" and (
            alternating or self.feint_openings >= self.safe_feint_limit
        )
        reed_blocked = False
        if feint_adapted and self.reed_sandals_active and not self.reed_sandals_used:
            feint_adapted = False
            self.reed_sandals_used = True
            reed_blocked = True

        result = combat.resolve_turn(
            action, intent, self.stance, self.opening_ready, self.gedan_guard,
            self.feint_streak, counter_bonus,
            combat.JADE_REDUCTION if self.jade_active else 0,
            self.iaido_streak, feint_adapted, self.katana_bonus, self.tachi_bonus,
            self.weapon,
        )
        if reed_blocked:
            result["messages"].append((
                "The Reed Sandals hide your first feint; he cannot read it.", "cyan",
            ))

        # Clash: an unopened Iaido meeting a committed cut.
        clash_won = False
        if (
            action == "Iaido Strike" and not self.opening_ready
            and intent in ("high", "low", "heavy")
        ):
            clash_won = self._iaido_clash(result, intent)

        special = enemy_turn.get("special")
        if special and intent == special.get("attack") and result["player_damage"] > 0:
            result["player_damage"] += special.get("bonus", 0)
            result["messages"].append((
                f"{special.get('name', 'The special attack')} lands with full "
                f"weight: +{special.get('bonus', 0)} damage.",
                "red",
            ))

        technique_key = combat.TECHNIQUE_ACTIONS.get(action)
        if technique_key:
            self.techniques[technique_key] -= 1

        if result["counter_success"] and counter_bonus > 0:
            self.warrior_active = False
            self.mask_active = False
        if self.jade_active and result["player_damage"] > 0:
            self.jade_active = False

        bonus = combat.FEINT_FOLLOWUP_BONUS + self.feint_bonus_extra
        if self.enemy_advantage and intent != "feint":
            if result["player_damage"] > 0 and self.stance != "Kagero":
                if self.bell_charm_active:
                    self.bell_charm_active = False
                    result["messages"].append((
                        "The Bell Charm silences the feint follow-up: no bonus damage.",
                        "cyan",
                    ))
                elif bonus > 0:
                    result["player_damage"] += bonus
                    result["messages"].append((
                        f"His feint set up this cut: +{bonus} damage.", "red",
                    ))
            elif result["player_damage"] > 0:
                result["messages"].append((
                    "Kagerō breaks the line of his feint. The follow-up gains no weight.",
                    "cyan",
                ))
            self.enemy_advantage = False
        if result["baited"]:
            self.enemy_advantage = True
        return result, clash_won

    def _iaido_clash(self, result, intent):
        """Both blades commit at once: Push, Slip or Yield decides it."""
        choice = self.ui.choose_clash()
        enemy_choice = tx.choose_enemy_clash(
            self.enemy, self.clash_history, self.level, self.rng,
        )
        self.clash_history.append(choice)
        outcome = tx.resolve_clash(
            choice, enemy_choice, tx.player_power(self.stats),
            tx.enemy_power(self.enemy), self.rng,
        )
        if outcome == "bind" and self.sig == "clash_master":
            outcome = "win"
        if outcome == "win" and self.sig == "clash_master":
            result["enemy_damage"] += self.sig_power + 1
        result["messages"].append((
            f"CLASH — you {choice.lower()}, he chooses to {enemy_choice.lower()}.",
            "bold yellow",
        ))
        if outcome == "win":
            result["player_damage"] = 0
            result["messages"].append(("You win the clash: his blade never reaches you.", "green"))
            return True
        if outcome == "lose":
            result["enemy_damage"] = 0
            result["messages"].append(("He wins the clash: your draw is smothered.", "red"))
        else:
            result["messages"].append(("The bind holds — both blades land.", "yellow"))
        return False

    def _bookkeeping(self, action, result):
        """Feint/Iaido rhythm tracking, Chudan, Gedan and openings."""
        self.feint_streak = self.feint_streak + 1 if action == "Feint" else 0
        self.iaido_streak = self.iaido_streak + 1 if action == "Iaido Strike" else 0
        if action == "Feint":
            self.last_feint_succeeded = result["opening_granted"]
            if self.last_feint_succeeded:
                self.feint_openings += 1
            elif result["feint_failed"]:
                self.feint_openings = max(self.feint_openings, self.safe_feint_limit)
            self.last_iaido_from_feint = False
        elif action == "Iaido Strike":
            self.last_iaido_from_feint = (
                self.last_action == "Feint" and self.last_feint_succeeded
            )
            self.last_feint_succeeded = False
        else:
            self.last_feint_succeeded = False
            self.last_iaido_from_feint = False
        self.last_action = action

        self.player_health, self.chudan_heal_used, healed = combat.chudan_heal(
            self.player_health, self.chudan_heal_used, result["parry_success"],
            self.stance, self.max_health,
        )
        if healed:
            result["messages"].append(("Chudan closes a small wound (+1 HP).", "green"))
        if self.stance == "Gedan" and result["defensive_failure"]:
            self.gedan_guard = False
        if result["opening_granted"]:
            self.opening_ready = True
        elif result["opening_used"]:
            self.opening_ready = False

    # ------------------------------------------------------------------
    # Offence turn: you have the initiative, he reads you
    # ------------------------------------------------------------------
    def _offence_turn(self):
        habit = tx.dominant_habit(self.offence_habits, self.level)
        weights = tx.reaction_weights(
            self.enemy, habit, self.level, self.enemy_injuries.get("leg", 0),
        )
        lines = self._enemy_lines()
        lines.append(f"[cyan]{tx.guard_read(weights, self._margin())}[/cyan]")
        if habit and habit in tx.OFFENCE_HABIT_COUNTERS:
            lines.append(f"[yellow]{tx.HABIT_NOTES[habit]}[/yellow]")
        self.ui.offence_panel(self.turn, self.enemy, self.enemy_health, lines)

        while True:
            usable = self._show_player()
            actions = []
            if self.enemy_broken:
                actions.append(tx.EXECUTION_ACTION)
            if self.opening_ready:
                actions.append("Iaido Strike")
            actions.extend(tx.OFFENCE_ACTIONS)
            actions.extend(self._common_actions(usable))
            action = self.ui.choose("Choose your attack:", actions)
            if action is None:
                self.abandoned = True
                return
            if self._handle_free_action(action, usable):
                if self.player_health <= 0:
                    return
                continue
            break

        if action == tx.EXECUTION_ACTION:
            self._execute()
            self._end_turn(False, True)
            return
        if action == "Iaido Strike":
            self._offence_iaido()
            return

        if self.enemy_broken:
            # A shattered guard cannot answer: every line is open.
            reaction = {"Strike High": "guard_low", "Strike Low": "guard_high"}.get(
                action, "guard_high",
            )
        else:
            reaction = tx.choose_reaction(weights, self.rng)
        result = tx.resolve_offence(action, reaction, self.stats)

        if result["clash"]:
            choice = self.ui.choose_clash()
            enemy_choice = tx.choose_enemy_clash(
                self.enemy, self.clash_history, self.level, self.rng,
            )
            self.clash_history.append(choice)
            outcome = tx.resolve_clash(
                choice, enemy_choice,
                tx.player_power(self.stats, heavy=action == tx.HEAVY_BLOW),
                tx.enemy_power(self.enemy), self.rng,
            )
            if outcome == "bind" and self.sig == "clash_master":
                outcome = "win"
            clash = tx.resolve_clash_outcome(action, outcome, self.stats)
            result["messages"].append((
                f"CLASH — you {choice.lower()}, he chooses to {enemy_choice.lower()}.",
                "bold yellow",
            ))
            result["messages"].extend(clash["messages"])
            for key in ("player_damage", "enemy_damage", "player_posture",
                        "enemy_posture", "keep_initiative"):
                result[key] = clash[key]
            if outcome == "win":
                self.qi = min(self.qi_cap, self.qi + 1)

        result = _defaults(result)
        if (
            self.sig == "shadow_feint" and action == tx.PRESSING_FEINT
            and result["opening_granted"]
        ):
            result["enemy_damage"] = self.sig_power + 1
            result["messages"].append((
                f"{self.art_name} — the feint was never empty.", "bold magenta",
            ))
        self._range_and_wounds(result)
        if result["clash"]:
            kind = "clash"
        elif action == tx.HEAVY_BLOW:
            kind = "heavy"
        elif action == tx.PRESSING_FEINT:
            kind = "feint"
        else:
            kind = "strike"
        result["enemy_damage"] = self._empower(result["enemy_damage"], result, kind)
        self._mitigate(result, action, None)

        if result.get("enemy_injury") and result["enemy_damage"] > 0:
            self.enemy_injuries = tx.add_injury(self.enemy_injuries, result["enemy_injury"])
        if result.get("evaded") and not self.enemy_injuries.get("leg"):
            self.band = tx.toward(self.band, tx.enemy_band(self.enemy))
        if result["opening_granted"]:
            self.opening_ready = True

        self.player_posture += result["player_posture"]
        self.enemy_posture += result["enemy_posture"]
        self.player_health = max(0, self.player_health - result["player_damage"])
        self.enemy_health = max(0, self.enemy_health - result["enemy_damage"])
        self.offence_habits.append(action)

        self.offence_chain += 1
        if not result["keep_initiative"]:
            self.initiative = "enemy"
            self.offence_chain = 0
            self.chain_hits = 0
        elif self.offence_chain >= self.max_chain and not self.enemy_broken:
            self.initiative = "enemy"
            self.offence_chain = 0
            result["messages"].append(("He wrenches the tempo back.", "yellow"))

        self.ui.exchange(self.turn, action, result, None)
        self._end_turn(result["player_posture"] > 0, result["enemy_posture"] > 0)

    def _offence_iaido(self):
        """Iaido from an opening on your own tempo: safe and decisive."""
        result = combat.resolve_turn(
            "Iaido Strike", "high", self.stance, True, self.gedan_guard,
            0, 0, 0, 0, False, self.katana_bonus, self.tachi_bonus, self.weapon,
        )
        result = _defaults(result)
        self._range_and_wounds(result, enemy_attacked=False)
        result["enemy_damage"] = self._empower(result["enemy_damage"], result, "finisher")
        self.enemy_health = max(0, self.enemy_health - result["enemy_damage"])
        self.enemy_posture += 2
        self.opening_ready = False
        self.iaido_streak = 0
        self.last_action = "Iaido Strike"
        self.initiative = "enemy"
        self.offence_chain = 0
        result["messages"].append(("He recovers as you resheathe. The tempo returns to him.", "dim"))
        self.ui.exchange(self.turn, "Iaido Strike", result, None)
        self._end_turn(False, True)

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self):
        while self.player_health > 0 and self.enemy_health > 0:
            enemy_turn = self._next_enemy_turn()
            if self.initiative == "player" and enemy_turn.get("special") and not self.enemy_broken:
                self.initiative = "enemy"
                self.offence_chain = 0
                self.ui.note(
                    f"He tears the tempo away — {enemy_turn['special'].get('name', 'a special')}!",
                    "bold red",
                )
            if self.initiative == "player":
                self._offence_turn()
            else:
                self._defence_turn(enemy_turn)
            if self.abandoned:
                self.ui.note("You lower your blade and leave the duel.", "yellow")
                return self._result("abandoned")

        if self.enemy_health <= 0 and self.player_health > 0:
            return self._result("victory")
        return self._result("defeat")

    def _result(self, outcome):
        return {
            "outcome": outcome,
            "health": self.player_health,
            "techniques": self.techniques,
            "sharpened_edge": self.sharpened_edge,
            "items": self.items,
            "injuries": dict(self.injuries),
        }
