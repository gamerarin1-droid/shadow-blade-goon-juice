"""Martial arts styles: 111 styles, 6 rarity tiers, 7 classes.

A style is what you fight with. It decides:
  - your class      (Tank, Heavy Hitter, Duelist, Speedster, Counter Master,
                     Trickster, Qi Master) -> combat modifiers
  - your rarity     (Common ... Legendary, then DEMON KING / ASURA)
                     -> stat points, bonus HP, signature strength
  - your weapon     (fist, sword, saber, spear, staff, dual, greatblade, chain)
  - your signature  a named art with a special rule (see SIGNATURES)
  - your rule-set   the underlying stance rules in combat.py (base stance)

Pure data and maths; no screen code. The duel reads style_mods().
"""

import random

# =====================================================================
# Rarities
# =====================================================================
# DEMON KING and ASURA are the same tier with different flavours.
RARITIES = {
    "common": {"label": "Common", "tier": 1, "color": "white",
               "power": 1, "stat_points": 0, "hp": 0, "attack": 0},
    "uncommon": {"label": "Uncommon", "tier": 2, "color": "green",
                 "power": 1, "stat_points": 1, "hp": 1, "attack": 0},
    "rare": {"label": "Rare", "tier": 3, "color": "dodger_blue1",
             "power": 2, "stat_points": 2, "hp": 2, "attack": 0},
    "epic": {"label": "Epic", "tier": 4, "color": "medium_purple1",
             "power": 2, "stat_points": 3, "hp": 3, "attack": 1},
    "legendary": {"label": "Legendary", "tier": 5, "color": "gold1",
                  "power": 3, "stat_points": 4, "hp": 4, "attack": 1},
    "demon_king": {"label": "DEMON KING", "tier": 6, "color": "bold red",
                   "power": 4, "stat_points": 5, "hp": 5, "attack": 2},
    "asura": {"label": "ASURA", "tier": 6, "color": "bold magenta",
              "power": 4, "stat_points": 5, "hp": 5, "attack": 2},
}
RARITY_ORDER = ["common", "uncommon", "rare", "epic", "legendary", "demon_king", "asura"]

# Roll weights (percent-ish). The top tier is split between its two names.
START_WEIGHTS = {"common": 48, "uncommon": 31.5, "rare": 16, "epic": 3.25,
                 "legendary": 1.0, "demon_king": 0.125, "asura": 0.125}
MINIBOSS_WEIGHTS = {"uncommon": 30, "rare": 40, "epic": 21,
                    "legendary": 8, "demon_king": 0.5, "asura": 0.5}
BOSS_WEIGHTS = {"rare": 28, "epic": 40, "legendary": 26,
                "demon_king": 0.25, "asura": 0.25}

# =====================================================================
# Classes
# =====================================================================
# base_stance: (rule-set for common/uncommon, rule-set for rare and above)
CLASSES = {
    "tank": {
        "label": "Tank", "icon": "🛡",
        "summary": "Soaks blows, never breaks, outlasts everyone.",
        "base_stance": ("Gedan", "Gogan"),
        "mods": {"hp": 3, "guard": 1, "poise": 3, "dash": -1, "tempo": -1},
        "stats": ("strength", "spirit"),
    },
    "bruiser": {
        "label": "Heavy Hitter", "icon": "🔨",
        "summary": "Slow, committed, devastating. Every blow cracks guards.",
        "base_stance": ("Jodan", "Gogan"),
        "mods": {"hp": 2, "heavy": 3, "posture": 1, "tempo": -1},
        "stats": ("strength",),
    },
    "duelist": {
        "label": "Duelist", "icon": "⚔",
        "summary": "Pure damage. Clean, fast, no wasted motion.",
        "base_stance": ("Chudan", "Hasso"),
        "mods": {"attack": 1, "counter": 1},
        "stats": ("strength", "perception"),
    },
    "speedster": {
        "label": "Speedster", "icon": "⚡",
        "summary": "Gone before he swings. Fragile, but untouchable.",
        "base_stance": ("Kagero", "Kagero"),
        "mods": {"hp": -1, "attack": 1, "dash": 2, "evasion": 2, "tempo": 1},
        "stats": ("perception",),
    },
    "counter": {
        "label": "Counter Master", "icon": "↺",
        "summary": "Lets him attack. Makes him regret it.",
        "base_stance": ("Hasso", "Mizukage"),
        "mods": {"counter": 3, "qi": 1, "posture": 1},
        "stats": ("perception", "spirit"),
    },
    "trickster": {
        "label": "Trickster", "icon": "🎭",
        "summary": "Feints, lies and broken rhythm.",
        "base_stance": ("Kagebushi", "Kagebushi"),
        "mods": {"posture": 1, "read": 1},
        "stats": ("perception",),
    },
    "qi_master": {
        "label": "Qi Master", "icon": "☯",
        "summary": "Internal energy first, blade second.",
        "base_stance": ("Mizukage", "Mizukage"),
        "mods": {"qi": 3, "surge": 2, "attack": 1},
        "stats": ("spirit",),
    },
}
CLASS_ORDER = ["tank", "bruiser", "duelist", "speedster", "counter", "trickster", "qi_master"]

# =====================================================================
# Weapon families -> the weapon a style starts with (synergies.WEAPONS)
# =====================================================================
WEAPON_FAMILIES = {
    "fist": {"label": "Fists & Palms", "starter": "fists"},
    "sword": {"label": "Sword", "starter": "kage"},
    "saber": {"label": "Saber", "starter": "dao"},
    "spear": {"label": "Spear", "starter": "spear"},
    "staff": {"label": "Staff", "starter": "staff"},
    "dual": {"label": "Twin Blades", "starter": "dual_blades"},
    "greatblade": {"label": "Greatblade", "starter": "nodachi"},
    "chain": {"label": "Chain Weapon", "starter": "kusarigama"},
}

# =====================================================================
# Signatures: one special rule per style, scaled by rarity power p (1-4)
# =====================================================================
SIGNATURES = {
    "bloom": "Every 3rd hit that lands blooms for +{b} damage.",
    "iron_body": "The first {p} blows each duel deal {p} less damage.",
    "rage": "Below half HP, your hits deal +{n} damage.",
    "drain": "Counters and Executions heal {p} HP.",
    "flow": "Clean parries restore +1 extra qi. Qi Surge deals +{p} more.",
    "crusher": "Heavy Blows and counters deal +{b} posture damage.",
    "first_strike": "You open every duel with the initiative and {n} posture damage on him.",
    "clash_master": "You never lose a tied clash. Clash wins deal +{n} damage.",
    "insight": "You read clues as if your Perception were {p} higher.",
    "momentum": "Each hit in an unbroken offence chain adds +1 damage (max +{n}).",
    "counter_storm": "Parry counters deal +{p} damage and break +1 more posture.",
    "fortress": "+{b} max posture, and your posture recovers 2 per calm turn.",
    "shadow_feint": "Feints that open him also cut for {n} damage.",
    "dominion": "Every hit deals +{p} damage and his posture bar is a third shorter. "
                "You take +1 damage from everything.",
    "asura_frenzy": "Every wound you take adds +1 damage to your hits (max +{c}). "
                    "Executions heal {p} HP.",
}


def signature_text(signature, power):
    return SIGNATURES[signature].format(p=power, n=power + 1, b=2 * power, c=power + 2)


# =====================================================================
# The 111 styles
# (key, name, origin, rarity, class, weapon family, signature, art, tagline)
# =====================================================================
_C, _U, _R, _E, _L, _DK, _AS = (
    "common", "uncommon", "rare", "epic", "legendary", "demon_king", "asura",
)

_STYLE_ROWS = [
    # ---------------- COMMON (30) ----------------
    ("street_boxing", "Street Boxing", "Back-alley fight rings", _C, "duelist", "fist",
     "momentum", "One-Two Combination", "Jab, cross, and never let him breathe."),
    ("shotokan_karate", "Shotokan Karate", "Okinawa to Tokyo", _C, "duelist", "fist",
     "crusher", "Reverse Punch", "Deep stances and a single decisive line."),
    ("amateur_wrestling", "Amateur Wrestling", "School mats", _C, "tank", "fist",
     "iron_body", "Sprawl and Grind", "Low base, heavy hips, impossible to move."),
    ("kickboxing", "Kickboxing", "Ring sport", _C, "duelist", "fist",
     "momentum", "Low-Kick Chain", "Hands set it up, shins end it."),
    ("tavern_brawling", "Tavern Brawling", "Every harbour inn", _C, "bruiser", "fist",
     "rage", "Bottle-Breaker Haymaker", "Ugly, wild, and surprisingly effective."),
    ("militia_spear_drill", "Militia Spear Drill", "Village levies", _C, "tank", "spear",
     "fortress", "Hold the Line", "Point forward, feet planted, nobody passes."),
    ("village_staff", "Village Staff", "Farm roads", _C, "counter", "staff",
     "counter_storm", "Turning Pole", "A walking stick that remembers every bandit."),
    ("bandit_saber", "Bandit Saber", "Mountain hideouts", _C, "bruiser", "saber",
     "rage", "Desperate Chop", "Swing first, ask questions never."),
    ("basic_swordsmanship", "Basic Swordsmanship", "Any dojo's first year", _C, "duelist", "sword",
     "bloom", "Thousand Practice Cuts", "Ten thousand repetitions of the same cut."),
    ("wooden_sword_drill", "Wooden Sword Drill", "Temple courtyards", _C, "counter", "sword",
     "counter_storm", "Bokken Parry", "Taught with bruises, kept forever."),
    ("knife_fighting", "Hunter's Knife Fighting", "Forest trappers", _C, "speedster", "dual",
     "momentum", "Skinning Flurry", "Close, fast, and very personal."),
    ("rope_dart", "Rope Dart", "Travelling performers", _C, "trickster", "chain",
     "shadow_feint", "Whirling Dart", "Spinning steel on a cord, never where you look."),
    ("broom_staff", "Temple Sweeper's Broom", "Monastery chores", _C, "counter", "staff",
     "flow", "Sweeping the Dust", "Ten years of sweeping, one day of fighting."),
    ("iron_shirt_basics", "Iron Shirt Basics", "Wandering strongmen", _C, "tank", "fist",
     "iron_body", "Bronze Skin", "Breathe in, tense up, take the hit."),
    ("horse_stance", "Horse Stance Endurance", "Kung fu schools", _C, "tank", "fist",
     "fortress", "Rooted Horse", "Three hours a day of standing still."),
    ("breath_counting", "Breath-Counting Fist", "Hermit huts", _C, "qi_master", "fist",
     "flow", "Ten Breaths", "Count, breathe, strike on the out-breath."),
    ("third_rate_sword", "Third-Rate Sect Sword", "A forgotten sect", _C, "duelist", "sword",
     "bloom", "Rotating Blossom Cut", "Nobody fears it. That's the advantage."),
    ("wanderer_sword", "Wandering Swordsman Basics", "The open road", _C, "speedster", "sword",
     "first_strike", "Road-Dust Draw", "Draw before the stranger finishes speaking."),
    ("pugilism", "Classic Pugilism", "Gentlemen's clubs", _C, "counter", "fist",
     "counter_storm", "Slip and Counter", "Upright guard, sharp counters, good manners."),
    ("shuai_jiao", "Shuai Jiao", "Northern fairgrounds", _C, "tank", "fist",
     "crusher", "Jacket Throw", "Grab the collar and plant him in the dirt."),
    ("prizefighting", "Bare-Knuckle Prizefighting", "Riverside pits", _C, "bruiser", "fist",
     "rage", "Last-Round Haymaker", "No gloves, no rules, no backing down."),
    ("flail_swing", "Farmhand Flail", "Threshing floors", _C, "bruiser", "chain",
     "crusher", "Threshing Swing", "Harvest tool turned skull-cracker."),
    ("escort_saber", "Escort Agency Saber", "Caravan guards", _C, "tank", "saber",
     "fortress", "Wagon Guard", "Protect the cargo, protect yourself."),
    ("drunken_brawler", "Drunken Brawler", "Wine-house floors", _C, "trickster", "fist",
     "shadow_feint", "Stumbling Hook", "Not actually drunk. Probably."),
    ("sword_dance", "Festival Sword Dance", "Spring festivals", _C, "trickster", "sword",
     "shadow_feint", "Ribbon Turn", "Pretty enough to distract, sharp enough to kill."),
    ("shadowboxing", "Shadowboxing Feints", "Lonely training yards", _C, "trickster", "fist",
     "insight", "Ghost Opponent", "You've fought this fight a thousand times alone."),
    ("stone_palm", "Stone-Breaking Palm", "Quarry workers", _C, "bruiser", "fist",
     "crusher", "Bricks to Dust", "Conditioned palms, broken bricks, broken guards."),
    ("spear_wall", "Gate Guard Spear Wall", "City gates", _C, "tank", "spear",
     "iron_body", "Bristling Gate", "Nobody gets through the gate on your watch."),
    ("courier_legs", "Courier's Running Legs", "Imperial relay posts", _C, "speedster", "fist",
     "first_strike", "Relay Sprint", "Forty miles a day. Your legs are weapons."),
    ("luohan_fist", "Luohan Fist", "Shaolin outer courtyard", _C, "duelist", "fist",
     "flow", "Arhat's Strike", "The first fist every Shaolin novice learns."),

    # ---------------- UNCOMMON (25) ----------------
    ("muay_thai", "Muay Thai", "Siam", _U, "bruiser", "fist",
     "crusher", "Art of Eight Limbs", "Fists, elbows, knees, shins. Eight weapons."),
    ("taekwondo", "Taekwondo", "Korea", _U, "speedster", "fist",
     "momentum", "Tornado Kick", "Feet faster than his hands."),
    ("judo", "Judo", "Kodokan, Japan", _U, "counter", "fist",
     "counter_storm", "Seoi Nage", "Use his force. Put him on the floor."),
    ("aikido", "Aikido", "Japan", _U, "counter", "fist",
     "flow", "Blending Wrist Lock", "Never meet force. Redirect it."),
    ("capoeira", "Capoeira", "Brazil", _U, "trickster", "fist",
     "shadow_feint", "Ginga Rhythm", "Dance, sway, and kick from nowhere."),
    ("savate", "Savate", "French docks", _U, "speedster", "fist",
     "momentum", "Fouetté Whip Kick", "Boots like rapiers."),
    ("kendo", "Kendo", "Japan", _U, "duelist", "sword",
     "first_strike", "Men Strike Kiai", "One shout, one strike, one point."),
    ("kenjutsu", "Kenjutsu", "Samurai schools", _U, "duelist", "sword",
     "bloom", "Kesa-Giri", "The diagonal cut that ended wars."),
    ("bojutsu", "Bojutsu", "Okinawa", _U, "counter", "staff",
     "counter_storm", "Six-Foot Reversal", "Both ends of the staff are dangerous."),
    ("sojutsu", "Sojutsu", "Samurai spearmen", _U, "duelist", "spear",
     "first_strike", "Thrusting Dragon", "Reach him before he reaches you."),
    ("systema", "Systema", "Northern forests", _U, "qi_master", "fist",
     "flow", "Breath-Led Strikes", "Relaxed body, breath first, strike through."),
    ("long_fist", "Shaolin Long Fist", "Shaolin Temple", _U, "duelist", "fist",
     "momentum", "Extended Arm Barrage", "Long reach, big steps, nonstop."),
    ("pankration", "Pankration", "Ancient Olympia", _U, "bruiser", "fist",
     "rage", "Olympic Strangle", "Everything allowed except biting."),
    ("glima", "Glima", "The northern isles", _U, "tank", "fist",
     "iron_body", "Belt-Hold Throw", "Upright wrestling of the sea-raiders."),
    ("catch_wrestling", "Catch Wrestling", "Carnival tents", _U, "tank", "fist",
     "crusher", "Hooker's Twist", "Catch anything you can. Break it."),
    ("shorinji_kempo", "Shorinji Kempo", "Japan", _U, "counter", "fist",
     "counter_storm", "Defence-First Fist", "Defend first, counter always."),
    ("ninjutsu", "Ninjutsu", "Iga and Koga", _U, "trickster", "dual",
     "shadow_feint", "Vanishing Step", "If he sees you coming, you've already failed."),
    ("gatka", "Gatka", "Punjab", _U, "speedster", "saber",
     "momentum", "Spinning Saber Guard", "Blades in constant rotation."),
    ("longsword", "Longsword Fencing", "Old European fight books", _U, "duelist", "greatblade",
     "clash_master", "Zornhau Wrath Strike", "Bind, wind, and win the centre."),
    ("rapier", "Rapier Fencing", "Fencing halls", _U, "speedster", "sword",
     "insight", "Measure and Lunge", "Distance, timing, a single point."),
    ("willow_saber", "Willow-Leaf Saber", "Southern militias", _U, "duelist", "saber",
     "bloom", "Wrapping Head Cut", "A curved blade that never stops moving."),
    ("old_jujutsu", "Battlefield Jujutsu", "Armoured samurai", _U, "tank", "fist",
     "clash_master", "Armoured Throw", "Unarmed killing for men in armour."),
    ("kobudo", "Kobudo Tonfa", "Okinawan farmers", _U, "counter", "dual",
     "counter_storm", "Spinning Tonfa Block", "Tools of the field, perfected."),
    ("iron_chain_whip", "Nine-Section Whip", "Northern kung fu", _U, "trickster", "chain",
     "shadow_feint", "Coiling Dragon Lash", "A steel snake that strikes around guards."),
    ("hwarang", "Hwarang Sword", "Silla knights", _U, "qi_master", "sword",
     "flow", "Flower Knight's Cut", "Poetry, honour and a very sharp sword."),

    # ---------------- RARE (22) ----------------
    ("wing_chun", "Wing Chun", "Foshan", _R, "counter", "fist",
     "momentum", "Chain Punch", "Centreline, simultaneous block and strike, endless chain punches."),
    ("baguazhang", "Baguazhang", "Beijing", _R, "speedster", "fist",
     "insight", "Circle Walking", "Walk the circle; he never finds your front."),
    ("xingyiquan", "Xingyiquan", "Shanxi", _R, "bruiser", "fist",
     "first_strike", "Crushing Fist", "Straight in, straight through. Like a falling axe."),
    ("chen_taiji", "Chen Taijiquan", "Chen Village", _R, "qi_master", "fist",
     "flow", "Silk-Reeling Burst", "Slow as silk, then a sudden explosion."),
    ("hung_gar", "Hung Gar Tiger-Crane", "Guangdong", _R, "tank", "fist",
     "fortress", "Iron Wire Form", "Tiger's power, crane's precision, iron bridges."),
    ("choy_li_fut", "Choy Li Fut", "Guangdong", _R, "bruiser", "fist",
     "momentum", "Swinging Hammer Fist", "Wide swinging arms like windmill blades."),
    ("praying_mantis", "Praying Mantis Fist", "Shandong", _R, "speedster", "fist",
     "bloom", "Mantis Hook Hands", "Hook, trap, strike in the same instant."),
    ("eagle_claw", "Eagle Claw", "Northern Shaolin", _R, "counter", "fist",
     "crusher", "Seizing the Joint", "Grip, twist, tear."),
    ("monkey_fist", "Monkey Fist", "Mountain hermits", _R, "trickster", "fist",
     "shadow_feint", "Stolen Peach", "Chaotic, low, mocking, and very fast."),
    ("snake_fist", "Snake Fist", "Southern temples", _R, "speedster", "fist",
     "insight", "Striking Viper Fingers", "Soft body, venomous fingertips."),
    ("crane_style", "White Crane", "Fujian", _R, "counter", "fist",
     "counter_storm", "Spreading Wings", "Balance on one leg, strike when he overcommits."),
    ("kyokushin", "Kyokushin Karate", "Tokyo", _R, "tank", "fist",
     "iron_body", "Hundred-Man Kumite", "Full contact. Take everything, give it back."),
    ("bjj", "Brazilian Jiu-Jitsu", "Rio de Janeiro", _R, "counter", "fist",
     "clash_master", "Guard Pull Reversal", "Every bad position is a trap for him."),
    ("sambo", "Combat Sambo", "Northern military", _R, "bruiser", "fist",
     "crusher", "Leg Lock Ambush", "Strikes, throws, and joint locks in one motion."),
    ("silat", "Pencak Silat", "Malay archipelago", _R, "trickster", "dual",
     "shadow_feint", "Kerambit Spiral", "Flowing steps that end in a hooked blade."),
    ("kali", "Kali Double Sticks", "Philippine islands", _R, "speedster", "dual",
     "momentum", "Sinawali Weave", "Two sticks, one endless rhythm."),
    ("iaijutsu", "Iaijutsu", "Samurai draw schools", _R, "duelist", "sword",
     "first_strike", "Single Draw", "The fight ends on the draw."),
    ("naginata", "Naginatajutsu", "Temple warriors", _R, "duelist", "spear",
     "bloom", "Reaping Arc", "A sweeping polearm that cuts legs out."),
    ("lethwei", "Lethwei", "Burma", _R, "bruiser", "fist",
     "rage", "Headbutt Finisher", "Nine limbs: the headbutt counts."),
    ("hapkido", "Hapkido", "Korea", _R, "counter", "fist",
     "flow", "Circle of Harmony", "Circular deflections into crushing locks."),
    ("sumo", "Sumo", "The sacred ring", _R, "tank", "fist",
     "fortress", "Mountain Push", "Out of the ring or into the floor."),
    ("bokator", "Bokator", "Angkor", _R, "duelist", "fist",
     "crusher", "Lion Elbow", "Ancient battlefield art of elbows and knees."),

    # ---------------- EPIC (16) ----------------
    ("emei_sword", "Emei Golden Summit Sword", "Emei Sect", _E, "speedster", "sword",
     "insight", "Golden Summit Flash", "Light as mountain mist, sharp as morning frost."),
    ("kunlun_sword", "Kunlun Cloud-Treading Sword", "Kunlun Sect", _E, "speedster", "sword",
     "first_strike", "Cloud-Treading Step", "Strike from above the clouds."),
    ("tang_hands", "Tang Clan Thousand-Poison Hands", "Sichuan Tang Clan", _E, "trickster", "chain",
     "shadow_feint", "Rain of Hidden Needles", "Every gesture hides a needle."),
    ("peng_saber", "Peng Clan Tiger Saber", "Hebei Peng Clan", _E, "bruiser", "saber",
     "rage", "Five-Tiger Breaking Saber", "Pure ferocity in saber form."),
    ("two_heavens", "Two Heavens as One", "The undefeated duelist's school", _E, "duelist", "dual",
     "clash_master", "Crossed-Blade Pin", "Two swords, one mind, no defeats."),
    ("intercepting_fist", "Way of the Intercepting Fist", "A legendary modern master", _E, "counter", "fist",
     "counter_storm", "Stop-Hit", "Hit him as his attack begins."),
    ("muay_boran", "Muay Boran", "Ancient Siam", _E, "bruiser", "fist",
     "crusher", "Elephant Knee", "The battlefield ancestor of Muay Thai."),
    ("drunken_immortals", "Eight Drunken Immortals", "Taoist legends", _E, "trickster", "fist",
     "insight", "Immortal Staggers", "Eight drunk gods, eight impossible angles."),
    ("dragon_kung_fu", "Dragon Style", "Southern Shaolin", _E, "qi_master", "fist",
     "flow", "Dragon Rises from the Sea", "Coiling power that surges like a tide."),
    ("bajiquan", "Bajiquan Eight Extremes", "Cangzhou", _E, "bruiser", "fist",
     "first_strike", "Iron Mountain Lean", "Explode into him at point blank. Shoulder first."),
    ("kalaripayattu", "Kalaripayattu", "Kerala", _E, "speedster", "sword",
     "momentum", "Urumi Coil Strike", "Oldest of all. Leaps, animal forms, flexible blades."),
    ("flame_breath", "Flame-Breathing Swordsmanship", "Demon-hunter corps", _E, "duelist", "sword",
     "bloom", "Ninth Form: Blazing Sun", "Breath like a furnace, a blade like a sunrise."),
    ("severing_advance", "Severing Advance Style", "Underground fight rings", _E, "trickster", "fist",
     "clash_master", "Iron Fortress Reversal", "An old school built to break champions."),
    ("pendulum_roll", "Pendulum Roll Boxing", "Prize-ring legends", _E, "bruiser", "fist",
     "momentum", "Infinity Weave", "Sway in a figure eight. Every swing a hook."),
    ("seven_injuries", "Kongtong Seven Injuries Fist", "Kongtong Sect", _E, "qi_master", "fist",
     "rage", "Seven Wounds Fist", "Every punch hides seven kinds of inner force."),
    ("dog_beating_staff", "Dog-Beating Staff", "The Beggar Sect", _E, "counter", "staff",
     "counter_storm", "Trip, Seal, Sweep", "Taught only to the Beggar Sect's chief."),

    # ---------------- LEGENDARY (10) ----------------
    ("plum_blossom_sword", "Mount Hua Plum Blossom Sword", "Mount Hua Sect", _L, "duelist", "sword",
     "bloom", "Twenty-Four Plum Blossom Swords",
     "Blossoms open across the air. Every petal is a cut."),
    ("diamond_body", "Shaolin Diamond Body", "Shaolin Temple", _L, "tank", "fist",
     "iron_body", "Vajra Indestructible Body", "Skin like diamond. Blades simply stop."),
    ("taiji_sword", "Wudang Taiji Sword", "Wudang Sect", _L, "qi_master", "sword",
     "flow", "Ten-Thousand Swords Return to One", "Softness overcomes hardness."),
    ("dragon_subduing_palms", "Eighteen Dragon-Subduing Palms", "The Beggar Sect", _L, "bruiser", "fist",
     "crusher", "Haughty Dragon Repents", "Palm strikes with the weight of a dragon."),
    ("heavenly_emperor_sword", "Namgung Heavenly Emperor Sword", "Namgung Clan", _L, "duelist", "greatblade",
     "clash_master", "Emperor's Edict", "A sword that does not ask. It commands."),
    ("nine_yang", "Nine Yang Divine Art", "A lost scripture", _L, "qi_master", "fist",
     "drain", "Endless Yang Fire", "Inner energy that never runs dry."),
    ("sword_saint", "Sword Saint's Single Stroke", "A nameless hermit", _L, "duelist", "sword",
     "first_strike", "The Only Cut", "He drew once in forty years. Once was enough."),
    ("thousand_hand_palm", "Thousand-Hand Buddha Palm", "Shaolin Temple", _L, "counter", "fist",
     "counter_storm", "Thousand Arms of Mercy", "Every strike answered by a thousand palms."),
    ("flying_heaven_sword", "Flying Heaven God-Speed Sword", "A secret lineage", _L, "speedster", "sword",
     "momentum", "Nine-Headed Dragon Flash", "Nine strikes in the time of one breath."),
    ("big_dipper_fist", "Big Dipper Pressure-Point Fist", "A doomed assassin clan", _L, "trickster", "fist",
     "insight", "Seven-Star Death Points", "Touch the right points. He is already finished."),

    # ---------------- DEMON KING (4) ----------------
    ("heavenly_demon", "Heavenly Demon Divine Art", "The Demonic Cult", _DK, "qi_master", "fist",
     "dominion", "Heavenly Demon Descends", "Under heaven, only one stands above all."),
    ("blood_demon_sword", "Blood Demon Sword", "A cursed lineage", _DK, "duelist", "sword",
     "dominion", "Crimson Sky Massacre", "The blade drinks. The wielder grows stronger."),
    ("black_flame_fist", "Demon King's Black Flame Fist", "The abyssal throne", _DK, "bruiser", "fist",
     "dominion", "Black Sun Rising", "Fire that burns darker than night."),
    ("sky_devouring_saber", "Sky-Devouring Demon Saber", "The Demonic Cult", _DK, "bruiser", "saber",
     "dominion", "Swallow the Heavens", "One sweep, and even the sky is cut."),

    # ---------------- ASURA (4) ----------------
    ("six_armed_asura", "Six-Armed Asura Fist", "The battlefield beyond death", _AS, "bruiser", "fist",
     "asura_frenzy", "Six Hands of Wrath", "Three faces, six arms, endless fury."),
    ("asura_slaughter_sword", "Asura Slaughter Sword", "A war-god's oath", _AS, "duelist", "sword",
     "asura_frenzy", "Ten-Thousand Corpse Road", "The more he bleeds you, the faster you kill."),
    ("asura_battle_body", "Asura Battle Body", "Eternal warfare", _AS, "tank", "fist",
     "asura_frenzy", "Undying War Body", "Every wound only makes you stronger."),
    ("war_god_spear", "War-God Asura Spear", "The heavenly war", _AS, "speedster", "spear",
     "asura_frenzy", "Heaven-Piercing Thrust", "A spear that has never once retreated."),
]


def _build():
    styles = {}
    for key, name, origin, rarity, cls, weapon, sig, art, tagline in _STYLE_ROWS:
        if key in styles:
            raise ValueError(f"duplicate style key {key}")
        styles[key] = {
            "key": key, "name": name, "origin": origin, "rarity": rarity,
            "class": cls, "weapon": weapon, "signature": sig, "art": art,
            "tagline": tagline,
        }
    return styles


STYLES = _build()
STYLE_ORDER = [row[0] for row in _STYLE_ROWS]

# Each old samurai stance lives on as a style key -> its rule-set.
# (Kept so old saves and the legacy stance names still resolve.)
DEFAULT_STYLE = "basic_swordsmanship"


# =====================================================================
# Derived numbers
# =====================================================================

def get_style(key):
    return STYLES.get(key) or STYLES[DEFAULT_STYLE]


def rarity_of(key):
    return RARITIES[get_style(key)["rarity"]]


def power(key):
    return rarity_of(key)["power"]


def base_stance(key):
    """The combat.py stance rule-set this style fights with."""
    style = get_style(key)
    low, high = CLASSES[style["class"]]["base_stance"]
    return low if RARITIES[style["rarity"]]["tier"] <= 2 else high


def starter_weapon(key):
    return WEAPON_FAMILIES[get_style(key)["weapon"]]["starter"]


def stat_bonuses(key):
    """Stat points from rarity, spread over the class's favourite stats."""
    style = get_style(key)
    favourites = CLASSES[style["class"]]["stats"]
    points = RARITIES[style["rarity"]]["stat_points"]
    bonuses = {"strength": 0, "perception": 0, "spirit": 0}
    for index in range(points):
        bonuses[favourites[index % len(favourites)]] += 1
    return bonuses


def hp_bonus(key):
    style = get_style(key)
    return CLASSES[style["class"]]["mods"].get("hp", 0) + RARITIES[style["rarity"]]["hp"]


def style_mods(key):
    """Every number the duel needs from a style.

    attack   +damage on every landing hit      counter  +damage on parry counters
    dash     +damage on Dash Slash             heavy    +damage on Heavy Blow
    guard    -damage taken (min 1)             poise    +max posture
    posture  +posture damage on landing hits   qi       +max qi
    surge    +Qi Surge damage                  tempo    +offence chain length
    evasion  -damage when dodging heavy        read     +Perception for reading
    """
    style = get_style(key)
    rarity = RARITIES[style["rarity"]]
    mods = {name: 0 for name in (
        "attack", "counter", "dash", "heavy", "guard", "poise", "posture",
        "qi", "surge", "tempo", "evasion", "read",
    )}
    for name, value in CLASSES[style["class"]]["mods"].items():
        if name in mods:
            mods[name] += value
    mods["attack"] += rarity["attack"]
    mods["signature"] = style["signature"]
    mods["power"] = rarity["power"]
    return mods


def describe(key):
    """One dict with everything a menu or card needs to show."""
    style = get_style(key)
    rarity = RARITIES[style["rarity"]]
    cls = CLASSES[style["class"]]
    return {
        **style,
        "rarity_label": rarity["label"],
        "rarity_color": rarity["color"],
        "tier": rarity["tier"],
        "class_label": cls["label"],
        "class_icon": cls["icon"],
        "class_summary": cls["summary"],
        "weapon_label": WEAPON_FAMILIES[style["weapon"]]["label"],
        "signature_text": signature_text(style["signature"], rarity["power"]),
        "stat_bonuses": stat_bonuses(key),
        "hp_bonus": hp_bonus(key),
        "base_stance": base_stance(key),
    }


# =====================================================================
# Rolling
# =====================================================================

def roll_rarity(weights, rng=random):
    keys = list(weights)
    return rng.choices(keys, weights=[weights[k] for k in keys], k=1)[0]


def roll_styles(count=3, weights=None, rng=random, exclude=()):
    """Roll distinct styles. Each slot rolls a rarity, then a style of it."""
    weights = weights or START_WEIGHTS
    picked = []
    blocked = set(exclude)
    for _ in range(count * 20):
        if len(picked) >= count:
            break
        rarity = roll_rarity(weights, rng)
        pool = [k for k in STYLE_ORDER
                if STYLES[k]["rarity"] == rarity and k not in blocked]
        if not pool:
            continue
        key = rng.choice(pool)
        picked.append(key)
        blocked.add(key)
    return picked


def styles_by_rarity():
    table = {name: [] for name in RARITY_ORDER}
    for key in STYLE_ORDER:
        table[STYLES[key]["rarity"]].append(key)
    return table
