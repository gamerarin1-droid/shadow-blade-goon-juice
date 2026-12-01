# ⚔️ SHADOW BLADE: SAMURAI DUELIST

### 111 martial arts. Every strike has a consequence.

**SHADOW BLADE: SAMURAI DUELIST** is a high-lethality samurai roguelike built around precision, timing, tactical decisions and mastery of the blade.

Enter a dangerous world of rival warriors, deadly duels, secret fighting styles and powerful bosses. Read your opponent's intentions, choose your response carefully, and survive one encounter at a time.

Your weapon is your identity. Your stance is your philosophy. Your decisions determine whether you survive.

---

## 🥷 The Game

Shadow Blade is a terminal-based samurai combat game developed in Python.

Unlike conventional combat games that rely primarily on attacking repeatedly, Shadow Blade focuses on reading opponents and making deliberate decisions.

Enemies communicate their intentions through combat clues. Players must interpret those clues and choose between parrying, dodging, feinting, attacking or using special techniques.

Combat is dangerous, and careless decisions can quickly turn a duel against you.

The game combines:

- Tactical, high-lethality duels.
- Multiple weapons and fighting stances.
- Unique weapon–stance combinations.
- Enemy fighters with distinct personalities and attack tendencies.
- Mini-bosses and major boss encounters.
- Techniques, relics, consumables and rewards.
- Roguelike progression and permanent unlocks.

## ⚔️ Combat System

Every duel is a test of observation, timing and decision-making.

### Your combat actions

| Action | Purpose |
|---|---|
| Parry High | Defend against high attacks and create counterattack opportunities. |
| Parry Low | Defend against low attacks and punish the opponent. |
| Dash Slash | Evade certain attacks while striking back. |
| Feint | Mislead your opponent and create openings. |
| Iaido Strike | Deliver a powerful sword-draw attack, especially when an opening is available. |
| Special Techniques | Use learned abilities with limited charges. |
| Consumables | Recover or gain an advantage during a duel. |

Enemies have different fighting tendencies. Some favour aggressive pressure, others use deception, defensive tactics or powerful committed attacks.

### The deeper duel

Combat is a two-sided fight, not just a reaction test:

- **Initiative**: win an exchange and you attack next; now *he* has to read *you*.
- **Posture**: break his guard for an Execution, or stagger if yours breaks.
- **Qi**: surge it into a strike, breathe to recover it, or force it and risk qi deviation.
- **Adaptation**: lean on one answer and he learns to punish it.
- **Range**: Close / Mid / Far, and every weapon has a home band.
- **Strings**: strong foes chain two or three strikes together.
- **Reading**: your Perception against his Deception decides how honest the clues are.
- **Wounds**: cut an arm or a leg, and carry your own wounds into the next duel.
- **Clashes**: when both blades commit: Push, Slip or Yield.

Stats (Strength, Perception, Spirit) grow after every boss and mini-boss.

**Important:** An enemy's introduction describes its fighting style, not necessarily its next move. You must read each combat clue individually.

## 🥋 The 111 Martial Arts

Every run starts with **three random scrolls**: pick one martial art. Mini-bosses drop 2 scrolls (Uncommon or better), bosses drop 3 (Rare or better). Learned arts can be swapped between fights from the preparation menu, and each art brings its own weapon.

**Rarities:** Common ★ · Uncommon ★★ · Rare ★★★ · Epic ★★★★ · Legendary ★★★★★ · **DEMON KING / ASURA** ★★★★★★ (same tier, two paths). Higher rarity = more stat points, more HP, stronger signature art. Start-roll odds: Common 48%, Uncommon 31.5%, Rare 16%, Epic 3.25%, Legendary 1%, Demon King 0.125%, Asura 0.125%.

**Classes:**

- 🛡 **Tank** — Soaks blows, never breaks, outlasts everyone.
- 🔨 **Heavy Hitter** — Slow, committed, devastating. Every blow cracks guards.
- ⚔ **Duelist** — Pure damage. Clean, fast, no wasted motion.
- ⚡ **Speedster** — Gone before he swings. Fragile, but untouchable.
- ↺ **Counter Master** — Lets him attack. Makes him regret it.
- 🎭 **Trickster** — Feints, lies and broken rhythm.
- ☯ **Qi Master** — Internal energy first, blade second.

Every art has a **signature art** with a special rule (blooming combos, an iron body, berserk fury, life drain, first strike, clash mastery, demonic dominion, asura frenzy...).

<details><summary><b>★ Common</b> (30)</summary>

| Art | Class | Weapon | Signature |
|---|---|---|---|
| **Street Boxing** — Back-alley fight rings | Duelist | Fists & Palms | One-Two Combination |
| **Shotokan Karate** — Okinawa to Tokyo | Duelist | Fists & Palms | Reverse Punch |
| **Amateur Wrestling** — School mats | Tank | Fists & Palms | Sprawl and Grind |
| **Kickboxing** — Ring sport | Duelist | Fists & Palms | Low-Kick Chain |
| **Tavern Brawling** — Every harbour inn | Heavy Hitter | Fists & Palms | Bottle-Breaker Haymaker |
| **Militia Spear Drill** — Village levies | Tank | Spear | Hold the Line |
| **Village Staff** — Farm roads | Counter Master | Staff | Turning Pole |
| **Bandit Saber** — Mountain hideouts | Heavy Hitter | Saber | Desperate Chop |
| **Basic Swordsmanship** — Any dojo's first year | Duelist | Sword | Thousand Practice Cuts |
| **Wooden Sword Drill** — Temple courtyards | Counter Master | Sword | Bokken Parry |
| **Hunter's Knife Fighting** — Forest trappers | Speedster | Twin Blades | Skinning Flurry |
| **Rope Dart** — Travelling performers | Trickster | Chain Weapon | Whirling Dart |
| **Temple Sweeper's Broom** — Monastery chores | Counter Master | Staff | Sweeping the Dust |
| **Iron Shirt Basics** — Wandering strongmen | Tank | Fists & Palms | Bronze Skin |
| **Horse Stance Endurance** — Kung fu schools | Tank | Fists & Palms | Rooted Horse |
| **Breath-Counting Fist** — Hermit huts | Qi Master | Fists & Palms | Ten Breaths |
| **Third-Rate Sect Sword** — A forgotten sect | Duelist | Sword | Rotating Blossom Cut |
| **Wandering Swordsman Basics** — The open road | Speedster | Sword | Road-Dust Draw |
| **Classic Pugilism** — Gentlemen's clubs | Counter Master | Fists & Palms | Slip and Counter |
| **Shuai Jiao** — Northern fairgrounds | Tank | Fists & Palms | Jacket Throw |
| **Bare-Knuckle Prizefighting** — Riverside pits | Heavy Hitter | Fists & Palms | Last-Round Haymaker |
| **Farmhand Flail** — Threshing floors | Heavy Hitter | Chain Weapon | Threshing Swing |
| **Escort Agency Saber** — Caravan guards | Tank | Saber | Wagon Guard |
| **Drunken Brawler** — Wine-house floors | Trickster | Fists & Palms | Stumbling Hook |
| **Festival Sword Dance** — Spring festivals | Trickster | Sword | Ribbon Turn |
| **Shadowboxing Feints** — Lonely training yards | Trickster | Fists & Palms | Ghost Opponent |
| **Stone-Breaking Palm** — Quarry workers | Heavy Hitter | Fists & Palms | Bricks to Dust |
| **Gate Guard Spear Wall** — City gates | Tank | Spear | Bristling Gate |
| **Courier's Running Legs** — Imperial relay posts | Speedster | Fists & Palms | Relay Sprint |
| **Luohan Fist** — Shaolin outer courtyard | Duelist | Fists & Palms | Arhat's Strike |

</details>

<details><summary><b>★★ Uncommon</b> (25)</summary>

| Art | Class | Weapon | Signature |
|---|---|---|---|
| **Muay Thai** — Siam | Heavy Hitter | Fists & Palms | Art of Eight Limbs |
| **Taekwondo** — Korea | Speedster | Fists & Palms | Tornado Kick |
| **Judo** — Kodokan, Japan | Counter Master | Fists & Palms | Seoi Nage |
| **Aikido** — Japan | Counter Master | Fists & Palms | Blending Wrist Lock |
| **Capoeira** — Brazil | Trickster | Fists & Palms | Ginga Rhythm |
| **Savate** — French docks | Speedster | Fists & Palms | Fouetté Whip Kick |
| **Kendo** — Japan | Duelist | Sword | Men Strike Kiai |
| **Kenjutsu** — Samurai schools | Duelist | Sword | Kesa-Giri |
| **Bojutsu** — Okinawa | Counter Master | Staff | Six-Foot Reversal |
| **Sojutsu** — Samurai spearmen | Duelist | Spear | Thrusting Dragon |
| **Systema** — Northern forests | Qi Master | Fists & Palms | Breath-Led Strikes |
| **Shaolin Long Fist** — Shaolin Temple | Duelist | Fists & Palms | Extended Arm Barrage |
| **Pankration** — Ancient Olympia | Heavy Hitter | Fists & Palms | Olympic Strangle |
| **Glima** — The northern isles | Tank | Fists & Palms | Belt-Hold Throw |
| **Catch Wrestling** — Carnival tents | Tank | Fists & Palms | Hooker's Twist |
| **Shorinji Kempo** — Japan | Counter Master | Fists & Palms | Defence-First Fist |
| **Ninjutsu** — Iga and Koga | Trickster | Twin Blades | Vanishing Step |
| **Gatka** — Punjab | Speedster | Saber | Spinning Saber Guard |
| **Longsword Fencing** — Old European fight books | Duelist | Greatblade | Zornhau Wrath Strike |
| **Rapier Fencing** — Fencing halls | Speedster | Sword | Measure and Lunge |
| **Willow-Leaf Saber** — Southern militias | Duelist | Saber | Wrapping Head Cut |
| **Battlefield Jujutsu** — Armoured samurai | Tank | Fists & Palms | Armoured Throw |
| **Kobudo Tonfa** — Okinawan farmers | Counter Master | Twin Blades | Spinning Tonfa Block |
| **Nine-Section Whip** — Northern kung fu | Trickster | Chain Weapon | Coiling Dragon Lash |
| **Hwarang Sword** — Silla knights | Qi Master | Sword | Flower Knight's Cut |

</details>

<details><summary><b>★★★ Rare</b> (22)</summary>

| Art | Class | Weapon | Signature |
|---|---|---|---|
| **Wing Chun** — Foshan | Counter Master | Fists & Palms | Chain Punch |
| **Baguazhang** — Beijing | Speedster | Fists & Palms | Circle Walking |
| **Xingyiquan** — Shanxi | Heavy Hitter | Fists & Palms | Crushing Fist |
| **Chen Taijiquan** — Chen Village | Qi Master | Fists & Palms | Silk-Reeling Burst |
| **Hung Gar Tiger-Crane** — Guangdong | Tank | Fists & Palms | Iron Wire Form |
| **Choy Li Fut** — Guangdong | Heavy Hitter | Fists & Palms | Swinging Hammer Fist |
| **Praying Mantis Fist** — Shandong | Speedster | Fists & Palms | Mantis Hook Hands |
| **Eagle Claw** — Northern Shaolin | Counter Master | Fists & Palms | Seizing the Joint |
| **Monkey Fist** — Mountain hermits | Trickster | Fists & Palms | Stolen Peach |
| **Snake Fist** — Southern temples | Speedster | Fists & Palms | Striking Viper Fingers |
| **White Crane** — Fujian | Counter Master | Fists & Palms | Spreading Wings |
| **Kyokushin Karate** — Tokyo | Tank | Fists & Palms | Hundred-Man Kumite |
| **Brazilian Jiu-Jitsu** — Rio de Janeiro | Counter Master | Fists & Palms | Guard Pull Reversal |
| **Combat Sambo** — Northern military | Heavy Hitter | Fists & Palms | Leg Lock Ambush |
| **Pencak Silat** — Malay archipelago | Trickster | Twin Blades | Kerambit Spiral |
| **Kali Double Sticks** — Philippine islands | Speedster | Twin Blades | Sinawali Weave |
| **Iaijutsu** — Samurai draw schools | Duelist | Sword | Single Draw |
| **Naginatajutsu** — Temple warriors | Duelist | Spear | Reaping Arc |
| **Lethwei** — Burma | Heavy Hitter | Fists & Palms | Headbutt Finisher |
| **Hapkido** — Korea | Counter Master | Fists & Palms | Circle of Harmony |
| **Sumo** — The sacred ring | Tank | Fists & Palms | Mountain Push |
| **Bokator** — Angkor | Duelist | Fists & Palms | Lion Elbow |

</details>

<details><summary><b>★★★★ Epic</b> (16)</summary>

| Art | Class | Weapon | Signature |
|---|---|---|---|
| **Emei Golden Summit Sword** — Emei Sect | Speedster | Sword | Golden Summit Flash |
| **Kunlun Cloud-Treading Sword** — Kunlun Sect | Speedster | Sword | Cloud-Treading Step |
| **Tang Clan Thousand-Poison Hands** — Sichuan Tang Clan | Trickster | Chain Weapon | Rain of Hidden Needles |
| **Peng Clan Tiger Saber** — Hebei Peng Clan | Heavy Hitter | Saber | Five-Tiger Breaking Saber |
| **Two Heavens as One** — The undefeated duelist's school | Duelist | Twin Blades | Crossed-Blade Pin |
| **Way of the Intercepting Fist** — A legendary modern master | Counter Master | Fists & Palms | Stop-Hit |
| **Muay Boran** — Ancient Siam | Heavy Hitter | Fists & Palms | Elephant Knee |
| **Eight Drunken Immortals** — Taoist legends | Trickster | Fists & Palms | Immortal Staggers |
| **Dragon Style** — Southern Shaolin | Qi Master | Fists & Palms | Dragon Rises from the Sea |
| **Bajiquan Eight Extremes** — Cangzhou | Heavy Hitter | Fists & Palms | Iron Mountain Lean |
| **Kalaripayattu** — Kerala | Speedster | Sword | Urumi Coil Strike |
| **Flame-Breathing Swordsmanship** — Demon-hunter corps | Duelist | Sword | Ninth Form: Blazing Sun |
| **Severing Advance Style** — Underground fight rings | Trickster | Fists & Palms | Iron Fortress Reversal |
| **Pendulum Roll Boxing** — Prize-ring legends | Heavy Hitter | Fists & Palms | Infinity Weave |
| **Kongtong Seven Injuries Fist** — Kongtong Sect | Qi Master | Fists & Palms | Seven Wounds Fist |
| **Dog-Beating Staff** — The Beggar Sect | Counter Master | Staff | Trip, Seal, Sweep |

</details>

<details><summary><b>★★★★★ Legendary</b> (10)</summary>

| Art | Class | Weapon | Signature |
|---|---|---|---|
| **Mount Hua Plum Blossom Sword** — Mount Hua Sect | Duelist | Sword | Twenty-Four Plum Blossom Swords |
| **Shaolin Diamond Body** — Shaolin Temple | Tank | Fists & Palms | Vajra Indestructible Body |
| **Wudang Taiji Sword** — Wudang Sect | Qi Master | Sword | Ten-Thousand Swords Return to One |
| **Eighteen Dragon-Subduing Palms** — The Beggar Sect | Heavy Hitter | Fists & Palms | Haughty Dragon Repents |
| **Namgung Heavenly Emperor Sword** — Namgung Clan | Duelist | Greatblade | Emperor's Edict |
| **Nine Yang Divine Art** — A lost scripture | Qi Master | Fists & Palms | Endless Yang Fire |
| **Sword Saint's Single Stroke** — A nameless hermit | Duelist | Sword | The Only Cut |
| **Thousand-Hand Buddha Palm** — Shaolin Temple | Counter Master | Fists & Palms | Thousand Arms of Mercy |
| **Flying Heaven God-Speed Sword** — A secret lineage | Speedster | Sword | Nine-Headed Dragon Flash |
| **Big Dipper Pressure-Point Fist** — A doomed assassin clan | Trickster | Fists & Palms | Seven-Star Death Points |

</details>

<details><summary><b>★★★★★★ DEMON KING</b> (4)</summary>

| Art | Class | Weapon | Signature |
|---|---|---|---|
| **Heavenly Demon Divine Art** — The Demonic Cult | Qi Master | Fists & Palms | Heavenly Demon Descends |
| **Blood Demon Sword** — A cursed lineage | Duelist | Sword | Crimson Sky Massacre |
| **Demon King's Black Flame Fist** — The abyssal throne | Heavy Hitter | Fists & Palms | Black Sun Rising |
| **Sky-Devouring Demon Saber** — The Demonic Cult | Heavy Hitter | Saber | Swallow the Heavens |

</details>

<details><summary><b>★★★★★★ ASURA</b> (4)</summary>

| Art | Class | Weapon | Signature |
|---|---|---|---|
| **Six-Armed Asura Fist** — The battlefield beyond death | Heavy Hitter | Fists & Palms | Six Hands of Wrath |
| **Asura Slaughter Sword** — A war-god's oath | Duelist | Sword | Ten-Thousand Corpse Road |
| **Asura Battle Body** — Eternal warfare | Tank | Fists & Palms | Undying War Body |
| **War-God Asura Spear** — The heavenly war | Speedster | Spear | Heaven-Piercing Thrust |

</details>

## 🗡️ Weapons

Shadow Blade features six weapon definitions, each designed to provide a different fighting identity.

| Weapon | Combat identity |
|---|---|
| KAGE — The Shadow Blade | Balanced and adaptable swordplay. |
| Ash Gate Katana | Aggressive swordplay and pressure. |
| Tidebound Tachi | Controlled attacks and opening-based combat. |
| Dual Blades | Rapid attacks and follow-ups. |
| Nodachi | Heavy, committed attacks with extended reach. |
| Kusarigama | Sweeping attacks, deception and control. |

Weapons can be collected through progression and victory rewards. Collected weapons can be switched between encounters.

## 🥋 Fighting Stances

Your stance changes how you approach combat.

Shadow Blade features eight stances:

| Stance | Identity |
|---|---|
| Chūdan | Balanced — reliable and adaptable swordplay. |
| Jōdan | Aggressive — powerful overhead attacks. |
| Gedan | Defensive — low attacks and defensive control. |
| Hassō | Counter-focused — rapid counterattacks and follow-ups. |
| Gōgan — Iron Mountain | Strength and defensive resilience. |
| Kagerō — Shadow Flicker | Evasion, deception and misdirection. |
| Mizukage — Flowing Shadow | Fluid defensive movement and openings. |
| Kagebushi — Phantom Deceiver | Feints and deceptive combat techniques. |

Some stances are discovered through special encounters and permanent unlocks.

## 🔥 Weapon–Stance Synergy System

One of Shadow Blade's central features is its weapon–stance combination system.

Different weapons are compatible with different stances.

A compatible combination activates its dedicated synergy moveset.

The system includes:

- Unique basic attacks.
- Distinct attack patterns.
- Different speed and range characteristics.
- Three-step combo chains.
- Special attacks.
- Follow-up strikes.
- Recovery characteristics.
- Defensive properties.
- Technique affinities.

There are **27 compatible weapon–stance combinations**, each with its own defined moveset.

### Compatibility indicators

- 🟢 Green indicates a compatible combination that activates its synergy.
- 🔴 Red indicates an incompatible combination without its synergy bonus.

The objective is to make weapon and stance selection meaningful: choosing a different combination should change how you approach a duel.

## 👹 Enemies, Mini-Bosses and Bosses

Enemies are not simply targets with different health values.

Different fighter types have distinct attack tendencies, combat behaviour and clues.

Mini-bosses introduce additional challenges and can reward players with special techniques, relics and permanent fighting styles.

Some known encounters include:

- Ashen Brute
- Silent Fang
- The Pale Heron
- The Bell Widow
- Ronin of the Ash Gate
- Warden of the Drowned Gate

Major bosses provide important progression rewards, including special weapons.

## 🌏 Regions and Progression

The game is designed around a journey through increasingly dangerous regions.

### Region 1 — Ashen Province

**Stages 1–10**

A harsh opening region where players learn the fundamentals of samurai combat and face increasingly challenging opponents.

The region culminates in the Ronin of the Ash Gate.

### Region 2 — Mistveil Lowlands

**Stages 11–20**

A mysterious region of drowned paths, mist-covered shrines and dangerous warriors.

New enemies, mini-bosses, techniques, relics and the Warden of the Drowned Gate await.

### Region 3 — Obsidian Court

**Stages 21–30**

A planned future region featuring a black-glass citadel, mirror halls and powerful opponents.

### Future — Awakenings

An additional progression system planned beyond Stage 30.

*Planned content is not necessarily available in the current playable version.*

## 🏆 Rewards and Progression

Surviving encounters can provide:

- New weapons.
- Special techniques.
- Relics.
- Consumables.
- Permanent stance unlocks.
- Other run-based rewards.

Some rewards remain available permanently, while others are tied to the current run.

Understanding the difference between permanent progression and temporary rewards is important to long-term survival.

## 🎮 Installation and Setup

Shadow Blade currently runs as a Python terminal game on Windows.

### Requirements

- Windows
- Python 3
- pip
- A terminal that supports the game's interactive interface

### Download the game

1. Open the GitHub repository.
2. Select **Code**.
3. Select **Download ZIP**.
4. Extract the downloaded folder.

**GitHub Repository:**

https://github.com/dragonpwoh01/Shadowblade

### Install dependencies

Open Command Prompt inside the extracted ShadowBlade folder.

Run:

```bash
py -m pip install -r requirements.txt
```

### Launch the game

```bash
py main.py
```

The game opens full-screen. **Click** any choice with the mouse, or press its
**number**, or use the arrow keys / Tab and Enter. **Space** (or a click on the
story) skips text animations, the mouse wheel scrolls the story, and **Ctrl+Q** quits.
Your run status (HP, posture, qi, stats, wounds, items) stays visible on the right.

Prefer the original scrolling version? Run:

```bash
py main.py --classic
```

Use Windows Terminal (or any modern terminal) for mouse support.

## 🛠️ Development

Shadow Blade is built using:

- **Python 3** — Core game implementation.
- **Textual** — Full-screen app with mouse support.
- **Rich** — Panels, colours and text styling.
- **Questionary** — Arrow-key menus for the classic (`--classic`) mode.
- **pytest / unittest** — Testing and regression verification, as used by the project.

The code is split for an eventual move to a 2D engine (Godot):

```
main.py                 start the game
shadowblade/core/       pure game rules + data (no screen code)
shadowblade/ui/         frontend port, animation, duel panels
shadowblade/game.py     run flow and menus
shadowblade/frontends/  textual_app.py (full-screen) and classic.py
tools/                  export_godot_data.py -> data/godot/*.json
docs/ARCHITECTURE.md    how it all fits, and the Godot porting plan
```

### Long-term vision

The current terminal game is the foundation of a much larger project.

The long-term ambition is to evolve Shadow Blade into a polished 2D pixel-art action roguelite.

The intended visual direction draws inspiration from the pixel-art aesthetics of *Samurai Bringer* and *Otherworld Legends*, while maintaining its own world, combat identity and characters.

A future Godot-based presentation layer is being considered.

## 🚧 Development Status

Shadow Blade is an actively evolving project.

The latest reported development milestone includes:

- Six weapon definitions.
- Eight fighting stances.
- Twenty-seven compatible weapon–stance movesets.
- Weapon collection and switching.
- Combo-chain definitions.
- Special attacks and follow-up data.
- Compatibility indicators.
- Permanent stance progression.
- Ashen Province and Mistveil Lowlands content.

Further development includes functional combo-state tracking, cinematic combat presentation, pixel-art animation preparation, future regions and the Awakening system.

Features and availability may change as development continues.

## ❤️ Credits

**SHADOW BLADE: SAMURAI DUELIST**

An independently developed samurai roguelike project.

GitHub: https://github.com/dragonpwoh01/Shadowblade

Thank you for checking out Shadow Blade.

**Read your opponent. Master your stance. Trust your blade.**

*The duel begins when you are ready.* ⚔️
