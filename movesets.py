"""Weapon + stance movesets for Shadow Blade.

This module is pure data and small helper functions. It has no Rich,
Questionary or terminal imports, so combat rules can be tested headlessly
and the same data can later drive a 2D engine such as Godot.

Each compatible weapon/stance pair owns a distinct fighting style:
basic attack pattern, speed, range, combo chain, special attack,
follow-up, recovery, defensive character and technique affinity.

Mechanical traits used by combat.resolve_turn():
    deflect             damage removed from a wrong parry
    dash_evades_heavy   Dash Slash slips a Heavy Charge completely
    extra_safe_feint    extra safe Feint openings per duel
    draw_guard          damage removed from an unopened Iaido draw
    follow_up_damage    extra strike after a successful parry
    technique_bonus     extra damage for named techniques

Presentation keys are identifiers only. They are deliberately not drawn
here; a future pixel-art frontend can map them to animation clips, hit
effects and sword trails.
"""

DEFAULT_TRAITS = {
    "deflect": 0,
    "dash_evades_heavy": False,
    "extra_safe_feint": 0,
    "draw_guard": 0,
    "follow_up_damage": 0,
    "technique_bonus": {},
}


def _traits(**traits):
    """Return a trait dictionary with defaults filled in."""
    merged = dict(DEFAULT_TRAITS)
    merged["technique_bonus"] = {}
    merged.update(traits)
    return merged


def _form(
    name,
    basic,
    combo,
    special,
    follow_up,
    recovery,
    defense,
    technique,
    traits=None,
):
    """Build one moveset from its readable style description."""
    basic_name, speed, reach, pattern = basic
    return {
        "name": name,
        "basic": {
            "name": basic_name,
            "speed": speed,
            "range": reach,
            "pattern": pattern,
        },
        "combo": list(combo),
        "special": special,
        "follow_up": follow_up,
        "recovery": recovery,
        "defense": defense,
        "technique": technique,
        "traits": traits if traits is not None else _traits(),
    }


# Every compatible weapon/stance pair. Keep this table complete: the
# regression tests fail if a green-dot combination has no moveset.
MOVESETS = {
    ("kage", "Chudan"): _form(
        "Balanced Shadow",
        ("Center-Line Cut", "Balanced", "Medium", "middle, middle, low"),
        ["Center-Line Cut", "Returning Cut", "Still-Point Thrust"],
        "Shadow Counter — a clean two-beat riposte after any parry.",
        "Pommel Check — a short hilt strike that keeps pressure.",
        "Steady Recovery — the shortest guard gap of the KAGE forms.",
        "Reliable Guard — small deflection on a wrong read.",
        "Techniques flow without extra risk.",
        traits=_traits(deflect=1, technique_bonus={"Iron Reversal": 1}),
    ),
    ("kage", "Jodan"): _form(
        "Falling Shadow",
        ("Overhead Fall", "Fast", "Medium", "high, high, low"),
        ["Overhead Fall", "Rising Shadow", "Severing Draw"],
        "Moon-Cleaving Cut — a committed vertical finisher.",
        "Descending Hilt — a sharp check after the blade passes.",
        "High Commitment — long recovery if the read is wrong.",
        "Open High Guard — no deflection; the cut must land first.",
        "Iaido already gains Jodan's damage; the draw is still exposed.",
        traits=_traits(follow_up_damage=1),
    ),
    ("kage", "Gedan"): _form(
        "Low Shadow",
        ("Grounding Cut", "Balanced", "Medium", "low, middle, low"),
        ["Grounding Cut", "Ankle Bite", "Rising Sweep"],
        "Earth-Bound Counter — turns a low attack into a rising cut.",
        "Low Hilt — a short check below the opponent's guard.",
        "Patient Recovery — slow but very safe.",
        "Low Guard — absorbs part of a wrong parry.",
        "Still Water reads the low line more cleanly.",
        traits=_traits(deflect=1, technique_bonus={"Still Water": 1}),
    ),
    ("kage", "Hasso"): _form(
        "Side Shadow",
        ("Sideward Kissaki", "Fast", "Medium", "middle, side, middle"),
        ["Sideward Kissaki", "Wheel Cut", "Returning Line"],
        "Half-Moon Counter — a circular counter from the side guard.",
        "Shoulder Check — a follow-up that opens the next line.",
        "Measured Recovery — balanced guard return.",
        "Angled Guard — reliable against side cuts.",
        "Iaido from an opening remains the strongest finish.",
        traits=_traits(follow_up_damage=1),
    ),
    ("kage", "Gogan"): _form(
        "Iron Shadow",
        ("Mountain Cut", "Slow", "Medium", "high, middle, low"),
        ["Mountain Cut", "Rooted Push", "Stone Draw"],
        "Iron Shadow Reversal — takes the weight and gives it back.",
        "Immovable Hilt — a heavy check after the parry.",
        "Rooted Recovery — slow, but hard to punish.",
        "Rooted Guard — strong deflection on a wrong read.",
        "Iron Reversal carries KAGE's balance into the counter.",
        traits=_traits(
            deflect=2,
            draw_guard=1,
            technique_bonus={"Iron Reversal": 2},
        ),
    ),
    ("kage", "Kagero"): _form(
        "Flicker Shadow",
        ("Flickering Cut", "Very Fast", "Medium", "middle, empty, middle"),
        ["Flickering Cut", "Vanishing Edge", "Shadow Draw"],
        "Now-You-See Cut — a broken-tempo cut that hides its line.",
        "Afterimage Hilt — a check from the blind side.",
        "Light Recovery — quick return to guard.",
        "Broken Guard — relies on movement, not deflection.",
        "One extra safe Feint opening each duel.",
        traits=_traits(extra_safe_feint=1),
    ),
    ("kage", "Mizukage"): _form(
        "Flowing Shadow",
        ("Flowing Cut", "Fast", "Medium", "middle, low, middle"),
        ["Flowing Cut", "Redirecting Cut", "Tidal Draw"],
        "Water-Form Counter — redirects the line of the attack.",
        "Current Hilt — a short follow-up that keeps the flow.",
        "Fluid Recovery — recovers while stepping offline.",
        "Flowing Guard — small deflection on a wrong read.",
        "Iaido pays for the flow with a slightly weaker opening cut.",
        traits=_traits(deflect=1),
    ),
    ("kage", "Kagebushi"): _form(
        "Phantom Shadow",
        ("Phantom Cut", "Fast", "Medium", "middle, empty, low"),
        ["Phantom Cut", "Empty Blade", "Ghost Draw"],
        "Deceiver's Counter — punishes a committed attack from an empty line.",
        "Phantom Hilt — a follow-up that appears from the feint line.",
        "Tricky Recovery — the guard returns late but the line is unclear.",
        "Deceptive Guard — no deflection; movement hides the read.",
        "One extra safe Feint opening each duel.",
        traits=_traits(extra_safe_feint=1, follow_up_damage=1),
    ),
    ("ash_gate_katana", "Chudan"): _form(
        "Ashen Center",
        ("Ash Line Cut", "Fast", "Medium", "middle, middle, high"),
        ["Ash Line Cut", "Cinder Return", "Gate Draw"],
        "Ash-Gate Counter — a sparking riposte after a parry.",
        "Ember Hilt — a hot check that keeps the initiative.",
        "Quick Recovery — fast return to center.",
        "Ashen Guard — small deflection on a wrong read.",
        "The katana's Dash Slash bonus stays intact.",
        traits=_traits(deflect=1),
    ),
    ("ash_gate_katana", "Jodan"): _form(
        "Ash-Gate Rend",
        ("Cinder Fall", "Fast", "Medium", "high, high, middle"),
        ["Cinder Fall", "Ash Rain", "Gate Splitter"],
        "Burning Sky Cut — an overhead finisher that rains sparks.",
        "Falling Ember — a heavy follow-up after the parry.",
        "Long Recovery — the overhead leaves the guard high.",
        "Open Guard — no deflection; commit to the cut.",
        "Iaido from an opening gains the stance bonus as normal.",
        traits=_traits(follow_up_damage=2),
    ),
    ("ash_gate_katana", "Hasso"): _form(
        "Ashen Counter-Line",
        ("Ash Side Cut", "Very Fast", "Medium", "side, middle, side"),
        ["Ash Side Cut", "Counter Ember", "Gate Wheel"],
        "Ashen Riposte — a fast counter that steps past the heavy line.",
        "Scorching Hilt — a quick check after the parry.",
        "Snap Recovery — fast enough to slip a Heavy Charge.",
        "Angled Guard — turns aside the committed line.",
        "Dash Slash can evade a Heavy Charge entirely.",
        traits=_traits(
            dash_evades_heavy=True,
            follow_up_damage=1,
            technique_bonus={"Iron Reversal": 1},
        ),
    ),
    ("ash_gate_katana", "Gogan"): _form(
        "Cinder Mountain",
        ("Cinder Mountain Cut", "Slow", "Medium", "high, low, middle"),
        ["Cinder Mountain Cut", "Iron Ash", "Gate Breaker"],
        "Ashen Mountain — a rooted reversal that answers the heaviest cut.",
        "Ash Hilt — a short, heavy follow-up.",
        "Rooted Recovery — slow but stable.",
        "Rooted Guard — strong deflection and a guarded draw.",
        "Iron Reversal gains the mountain's weight.",
        traits=_traits(
            deflect=2,
            draw_guard=1,
            technique_bonus={"Iron Reversal": 2},
        ),
    ),
    ("tidebound_tachi", "Chudan"): _form(
        "Tidal Center",
        ("Tidal Line", "Medium", "Long", "middle, middle, low"),
        ["Tidal Line", "Ebb Cut", "Draw of the Tide"],
        "Tidebound Counter — a long, clean riposte.",
        "Wave Hilt — a measured check after the parry.",
        "Even Recovery — the long blade returns under control.",
        "Long Guard — small deflection at extended reach.",
        "Iaido from an opening gains the tachi's draw bonus.",
        traits=_traits(deflect=1),
    ),
    ("tidebound_tachi", "Hasso"): _form(
        "Tide Counter",
        ("Wave-Edge Cut", "Medium", "Long", "side, middle, high"),
        ["Wave-Edge Cut", "Undertow", "Moon Draw"],
        "Tidal Riposte — a long counter that pulls the enemy off line.",
        "Salt Hilt — a follow-up from the side guard.",
        "Measured Recovery — safe, but not fast.",
        "Angled Long Guard — reliable at reach.",
        "Opening Iaido and Hasso's counter bonus both apply.",
        traits=_traits(follow_up_damage=1),
    ),
    ("tidebound_tachi", "Mizukage"): _form(
        "Tidal Draw",
        ("Flowing Draw", "Medium", "Long", "low, middle, high"),
        ["Flowing Draw", "Ebb Return", "Deep Current"],
        "Mist-Water Counter — redirects a cut into a long draw.",
        "Drift Hilt — a short follow-up from the flow.",
        "Fluid Recovery — recovers while drifting back.",
        "Flowing Guard — deflection and a guarded draw.",
        "Iaido from an opening gains the tachi's draw bonus.",
        traits=_traits(deflect=1, draw_guard=1),
    ),
    ("tidebound_tachi", "Kagero"): _form(
        "Mist-Flicker Draw",
        ("Mist Flicker", "Fast", "Long", "middle, empty, high"),
        ["Mist Flicker", "Vanishing Tide", "Hidden Draw"],
        "Fog-Cut — a hidden draw from the mist line.",
        "Mist Hilt — a check that vanishes after the strike.",
        "Light Recovery — quick enough to hide the return.",
        "Mist Guard — movement instead of deflection.",
        "One extra safe Feint opening each duel.",
        traits=_traits(extra_safe_feint=1),
    ),
    ("dual_blades", "Hasso"): _form(
        "Twin-Fang Counter",
        ("Twin Fang", "Very Fast", "Short", "side, side, middle"),
        ["Twin Fang", "Cross Riposte", "Fang Follow"],
        "Double Riposte — both blades answer the parry.",
        "Second Fang — a rapid follow-up strike.",
        "Snap Recovery — short enough to slip a Heavy Charge.",
        "Cross Guard — fast, angled defence.",
        "Dash Slash can evade a Heavy Charge entirely.",
        traits=_traits(dash_evades_heavy=True, follow_up_damage=2),
    ),
    ("dual_blades", "Kagero"): _form(
        "Flicker Flurry",
        ("Flicker Jab", "Very Fast", "Short", "middle, empty, side"),
        ["Flicker Jab", "Phantom Cross", "Blink Follow"],
        "Afterimage Flurry — a blur of cuts from the broken line.",
        "Blink Fang — a follow-up from outside the guard.",
        "Light Recovery — the fastest guard return.",
        "Flicker Guard — evades rather than blocks.",
        "One extra safe Feint opening each duel.",
        traits=_traits(
            extra_safe_feint=1,
            dash_evades_heavy=True,
            follow_up_damage=1,
        ),
    ),
    ("dual_blades", "Mizukage"): _form(
        "Flowing Twin-Cut",
        ("Twin Current", "Very Fast", "Short", "low, middle, side"),
        ["Twin Current", "Eddy Cross", "Flow Follow"],
        "Water-Fang Counter — one blade redirects, the other answers.",
        "Eddy Fang — a follow-up that circles the guard.",
        "Fluid Recovery — steps with the flow.",
        "Flowing Guard — small deflection without slowing the blades.",
        "Dash Slash can evade a Heavy Charge entirely.",
        traits=_traits(dash_evades_heavy=True, deflect=1),
    ),
    ("dual_blades", "Kagebushi"): _form(
        "Phantom Flurry",
        ("Ghost Jab", "Very Fast", "Short", "middle, empty, side"),
        ["Ghost Jab", "Empty Cross", "Phantom Follow"],
        "Deceiver's Flurry — punish the commitment, then vanish.",
        "Ghost Fang — a follow-up from the empty line.",
        "Tricky Recovery — late guard, unclear line.",
        "Deceptive Guard — movement hides the read.",
        "One extra safe Feint opening each duel.",
        traits=_traits(extra_safe_feint=1, follow_up_damage=2),
    ),
    ("nodachi", "Jodan"): _form(
        "Heaven-Splitting Cleave",
        ("Heaven Split", "Slow", "Very Long", "high, high, low"),
        ["Heaven Split", "Cloud Break", "Sky Draw"],
        "Horizon Cleave — a field-wide vertical finisher.",
        "Crushing Hilt — a heavy follow-up after the parry.",
        "Long Recovery — the longest guard gap in the game.",
        "Open Guard — no deflection; the reach is the defence.",
        "Iaido from an opening gains Jodan and Nodachi bonuses.",
        traits=_traits(follow_up_damage=2),
    ),
    ("nodachi", "Gogan"): _form(
        "Mountain Breaker",
        ("Mountain Fall", "Slow", "Very Long", "high, low, middle"),
        ["Mountain Fall", "Root Split", "Avalanche Draw"],
        "Mountain Breaker — a rooted reversal with crushing reach.",
        "Stone Hilt — a heavy check after the parry.",
        "Rooted Recovery — slow but nearly immovable.",
        "Rooted Guard — strong deflection.",
        "Iron Reversal gains the Nodachi's crushing weight.",
        traits=_traits(
            deflect=2,
            follow_up_damage=1,
            technique_bonus={"Iron Reversal": 2},
        ),
    ),
    ("nodachi", "Hasso"): _form(
        "Sweeping Horizon",
        ("Horizon Sweep", "Slow", "Very Long", "side, middle, side"),
        ["Horizon Sweep", "Wide Return", "Field Draw"],
        "Sweeping Counter — a wide riposte that owns the field.",
        "Long Hilt — a follow-up from the far guard.",
        "Measured Recovery — slow, but the reach keeps space.",
        "Angled Long Guard — reliable at distance.",
        "Parry counters already gain Hasso's bonus.",
        traits=_traits(follow_up_damage=1),
    ),
    ("kusarigama", "Gedan"): _form(
        "Chain Entangle",
        ("Low Chain Sweep", "Fast", "Variable", "low, low, middle"),
        ["Low Chain Sweep", "Ankle Snare", "Ground Pull"],
        "Entangling Counter — hooks the ankle and pulls the guard down.",
        "Chain Yank — a follow-up that drags the enemy off balance.",
        "Coiled Recovery — the chain returns while the sickle guards.",
        "Low Control Guard — small deflection and extra Feint control.",
        "Still Water reads the low line more cleanly.",
        traits=_traits(
            extra_safe_feint=1,
            deflect=1,
            technique_bonus={"Still Water": 1},
        ),
    ),
    ("kusarigama", "Kagero"): _form(
        "Shadow Snare",
        ("Flicker Chain", "Very Fast", "Variable", "middle, empty, low"),
        ["Flicker Chain", "Mist Snare", "Phantom Pull"],
        "Vanishing Snare — the chain disappears, then returns under the guard.",
        "Hook Follow — a fast follow-up from the blind side.",
        "Light Recovery — the chain covers the return.",
        "Flicker Guard — movement and reach instead of deflection.",
        "Two extra safe Feint openings each duel.",
        traits=_traits(extra_safe_feint=2),
    ),
    ("kusarigama", "Mizukage"): _form(
        "Tidal Chain",
        ("Flowing Chain", "Fast", "Variable", "low, middle, side"),
        ["Flowing Chain", "Undertow Snare", "Current Pull"],
        "Tidal Entangle — redirects the cut and drags it into the chain.",
        "Drift Hook — a follow-up that keeps the flow.",
        "Fluid Recovery — the chain drifts back to guard.",
        "Flowing Guard — small deflection with extra Feint control.",
        "Still Water and Mizukage's counter bonus both apply.",
        traits=_traits(deflect=1, extra_safe_feint=1),
    ),
    ("kusarigama", "Kagebushi"): _form(
        "Phantom Snare",
        ("Ghost Chain", "Very Fast", "Variable", "middle, empty, low"),
        ["Ghost Chain", "Empty Snare", "Deceiver Pull"],
        "Phantom Entangle — a trap hidden inside the feint line.",
        "Mirage Hook — a follow-up that seems to come from nowhere.",
        "Tricky Recovery — the chain hides the guard return.",
        "Deceptive Guard — movement and reach instead of deflection.",
        "One extra safe Feint opening each duel.",
        traits=_traits(extra_safe_feint=1, follow_up_damage=1),
    ),
}


def get_moveset(weapon_key, stance_key):
    """Return the moveset for a compatible pair, or None."""
    if not weapon_key or not stance_key:
        return None
    return MOVESETS.get((weapon_key, stance_key))


def moveset_traits(weapon_key, stance_key):
    """Mechanical traits for a pair. Incompatible pairs get no traits."""
    moveset = get_moveset(weapon_key, stance_key)
    if not moveset:
        return dict(DEFAULT_TRAITS)
    return dict(moveset["traits"])


def net_safe_feint_limit(base_limit, weapon_key, stance_key):
    """Safe Feint openings per duel for this style."""
    return max(0, base_limit + moveset_traits(weapon_key, stance_key)["extra_safe_feint"])


def technique_damage_bonus(weapon_key, stance_key, action_name):
    """Extra damage a style grants one technique, or 0."""
    traits = moveset_traits(weapon_key, stance_key)
    return traits["technique_bonus"].get(action_name, 0)


def presentation_keys(weapon_key, stance_key):
    """Animation/effect identifiers for a future pixel-art frontend.

    These keys are strings only; this module never draws anything.
    """
    slug = f"{weapon_key}_{stance_key.lower()}"
    return {
        "idle": f"{slug}/idle",
        "attack_1": f"{slug}/attack_1",
        "attack_2": f"{slug}/attack_2",
        "attack_3": f"{slug}/attack_3",
        "parry": f"{slug}/parry",
        "block": f"{slug}/block",
        "dodge": f"{slug}/dodge",
        "special": f"{slug}/special",
        "combo": f"{slug}/combo",
        "hit_effect": f"{slug}/hit_effect",
        "trail": f"{slug}/trail",
    }


def moveset_summary(weapon_key, stance_key):
    """Short text lines describing a style, for the terminal UI."""
    moveset = get_moveset(weapon_key, stance_key)
    if not moveset:
        return []
    basic = moveset["basic"]
    return [
        f"Style: {moveset['name']}",
        f"Basic: {basic['name']} ({basic['speed']}, {basic['range']} range)",
        f"Pattern: {basic['pattern']}",
        f"Combo: {' -> '.join(moveset['combo'])}",
        f"Special: {moveset['special']}",
        f"Follow-up: {moveset['follow_up']}",
    ]
