"""Data-driven weapon definitions, stance compatibility matrix, and synergies.

Kept completely independent of terminal UI (Rich/Questionary) so combat rules
and compatibility checks can be tested headlessly and reused in any frontend.
"""

WEAPONS = {
    "kage": {
        "family": "sword",
        "name": "KAGE — The Shadow Blade",
        "description": "Your balanced ancestral katana. Adapts cleanly to every stance.",
        "speed": "Balanced",
        "range": "Medium",
    },
    "ash_gate_katana": {
        "family": "sword",
        "name": "Ash Gate Katana",
        "description": "Forged at the Ash Gate. Dash Slash deals +2 damage.",
        "speed": "Fast",
        "range": "Medium",
    },
    "tidebound_tachi": {
        "family": "sword",
        "name": "Tidebound Tachi",
        "description": "Curved Mistveil blade. Iaido from an opening deals +2 damage.",
        "speed": "Medium",
        "range": "Long",
    },
    "dual_blades": {
        "family": "dual",
        "name": "Dual Blades",
        "description": "Twin short blades built for rapid counters and relentless follow-ups.",
        "speed": "Very Fast",
        "range": "Short",
    },
    "nodachi": {
        "family": "greatblade",
        "name": "Nodachi",
        "description": "A massive field blade with crushing reach and high commitment.",
        "speed": "Slow",
        "range": "Very Long",
    },
    "kusarigama": {
        "family": "chain",
        "name": "Kusarigama",
        "description": "Chain-sickle for low sweeps, entanglement, and deceptive feints.",
        "speed": "Fast",
        "range": "Variable",
    },
    "fists": {
        "family": "fist",
        "name": "Bare Hands",
        "description": "Conditioned fists, palms, elbows and knees. Never disarmed.",
        "speed": "Very Fast",
        "range": "Short",
    },
    "dao": {
        "family": "saber",
        "name": "Broad Dao Saber",
        "description": "A single-edged saber built for heavy, sweeping chops.",
        "speed": "Medium",
        "range": "Medium",
    },
    "spear": {
        "family": "spear",
        "name": "War Spear",
        "description": "The king of weapons. Reach first, everything else second.",
        "speed": "Medium",
        "range": "Long",
    },
    "staff": {
        "family": "staff",
        "name": "Iron-Capped Staff",
        "description": "Six feet of hardwood. Both ends hit.",
        "speed": "Fast",
        "range": "Long",
    },
}

WEAPON_ORDER = [
    "kage",
    "ash_gate_katana",
    "tidebound_tachi",
    "dual_blades",
    "nodachi",
    "kusarigama",
    "fists",
    "dao",
    "spear",
    "staff",
]

# Central weapon-stance compatibility matrix.
# Incompatible combinations can still be equipped, but receive NO synergy bonus.
# Style weapons (fists, dao, spear, staff) have no stance movesets: the
# martial arts style itself (styles.py) carries their flavour and bonuses.
WEAPON_STANCE_COMPATIBILITY = {
    "fists": set(),
    "dao": set(),
    "spear": set(),
    "staff": set(),
    "kage": {
        "Chudan", "Jodan", "Gedan", "Hasso",
        "Gogan", "Kagero", "Mizukage", "Kagebushi",
    },
    "ash_gate_katana": {"Chudan", "Jodan", "Hasso", "Gogan"},
    "tidebound_tachi": {"Chudan", "Hasso", "Mizukage", "Kagero"},
    "dual_blades": {"Hasso", "Kagero", "Mizukage", "Kagebushi"},
    "nodachi": {"Jodan", "Gogan", "Hasso"},
    "kusarigama": {"Gedan", "Kagero", "Mizukage", "Kagebushi"},
}

# Unique combat identities for compatible (weapon, stance) pairs.
WEAPON_STANCE_SYNERGIES = {
    ("kage", "Chudan"): {
        "name": "Balanced Shadow",
        "description": "Reliable, disciplined swordplay with steady counter timing.",
        "parry_counter_bonus": 0,
        "dash_bonus": 0,
        "iaido_opening_bonus": 0,
        "feint_followup_bonus": 0,
        "twin_strike": False,
        "heavy_cleave": False,
        "chain_entangle": False,
    },
    ("jodan_nodachi_key", "Jodan"): {},  # placeholder removed below
}
# Cleanly populate all key synergies without placeholders.
WEAPON_STANCE_SYNERGIES = {
    ("kage", "Chudan"): {
        "name": "Balanced Shadow",
        "description": "Reliable, disciplined swordplay with steady counter timing.",
    },
    ("nodachi", "Jodan"): {
        "name": "Heaven-Splitting Cleave",
        "description": "Long-reach Iaido from an opening deals +3; Dash Slash deals +1.",
        "iaido_opening_bonus": 3,
        "dash_bonus": 1,
        "heavy_cleave": True,
    },
    ("nodachi", "Gogan"): {
        "name": "Mountain Breaker",
        "description": "Parry counters regain +2 impact and opening Iaido deals +2.",
        "parry_counter_bonus": 2,
        "iaido_opening_bonus": 2,
        "heavy_cleave": True,
    },
    ("nodachi", "Hasso"): {
        "name": "Sweeping Horizon",
        "description": "Long-range parry counters deal +2; Dash Slash deals +1.",
        "parry_counter_bonus": 2,
        "dash_bonus": 1,
    },
    ("dual_blades", "Hasso"): {
        "name": "Twin-Fang Counter",
        "description": "Rapid twin-strike adds +2 to Dash Slash and +1 to parry counters.",
        "parry_counter_bonus": 1,
        "dash_bonus": 2,
        "twin_strike": True,
    },
    ("dual_blades", "Kagero"): {
        "name": "Flicker Flurry",
        "description": "Fast feint follow-ups deal +2; Dash Slash deals +1.",
        "feint_followup_bonus": 2,
        "dash_bonus": 1,
        "twin_strike": True,
    },
    ("dual_blades", "Mizukage"): {
        "name": "Flowing Twin-Cut",
        "description": "Offsets Mizukage's Dash penalty (+1 Dash) and adds +1 parry counter.",
        "parry_counter_bonus": 1,
        "dash_bonus": 1,
        "twin_strike": True,
    },
    ("dual_blades", "Kagebushi"): {
        "name": "Phantom Flurry",
        "description": "Feint follow-ups deal +2 and Dash Slash deals +1.",
        "feint_followup_bonus": 2,
        "dash_bonus": 1,
        "twin_strike": True,
    },
    ("kusarigama", "Gedan"): {
        "name": "Chain Entangle",
        "description": "Low control adds +2 to Feint follow-ups and +1 to parry counters.",
        "feint_followup_bonus": 2,
        "parry_counter_bonus": 1,
        "chain_entangle": True,
    },
    ("kusarigama", "Kagero"): {
        "name": "Shadow Snare",
        "description": "Deceptive chain feints add +2 to Feint follow-ups.",
        "feint_followup_bonus": 2,
        "chain_entangle": True,
    },
    ("kusarigama", "Mizukage"): {
        "name": "Tidal Chain",
        "description": "Flowing chain counters deal +1 and Feint follow-ups deal +1.",
        "parry_counter_bonus": 1,
        "feint_followup_bonus": 1,
        "chain_entangle": True,
    },
    ("kusarigama", "Kagebushi"): {
        "name": "Phantom Snare",
        "description": "Misdirection adds +2 to Feint follow-ups and +1 to Dash Slash.",
        "feint_followup_bonus": 2,
        "dash_bonus": 1,
        "chain_entangle": True,
    },
    ("ash_gate_katana", "Jodan"): {
        "name": "Ash-Gate Rend",
        "description": "Aggressive katana line adds +1 to Dash Slash and +1 to opening Iaido.",
        "dash_bonus": 1,
        "iaido_opening_bonus": 1,
    },
    ("ash_gate_katana", "Hasso"): {
        "name": "Ashen Counter-Line",
        "description": "Parry counters deal +1 and Dash Slash deals +1.",
        "parry_counter_bonus": 1,
        "dash_bonus": 1,
    },
    ("tidebound_tachi", "Mizukage"): {
        "name": "Tidal Draw",
        "description": "Flowing tachi draw adds +2 to opening Iaido and +1 to parry counters.",
        "iaido_opening_bonus": 2,
        "parry_counter_bonus": 1,
    },
    ("tidebound_tachi", "Kagero"): {
        "name": "Mist-Flicker Draw",
        "description": "Hidden tachi draw adds +2 to opening Iaido.",
        "iaido_opening_bonus": 2,
    },
}


def weapon_family(weapon_key):
    return WEAPONS.get(weapon_key, {}).get("family", "sword")


def is_compatible(weapon_key, stance_key):
    """Return True if weapon_key is compatible with stance_key."""
    if not weapon_key or not stance_key:
        return False
    return stance_key in WEAPON_STANCE_COMPATIBILITY.get(weapon_key, set())


def compatibility_indicator(weapon_key, stance_key):
    """Return the visual dot indicator (green = compatible, red = incompatible)."""
    return "🟢" if is_compatible(weapon_key, stance_key) else "🔴"


def compatibility_label(weapon_key, stance_key):
    """Return the text compatibility label."""
    return "Compatible" if is_compatible(weapon_key, stance_key) else "Not Compatible"


def format_weapon_compatibility(weapon_key, weapon_name, stance_key):
    """Format a weapon name with its compatibility dot and text label."""
    dot = compatibility_indicator(weapon_key, stance_key)
    label = compatibility_label(weapon_key, stance_key)
    return f"{dot} {weapon_name} ({label})"


def get_synergy(weapon_key, stance_key):
    """Return the synergy dict for a compatible pair, or None if incompatible."""
    if not is_compatible(weapon_key, stance_key):
        return None
    return WEAPONS and WEAPON_STANCE_SYNERGIES.get(
        (weapon_key, stance_key),
        {
            "name": "Harmonized Form",
            "description": "Weapon and stance move in sync (+1 parry counter).",
            "parry_counter_bonus": 1,
        },
    )
