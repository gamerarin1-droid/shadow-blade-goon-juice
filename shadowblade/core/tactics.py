"""Tactical combat layer for Shadow Blade.

Pure rules only: no input, no printing. Every system here is a small set
of numbers and functions the duel loop (duel.py) calls around the
original exchange rules in combat.resolve_turn.

Systems:
  1. Initiative  — whoever wins an exchange attacks next; the defender reads.
  2. Posture     — a second bar; break it to unlock an Execution.
  3. Qi          — internal energy: Qi Surge, Regulate Breath, qi deviation.
  4. Adaptation  — enemies learn your habits and shift their attacks.
  5. Range       — Close / Mid / Far bands; weapons and enemies prefer one.
  6. Strings     — enemies chain 2-3 attacks; later beats are harder to read.
  7. Reading     — Perception vs Deception changes how honest clues are.
  8. Injuries    — arm and leg wounds that weaken attacks or footwork.
  9. Clashes     — when both blades commit at once: Push, Slip or Yield.
"""

import random

from shadowblade.core.synergies import WEAPONS

# =====================================================================
# Stats
# =====================================================================
# Every stat starts at 1. A stat of 1 is the neutral baseline, so all
# bonuses use (stat - 1).
STAT_KEYS = ("strength", "perception", "spirit")
STAT_LABELS = {
    "strength": "Strength — harder strikes, heavier posture damage, wins clashes",
    "perception": "Perception — truer reads of clues and of his guard",
    "spirit": "Spirit — deeper qi pool, safer qi deviation",
}
DEFAULT_STATS = {"strength": 1, "perception": 1, "spirit": 1}
MAX_STAT = 6


def stat_bonus(stats, key):
    """Bonus above the neutral baseline of 1 (never negative)."""
    return max(0, (stats or {}).get(key, 1) - 1)


# =====================================================================
# 1. Initiative
# =====================================================================
STRIKE_HIGH = "Strike High"
STRIKE_LOW = "Strike Low"
HEAVY_BLOW = "Heavy Blow"
PRESSING_FEINT = "Pressing Feint"
OFFENCE_ACTIONS = [STRIKE_HIGH, STRIKE_LOW, HEAVY_BLOW, PRESSING_FEINT]

STRIKE_DAMAGE = {STRIKE_HIGH: 4, STRIKE_LOW: 4, HEAVY_BLOW: 6}
GUARD_BREAK_DAMAGE = 2       # a Heavy Blow crashing through a guard
HEAVY_WHIFF_PUNISH = 3       # a Heavy Blow that meets empty air
CLASH_COUNTER_DAMAGE = 5     # his counter-cut when you lose a clash

# After this many offence turns in a row he wrenches the tempo back.
MAX_OFFENCE_CHAIN = 3

ENEMY_REACTIONS = ("guard_high", "guard_low", "evade", "counter")
REACTION_TEXT = {
    "guard_high": "raises a high guard",
    "guard_low": "drops into a low guard",
    "evade": "gives ground",
    "counter": "cuts into your attack",
}
# How each fighter type likes to defend when you hold the initiative.
FIGHTER_REACTIONS = {
    "aggressor": {"guard_high": 2, "guard_low": 2, "evade": 1, "counter": 4},
    "counterfighter": {"guard_high": 3, "guard_low": 3, "evade": 1, "counter": 4},
    "distance": {"guard_high": 2, "guard_low": 2, "evade": 4, "counter": 1},
    "trickster": {"guard_high": 2, "guard_low": 2, "evade": 3, "counter": 2},
    "ash_gate": {"guard_high": 3, "guard_low": 3, "evade": 1, "counter": 3},
    "reed_stalker": {"guard_high": 2, "guard_low": 2, "evade": 4, "counter": 2},
    "drowned_spear": {"guard_high": 2, "guard_low": 3, "evade": 3, "counter": 2},
    "bell_widow": {"guard_high": 2, "guard_low": 2, "evade": 3, "counter": 3},
    "moon_warden": {"guard_high": 3, "guard_low": 3, "evade": 2, "counter": 3},
}
DEFAULT_REACTIONS = {"guard_high": 3, "guard_low": 3, "evade": 2, "counter": 2}

# What each habit teaches him when you are attacking.
OFFENCE_HABIT_COUNTERS = {
    STRIKE_HIGH: ("guard_high",),
    STRIKE_LOW: ("guard_low",),
    HEAVY_BLOW: ("evade",),
    PRESSING_FEINT: ("evade",),
}


# =====================================================================
# 2. Posture
# =====================================================================
PLAYER_POSTURE_MAX = 10
ENEMY_POSTURE_MAX = {"regular": 8, "miniboss": 10, "boss": 13}
EXECUTION_ACTION = "Execution — finish his broken guard"
EXECUTION_DAMAGE = 9
STAGGER_HIT_BONUS = 0  # staggered players lose their read, not extra HP


def enemy_posture_max(enemy):
    return enemy.get("posture", ENEMY_POSTURE_MAX.get(enemy.get("kind", "regular"), 8))


def recover_posture(value, took_posture_damage):
    """A side that was not pressured this turn steadies by 1."""
    if took_posture_damage:
        return value
    return max(0, value - 1)


def defence_posture(action, intent, result):
    """Posture change from one defensive exchange.

    Returns (player_posture_gain, enemy_posture_gain).
    """
    player_gain = 0
    enemy_gain = 0
    if result.get("parry_success") or result.get("counter_success"):
        enemy_gain += 3
    if result.get("baited"):
        player_gain += 2
    if result.get("defensive_failure"):
        player_gain += 3 if intent == "heavy" else 2
    if action == "Dash Slash":
        if intent == "heavy" and result.get("player_damage", 0) > 0:
            player_gain += 3
        elif result.get("enemy_damage", 0) > 0:
            enemy_gain += 1
    if action == "Feint" and result.get("opening_granted"):
        enemy_gain += 2
    if action == "Feint" and result.get("feint_failed"):
        player_gain += 2
    if action == "Iaido Strike" and result.get("enemy_damage", 0) > 0:
        enemy_gain += 2
    return player_gain, enemy_gain


# =====================================================================
# 3. Qi
# =====================================================================
QI_BASE = 4
QI_PER_SPIRIT = 2
QI_SURGE_COST = 2
QI_SURGE_DAMAGE = 3
QI_SURGE_POSTURE = 2
QI_SURGE_ACTION = "Qi Surge (2 qi) — empower your next hit"
QI_FORCE_ACTION = "Qi Surge — FORCE the meridians (deviation risk)"
BREATH_ACTION = "Regulate Breath"
BREATH_QI = 2
BREATH_POSTURE = 3
DEVIATION_BACKLASH = 3
DEVIATION_QI_SCAR = 2
DEVIATION_BASE_CHANCE = 0.60
DEVIATION_SPIRIT_REDUCTION = 0.15


def qi_max(stats):
    return QI_BASE + QI_PER_SPIRIT * (stats or {}).get("spirit", 1)


def deviation_chance(stats):
    chance = DEVIATION_BASE_CHANCE - DEVIATION_SPIRIT_REDUCTION * stat_bonus(stats, "spirit")
    return max(0.10, chance)


def qi_surge(qi, stats, rng=random):
    """Channel qi into the next landing hit.

    With enough qi it simply costs QI_SURGE_COST. Without enough, the
    player forces the meridians: qi drops to 0 and there is a chance of
    qi deviation (backlash damage and a scarred, smaller qi pool).
    """
    result = {
        "qi": qi,
        "surged": True,
        "deviation": False,
        "backlash": 0,
        "qi_scar": 0,
        "messages": [],
    }
    if qi >= QI_SURGE_COST:
        result["qi"] = qi - QI_SURGE_COST
        result["messages"].append((
            "Qi floods your meridians. Your next hit carries it.", "cyan",
        ))
        return result

    result["qi"] = 0
    if rng.random() < deviation_chance(stats):
        result["deviation"] = True
        result["backlash"] = DEVIATION_BACKLASH
        result["qi_scar"] = DEVIATION_QI_SCAR
        result["messages"].append((
            f"QI DEVIATION. Your meridians tear: {DEVIATION_BACKLASH} backlash "
            f"and your qi pool shrinks by {DEVIATION_QI_SCAR} this duel.",
            "red",
        ))
        result["messages"].append((
            "The surge still answers — your next hit carries it.", "yellow",
        ))
    else:
        result["messages"].append((
            "You force qi through empty meridians... and they hold. "
            "Your next hit carries it.",
            "yellow",
        ))
    return result


def regulate_breath(intent, enemy_hit_damage):
    """Spend the turn breathing. Restores qi and posture, but you do not defend."""
    result = {
        "player_damage": 0,
        "enemy_damage": 0,
        "qi_gain": BREATH_QI,
        "posture_recover": BREATH_POSTURE,
        "messages": [],
    }
    if intent == "feint":
        result["messages"].append((
            "He feints at a breathing statue. You draw your qi in unbothered.",
            "green",
        ))
    else:
        result["player_damage"] = enemy_hit_damage
        result["messages"].append((
            f"You close your eyes and draw qi in. His blade finds you for "
            f"{enemy_hit_damage}.",
            "red",
        ))
    result["messages"].append((
        f"+{BREATH_QI} qi, posture steadies by {BREATH_POSTURE}.", "cyan",
    ))
    return result


# =====================================================================
# 4. Enemy adaptation
# =====================================================================
ADAPT_LEVEL = {"regular": 1, "miniboss": 2, "boss": 3}
HABIT_WINDOW = 4
HABIT_THRESHOLD = {1: 3, 2: 3, 3: 2}
# Which enemy attacks punish a defensive habit.
DEFENCE_HABIT_COUNTERS = {
    "Parry High": ("low", "feint"),
    "Parry Low": ("high", "feint"),
    "Dash Slash": ("heavy",),
    "Iaido Strike": ("heavy",),
    "Step Back": ("low",),
    BREATH_ACTION: ("heavy",),
}
HABIT_NOTES = {
    "Parry High": "He has been watching your high guard.",
    "Parry Low": "He has been watching your low guard.",
    "Dash Slash": "He has learned the rhythm of your dash.",
    "Iaido Strike": "He has been timing your draw.",
    "Step Back": "He has noticed you keep giving ground.",
    BREATH_ACTION: "He has noticed you stopping to breathe.",
    STRIKE_HIGH: "He is ready for your high strike.",
    STRIKE_LOW: "He is ready for your low strike.",
    HEAVY_BLOW: "He has read the wind-up of your heavy blow.",
    PRESSING_FEINT: "Your pressing feints no longer move him.",
}


def adapt_level(enemy):
    return enemy.get("adapt_level", ADAPT_LEVEL.get(enemy.get("kind", "regular"), 1))


def dominant_habit(actions, level):
    """Return the action the player is leaning on, or None."""
    recent = list(actions)[-HABIT_WINDOW:]
    if not recent:
        return None
    threshold = HABIT_THRESHOLD.get(level, 3)
    best = None
    best_count = 0
    for action in recent:
        count = recent.count(action)
        if count > best_count:
            best, best_count = action, count
    if best_count >= threshold:
        return best
    return None


def adapted_weights(weights, habit, level, counters=DEFENCE_HABIT_COUNTERS):
    """Shift attack weights toward whatever punishes the habit."""
    if not habit or habit not in counters:
        return dict(weights)
    boost = 2 + 2 * level
    shifted = dict(weights)
    for key in counters[habit]:
        if key in shifted:
            shifted[key] += boost
    return shifted


def adaptation_triggers(level, rng=random):
    """Even a reader of habits does not act on them every turn."""
    return rng.random() < 0.45 + 0.15 * level


# =====================================================================
# 5. Range bands
# =====================================================================
BANDS = ["close", "mid", "far"]
BAND_LABELS = {"close": "CLOSE", "mid": "MID", "far": "FAR"}
WEAPON_RANGE_BAND = {
    "Short": "close",
    "Medium": "mid",
    "Long": "far",
    "Very Long": "far",
    "Variable": None,  # chain weapons fight at any distance
}
FIGHTER_RANGE = {
    "aggressor": "close",
    "balanced": "mid",
    "distance": "far",
    "trickster": "mid",
    "counterfighter": "mid",
    "ash_gate": "mid",
    "mist_walker": "mid",
    "reed_stalker": "close",
    "lantern_keeper": "far",
    "drowned_spear": "far",
    "bell_duelist": "mid",
    "tide_champion": "mid",
    "moon_warden": "far",
    "pale_heron": "far",
    "bell_widow": "close",
}
STEP_BACK_ACTION = "Step Back"
STEP_BACK_HEAVY_DAMAGE = 4


def weapon_band(weapon_key):
    weapon = WEAPONS.get(weapon_key or "kage", {})
    return WEAPON_RANGE_BAND.get(weapon.get("range", "Medium"), "mid")


def enemy_band(enemy):
    return enemy.get("range") or FIGHTER_RANGE.get(enemy.get("fighter"), "mid")


def band_distance(a, b):
    if a is None or b is None:
        return 0
    return abs(BANDS.index(a) - BANDS.index(b))


def shift_band(band, step):
    """Move one band. Negative is closer, positive is further."""
    index = BANDS.index(band) + step
    return BANDS[max(0, min(len(BANDS) - 1, index))]


def toward(band, target):
    if target is None or band == target:
        return band
    step = -1 if BANDS.index(target) < BANDS.index(band) else 1
    return shift_band(band, step)


def player_range_modifier(band, weapon_key):
    """+1 at your weapon's band, 0 one band off, -2 two bands off."""
    preferred = weapon_band(weapon_key)
    if preferred is None:
        return 0
    distance = band_distance(band, preferred)
    return {0: 1, 1: 0, 2: -2}[distance]


def enemy_range_modifier(band, enemy):
    """He hits 1 harder at his own band."""
    return 1 if band == enemy_band(enemy) else 0


def step_back(intent, leg_injury=0):
    """Give ground: slips light cuts, half-catches a heavy charge."""
    result = {"player_damage": 0, "enemy_damage": 0, "messages": [],
              "defensive_failure": False}
    if intent == "feint":
        result["messages"].append(("You give ground from an empty feint.", "yellow"))
    elif intent == "heavy":
        result["player_damage"] = STEP_BACK_HEAVY_DAMAGE
        result["defensive_failure"] = True
        result["messages"].append((
            f"The heavy charge follows you back. You take {STEP_BACK_HEAVY_DAMAGE}.",
            "red",
        ))
    elif leg_injury:
        result["player_damage"] = 2 * leg_injury
        result["messages"].append((
            f"Your wounded leg drags; his cut clips you for {2 * leg_injury}.",
            "red",
        ))
    else:
        result["messages"].append((
            "You step back and his cut passes a finger's width from you.",
            "green",
        ))
    return result


# =====================================================================
# 6. Attack strings
# =====================================================================
STRING_CHANCE = {"regular": 0.12, "miniboss": 0.25, "boss": 0.30}
STRING_DEFENCES = ["Parry High", "Parry Low", "Dash Slash", STEP_BACK_ACTION]
STRING_CLEAN_POSTURE = 3


def string_length(enemy, turn, rng=random):
    """0 for a normal turn, otherwise 2 or 3 beats."""
    kind = enemy.get("kind", "regular")
    if turn <= 2:
        return 0
    chance = enemy.get("string_chance", STRING_CHANCE.get(kind, 0.12))
    if rng.random() >= chance:
        return 0
    if kind == "boss" and rng.random() < 0.35:
        return 3
    return 2


def string_followups(count, first_attack, rng=random):
    """Attacks for the beats after the first. Strings never feint."""
    attacks = []
    previous = first_attack
    options = ["high", "low", "heavy"]
    for _ in range(count):
        choices = [a for a in options if not (a == previous == "heavy")]
        attack = rng.choice(choices)
        attacks.append(attack)
        previous = attack
    return attacks


# =====================================================================
# 7. Reading clues: Perception vs Deception
# =====================================================================
DECEPTIVE_FIGHTERS = {"trickster", "bell_duelist", "bell_widow", "lantern_keeper"}
DECEPTION_BY_KIND = {"regular": 1, "miniboss": 2, "boss": 2}
FALSE_CLUE_CHANCE = 0.25


def enemy_deception(enemy):
    if "deception" in enemy:
        return enemy["deception"]
    base = DECEPTION_BY_KIND.get(enemy.get("kind", "regular"), 1)
    if enemy.get("fighter") in DECEPTIVE_FIGHTERS:
        base += 1
    return base


def read_margin(stats, enemy):
    return (stats or {}).get("perception", 1) - enemy_deception(enemy)


def read_clue(turn, margin, clue_tables, rng=random, staggered=False):
    """Return a copy of an enemy turn as the player perceives it.

    clue_tables is (RELIABLE_CLUES, AMBIGUOUS_CLUES) from combat.py so
    this module stays free of text data duplication.
    """
    reliable, ambiguous = clue_tables
    seen = dict(turn)
    seen["insight"] = None
    seen["uncertain"] = False
    attack = turn["attack"]

    if staggered:
        seen["clue"] = "Your vision swims from the broken guard — you cannot read him."
        seen["candidates"] = ("high", "low", "heavy", "feint")
        return seen

    # Telegraphed specials are always honest.
    if turn.get("special"):
        return seen

    if margin <= -2:
        seen["uncertain"] = True
        if rng.random() < FALSE_CLUE_CHANCE:
            lies = [a for a in ("high", "low", "heavy") if a != attack]
            fake = rng.choice(lies)
            seen["clue"] = rng.choice(reliable[fake])
            seen["candidates"] = (fake,)
            seen["false_clue"] = True
        return seen

    if margin == -1 and turn.get("tell") == "reliable" and attack != "feint":
        options = [entry for entry in ambiguous if attack in entry[1]]
        if options:
            clue, candidates = rng.choice(options)
            seen["clue"] = clue
            seen["candidates"] = candidates
        return seen

    if margin >= 1 and turn.get("tell") == "ambiguous":
        if margin >= 2 or rng.random() < 0.5:
            others = [c for c in turn.get("candidates", ()) if c != attack]
            if others:
                seen["insight"] = f"Your eye catches it: not the {others[0]} line."

    if margin >= 2 and turn.get("tell") == "deceptive":
        seen["insight"] = "Your eye catches it: his first movement is a lie."
    return seen


def guard_read(reaction_weights, margin):
    """What Perception lets you see of his guard on your offence turn."""
    if margin < 0:
        return "You cannot read his guard."
    favourite = max(reaction_weights, key=reaction_weights.get)
    text = {
        "guard_high": "He is favouring a high guard.",
        "guard_low": "He is favouring a low guard.",
        "evade": "His feet are light — he wants to give ground.",
        "counter": "His hands are loose — he wants to cut into your attack.",
    }[favourite]
    if margin == 0:
        return text + " (a rough read)"
    return text


# =====================================================================
# 8. Injuries
# =====================================================================
INJURY_CAP = 2
INJURY_TEXT = {
    "arm": "Wounded arm: their strikes deal 1 less per wound",
    "leg": "Wounded leg: their footwork fails",
}


def empty_injuries():
    return {"arm": 0, "leg": 0}


def add_injury(injuries, part):
    injuries = dict(injuries)
    injuries[part] = min(INJURY_CAP, injuries.get(part, 0) + 1)
    return injuries


def heal_one_injury(injuries):
    """Healing consumables close one wound (leg first: footwork matters)."""
    injuries = dict(injuries)
    for part in ("leg", "arm"):
        if injuries.get(part, 0) > 0:
            injuries[part] -= 1
            return injuries, part
    return injuries, None


def player_injury_from_hit(intent, damage):
    """Which wound a landed enemy attack leaves on you, if any."""
    if damage <= 0:
        return None
    if intent == "heavy" and damage >= 6:
        return "arm"
    if intent == "low" and damage >= 4:
        return "leg"
    return None


def apply_arm_injury(damage, arm_wounds):
    """An arm wound weakens a landing blow by 1 per wound (minimum 1)."""
    if damage <= 0 or not arm_wounds:
        return damage
    return max(1, damage - arm_wounds)


# =====================================================================
# 9. Clashes
# =====================================================================
CLASH_CHOICES = ["Push", "Slip", "Yield"]
CLASH_HELP = {
    "Push": "Overpower the bind. Beats Slip.",
    "Slip": "Slide off his blade. Beats Yield.",
    "Yield": "Give way and redirect his force. Beats Push.",
}
CLASH_BEATS = {"Push": "Slip", "Slip": "Yield", "Yield": "Push"}
FIGHTER_POWER = {"aggressor": 3, "ash_gate": 4, "tide_champion": 3, "moon_warden": 4}
FIGHTER_CLASH_TASTE = {
    "aggressor": {"Push": 5, "Slip": 2, "Yield": 1},
    "ash_gate": {"Push": 4, "Slip": 2, "Yield": 2},
    "trickster": {"Push": 1, "Slip": 4, "Yield": 3},
    "counterfighter": {"Push": 2, "Slip": 2, "Yield": 4},
}
DEFAULT_CLASH_TASTE = {"Push": 3, "Slip": 3, "Yield": 3}


def enemy_power(enemy):
    base = enemy.get("power", FIGHTER_POWER.get(enemy.get("fighter"), 2))
    if enemy.get("kind") == "boss":
        base += 1
    return base


def player_power(stats, heavy=False):
    return 1 + (stats or {}).get("strength", 1) + (1 if heavy else 0)


def choose_enemy_clash(enemy, player_history, level, rng=random):
    """He leans on his taste, but a reader of habits counters your last choice."""
    if player_history and rng.random() < 0.2 * level:
        last = player_history[-1]
        for choice, beaten in CLASH_BEATS.items():
            if beaten == last:
                return choice
    taste = FIGHTER_CLASH_TASTE.get(enemy.get("fighter"), DEFAULT_CLASH_TASTE)
    keys = list(taste)
    return rng.choices(keys, weights=[taste[k] for k in keys], k=1)[0]


def resolve_clash(player_choice, enemy_choice, p_power, e_power, rng=random):
    """Return "win", "lose" or "bind" (both blades land)."""
    if CLASH_BEATS[player_choice] == enemy_choice:
        return "win"
    if CLASH_BEATS[enemy_choice] == player_choice:
        return "lose"
    # Same choice: raw power decides.
    player_roll = p_power + rng.randint(0, 2)
    enemy_roll = e_power + rng.randint(0, 2)
    if player_roll > enemy_roll:
        return "win"
    if enemy_roll > player_roll:
        return "lose"
    return "bind"


# =====================================================================
# Offence resolution (initiative turns)
# =====================================================================

def reaction_weights(enemy, offence_habit, level, leg_wounds=0):
    weights = dict(FIGHTER_REACTIONS.get(enemy.get("fighter"), DEFAULT_REACTIONS))
    weights = adapted_weights(weights, offence_habit, level, OFFENCE_HABIT_COUNTERS)
    if leg_wounds:
        weights["evade"] = max(0, weights["evade"] - 2 * leg_wounds)
    return weights


def choose_reaction(weights, rng=random):
    keys = [k for k in ENEMY_REACTIONS if weights.get(k, 0) > 0]
    return rng.choices(keys, weights=[weights[k] for k in keys], k=1)[0]


def resolve_offence(action, reaction, stats=None):
    """Work out one exchange where the player holds the initiative.

    Returns a dict. "clash" True means duel.py must run a clash and then
    call resolve_clash_outcome().
    """
    strength = stat_bonus(stats, "strength")
    result = {
        "player_damage": 0,
        "enemy_damage": 0,
        "player_posture": 0,
        "enemy_posture": 0,
        "keep_initiative": False,
        "opening_granted": False,
        "enemy_injury": None,
        "clash": False,
        "evaded": False,
        "messages": [],
    }
    react = REACTION_TEXT[reaction]

    if action in (STRIKE_HIGH, STRIKE_LOW):
        line = "high" if action == STRIKE_HIGH else "low"
        if reaction == "counter":
            result["clash"] = True
            result["messages"].append((f"He {react} — steel meets steel!", "yellow"))
        elif reaction == "evade":
            result["evaded"] = True
            result["messages"].append((
                f"He {react}. Your {line} strike cuts air and the tempo slips to him.",
                "yellow",
            ))
        elif reaction == f"guard_{line}":
            result["player_posture"] = 1
            result["enemy_posture"] = 1
            result["messages"].append((
                f"He {react} — exactly where your strike lands. Blocked; "
                "he takes the tempo.",
                "red",
            ))
        else:
            damage = STRIKE_DAMAGE[action] + strength
            result["enemy_damage"] = damage
            result["enemy_posture"] = 2
            result["keep_initiative"] = True
            result["enemy_injury"] = "arm" if line == "high" else "leg"
            wound = "sword arm" if line == "high" else "lead leg"
            result["messages"].append((
                f"He {react} on the wrong line. Your strike opens his {wound} "
                f"for {damage}.",
                "green",
            ))

    elif action == HEAVY_BLOW:
        if reaction == "counter":
            result["clash"] = True
            result["messages"].append((
                f"He {react} as you wind up — the blades bind!", "yellow",
            ))
        elif reaction == "evade":
            result["evaded"] = True
            result["player_damage"] = HEAVY_WHIFF_PUNISH
            result["player_posture"] = 2
            result["messages"].append((
                f"He {react}. Your heavy blow buries itself in the dirt and "
                f"he punishes the recovery for {HEAVY_WHIFF_PUNISH}.",
                "red",
            ))
        else:
            result["enemy_damage"] = GUARD_BREAK_DAMAGE + strength
            result["enemy_posture"] = 4 + strength
            result["keep_initiative"] = True
            result["messages"].append((
                f"He {react}, and your heavy blow crashes straight through it: "
                f"{result['enemy_damage']} damage, his posture buckles.",
                "green",
            ))

    elif action == PRESSING_FEINT:
        if reaction == "evade":
            result["evaded"] = True
            result["messages"].append((
                f"He {react} from your feint. Nothing gained, nothing lost — "
                "but the tempo is his.",
                "yellow",
            ))
        elif reaction == "counter":
            result["enemy_posture"] = 3
            result["opening_granted"] = True
            result["keep_initiative"] = True
            result["messages"].append((
                "He cuts into a feint that is not there and overextends. "
                "An Iaido would land unanswered.",
                "green",
            ))
        else:
            result["enemy_posture"] = 2
            result["opening_granted"] = True
            result["keep_initiative"] = True
            result["messages"].append((
                f"He {react} against a strike that never comes. His guard is "
                "out of place — an Iaido would land unanswered.",
                "green",
            ))
    return result


def resolve_clash_outcome(action, outcome, stats=None):
    """Turn a clash result on an offence turn into damage and tempo."""
    strength = stat_bonus(stats, "strength")
    base = STRIKE_DAMAGE.get(action, 4) + strength
    result = {
        "player_damage": 0,
        "enemy_damage": 0,
        "player_posture": 0,
        "enemy_posture": 0,
        "keep_initiative": False,
        "messages": [],
    }
    if outcome == "win":
        result["enemy_damage"] = base
        result["enemy_posture"] = 3
        result["keep_initiative"] = True
        result["messages"].append((
            f"You win the bind and cut through for {base}.", "green",
        ))
    elif outcome == "lose":
        result["player_damage"] = CLASH_COUNTER_DAMAGE
        result["player_posture"] = 3
        result["messages"].append((
            f"He wins the bind. His counter-cut lands for {CLASH_COUNTER_DAMAGE}.",
            "red",
        ))
    else:
        result["enemy_damage"] = base
        result["player_damage"] = CLASH_COUNTER_DAMAGE
        result["player_posture"] = 2
        result["enemy_posture"] = 2
        result["messages"].append((
            f"Neither yields. Both blades land: you deal {base}, take "
            f"{CLASH_COUNTER_DAMAGE}.",
            "yellow",
        ))
    return result


def execution_damage(stats):
    return EXECUTION_DAMAGE + 2 * stat_bonus(stats, "strength")


# Short rules text for the instructions screen.
TACTICAL_HELP = [
    ("Initiative", "Win an exchange (clean parry, counter, feint, clash) and you attack "
                   "next: Strike High/Low, Heavy Blow or Pressing Feint. He must read you."),
    ("Posture", "Clean reads and heavy blows wear his posture down. Break it and choose "
                "Execution. Break yours and you stagger, unable to read his next clue."),
    ("Qi", "Qi Surge empowers your next hit. Regulate Breath restores qi and posture but "
           "leaves you open. Forcing a surge on empty qi risks qi deviation."),
    ("Adaptation", "Lean on one answer and he learns it. Vary your reads."),
    ("Range", "Close / Mid / Far. Your weapon hits harder at its band; Dash closes in, "
              "Step Back opens up. He pulls toward his own band."),
    ("Strings", "Strong foes chain 2-3 strikes. Later strikes are harder to read. "
                "Weather the whole string to take the tempo."),
    ("Reading", "Perception against his Deception: low reads blur or even lie; "
                "high reads reveal insight."),
    ("Wounds", "Strike High wounds his arm, Strike Low his leg. Heavy hits and sweeps "
               "wound you too, and wounds last between duels."),
    ("Clash", "When both blades commit at once: Push beats Slip, Slip beats Yield, "
              "Yield beats Push. A tie goes to Strength."),
]
