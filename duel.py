"""The duel loop: one fight from first clue to last cut.

combat.py keeps the exchange rules (resolve_turn), clue text and display
helpers. tactics.py holds the nine tactical systems. This module ties
them together turn by turn.

All input and output goes through a small UI object, so a whole duel can
be scripted and tested without a terminal (see QuietUI and the tests).
"""

import random

import questionary
from rich.panel import Panel

import combat
import tactics as tx
from animation import animator, menu_style
from movesets import net_safe_feint_limit


# =====================================================================
# UI adapters
# =====================================================================
class TerminalUI:
    """Real terminal input/output using Rich and Questionary."""

    def choose(self, prompt, choices):
        return questionary.select(
            prompt, choices=choices, pointer=">", style=menu_style(),
        ).ask()

    def choose_clash(self):
        labels = [f"{c} — {tx.CLASH_HELP[c]}" for c in tx.CLASH_CHOICES]
        pick = self.choose("CLASH! Blades bound — how do you break it?", labels)
        if pick is None:
            return "Push"
        return pick.split(" — ")[0]

    def ask_consumable(self, items, health, max_health, techniques):
        return combat.ask_consumable(items, health, max_health, techniques)

    def note(self, text, color="white"):
        combat.console.print(f"[{color}]{text}[/{color}]")

    def phase(self, enemy, phase, opening):
        combat.show_phase_transition(enemy, phase, opening=opening)

    def enemy_panel(self, turn, enemy, enemy_health, seen, history,
                    feint_streak, enemy_advantage, extra):
        combat.show_enemy_turn(
            turn, enemy, enemy_health, seen, history,
            feint_streak, enemy_advantage, extra=extra,
        )

    def offence_panel(self, turn, enemy, enemy_health, lines):
        max_health = enemy.get("hp", combat.ENEMY_MAX_HEALTH)
        combat.console.print()
        combat.console.print(Panel(
            f"[bold red]{enemy.get('name', combat.ENEMY_NAME)}[/bold red]\n"
            f"{combat.health_bar(enemy_health, max_health, 'red')}  "
            f"{enemy_health}/{max_health}\n\n"
            "[bold green]YOU HOLD THE INITIATIVE.[/bold green] "
            "[white]Choose your attack — he must read you.[/white]\n"
            + "\n".join(lines),
            title=f"Turn {turn} — your tempo",
            border_style="green",
            padding=(1, 2),
        ))

    def string_panel(self, beat, total, seen):
        insight = f"\n[cyan]{seen['insight']}[/cyan]" if seen.get("insight") else ""
        combat.console.print(Panel(
            f"[italic yellow]{seen['clue']}[/italic yellow]{insight}",
            title=f"[bold red]STRING — strike {beat} of {total}[/bold red]",
            border_style="red",
        ))

    def player_panel(self, health, max_health, stance, opening, techniques,
                     sharpened_edge, consumable_status, extra):
        combat.show_player_status(
            health, max_health, stance, opening, techniques,
            sharpened_edge, consumable_status, extra=extra,
        )

    def exchange(self, turn, action, result, intent):
        animator.combat_beat(combat.console, action, result, intent=intent)
        combat.console.print(f"[bold white]Turn {turn} — {action}[/bold white]")
        for text, color in result["messages"]:
            combat.console.print("  ", end="")
            animator.type_line(combat.console, text, color, rate=0.6)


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
        self.ui = ui or TerminalUI()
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
        self.qi_cap = tx.qi_max(self.stats)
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
        return tx.read_margin(self.stats, self.enemy)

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
            f"Posture {self._bar(self.player_posture, tx.PLAYER_POSTURE_MAX, 'yellow')} "
            f"{self.player_posture}/{tx.PLAYER_POSTURE_MAX}   "
            f"Qi {self._bar(self.qi, self.qi_cap, 'magenta')} {self.qi}/{self.qi_cap}",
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
        damage = self._empower(tx.execution_damage(self.stats), bonus_notes)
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

    def _empower(self, damage, result):
        """Apply Sharpened Edge and a charged Qi Surge to a landing hit."""
        if damage <= 0:
            return damage
        if self.sharpened_edge > 0:
            damage += combat.SHARPENED_EDGE_BONUS
            self.sharpened_edge -= 1
            result["messages"].append((
                f"Sharpened Edge adds {combat.SHARPENED_EDGE_BONUS} damage.", "cyan",
            ))
        if self.surge_ready:
            damage += tx.QI_SURGE_DAMAGE
            self.enemy_posture += tx.QI_SURGE_POSTURE
            self.surge_ready = False
            result["messages"].append((
                f"Your qi surge erupts through the blade: +{tx.QI_SURGE_DAMAGE}.",
                "magenta",
            ))
        return damage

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
        if self.player_posture >= tx.PLAYER_POSTURE_MAX:
            self.player_posture = 0
            self.player_staggered = True
            self.initiative = "enemy"
            self.offence_chain = 0
            self.opening_ready = False
            self.ui.note("━━ YOUR POSTURE BREAKS. You stagger. ━━", "bold red")

    def _end_turn(self, player_pressured, enemy_pressured):
        self.player_posture = tx.recover_posture(self.player_posture, player_pressured)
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

        self._range_and_wounds(result)
        result["enemy_damage"] = self._empower(result["enemy_damage"], result)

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
        self._range_and_wounds(result)
        result["enemy_damage"] = self._empower(result["enemy_damage"], result)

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
        elif self.offence_chain >= tx.MAX_OFFENCE_CHAIN and not self.enemy_broken:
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
        result["enemy_damage"] = self._empower(result["enemy_damage"], result)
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
