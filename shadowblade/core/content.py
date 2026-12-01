"""Static content for Shadow Blade.

This file contains data only: stage tables, region details, enemy
profiles, techniques, items and reward pools. Combat rules live in
combat.py, run state in run_state.py, and menus in main.py.

Stages 1-10 stay defined here so the Ashen Province milestone remains
unchanged. Stages 11-20 (Mistveil Lowlands) live in late_content.py and
are merged into the shared tables below.
"""

from shadowblade.core.late_content import (
    MISTVEIL_FIGHTER_TYPES,
    MISTVEIL_ITEMS,
    MISTVEIL_MINIBOSSES,
    MISTVEIL_MINIBOSS_ORDER,
    MISTVEIL_RELIC_ORDER,
    MISTVEIL_REGION,
    MISTVEIL_REWARD_POOL,
    MISTVEIL_STAGES,
    MISTVEIL_TECHNIQUES,
)

# The first region keeps its original constant for compatibility.
REGION_NAME = "Ashen Province"

# Region metadata drives banners, mini-boss stages and boss rewards.
ASHEN_REGION = {
    "key": "ashen",
    "name": "Ashen Province",
    "start": 1,
    "end": 10,
    "miniboss_stage": 5,
    "boss_stage": 10,
    "boss_reward": "ash_gate_katana",
    "complete_title": "ASHEN PROVINCE COMPLETE",
    "tagline": "Ash roads and broken gates.",
}

REGIONS = [ASHEN_REGION, MISTVEIL_REGION]
TOTAL_STAGES = REGIONS[-1]["end"]

DEVELOPER_CODE = "pookie"


def region_for_stage(stage):
    """Return the region that contains one stage number."""
    for region in REGIONS:
        if region["start"] <= stage <= region["end"]:
            return region
    # Fall back to the final region for out-of-range values.
    return REGIONS[-1]

# Reusable fighter classifications. Enemies share these categories while
# keeping their own attack weights, tells and personalities. The
# introduction screen shows these descriptions before the duel.
FIGHTER_TYPES = {
    "aggressor": {
        "name": "Aggressor",
        "style": "Relentless forward pressure",
        "tendencies": (
            "Favours high cuts and quick follow-ups, will commit to a "
            "Heavy Charge, and occasionally feints before his real cut."
        ),
        "description": (
            "He advances on the front foot, trying to overwhelm you "
            "before you can settle into a rhythm."
        ),
    },
    "balanced": {
        "name": "Balanced Duelist",
        "style": "Measured, adaptable swordwork",
        "tendencies": (
            "Mixes high and low cuts with the occasional Heavy Charge or "
            "feint, adjusting to whatever you show him."
        ),
        "description": (
            "A complete swordsman with no obvious weakness. He answers "
            "your habits rather than forcing one line."
        ),
    },
    "distance": {
        "name": "Distance Controller",
        "style": "Rhythm and spacing",
        "tendencies": (
            "Favours low sweeps and long measuring strikes, saves Heavy "
            "Charges, and uses feints to break your rhythm."
        ),
        "description": (
            "He fights at the range he chooses, trying to make you reach "
            "too far and pay for it."
        ),
    },
    "trickster": {
        "name": "Trickster",
        "style": "Deception and broken rhythm",
        "tendencies": (
            "Leans on deceptive tells and frequent feints, changing his "
            "follow-up to bait a predictable parry."
        ),
        "description": (
            "He wants you to trust the first thing you see. The second "
            "movement is the real cut."
        ),
    },
    "counterfighter": {
        "name": "Counterfighter",
        "style": "Defence into punishment",
        "tendencies": (
            "Waits out your aggression, uses strategic feints, then "
            "answers a predictable reaction with a measured or heavy cut."
        ),
        "description": (
            "He gives ground to invite a wrong read, then makes you pay "
            "for the opening you thought you saw."
        ),
    },
    "ash_gate": {
        "name": "Ash Gate Sovereign",
        "style": "Complete, shifting mastery",
        "tendencies": (
            "Blends every line, changes rhythm without warning, and uses "
            "distinctive feints to punish any read held for too long."
        ),
        "description": (
            "The last guardian of the province. He has already seen "
            "every answer you know, and he is not impressed by it."
        ),
    },
}

# Mistveil adds its own fighter identities without changing the originals.
FIGHTER_TYPES.update(MISTVEIL_FIGHTER_TYPES)

# Each stage entry is a regular enemy unless kind says otherwise.
# weights control the enemy's attack preference (high / low / heavy / feint).
# weights_cycle rotates between weight sets over the fight for varied,
# still-learnable patterns. tell_schedule controls clue difficulty.
STAGES = [
    {
        "stage": 1,
        "name": "Ashen Ronin",
        "hp": 16,
        "kind": "regular",
        "fighter": "aggressor",
        "weights": {"high": 5, "low": 3, "heavy": 2, "feint": 1},
        "tell_schedule": ["reliable", "reliable", "ambiguous", "reliable"],
        "intel": "Scouts say he opens every duel with pressure. Do not give him the first tempo.",
    },
    {
        "stage": 2,
        "name": "Wandering Swordsman",
        "hp": 16,
        "kind": "regular",
        "fighter": "balanced",
        "weights": {"high": 4, "low": 4, "heavy": 2, "feint": 1},
        "tell_schedule": ["reliable", "ambiguous", "reliable", "deceptive"],
        "intel": "He has no favourite cut. Watch his feet, not his reputation.",
    },
    {
        "stage": 3,
        "name": "Ashen Spearman",
        "hp": 18,
        "kind": "regular",
        "fighter": "distance",
        "weights": {"high": 2, "low": 6, "heavy": 2, "feint": 1},
        "tell_schedule": ["reliable", "ambiguous", "reliable", "ambiguous"],
        "intel": "His reach punishes impatience. Let him come to you.",
    },
    {
        "stage": 4,
        "name": "Bandit Duelist",
        "hp": 17,
        "kind": "regular",
        "fighter": "trickster",
        "weights": {"high": 4, "low": 3, "heavy": 3, "feint": 2},
        "weights_cycle": [
            {"high": 5, "low": 2, "heavy": 3, "feint": 2},
            {"high": 2, "low": 5, "heavy": 3, "feint": 3},
        ],
        "tell_schedule": ["ambiguous", "deceptive", "ambiguous", "reliable"],
        "intel": "He sells you a false line before every real one. Trust the second movement.",
    },
    {
        "stage": 5,
        "name": "Wandering Swordsman",
        "hp": 17,
        "kind": "regular",
        "fighter": "balanced",
        "weights": {"high": 4, "low": 4, "heavy": 2, "feint": 1},
        "weights_cycle": [
            {"high": 5, "low": 3, "heavy": 2, "feint": 1},
            {"high": 3, "low": 5, "heavy": 2, "feint": 2},
        ],
        "tell_schedule": ["reliable", "ambiguous", "deceptive", "reliable"],
        "intel": "A patient veteran of the road. He will test both guards before committing.",
    },
    {
        "stage": 6,
        "name": "Corrupted Samurai",
        "hp": 20,
        "kind": "regular",
        "fighter": "counterfighter",
        "weights": {"high": 3, "low": 3, "heavy": 4, "feint": 2},
        "weights_cycle": [
            {"high": 3, "low": 3, "heavy": 4, "feint": 2},
            {"high": 4, "low": 2, "heavy": 3, "feint": 2},
        ],
        "tell_schedule": ["reliable", "deceptive", "ambiguous", "deceptive"],
        "intel": "He waits for a wrong read and answers it hard. Keep your guard honest.",
    },
    {
        "stage": 7,
        "name": "Ashen Spearman Elite",
        "hp": 20,
        "kind": "regular",
        "fighter": "distance",
        "weights": {"high": 3, "low": 5, "heavy": 2, "feint": 1},
        "weights_cycle": [
            {"high": 2, "low": 6, "heavy": 2, "feint": 1},
            {"high": 4, "low": 4, "heavy": 2, "feint": 2},
            {"high": 4, "low": 3, "heavy": 3, "feint": 2},
        ],
        "tell_schedule": ["reliable", "ambiguous", "deceptive", "reliable"],
        "intel": "An elite spearman shifts range mid-fight. What worked last turn may not work now.",
    },
    {
        "stage": 8,
        "name": "Wandering Swordsman Elite",
        "hp": 21,
        "kind": "regular",
        "fighter": "balanced",
        "weights": {"high": 4, "low": 4, "heavy": 2, "feint": 1},
        "weights_cycle": [
            {"high": 5, "low": 4, "heavy": 1, "feint": 2},
            {"high": 2, "low": 5, "heavy": 3, "feint": 1},
            {"high": 2, "low": 3, "heavy": 4, "feint": 2},
        ],
        "tell_schedule": ["ambiguous", "deceptive", "reliable", "deceptive"],
        "intel": "His combinations are longer than they look. Do not relax after the first cut.",
    },
    {
        "stage": 9,
        "name": "Ronin Veteran",
        "hp": 22,
        "kind": "regular",
        "fighter": "aggressor",
        "weights": {"high": 4, "low": 3, "heavy": 3, "feint": 1},
        "weights_cycle": [
            {"high": 6, "low": 2, "heavy": 2, "feint": 1},
            {"high": 3, "low": 4, "heavy": 3, "feint": 2},
            {"high": 5, "low": 3, "heavy": 2, "feint": 2},
        ],
        "tell_schedule": ["reliable", "deceptive", "ambiguous", "deceptive"],
        "intel": "He has survived a hundred duels by pressing first. Expect the High line.",
    },
    {
        "stage": 10,
        "name": "Ronin of the Ash Gate",
        "hp": 26,
        "kind": "boss",
        "fighter": "ash_gate",
        "weights": {"high": 4, "low": 3, "heavy": 3, "feint": 2},
        "weights_cycle": [
            {"high": 5, "low": 2, "heavy": 3, "feint": 2},
            {"high": 2, "low": 5, "heavy": 3, "feint": 3},
            {"high": 3, "low": 3, "heavy": 4, "feint": 2},
        ],
        "tell_schedule": ["ambiguous", "deceptive", "reliable", "deceptive", "ambiguous"],
        "intel": "No reliable pattern holds for long. Read each tell as if it is your last.",
    },
]

# Stages 11-20 are appended after the untouched Ashen Province table.
STAGES.extend(MISTVEIL_STAGES)

MINIBOSSES = {
    "brute": {
        "name": "The Ashen Brute",
        "hp": 24,
        "kind": "miniboss",
        "fighter": "aggressor",
        "weights": {"high": 3, "low": 1, "heavy": 6, "feint": 1},
        "tell_schedule": ["reliable", "reliable", "ambiguous", "reliable"],
        "technique": "iron_reversal",
        "power_item": "ashen_heart",
        "blurb": "Slow and powerful. Favours Heavy Charges.",
        "intel": "He telegraphs the Heavy Charge honestly. The danger is ignoring it twice.",
    },
    "fang": {
        "name": "The Silent Fang",
        "hp": 20,
        "kind": "miniboss",
        "fighter": "trickster",
        "weights": {"high": 5, "low": 4, "heavy": 1, "feint": 3},
        "weights_cycle": [
            {"high": 6, "low": 3, "heavy": 1, "feint": 3},
            {"high": 3, "low": 6, "heavy": 1, "feint": 2},
        ],
        "tell_schedule": ["ambiguous", "deceptive", "reliable", "deceptive"],
        "technique": "phantom_step",
        "power_item": "mask_focus",
        "blurb": "Fast and deceptive. Hides his line behind quiet tells.",
        "intel": "His tells are quiet and half-finished. Let the second detail decide your parry.",
    },
}
MINIBOSS_ORDER = ["brute", "fang"]

# Mini-bosses are looked up in one table, but each region rolls only its
# own pool. The Ashen Province pool therefore never changes.
MINIBOSSES.update(MISTVEIL_MINIBOSSES)
MINIBOSS_REGION = {
    "brute": "ashen",
    "fang": "ashen",
    "heron": "mistveil",
    "widow": "mistveil",
}
REGION_MINIBOSSES = {
    "ashen": list(MINIBOSS_ORDER),
    "mistveil": list(MISTVEIL_MINIBOSS_ORDER),
}

TECHNIQUES = {
    "iron_reversal": {
        "name": "Iron Reversal",
        "action": "Iron Reversal",
        "max_charges": 2,
        "description": (
            "2 charges per run. Counters high and low attacks for 10 damage "
            "with no retaliation. A heavy charge breaks it."
        ),
    },
    "phantom_step": {
        "name": "Phantom Step",
        "action": "Phantom Step",
        "max_charges": 2,
        "description": (
            "2 charges per run. Evades any attack and opens a safe Iaido "
            "(+6 damage)."
        ),
    },
}

TECHNIQUES.update(MISTVEIL_TECHNIQUES)

ITEMS = {
    "healing_elixir": {
        "name": "Healing Elixir",
        "kind": "consumable",
        "max_stack": 3,
        "description": "Restores 5 HP (cannot exceed maximum health).",
    },
    "spirit_elixir": {
        "name": "Spirit Elixir",
        "kind": "consumable",
        "max_stack": 3,
        "description": "Restores 1 charge to an unlocked technique (maximum 2).",
    },
    "jade_protection": {
        "name": "Jade Protection",
        "kind": "charm",
        "max_stack": 1,
        "description": "Each duel, the first hit you take is reduced by 2.",
    },
    "warrior_resolve": {
        "name": "Warrior's Resolve",
        "kind": "charm",
        "max_stack": 1,
        "description": "Each duel, your first successful counter deals +2 damage.",
    },
    "ashen_heart": {
        "name": "Ashen Heart",
        "kind": "relic",
        "max_stack": 1,
        "description": "Restores 2 HP after every victory.",
    },
    "mask_focus": {
        "name": "Mask of Focus",
        "kind": "relic",
        "max_stack": 1,
        "description": "Each duel, your first successful counter deals +3 damage.",
    },
    "ash_gate_katana": {
        "name": "Ash Gate Katana",
        "kind": "blade",
        "max_stack": 1,
        "description": (
            "Legendary blade. Your dependable Dash Slash deals +2 damage."
        ),
    },
    "dual_blades": {
        "name": "Dual Blades",
        "kind": "blade",
        "max_stack": 1,
        "description": (
            "Twin short blades. Very fast, short reach, built for counters "
            "and follow-ups."
        ),
    },
    "nodachi": {
        "name": "Nodachi",
        "kind": "blade",
        "max_stack": 1,
        "description": (
            "A massive field blade. Slow, very long reach, heavy commitment."
        ),
    },
    "kusarigama": {
        "name": "Kusarigama",
        "kind": "blade",
        "max_stack": 1,
        "description": (
            "Chain-sickle. Low sweeps, entanglement, deceptive feints and "
            "variable reach."
        ),
    },
}

ITEMS.update(MISTVEIL_ITEMS)

# Small one-off combat bonuses. These are not inventory items.
BONUSES = {
    "sharpened_edge": {
        "name": "Sharpened Edge",
        "kind": "bonus",
        "max_stack": 3,
        "description": (
            "Banks +2 damage for your next successful attack (maximum 3 banks). "
            "At maximum banks, restores 1 HP instead."
        ),
    },
    "iron_will": {
        "name": "Iron Will",
        "kind": "bonus",
        "description": (
            "Restores 2 HP immediately (maximum health applies). "
            "At full health, banks a Sharpened Edge use instead."
        ),
    },
    "focused_mind": {
        "name": "Focused Mind",
        "kind": "bonus",
        "description": (
            "Restores 1 technique charge (maximum 2). "
            "At full charges, banks a Sharpened Edge use instead."
        ),
    },
}

BONUS_ORDER = ["sharpened_edge", "iron_will", "focused_mind"]

# Relic rewards reserved for mini-bosses when possible.
MINIBOSS_RELIC_ORDER = ["ashen_heart", "mask_focus"]

# Rewards offered after regular enemies. Consumables can appear again
# until their stack cap; charms and relics appear only once.
REGULAR_REWARD_POOL = [
    "healing_elixir",
    "spirit_elixir",
    "jade_protection",
    "warrior_resolve",
    "ashen_heart",
    "mask_focus",
]

# Region-specific reward and relic pools. The Ashen pool above is kept
# exactly as it was, so Stages 1-10 offer the same rewards.
REWARD_POOLS = {
    "ashen": REGULAR_REWARD_POOL,
    "mistveil": MISTVEIL_REWARD_POOL,
}
MINIBOSS_RELIC_ORDERS = {
    "ashen": MINIBOSS_RELIC_ORDER,
    "mistveil": MISTVEIL_RELIC_ORDER,
}
REGION_BOSS_REWARDS = {
    region["key"]: region["boss_reward"] for region in REGIONS
}

ITEM_ORDER = [
    "healing_elixir",
    "spirit_elixir",
    "mist_tonic",
    "jade_protection",
    "warrior_resolve",
    "ashen_heart",
    "mask_focus",
    "reed_sandals",
    "bell_charm",
    "ash_gate_katana",
    "tidebound_tachi",
    "dual_blades",
    "nodachi",
    "kusarigama",
]

# Weapons that can be claimed as a normal victory reward. Boss blades
# (Ash Gate Katana, Tidebound Tachi) keep their scripted rewards.
WEAPON_REWARD_POOL = ["dual_blades", "nodachi", "kusarigama"]
