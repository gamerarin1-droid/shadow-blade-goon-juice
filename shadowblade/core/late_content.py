"""Static content for the Mistveil Lowlands (Stages 11-20).

Data only: region details, enemy profiles, mini-bosses, techniques, items
and reward pools. Nothing here contains combat rules or terminal code.
Stages 21-30 (the Obsidian Court) are not part of this milestone.
"""

MISTVEIL_REGION = {
    "key": "mistveil",
    "name": "Mistveil Lowlands",
    "start": 11,
    "end": 20,
    "miniboss_stage": 15,
    "boss_stage": 20,
    "boss_reward": "tidebound_tachi",
    "complete_title": "MISTVEIL LOWLANDS COMPLETE",
    "tagline": "Drowned shrine roads, reed beds and pale mist.",
}

# Fighter classifications unique to the lowlands. They describe a style,
# never a specific next attack, so clues stay fair.
MISTVEIL_FIGHTER_TYPES = {
    "mist_walker": {
        "name": "Mist Walker",
        "style": "Half-seen movement in the fog",
        "tendencies": (
            "Mixes high and low cuts behind soft tells, then slips a feint "
            "into the rhythm when you settle into a guess."
        ),
        "description": (
            "He fights from the edge of sight, making you commit before the "
            "mist shows you the real line."
        ),
    },
    "reed_stalker": {
        "name": "Reed Stalker",
        "style": "Sudden pressure from cover",
        "tendencies": (
            "Favours high cuts and short bursts of Heavy Charge, using the "
            "reeds to hide where the next step begins."
        ),
        "description": (
            "He waits inside the reeds and attacks the moment you look away. "
            "The first movement is rarely the last."
        ),
    },
    "lantern_keeper": {
        "name": "Lantern Keeper",
        "style": "Counter-punishment by lamplight",
        "tendencies": (
            "Waits behind a steady light, answers predictable parries, and "
            "leans on deceptive tells to draw the wrong guard."
        ),
        "description": (
            "The lantern never wavers, but his blade does. He punishes the "
            "reaction he has seen you use before."
        ),
    },
    "drowned_spear": {
        "name": "Drowned Spearman",
        "style": "Long reach and sinking lines",
        "tendencies": (
            "Controls distance with low sweeps, saves Heavy Charges for a "
            "caught guard, and feints to make you reach too far."
        ),
        "description": (
            "His weapon keeps you at arm's length, where his low line is "
            "waiting and yours is not."
        ),
    },
    "bell_duelist": {
        "name": "Bell Duelist",
        "style": "Broken rhythm and false openings",
        "tendencies": (
            "Uses frequent feints and uneven timing, changing his follow-up "
            "so a memorised parry becomes a mistake."
        ),
        "description": (
            "He fights to a rhythm only he can hear. When the bell stops, the "
            "cut is already moving."
        ),
    },
    "tide_champion": {
        "name": "Tide Champion",
        "style": "Three rotating tides of attack",
        "tendencies": (
            "Rotates between aggressive, deceptive and heavy sets, so no "
            "single defensive habit survives a long exchange."
        ),
        "description": (
            "A champion of the drowned road. He changes like the tide, and "
            "expects you to drown in the change."
        ),
    },
    "moon_warden": {
        "name": "Moon Warden",
        "style": "Phased mastery of still and black water",
        "tendencies": (
            "Opens measured, turns deceptive as the mist thickens, then "
            "commits to heavy special lines wrapped in black water."
        ),
        "description": (
            "The last keeper of the drowned gate. He has three states of "
            "mind, and each one fights differently."
        ),
    },
    "pale_heron": {
        "name": "Pale Heron",
        "style": "Patient distance into one perfect low line",
        "tendencies": (
            "Measures with long low sweeps, then commits to a reliable "
            "special low line every third exchange."
        ),
        "description": (
            "Still as a wading bird until the exact moment the water breaks. "
            "His special cut is honest, heavy and always low."
        ),
    },
    "bell_widow": {
        "name": "Bell Widow",
        "style": "Tolling feints and a shortened patience",
        "tendencies": (
            "Feints often, makes each follow-up hit harder, and reads a "
            "repeated player Feint one step sooner than most fighters."
        ),
        "description": (
            "Every feint rings like a bell. She counts your answers and "
            "stops believing them sooner than you expect."
        ),
    },
}

MISTVEIL_STAGES = [
    {
        "stage": 11,
        "name": "Mistbound Wanderer",
        "hp": 22,
        "kind": "regular",
        "fighter": "mist_walker",
        "weights": {"high": 4, "low": 4, "heavy": 2, "feint": 1},
        "tell_schedule": ["reliable", "ambiguous", "reliable", "deceptive"],
        "intel": "He arrives with the mist and never stands where you last saw him.",
    },
    {
        "stage": 12,
        "name": "Reed Stalker",
        "hp": 23,
        "kind": "regular",
        "fighter": "reed_stalker",
        "weights": {"high": 5, "low": 3, "heavy": 2, "feint": 1},
        "weights_cycle": [
            {"high": 6, "low": 2, "heavy": 1, "feint": 1},
            {"high": 3, "low": 5, "heavy": 2, "feint": 2},
        ],
        "tell_schedule": ["ambiguous", "reliable", "deceptive", "reliable"],
        "intel": "The reeds move before he does. Watch which way they lean.",
    },
    {
        "stage": 13,
        "name": "Lantern Keeper",
        "hp": 23,
        "kind": "regular",
        "fighter": "lantern_keeper",
        "weights": {"high": 3, "low": 3, "heavy": 2, "feint": 3},
        "weights_cycle": [
            {"high": 4, "low": 3, "heavy": 1, "feint": 3},
            {"high": 2, "low": 4, "heavy": 3, "feint": 2},
        ],
        "tell_schedule": ["reliable", "deceptive", "ambiguous", "deceptive"],
        "intel": "His lamp is steady. That is how you know the flicker is a lie.",
    },
    {
        "stage": 14,
        "name": "Drowned Spearman",
        "hp": 24,
        "kind": "regular",
        "fighter": "drowned_spear",
        "weights": {"high": 2, "low": 6, "heavy": 2, "feint": 1},
        "weights_cycle": [
            {"high": 2, "low": 7, "heavy": 1, "feint": 1},
            {"high": 4, "low": 4, "heavy": 2, "feint": 2},
        ],
        "tell_schedule": ["reliable", "ambiguous", "deceptive", "ambiguous"],
        "intel": "His point sits lower than a sword should. Do not answer it high.",
    },
    {
        "stage": 15,
        "name": "Pale Tide Ronin",
        "hp": 24,
        "kind": "regular",
        "fighter": "balanced",
        "weights": {"high": 4, "low": 4, "heavy": 2, "feint": 1},
        "weights_cycle": [
            {"high": 5, "low": 3, "heavy": 2, "feint": 1},
            {"high": 2, "low": 5, "heavy": 3, "feint": 2},
            {"high": 3, "low": 3, "heavy": 3, "feint": 3},
        ],
        "tell_schedule": ["ambiguous", "deceptive", "reliable", "ambiguous"],
        "intel": "A tide-weather veteran. His pattern changes with the water, not the clock.",
    },
    {
        "stage": 16,
        "name": "Bell-Rope Duelist",
        "hp": 25,
        "kind": "regular",
        "fighter": "bell_duelist",
        "weights": {"high": 4, "low": 3, "heavy": 2, "feint": 3},
        "weights_cycle": [
            {"high": 5, "low": 2, "heavy": 1, "feint": 4},
            {"high": 2, "low": 5, "heavy": 3, "feint": 2},
        ],
        "tell_schedule": ["ambiguous", "deceptive", "ambiguous", "deceptive"],
        "intel": "Every bell he pulls is a false step. Let the second toll find the line.",
    },
    {
        "stage": 17,
        "name": "Bog Ambusher",
        "hp": 25,
        "kind": "regular",
        "fighter": "reed_stalker",
        "weights": {"high": 3, "low": 2, "heavy": 4, "feint": 3},
        "weights_cycle": [
            {"high": 3, "low": 2, "heavy": 5, "feint": 2},
            {"high": 4, "low": 3, "heavy": 2, "feint": 3},
        ],
        "tell_schedule": ["deceptive", "ambiguous", "reliable", "deceptive"],
        "intel": "He sinks into the bog to hide the weight of the next charge.",
    },
    {
        "stage": 18,
        "name": "Moonlit Sentinel",
        "hp": 26,
        "kind": "regular",
        "fighter": "lantern_keeper",
        "weights": {"high": 3, "low": 4, "heavy": 2, "feint": 3},
        "weights_cycle": [
            {"high": 3, "low": 5, "heavy": 1, "feint": 3},
            {"high": 2, "low": 2, "heavy": 4, "feint": 4},
        ],
        "tell_schedule": ["ambiguous", "deceptive", "deceptive", "reliable"],
        "intel": "Moonlight shows the blade, never the arm. Trust the weight, not the shine.",
    },
    {
        "stage": 19,
        "name": "Tideworn Champion",
        "hp": 27,
        "kind": "regular",
        "fighter": "tide_champion",
        "weights": {"high": 4, "low": 4, "heavy": 3, "feint": 2},
        "weights_cycle": [
            {"high": 6, "low": 2, "heavy": 2, "feint": 2},
            {"high": 2, "low": 6, "heavy": 2, "feint": 3},
            {"high": 3, "low": 2, "heavy": 5, "feint": 3},
        ],
        "tell_schedule": ["ambiguous", "deceptive", "reliable", "deceptive", "ambiguous"],
        "intel": "Three tides, three habits. The champion shows you all of them before the end.",
    },
    {
        "stage": 20,
        "name": "Warden of the Drowned Gate",
        "hp": 34,
        "kind": "boss",
        "fighter": "moon_warden",
        "weights": {"high": 4, "low": 4, "heavy": 2, "feint": 1},
        "tell_schedule": ["ambiguous", "deceptive", "reliable", "deceptive"],
        "phases": [
            {
                "name": "The Still Ford",
                "min_health_pct": 0.65,
                "weights": {"high": 4, "low": 4, "heavy": 2, "feint": 1},
                "tell_schedule": ["reliable", "ambiguous", "reliable"],
                "special": None,
            },
            {
                "name": "Mist Divides",
                "min_health_pct": 0.30,
                "weights": {"high": 2, "low": 5, "heavy": 2, "feint": 3},
                "tell_schedule": ["ambiguous", "deceptive", "deceptive"],
                "special": {
                    "name": "Drowning Sweep",
                    "every": 4,
                    "attack": "low",
                    "bonus": 2,
                    "clue": (
                        "Drowning Sweep — mist coils low around his ankles, "
                        "and his blade sinks into a rising low line."
                    ),
                },
            },
            {
                "name": "Black Water",
                "min_health_pct": 0.0,
                "weights": {"high": 2, "low": 3, "heavy": 4, "feint": 3},
                "tell_schedule": ["deceptive", "ambiguous", "deceptive"],
                "special": {
                    "name": "Black Water Rise",
                    "every": 3,
                    "attack": "heavy",
                    "bonus": 2,
                    "clue": (
                        "Black Water Rise — black water climbs his blade, his "
                        "breath slows, and both hands lock for a heavy charge."
                    ),
                },
            },
        ],
        "intel": "Three waters, three minds. Every special line is telegraphed — but only once.",
    },
]

MISTVEIL_MINIBOSSES = {
    "heron": {
        "name": "The Pale Heron",
        "hp": 28,
        "kind": "miniboss",
        "fighter": "pale_heron",
        "weights": {"high": 2, "low": 6, "heavy": 1, "feint": 2},
        "tell_schedule": ["reliable", "ambiguous", "deceptive", "reliable"],
        "special": {
            "name": "Still Water",
            "every": 3,
            "attack": "low",
            "bonus": 2,
            "clue": (
                "Still Water — the water around his feet goes flat, and his "
                "blade begins a deliberate low sweep."
            ),
        },
        "technique": "still_water",
        "power_item": "reed_sandals",
        "blurb": "Patient and precise. His special line is always low.",
        "intel": "The flat water is the warning. A high parry will not save you from Still Water.",
    },
    "widow": {
        "name": "The Bell Widow",
        "hp": 26,
        "kind": "miniboss",
        "fighter": "bell_widow",
        "weights": {"high": 4, "low": 3, "heavy": 1, "feint": 4},
        "weights_cycle": [
            {"high": 5, "low": 2, "heavy": 1, "feint": 4},
            {"high": 2, "low": 5, "heavy": 1, "feint": 3},
        ],
        "tell_schedule": ["ambiguous", "deceptive", "deceptive", "reliable"],
        "feint_bonus_extra": 1,
        "feint_limit_delta": -1,
        "technique": "mist_step",
        "power_item": "bell_charm",
        "blurb": "A trickster whose feints carry extra weight and read you quickly.",
        "intel": "Her feints ring twice. The follow-up hurts more, and she learns your own feints faster.",
    },
}

MISTVEIL_MINIBOSS_ORDER = ["heron", "widow"]

MISTVEIL_TECHNIQUES = {
    "still_water": {
        "name": "Still Water",
        "action": "Still Water",
        "max_charges": 2,
        "description": (
            "2 charges per run. Counters a low sweep for 12 damage with no "
            "retaliation and grants an opening. High or heavy breaks it for 3."
        ),
    },
    "mist_step": {
        "name": "Mist Step",
        "action": "Mist Step",
        "max_charges": 2,
        "description": (
            "2 charges per run. Evades high and low attacks and grants an "
            "opening. A heavy charge hits you for 4."
        ),
    },
}

MISTVEIL_ITEMS = {
    "mist_tonic": {
        "name": "Mist Tonic",
        "kind": "consumable",
        "max_stack": 2,
        "description": "Restores 7 HP (cannot exceed maximum health).",
    },
    "reed_sandals": {
        "name": "Reed Sandals",
        "kind": "relic",
        "max_stack": 1,
        "description": "Each duel, your first Feint cannot be read.",
    },
    "bell_charm": {
        "name": "Bell Charm",
        "kind": "relic",
        "max_stack": 1,
        "description": "Each duel, the enemy's first feint follow-up loses its bonus.",
    },
    "tidebound_tachi": {
        "name": "Tidebound Tachi",
        "kind": "blade",
        "max_stack": 1,
        "description": "Tide-forged blade. Iaido from an opening deals +2 damage.",
    },
}

MISTVEIL_RELIC_ORDER = ["reed_sandals", "bell_charm"]

MISTVEIL_REWARD_POOL = [
    "mist_tonic",
    "spirit_elixir",
    "reed_sandals",
    "bell_charm",
    "jade_protection",
    "warrior_resolve",
]
