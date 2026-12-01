"""Combat rules and duel flow for Shadow Blade.

Enemy attacks are chosen before their clues are shown. Clues stay fair:
reliable tells always mean one attack, ambiguous clues fit two lines,
and deceptive clues bait one parry while containing the real tell.
Enemy profiles (health, attack weights, tell schedule) come from
content.py; run progression lives in run_state.py.

Iaido Strike is the situational attack: it cuts hard, but only an
opening created by a parry, a Feint or Phantom Step makes it safe.
Consumables are used here, at most one per duel.
"""

import random

from rich.console import Console
from rich.panel import Panel
import questionary

from content import ITEMS, TECHNIQUES
from animation import animator, menu_style
from movesets import get_moveset, net_safe_feint_limit, technique_damage_bonus
from synergies import get_synergy

console = Console()

# --- Balance numbers (change these to tune the duel) ---
PLAYER_MAX_HEALTH = 15
ENEMY_MAX_HEALTH = 20

LIGHT_ATTACK_DAMAGE = 5
HEAVY_ATTACK_DAMAGE = 8
PARRY_COUNTER_DAMAGE = 7
DASH_SLASH_DAMAGE = 4

# Iaido: a heavy draw-cut. Without an opening it costs health, and a
# repeated draw is read by the enemy. With an opening it is safe and
# strong, which makes parries and Feints into real offensive setup.
# Base 7 and opening +6 keep a parry-opened Iaido at 13: still a strong
# two-step payoff, but the unopened cut is no longer a dominant option.
IAIDO_DAMAGE = 7
IAIDO_OPENING_BONUS = 6
IAIDO_SELF_DAMAGE = 3
IAIDO_HEAVY_SELF_DAMAGE = 6
IAIDO_REPEAT_DAMAGE_PENALTY = 3
IAIDO_REPEAT_SELF_PENALTY = 3
IRON_REVERSAL_DAMAGE = 10

# Three consecutive player feints and the enemy stops taking the bait.
FEINT_PUNISH_AT = 3

# A Feint may create an opening, but only a limited number per duel.
# After that the enemy reads the pattern and punishes it. Kagerō uses
# its own larger limit (KAGERO_SAFE_FEINTS).
FEINT_SAFE_OPENINGS = 1

# If the player parries an enemy Feint, the enemy's next committed cut
# deals this much extra damage if it lands. Defending that next turn
# correctly clears the threat.
FEINT_FOLLOWUP_BONUS = 2

# Item bonuses (applied by the combat engine, once per duel)
JADE_REDUCTION = 2
WARRIOR_RESOLVE_BONUS = 2
MASK_FOCUS_BONUS = 3
SHARPENED_EDGE_BONUS = 2

# The Stage 10 legendary blade. It only strengthens Dash Slash, keeping
# the reward dependable without making Iaido or techniques stronger.
KATANA_DASH_BONUS = 2

# In-fight consumables: one use per duel, reset every fight.
HEALING_ELIXIR_HEAL = 5
MIST_TONIC_HEAL = 7
CONSUMABLE_ACTION = "Use a consumable (1 per duel)"
CONSUMABLE_KEYS = ("healing_elixir", "spirit_elixir", "mist_tonic")

# Mistveil techniques.
STILL_WATER_DAMAGE = 12
STILL_WATER_FAILURE = 3
MIST_STEP_HEAVY_DAMAGE = 4

# The Stage 20 legendary blade. It only strengthens Iaido from an
# opening, keeping the Ashen blade's Dash Slash niche separate.
TACHI_IAIDO_BONUS = 2

# Technique action names, mapped back to their data keys.
TECHNIQUE_ACTIONS = {
    data["action"]: key for key, data in TECHNIQUES.items()
}

# --- Stance modifiers ---
JODAN_IAIDO_BONUS = 3
JODAN_PUNISHMENT = 2
GEDAN_REDUCTION = 3
HASSO_COUNTER_BONUS = 2
HASSO_IAIDO_BONUS = 2  # extra on top of the normal opening bonus

# Permanent secret stances. Their keys stay ASCII so the save file is
# simple; the visible labels carry the proper accents.
GOGAN_HEAVY_REDUCTION = 2
GOGAN_COUNTER_PENALTY = 2
GOGAN_IAIDO_BONUS = 2
KAGERO_SAFE_FEINTS = 2
KAGERO_IAIDO_PENALTY = 2
MIZUKAGE_COUNTER_BONUS = 2
MIZUKAGE_DASH_PENALTY = 1
KAGEBUSHI_SAFE_FEINTS = 2
KAGEBUSHI_FEINT_FOLLOWUP_BONUS = 2
KAGEBUSHI_PUNISHMENT = 2

PLAYER_NAME = "You"
ENEMY_NAME = "Ronin of the Ash Gate"

ACTIONS = [
    "Parry High",
    "Parry Low",
    "Dash Slash",
    "Feint",
    "Iaido Strike",
]

STANCES = {
    "Chudan": {
        "label": "CHUDAN — Balanced",
        "summary": "A reliable, beginner-friendly guard. Forgiving and steady.",
        "passive": "The first clean parry while wounded restores 1 HP.",
    },
    "Jodan": {
        "label": "JODAN — Aggressive",
        "summary": "A high guard that commits everything to the cut.",
        "passive": "Iaido deals +3 damage. Failed parries deal +2 damage to you.",
    },
    "Gedan": {
        "label": "GEDAN — Defensive",
        "summary": "A low, patient guard built to survive one bad exchange.",
        "passive": "Your first failed parry deals 3 less damage. No attack bonus.",
    },
    "Hasso": {
        "label": "HASSO — Counterattack",
        "summary": "A technical stance that turns defence into a killing line.",
        "passive": "Parry counters deal +2. Iaido from an opening deals +2 extra.",
    },
    "Gogan": {
        "label": "GŌGAN — Iron Mountain",
        "summary": "A rooted guard that takes the weight of a committed cut and gives it back.",
        "passive": (
            "Heavy Charge damage is reduced by 2. Parry counters deal 2 less. "
            "Iaido from an opening deals +2."
        ),
        "secret": True,
    },
    "Kagero": {
        "label": "KAGERŌ — Shadow Flicker",
        "summary": "A broken rhythm that slips the line of attack and hides the draw-cut.",
        "passive": (
            "Two safe Feint openings, until he reads the pattern. Enemy feint "
            "follow-ups lose their bonus. Iaido from an opening deals 2 less."
        ),
        "secret": True,
    },
    "Mizukage": {
        "label": "MIZUKAGE — Flowing Shadow",
        "summary": "A fluid defensive stance focused on evasion, counterattacks and exploiting enemy openings.",
        "passive": (
            "Parry counters deal +2. First clean parry while wounded restores 1 HP. "
            "Dash Slash deals 1 less."
        ),
        "secret": True,
    },
    "Kagebushi": {
        "label": "KAGEBUSHI — Phantom Deceiver",
        "summary": "A tactical stance focused on Feints, misdirection and punishing enemies that commit to attacks.",
        "passive": (
            "Two safe Feint openings. Attacks from a Feint opening deal +2. "
            "Failed parries deal +2 damage to you."
        ),
        "secret": True,
    },
}
STANCE_ORDER = ["Chudan", "Jodan", "Gedan", "Hasso"]
SECRET_STANCE_ORDER = ["Gogan", "Kagero", "Mizukage", "Kagebushi"]

# Each mini-boss permanently teaches one secret stance.
MINIBOSS_STANCE_UNLOCKS = {
    "brute": "Gogan",
    "fang": "Kagero",
    "heron": "Mizukage",
    "widow": "Kagebushi",
}

INTENT_NAMES = {
    "high": "high slash",
    "low": "low sweep",
    "heavy": "heavy charge",
    "feint": "feint",
}

ATTACK_LABELS = {
    "high": "HIGH ATTACK",
    "low": "LOW ATTACK",
    "heavy": "HEAVY ATTACK",
    "feint": "ENEMY FEINT",
}

ACTION_HELP = [
    ("Parry High", "Stops a high slash, counters hard, and opens a safe Iaido."),
    ("Parry Low", "Stops a low sweep, counters hard, and opens a safe Iaido."),
    ("Dash Slash", "Dependable light damage. Slips past high and low, but not heavy."),
    ("Feint", "Avoids any attack and can open one safe Iaido per duel. Do not repeat it."),
    ("Iaido Strike", "Powerful cut. Safe only from an opening; otherwise both blades land."),
    ("Use a consumable", "Once per duel. Healing or Spirit Elixir, chosen in the fight."),
]

# --- Enemy telegraph data ---
# Reliable clues always mean the same attack.
RELIABLE_CLUES = {
    "high": [
        "His rear foot digs into the dirt.",
        "His lead shoulder turns a fraction too far.",
        "He rolls his wrists and lifts the blade toward your collar.",
    ],
    "low": [
        "His shoulders drop, and his gaze sinks toward your knees.",
        "His rear hand slides down the hilt.",
        "His point dips and traces a low line across the dust.",
    ],
    "heavy": [
        "His breathing becomes unusually slow.",
        "Both hands settle on the hilt, and his jaw tightens.",
        "He squares his shoulders and gathers his whole body behind the blade.",
    ],
    "feint": [
        "Steel flickers forward, then withdraws. He has not committed to the strike.",
        "His blade darts out and snaps back — a probe, not a cut. Do not overcommit.",
        "A half-step, a shallow flick of steel — then the blade is gone again.",
    ],
}

# Ambiguous clues fit two possible lines. The attack is chosen first.
AMBIGUOUS_CLUES = [
    ("He glides half a step closer, blade held level.", ("high", "low")),
    ("His weight rolls onto his front foot.", ("high", "heavy")),
    ("His grip loosens, then tightens again.", ("low", "heavy")),
    ("He shifts his grip and turns the blade flat.", ("high", "low")),
    ("His heel lifts as both hands draw back.", ("high", "heavy")),
    ("He sinks slightly, blade angled across his body.", ("low", "heavy")),
]

# Deceptive clues bait one line, then reveal the true tell in the same line.
DECEPTIVE_CLUES = {
    "high": [
        "His shoulders drop as if to sweep — then his rear foot digs in.",
        "He lets the point drift low — then his weight snaps forward and the steel rises.",
    ],
    "low": [
        "He lifts his blade, then lets it fall back level as his gaze sinks.",
        "He raises his guard a hand's width, then sinks beneath it as his gaze drops.",
    ],
    "heavy": [
        "He starts to glide closer — then his breathing slows and both hands settle.",
        "He steps lightly as if to cut — then his breath slows and his grip locks.",
    ],
}

# Clue difficulty rises over the fight, then repeats: clear, then mixed.
TELL_SCHEDULE = ["reliable", "ambiguous", "deceptive", "reliable"]

# The Ronin favours high cuts, but keeps all three attacks in play.
ATTACK_WEIGHTS = {"high": 4, "low": 3, "heavy": 3}



def health_bar(current, maximum, color, width=18):
    """Return a coloured Rich health bar string."""
    filled = round(width * current / maximum)
    full = "█" * filled
    empty = "░" * (width - filled)
    return f"[{color}]{full}[/{color}][grey37]{empty}[/grey37]"


def choose_next_attack(history, rng=random, weights=None):
    """Pick one weighted attack, avoiding unfair repetition.

    No attack may appear three times in a row, the heavy charge cannot
    follow itself directly, an enemy feint needs two turns between uses,
    and a simple A-B-A-B loop is broken up.
    """
    if weights is None:
        weights = ATTACK_WEIGHTS
    attacks = list(weights.keys())
    attack_weights = [weights[attack] for attack in attacks]

    def allowed(attack):
        if len(history) >= 2 and attack == history[-1] == history[-2]:
            return False
        if history and attack == "heavy" and history[-1] == "heavy":
            return False
        # An enemy feint needs at least two normal turns between uses.
        if attack == "feint" and "feint" in history[-2:]:
            return False
        if (
            len(history) >= 3
            and history[-1] == history[-3]
            and attack == history[-2]
        ):
            return False
        return True

    for _ in range(12):
        attack = rng.choices(attacks, weights=attack_weights, k=1)[0]
        if allowed(attack):
            return attack

    # Fallback that still respects the anti-repeat rules.
    for attack in attacks:
        if allowed(attack):
            return attack
    return "low"


def weights_for_turn(index, weights=None, weights_cycle=None):
    """Return the weight set for one turn of the fight."""
    if weights_cycle:
        return weights_cycle[index % len(weights_cycle)]
    return weights


def build_attack_sequence(length=20, rng=random, weights=None, weights_cycle=None):
    """Build one enemy's attacks for a whole run, one at a time."""
    sequence = []
    while len(sequence) < length:
        current_weights = weights_for_turn(len(sequence), weights, weights_cycle)
        sequence.append(choose_next_attack(sequence, rng, current_weights))
    return sequence


def choose_clue(attack, tell_type, rng=random):
    """Pick a clue that is valid for an attack that is already chosen.

    Returns (clue text, possible readings).
    """
    if tell_type == "reliable":
        return rng.choice(RELIABLE_CLUES[attack]), (attack,)
    if tell_type == "deceptive":
        return rng.choice(DECEPTIVE_CLUES[attack]), (attack,)

    options = [entry for entry in AMBIGUOUS_CLUES if attack in entry[1]]
    clue, candidates = rng.choice(options)
    return clue, candidates


def build_enemy_turns(length=20, rng=random, weights=None, tell_schedule=None,
                      weights_cycle=None):
    """Build a run's attacks and their clues. The attack comes first."""
    attacks = build_attack_sequence(length, rng, weights, weights_cycle)
    schedule = tell_schedule or TELL_SCHEDULE
    turns = []
    for index, attack in enumerate(attacks):
        # An enemy Feint always uses its own unmistakable clue.
        if attack == "feint":
            tell_type = "reliable"
        else:
            tell_type = schedule[index % len(schedule)]
        clue, candidates = choose_clue(attack, tell_type, rng)
        turns.append({
            "attack": attack,
            "tell": tell_type,
            "clue": clue,
            "candidates": candidates,
        })
    return turns


def apply_special_turns(turns, special):
    """Replace every Nth turn with a telegraphed special attack."""
    if not special:
        return turns
    every = max(1, special.get("every", 3))
    for index in range(len(turns)):
        if (index + 1) % every == 0:
            turns[index] = {
                "attack": special["attack"],
                "tell": "reliable",
                "clue": special["clue"],
                "candidates": (special["attack"],),
                "special": special,
            }
    return turns


def phase_index_for_health(enemy_health, max_health, phases):
    """Which phase is active at this enemy health.

    Each phase lists the health fraction above which it applies. The
    first matching phase wins; the last phase is the fallback.
    """
    if max_health <= 0 or not phases:
        return 0
    ratio = enemy_health / max_health
    for index, phase in enumerate(phases):
        if ratio > phase.get("min_health_pct", 0.0):
            return index
    return len(phases) - 1


def build_phase_turns(enemy, rng, length=40):
    """Build one attack list per boss phase, with specials in place."""
    phase_turns = []
    for phase in enemy.get("phases", []):
        turns = build_enemy_turns(
            length,
            rng,
            phase.get("weights"),
            phase.get("tell_schedule"),
            phase.get("weights_cycle"),
        )
        apply_special_turns(turns, phase.get("special"))
        phase_turns.append(turns)
    return phase_turns


def available_actions(techniques=None, consumable_label=None):
    """Return the base actions, techniques, and the consumable entry."""
    actions = list(ACTIONS)
    charges = techniques or {}
    for key, technique in TECHNIQUES.items():
        if charges.get(key, 0) > 0:
            actions.append(technique["action"])
    if consumable_label:
        actions.append(consumable_label)
    return actions


def techniques_needing_charge(techniques):
    """Technique keys below their charge cap."""
    return [
        key for key, charges in techniques.items()
        if charges < TECHNIQUES[key]["max_charges"]
    ]


def usable_consumables(items, health, max_health, techniques):
    """Consumables that would actually do something right now."""
    usable = []
    if items.get("healing_elixir", 0) > 0 and health < max_health:
        usable.append("healing_elixir")
    if items.get("mist_tonic", 0) > 0 and health < max_health:
        usable.append("mist_tonic")
    if items.get("spirit_elixir", 0) > 0 and techniques_needing_charge(techniques):
        usable.append("spirit_elixir")
    return usable


def consumable_menu_label(consumable_used, usable):
    """Label that tells the player whether the item is still available."""
    if consumable_used:
        return "Consumable — already used this duel"
    if not usable:
        return "Consumable — none usable"
    return CONSUMABLE_ACTION


def apply_consumable(key, items, health, max_health, techniques, technique_key=None):
    """Apply one consumable. Pure rules, no input or printing."""
    items = dict(items)
    techniques = dict(techniques)

    result = {
        "used": False,
        "health": health,
        "items": items,
        "techniques": techniques,
        "message": "",
    }

    if items.get(key, 0) <= 0:
        result["message"] = f"You have no {ITEMS[key]['name']} left."
        return result

    if key == "healing_elixir":
        if health >= max_health:
            result["message"] = "Your health is already full."
            return result
        items[key] -= 1
        healed = min(HEALING_ELIXIR_HEAL, max_health - health)
        result["used"] = True
        result["health"] = health + healed
        result["message"] = f"The Healing Elixir restores {healed} HP."
        return result

    if key == "mist_tonic":
        if health >= max_health:
            result["message"] = "Your health is already full."
            return result
        items[key] -= 1
        healed = min(MIST_TONIC_HEAL, max_health - health)
        result["used"] = True
        result["health"] = health + healed
        result["message"] = f"The Mist Tonic restores {healed} HP."
        return result

    if key == "spirit_elixir":
        if technique_key is None:
            candidates = techniques_needing_charge(techniques)
            if len(candidates) == 1:
                technique_key = candidates[0]
            else:
                result["message"] = "Choose which technique to restore."
                return result
        if technique_key not in techniques:
            result["message"] = "That technique is not unlocked."
            return result
        maximum = TECHNIQUES[technique_key]["max_charges"]
        if techniques[technique_key] >= maximum:
            result["message"] = "That technique already has full charges."
            return result
        items[key] -= 1
        techniques[technique_key] += 1
        result["used"] = True
        result["message"] = (
            f"The Spirit Elixir restores one charge of "
            f"{TECHNIQUES[technique_key]['name']}."
        )
        return result

    result["message"] = "That consumable is not recognised."
    return result


def ask_consumable(items, health, max_health, techniques):
    """Prompt for one consumable. Returns a result dict, or None if cancelled."""
    usable = usable_consumables(items, health, max_health, techniques)
    if not usable:
        return None

    labels = [
        f"{ITEMS[key]['name']} x{items[key]} — {ITEMS[key]['description']}"
        for key in usable
    ]
    choice = questionary.select(
        "Use which consumable?",
        choices=labels + ["Back"],
        pointer=">",
        style=menu_style(),
    ).ask()
    if choice is None or choice == "Back":
        return None

    key = usable[labels.index(choice)]
    technique_key = None
    if key == "spirit_elixir":
        needs_charge = techniques_needing_charge(techniques)
        if len(needs_charge) > 1:
            technique_labels = [TECHNIQUES[tech]["name"] for tech in needs_charge]
            pick = questionary.select(
                "Restore which technique?",
                choices=technique_labels + ["Back"],
                pointer=">",
                style=menu_style(),
            ).ask()
            if pick is None or pick == "Back":
                return None
            technique_key = needs_charge[technique_labels.index(pick)]

    return apply_consumable(
        key, items, health, max_health, techniques, technique_key
    )


def format_history(history):
    """Show the last three enemy attacks. Never shows future turns."""
    if not history:
        return "No exchanges yet."
    recent = history[-3:]
    return "   ".join(
        f"Turn {turn}: {ATTACK_LABELS[attack]}" for turn, attack in recent
    )


def chudan_heal(player_health, heal_used, parry_success, stance, max_health=PLAYER_MAX_HEALTH):
    """Apply Chudan's once-per-duel recovery. Returns (health, used, healed).

    The recovery waits for a parry that is actually needed, so it is not
    wasted on the opening exchange at full health.
    """
    if (
        stance in ("Chudan", "Mizukage")
        and parry_success
        and not heal_used
        and player_health < max_health
    ):
        return min(max_health, player_health + 1), True, True
    return player_health, heal_used, False


def resolve_turn(
    action,
    intent,
    stance="Chudan",
    opening=False,
    gedan_guard=True,
    feint_streak=0,
    counter_bonus=0,
    damage_reduction=0,
    iaido_streak=0,
    feint_adapted=False,
    katana_bonus=0,
    tachi_bonus=0,
    equipped_weapon=None,
):
    """Work out one exchange.

    Returns damage, log messages and stance-relevant flags. This function
    contains only rules: no input and no printing, so it is easy to test.
    feint_streak is the number of consecutive Feints before this turn.
    iaido_streak is the number of consecutive Iaido Strikes before this
    turn. feint_adapted means the enemy has read the player's Feint
    pattern, so the Feint fails. counter_bonus comes from charms and
    relics; damage_reduction comes from Jade Protection. katana_bonus is
    the Ash Gate Katana's extra Dash Slash damage.
    """
    synergy = get_synergy(equipped_weapon, stance) if equipped_weapon else None
    synergy_parry_bonus = synergy.get("parry_counter_bonus", 0) if synergy else 0
    synergy_dash_bonus = synergy.get("dash_bonus", 0) if synergy else 0
    synergy_iaido_bonus = synergy.get("iaido_opening_bonus", 0) if synergy else 0

    # Style traits come from the equipped weapon + stance pair. An
    # incompatible pair has no moveset, so it silently gains nothing.
    moveset = get_moveset(equipped_weapon, stance) if equipped_weapon else None
    traits = moveset["traits"] if moveset else {}
    deflect = traits.get("deflect", 0)
    follow_up_damage = traits.get("follow_up_damage", 0)

    result = {
        "player_damage": 0,
        "enemy_damage": 0,
        "messages": [],
        "parry_success": False,
        "defensive_failure": False,
        "opening_granted": False,
        "opening_used": False,
        "feint_failed": False,
        "counter_success": False,
        "technique_used": None,
        "baited": False,
    }
    attack_name = INTENT_NAMES[intent]
    if intent == "heavy":
        hit_damage = HEAVY_ATTACK_DAMAGE
    elif intent == "feint":
        hit_damage = 0
    else:
        hit_damage = LIGHT_ATTACK_DAMAGE

    if action in ("Parry High", "Parry Low") and intent == "feint":
        # The parry was the bait: no strike comes, so there is no counter.
        result["baited"] = True
        result["messages"].append((
            "You brace for a cut that never comes. He has drawn your guard out of line.",
            "yellow",
        ))
        result["messages"].append((
            "His follow-up will carry the weight of your mistake.",
            "cyan",
        ))

    elif action in ("Parry High", "Parry Low"):
        wanted = "high" if action == "Parry High" else "low"
        if intent == wanted:
            counter = PARRY_COUNTER_DAMAGE
            if stance in ("Hasso", "Mizukage"):
                counter += HASSO_COUNTER_BONUS if stance == "Hasso" else MIZUKAGE_COUNTER_BONUS
            if stance == "Gogan":
                counter = max(1, counter - GOGAN_COUNTER_PENALTY)
            counter += counter_bonus + synergy_parry_bonus
            if follow_up_damage:
                counter += follow_up_damage
            result["enemy_damage"] = counter
            result["parry_success"] = True
            result["counter_success"] = True
            result["opening_granted"] = True
            result["messages"].append((
                f"Clean parry! You turn his {attack_name} aside and counter for {counter}.",
                "green",
            ))
            if follow_up_damage:
                result["messages"].append((
                    f"{moveset['follow_up'].split(' — ')[0]} follows the parry "
                    f"for an extra {follow_up_damage}.",
                    "green",
                ))
            if stance == "Gogan":
                result["messages"].append((
                    f"Gōgan's iron guard costs the counter {GOGAN_COUNTER_PENALTY} damage.",
                    "cyan",
                ))
            result["messages"].append((
                "His balance breaks — an Iaido now would land unanswered.",
                "cyan",
            ))
        else:
            damage = hit_damage
            notes = []
            if stance in ("Jodan", "Kagebushi"):
                punish = JODAN_PUNISHMENT if stance == "Jodan" else KAGEBUSHI_PUNISHMENT
                damage += punish
                notes.append((f"{stance}'s open guard adds {punish} damage.", "yellow"))
            if stance == "Gedan" and gedan_guard:
                damage = max(1, damage - GEDAN_REDUCTION)
                notes.append((f"Gedan turns aside {GEDAN_REDUCTION} damage.", "cyan"))
            if deflect:
                damage = max(1, damage - deflect)
                notes.append((
                    f"{moveset['name']} deflects {deflect} damage.",
                    "cyan",
                ))
            result["player_damage"] = damage
            result["defensive_failure"] = True
            result["messages"].append((
                f"Wrong read. His {attack_name} cuts you for {damage}.",
                "red",
            ))
            result["messages"].extend(notes)

    elif action == "Dash Slash":
        dash_damage = DASH_SLASH_DAMAGE + katana_bonus + synergy_dash_bonus
        if stance == "Mizukage":
            dash_damage = max(1, dash_damage - MIZUKAGE_DASH_PENALTY)
        blade_note = ""
        if katana_bonus:
            blade_note = f" The Ash Gate Katana adds {katana_bonus} damage."
        result["enemy_damage"] = dash_damage
        if intent == "heavy" and traits.get("dash_evades_heavy"):
            result["messages"].append((
                f"You slip beneath the {attack_name} and cut for "
                f"{dash_damage}.{blade_note}",
                "green",
            ))
        elif intent == "heavy":
            result["player_damage"] = HEAVY_ATTACK_DAMAGE
            result["messages"].append((
                f"Your dash runs into the {attack_name}: you take {HEAVY_ATTACK_DAMAGE}, "
                f"though your blade still draws blood ({dash_damage}).{blade_note}",
                "red",
            ))
        else:
            result["messages"].append((
                f"You slip past the {attack_name} and graze him for "
                f"{dash_damage}.{blade_note}",
                "green",
            ))

    elif action == "Feint":
        feint_number = feint_streak + 1
        if intent == "feint":
            result["messages"].append((
                "You answer his feint with one of your own. Neither blade commits.",
                "yellow",
            ))
        elif feint_adapted:
            result["player_damage"] = hit_damage
            result["feint_failed"] = True
            result["messages"].append((
                f"He has read your rhythm. He ignores the feint, and his "
                f"{attack_name} cuts you for {hit_damage}.",
                "red",
            ))
        elif feint_number >= FEINT_PUNISH_AT:
            result["player_damage"] = hit_damage
            result["feint_failed"] = True
            result["messages"].append((
                f"He ignores the feint. His {attack_name} lands for {hit_damage}.",
                "red",
            ))
        else:
            result["opening_granted"] = True
            result["messages"].append((
                "You feint. He commits, and his strike cuts only air.",
                "yellow",
            ))
            result["messages"].append((
                "He is off balance — an Iaido now would land unanswered. "
                "The same trick will not work forever.",
                "cyan",
            ))
            if feint_number == FEINT_PUNISH_AT - 1:
                result["messages"].append((
                    "He is beginning to read your rhythm. A third feint will not fool him.",
                    "cyan",
                ))

    elif action == "Iron Reversal":
        result["technique_used"] = "iron_reversal"
        if intent == "feint":
            result["messages"].append((
                "There is no committed cut to reverse. His feint wastes your charge.",
                "yellow",
            ))
        elif intent == "heavy":
            result["player_damage"] = HEAVY_ATTACK_DAMAGE
            result["messages"].append((
                f"The heavy charge breaks your reversal. You take {HEAVY_ATTACK_DAMAGE}.",
                "red",
            ))
        else:
            damage = IRON_REVERSAL_DAMAGE + counter_bonus
            damage += technique_damage_bonus(equipped_weapon, stance, "Iron Reversal")
            result["enemy_damage"] = damage
            result["counter_success"] = True
            result["messages"].append((
                f"Iron Reversal catches his {attack_name}. You counter for {damage}.",
                "green",
            ))

    elif action == "Phantom Step":
        result["technique_used"] = "phantom_step"
        result["opening_granted"] = True
        if intent == "feint":
            message = "Phantom Step flows past his empty line. His balance is yours."
        else:
            message = "Phantom Step carries you beyond his cut. His balance is broken."
        result["messages"].append((message, "cyan"))

    elif action == "Still Water":
        result["technique_used"] = "still_water"
        if intent == "feint":
            result["messages"].append((
                "There is no committed cut to still. His feint wastes your charge.",
                "yellow",
            ))
        elif intent == "low":
            damage = STILL_WATER_DAMAGE + counter_bonus
            damage += technique_damage_bonus(equipped_weapon, stance, "Still Water")
            result["enemy_damage"] = damage
            result["counter_success"] = True
            result["opening_granted"] = True
            result["messages"].append((
                f"Still Water catches his low sweep. You counter for {damage}.",
                "green",
            ))
            result["messages"].append((
                "His balance breaks — an Iaido now would land unanswered.",
                "cyan",
            ))
        else:
            result["player_damage"] = STILL_WATER_FAILURE
            result["messages"].append((
                f"Still Water is the wrong shape for his {attack_name}. "
                f"He breaks it and you take {STILL_WATER_FAILURE}.",
                "red",
            ))

    elif action == "Mist Step":
        result["technique_used"] = "mist_step"
        if intent == "feint":
            result["messages"].append((
                "Mist Step finds only empty air. His feint wastes your charge.",
                "yellow",
            ))
        elif intent == "heavy":
            result["player_damage"] = MIST_STEP_HEAVY_DAMAGE
            result["messages"].append((
                f"Mist Step cannot carry you past the heavy charge. You take "
                f"{MIST_STEP_HEAVY_DAMAGE}.",
                "red",
            ))
        else:
            result["opening_granted"] = True
            result["messages"].append((
                "Mist Step slips beyond his cut. His balance is broken.",
                "cyan",
            ))

    elif action == "Iaido Strike":
        damage = IAIDO_DAMAGE
        if stance == "Jodan":
            damage += JODAN_IAIDO_BONUS

        extra = ""
        if opening:
            # A parry, Feint or Phantom Step covers the draw, so the
            # attack is both stronger and safe.
            damage += IAIDO_OPENING_BONUS
            if tachi_bonus:
                damage += tachi_bonus
                extra += f" The Tidebound Tachi adds {tachi_bonus}."
            if stance == "Hasso":
                damage += HASSO_IAIDO_BONUS
                extra += " Hasso's line is perfect."
            if stance == "Gogan":
                damage += GOGAN_IAIDO_BONUS
                extra += " Gōgan's weight drives the cut deeper."
            if stance == "Kagero":
                damage = max(1, damage - KAGERO_IAIDO_PENALTY)
                extra += " Kagerō trades part of the cut for its broken line."
            result["opening_used"] = True
            result["player_damage"] = 0
            extra += " The opening keeps his blade from you."
        elif intent == "feint":
            # There is no committed attack to punish the draw.
            result["player_damage"] = 0
            extra += " His feint leaves nothing to guard against."
        else:
            self_damage = (
                IAIDO_HEAVY_SELF_DAMAGE if intent == "heavy" else IAIDO_SELF_DAMAGE
            )
            if iaido_streak >= 1:
                # Drawing the same cut twice lets him read the rhythm.
                damage = max(1, damage - IAIDO_REPEAT_DAMAGE_PENALTY)
                self_damage += IAIDO_REPEAT_SELF_PENALTY
                extra += " He reads the repeated draw."
            draw_guard = traits.get("draw_guard", 0)
            if draw_guard:
                self_damage = max(1, self_damage - draw_guard)
                extra += (
                    f" {moveset['name']} keeps the draw guarded "
                    f"({draw_guard} less)."
                )
            result["player_damage"] = self_damage

        if stance == "Jodan":
            extra += " Jodan drives the cut deeper."
        result["enemy_damage"] = damage

        if intent == "feint":
            result["messages"].append((
                f"You cut into his unfinished feint for {damage}.{extra}",
                "green",
            ))
        elif result["player_damage"] > 0:
            result["messages"].append((
                f"You draw and cut for {damage}, but his {attack_name} lands for "
                f"{result['player_damage']} (your guard was open).{extra}",
                "yellow",
            ))
        else:
            result["messages"].append((
                f"You draw into the opening and cut for {damage}; his "
                f"{attack_name} never arrives.{extra}",
                "green",
            )) 

        if not opening and iaido_streak == 0 and intent != "feint":
            result["messages"].append((
                "A clean parry, Feint or Phantom Step would make the next Iaido safe.",
                "dim",
            ))

    # Jade Protection softens the first hit that actually lands.
    if damage_reduction and result["player_damage"] > 0:
        blocked = min(damage_reduction, result["player_damage"] - 1)
        if blocked > 0:
            result["player_damage"] -= blocked
            result["messages"].append((
                f"Jade Protection absorbs {blocked} damage.",
                "cyan",
            ))

    # Gōgan roots the player and takes the weight of a Heavy Charge.
    if stance == "Gogan" and intent == "heavy" and result["player_damage"] > 0:
        blocked = min(GOGAN_HEAVY_REDUCTION, result["player_damage"] - 1)
        if blocked > 0:
            result["player_damage"] -= blocked
            result["messages"].append((
                f"Gōgan's iron mountain turns aside {blocked} damage.",
                "cyan",
            ))

    return result


def show_enemy_turn(turn, enemy, enemy_health, enemy_turn, history,
                    feint_streak=0, enemy_advantage=False):
    """Display enemy health, its clue, anticipation, and past behaviour."""
    feint_note = ""
    if feint_streak == 1:
        feint_note = "\n[dim]His eyes linger on your shoulders.[/dim]"
    elif feint_streak >= 2:
        feint_note = "\n[yellow]He is waiting for the feint.[/yellow]"

    # A parried enemy Feint gives him the tempo for one committed cut.
    advantage_note = ""
    if enemy_advantage:
        advantage_note = (
            "\n[red]He still holds the tempo from your parried feint.[/red]"
        )

    max_health = enemy.get("hp", ENEMY_MAX_HEALTH)
    console.print()
    console.print(Panel(
        f"[bold red]{enemy.get('name', ENEMY_NAME)}[/bold red]\n"
        f"{health_bar(enemy_health, max_health, 'red')}  "
        f"{enemy_health}/{max_health}\n\n"
        f"[italic yellow]{enemy_turn['clue']}[/italic yellow]{feint_note}"
        f"{advantage_note}\n\n"
        f"[dim]Recent: {format_history(history)}[/dim]",
        title=f"Turn {turn} — {enemy.get('name', ENEMY_NAME)}",
        border_style="red",
        padding=(1, 2),
    ))


def show_player_status(player_health, max_health, stance, opening, techniques=None,
                       sharpened_edge=0, consumable_status=""):
    """Display the player's health, stance, techniques and consumable state."""
    stance_label = STANCES[stance]["label"]
    opening_text = ""
    if opening:
        opening_text = "\n[yellow]Opening: your next Iaido is safe and empowered.[/yellow]"

    sharpened_text = ""
    if sharpened_edge > 0:
        sharpened_text = (
            f"\n[cyan]Sharpened Edge: {sharpened_edge} bank(s) — "
            "next successful attack +2 each.[/cyan]"
        )

    technique_text = ""
    if techniques:
        parts = []
        for key, charges in techniques.items():
            maximum = TECHNIQUES[key]["max_charges"]
            parts.append(f"{TECHNIQUES[key]['name']} {charges}/{maximum}")
        if parts:
            technique_text = "\n[dim]Techniques: " + "   ".join(parts) + "[/dim]"

    consumable_text = ""
    if consumable_status:
        consumable_text = f"\n[dim]{consumable_status}[/dim]"

    console.print(Panel(
        f"[bold cyan]{PLAYER_NAME}[/bold cyan] — [bold white]{stance_label}[/bold white]\n"
        f"{health_bar(player_health, max_health, 'cyan')}  "
        f"{player_health}/{max_health}{opening_text}{technique_text}"
        f"{sharpened_text}{consumable_text}",
        border_style="cyan",
        padding=(1, 2),
    ))


def ask_player_action(actions=None):
    """Show the arrow-key combat menu and return the chosen action."""
    return questionary.select(
        "Choose your action:",
        choices=actions or ACTIONS,
        pointer=">",
        style=menu_style(),
    ).ask()


def show_phase_transition(enemy, phase, opening=False):
    """Announce a boss phase change without revealing future attacks."""
    title = "THE DUEL OPENS" if opening else "PHASE SHIFT"
    lines = [
        f"[bold white]{phase.get('name', 'New phase')}[/bold white]",
        f"[dim]{enemy.get('name', ENEMY_NAME)} changes his stance.[/dim]",
    ]
    special = phase.get("special")
    if special:
        lines.append(
            f"[red]{special['name']}[/red] — a telegraphed special joins his lines."
        )
    console.print()
    animator.beat(0.18)
    animator.separator(console, "━", "red")
    console.print(Panel(
        "\n".join(lines),
        title=f"[bold red]{title}[/bold red]",
        border_style="red",
        padding=(1, 2),
    ))
    animator.beat(0.2)


def play_fight(enemy, stance, player_state, rng=None):
    """Run one duel from start to finish.

    enemy is a profile from content.py, stance is the run stance, and
    player_state is RunState.player_combat_state(). A fresh attack
    sequence and fresh per-duel state are created every fight.
    Returns a dictionary with outcome, health and technique charges.
    """
    if rng is None:
        rng = random

    enemy = dict(enemy)
    max_health = player_state.get("max_health", PLAYER_MAX_HEALTH)
    player_health = player_state.get("health", max_health)
    enemy_health = enemy.get("hp", ENEMY_MAX_HEALTH)
    techniques = dict(player_state.get("techniques", {}))
    sharpened_edge = player_state.get("sharpened_edge", 0)
    items = dict(player_state.get("items", {}))
    katana_bonus = KATANA_DASH_BONUS if player_state.get("ash_gate_katana") else 0
    tachi_bonus = TACHI_IAIDO_BONUS if player_state.get("tidebound_tachi") else 0

    # Charm and relic effects refresh at the start of every duel.
    jade_active = player_state.get("jade_protection", False)
    warrior_active = player_state.get("warrior_resolve", False)
    mask_active = player_state.get("mask_focus", False)
    reed_sandals_active = player_state.get("reed_sandals", False)
    bell_charm_active = player_state.get("bell_charm", False)

    # Enemy-specific refinements. Stage 1-10 profiles define none, so
    # their fights behave exactly as before.
    feint_bonus_extra = enemy.get("feint_bonus_extra", 0)
    feint_limit_delta = enemy.get("feint_limit_delta", 0)

    phases = enemy.get("phases") or []
    if phases:
        phase_turns = build_phase_turns(enemy, rng)
        phase_counters = {0: 0}
        current_phase_index = 0
        show_phase_transition(enemy, phases[0], opening=True)
        enemy_turns = None
    else:
        phase_turns = None
        enemy_turns = build_enemy_turns(
            20,
            rng,
            enemy.get("weights"),
            enemy.get("tell_schedule"),
            enemy.get("weights_cycle"),
        )
        # A mini-boss may have a single repeating special line.
        apply_special_turns(enemy_turns, enemy.get("special"))

    history = []
    chudan_heal_used = False
    gedan_guard = True
    opening_ready = False
    feint_streak = 0
    iaido_streak = 0
    consumable_used = False  # one consumable per duel, reset by a new fight
    feint_openings = 0       # safe Feint-created openings used this duel
    safe_feint_limit = (
        KAGERO_SAFE_FEINTS if stance in ("Kagero", "Kagebushi") else FEINT_SAFE_OPENINGS
    )
    safe_feint_limit = net_safe_feint_limit(
        safe_feint_limit, player_state.get("equipped_weapon"), stance
    )
    safe_feint_limit = max(0, safe_feint_limit + feint_limit_delta)
    reed_sandals_used = False
    enemy_advantage = False  # set when the player parries an enemy Feint
    last_action = None
    last_feint_succeeded = False
    last_iaido_from_feint = False
    turn = 1

    while player_health > 0 and enemy_health > 0:
        if phase_turns is not None:
            phase_index = phase_index_for_health(
                enemy_health, enemy.get("hp", ENEMY_MAX_HEALTH), phases
            )
            if phase_index != current_phase_index:
                current_phase_index = phase_index
                phase_counters.setdefault(phase_index, 0)
                show_phase_transition(enemy, phases[phase_index])

            phase_turn = phase_counters[phase_index]
            phase_counters[phase_index] += 1
            current_turns = phase_turns[phase_index]
            enemy_turn = current_turns[phase_turn % len(current_turns)]
        else:
            enemy_turn = enemy_turns[(turn - 1) % len(enemy_turns)]
        intent = enemy_turn["attack"]

        show_enemy_turn(
            turn, enemy, enemy_health, enemy_turn, history,
            feint_streak, enemy_advantage,
        )

        usable = usable_consumables(items, player_health, max_health, techniques)
        consumable_label = consumable_menu_label(consumable_used, usable)
        if consumable_used:
            consumable_status = "Consumable: already used this duel."
        elif usable:
            consumable_status = "Consumable: ready (one per duel)."
        else:
            consumable_status = "Consumable: none usable."

        show_player_status(
            player_health,
            max_health,
            stance,
            opening_ready,
            techniques,
            sharpened_edge,
            consumable_status,
        )

        action = ask_player_action(
            available_actions(techniques, consumable_label)
        )
        if action is None:
            console.print("[yellow]You lower your blade and leave the duel.[/yellow]")
            return {
                "outcome": "abandoned",
                "health": player_health,
                "techniques": techniques,
                "sharpened_edge": sharpened_edge,
                "items": items,
            }

        # --- Consumables: at most one per duel, never outside a duel ---
        if action == consumable_label:
            if consumable_used:
                console.print("[yellow]You have already used a consumable this duel.[/yellow]")
                continue
            if not usable:
                console.print("[dim]Nothing in your pack can be used right now.[/dim]")
                continue

            consumable_result = ask_consumable(
                items, player_health, max_health, techniques
            )
            if consumable_result is None:
                continue
            if consumable_result["used"]:
                consumable_used = True
                player_health = consumable_result["health"]
                techniques = consumable_result["techniques"]
                items = consumable_result["items"]
                console.print(f"[green]{consumable_result['message']}[/green]")
                console.print("[dim]Using an item does not pass the turn.[/dim]")
            else:
                console.print(f"[yellow]{consumable_result['message']}[/yellow]")
            continue

        # Technique actions use one charge. The menu hides empty techniques.
        technique_key = TECHNIQUE_ACTIONS.get(action)
        if technique_key and techniques.get(technique_key, 0) <= 0:
            console.print("[yellow]You have no charges of that technique left.[/yellow]")
            continue

        counter_bonus = 0
        if warrior_active:
            counter_bonus += WARRIOR_RESOLVE_BONUS
        if mask_active:
            counter_bonus += MASK_FOCUS_BONUS

        # The enemy adapts to a repeated or alternating Feint pattern.
        alternating_feint = (
            action == "Feint"
            and last_action == "Iaido Strike"
            and last_iaido_from_feint
        )
        feint_adapted = (
            action == "Feint"
            and (alternating_feint or feint_openings >= safe_feint_limit)
        )
        # Reed Sandals protect the first Feint that would have been read.
        reed_blocked = False
        if feint_adapted and reed_sandals_active and not reed_sandals_used:
            feint_adapted = False
            reed_sandals_used = True
            reed_blocked = True

        result = resolve_turn(
            action,
            intent,
            stance,
            opening_ready,
            gedan_guard,
            feint_streak,
            counter_bonus,
            JADE_REDUCTION if jade_active else 0,
            iaido_streak,
            feint_adapted,
            katana_bonus,
            tachi_bonus,
            player_state.get("equipped_weapon"),
        )
        if reed_blocked:
            result["messages"].append((
                "The Reed Sandals hide your first feint; he cannot read it.",
                "cyan",
            ))

        # Scheduled specials hit harder only when the read was wrong.
        special = enemy_turn.get("special")
        if (
            special
            and intent == special.get("attack")
            and result["player_damage"] > 0
        ):
            result["player_damage"] += special.get("bonus", 0)
            result["messages"].append((
                f"{special.get('name', 'The special attack')} lands with full "
                f"weight: +{special.get('bonus', 0)} damage.",
                "red",
            ))

        if technique_key:
            techniques[technique_key] -= 1

        # Sharpened Edge is spent only when a player attack actually lands.
        if sharpened_edge > 0 and result["enemy_damage"] > 0:
            result["enemy_damage"] += SHARPENED_EDGE_BONUS
            sharpened_edge -= 1
            result["messages"].append((
                f"Sharpened Edge adds {SHARPENED_EDGE_BONUS} damage.",
                "cyan",
            ))

        # A charm or relic counter bonus is spent once it is used.
        if result["counter_success"] and counter_bonus > 0:
            warrior_active = False
            mask_active = False
        if jade_active and result["player_damage"] > 0:
            jade_active = False

        # A parried enemy Feint empowers his next committed cut, but
        # only if that cut actually lands. A clean defence clears it.
        followup_bonus = FEINT_FOLLOWUP_BONUS + feint_bonus_extra
        if enemy_advantage and intent != "feint":
            if result["player_damage"] > 0 and stance != "Kagero":
                if bell_charm_active:
                    bell_charm_active = False
                    result["messages"].append((
                        "The Bell Charm silences the feint follow-up: no bonus damage.",
                        "cyan",
                    ))
                elif followup_bonus > 0:
                    result["player_damage"] += followup_bonus
                    result["messages"].append((
                        f"His feint set up this cut: +{followup_bonus} damage.",
                        "red",
                    ))
            elif result["player_damage"] > 0:
                result["messages"].append((
                    "Kagerō breaks the line of his feint. The follow-up gains no weight.",
                    "cyan",
                ))
            enemy_advantage = False
        if result["baited"]:
            enemy_advantage = True

        player_health = max(0, player_health - result["player_damage"])
        enemy_health = max(0, enemy_health - result["enemy_damage"])

        # Any action other than Feint breaks the predictable rhythm.
        if action == "Feint":
            feint_streak += 1
        else:
            feint_streak = 0

        # Consecutive Iaido draws are read by the enemy.
        if action == "Iaido Strike":
            iaido_streak += 1
        else:
            iaido_streak = 0

        # Track Feint patterns. Iaido immediately after a successful
        # Feint marks an alternating rhythm the enemy can learn.
        if action == "Feint":
            last_feint_succeeded = result["opening_granted"]
            if last_feint_succeeded:
                feint_openings += 1
            elif result["feint_failed"]:
                # Once he reads the pattern, this duel's safe openings are gone.
                feint_openings = max(feint_openings, safe_feint_limit)
            last_iaido_from_feint = False
        elif action == "Iaido Strike":
            last_iaido_from_feint = (
                last_action == "Feint" and last_feint_succeeded
            )
            last_feint_succeeded = False
        else:
            last_feint_succeeded = False
            last_iaido_from_feint = False
        last_action = action

        # Chudan's recovery is once per duel.
        player_health, chudan_heal_used, healed = chudan_heal(
            player_health, chudan_heal_used, result["parry_success"], stance, max_health
        )
        if healed:
            result["messages"].append(("Chudan closes a small wound (+1 HP).", "green"))

        if stance == "Gedan" and result["defensive_failure"]:
            gedan_guard = False
        if result["opening_granted"]:
            opening_ready = True
        elif result["opening_used"]:
            opening_ready = False

        history.append((turn, intent))

        animator.combat_beat(console, action, result, intent=intent)
        console.print(f"[bold white]Turn {turn} — {action}[/bold white]")
        for text, color in result["messages"]:
            console.print("  ", end="")
            animator.type_line(console, text, color, rate=0.6)

        turn += 1

    if enemy_health <= 0 and player_health > 0:
        outcome = "victory"
    else:
        outcome = "defeat"
    return {
        "outcome": outcome,
        "health": player_health,
        "techniques": techniques,
        "sharpened_edge": sharpened_edge,
        "items": items,
    }
