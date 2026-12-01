# SHADOW BLADE — PROJECT STATUS

Last updated: 2026-11-29
Backup remote: `https://github.com/dragonpwoh01/Shadowblade.git`

## Current build

- Terminal game: `py main.py`
- Tests: `py -m unittest discover -s tests -t .`
- Regions implemented: Ashen Province (Stages 1–10) and Mistveil Lowlands
  (Stages 11–20). Obsidian Court and Awakenings are intentionally not
  implemented yet.
- Save file: `progress.json` (permanent stance unlocks only). No save
  format changes were made in this milestone.

## Completed before this milestone (commit 31a73bb)

- Six weapon definitions and eight stances.
- Weapon–stance compatibility matrix with 🟢 / 🔴 indicators.
- Synergy data for compatible pairs, with bonus fields.
- In-run weapon collection list, equip/switch menu, and boss weapons.
- Full Stage 1–20 combat, techniques, mini-bosses and rewards.

## Milestone 1 — Unique weapon–stance movesets (this milestone)

New module `movesets.py` is pure data + helpers with no terminal imports.
Every one of the 27 compatible pairs owns a distinct style:

- basic attack name, speed tier, range tier and strike pattern
- three-step combo chain
- special attack and follow-up attack
- recovery and defensive character
- technique affinity
- presentation hooks (animation/effect IDs only, no drawing)

### Mechanical style traits

These change *how* a style fights, not just its damage number:

| Trait | Effect |
| --- | --- |
| `deflect` | Removes damage from a wrong parry read |
| `dash_evades_heavy` | Dash Slash slips a Heavy Charge with no damage |
| `extra_safe_feint` | Adds safe Feint openings per duel |
| `draw_guard` | Reduces the self-damage of an unopened Iaido |
| `follow_up_damage` | Adds a named follow-up strike after a parry |
| `technique_bonus` | Changes Iron Reversal / Still Water damage |

Incompatible pairs get **no** moveset and **no** traits, so they can never
silently receive a style bonus.

### Weapon collection and switching

- Dual Blades, Nodachi and Kusarigama can now be claimed as victory
  rewards and are added to the run's collected weapons.
- Claiming a weapon does not auto-equip it.
- Switching weapons between duels changes only `equipped_weapon`:
  health, stage, enemy phase, technique charges, items, Sharpened Edge
  and progression are untouched.
- Boss blades (Ash Gate Katana, Tidebound Tachi) keep their scripted
  rewards.

### Compatibility matrix

| Weapon | Compatible stances |
| --- | --- |
| KAGE | Chudan, Jodan, Gedan, Hasso, Gogan, Kagero, Mizukage, Kagebushi |
| Ash Gate Katana | Chudan, Jodan, Hasso, Gogan |
| Tidebound Tachi | Chudan, Hasso, Mizukage, Kagero |
| Dual Blades | Hasso, Kagero, Mizukage, Kagebushi |
| Nodachi | Jodan, Gogan, Hasso |
| Kusarigama | Gedan, Kagero, Mizukage, Kagebushi |

### Example identities

- **Chudan + KAGE — Balanced Shadow**: steady center-line cuts, small
  deflection, reliable counters.
- **Jodan + Nodachi — Heaven-Splitting Cleave**: slow, very long reach,
  heavy follow-up, long recovery, no deflection.
- **Hasso + Dual Blades — Twin-Fang Counter**: very fast, short reach,
  double follow-up, Dash Slash evades Heavy Charges.
- **Gedan + Kusarigama — Chain Entangle**: low sweeps, extra safe Feints,
  deflection and a stronger Still Water.

## Milestone 2 — Cinematic terminal UI and animation system

New modules:

- `animation.py` — reusable `Animator` with typewriter text, timed beats,
  animated separators, skippable introductions, short combat flourishes,
  a loading reveal and a shared arrow-key menu style.
- `settings.py` — presentation preferences in `settings.json` (ignored by
  Git). Unlocks still live only in `progress.json`; no save change.

### Presentation options

The main menu now offers **Presentation settings**:

- Speed: Cinematic, Normal, Fast or Instant.
- Animations: On/Off.
- Reduced motion: On/Off (prints everything, no delays).

Any key skips the rest of a stage introduction. Combat messages use a
faster reveal rate than atmosphere text, and the action menu never waits
on an animation.

### Screen flow

- Title and instructions reveal in sequence.
- Each encounter is staged: region/stage atmosphere → enemy reveal →
  fighter identity → scout intelligence → preparation menu.
- Region, boss reward, mini-boss spoils, permanent stance unlock,
  inventory, completion and death screens use separators and staged
  reveals instead of instant dumps.
- Combat adds short `PARRY`, `HIT`, `DASH`, `IAIDO`, `COUNTER`,
  `HEAVY CHARGE` and `READ` beats, plus an animated victory/defeat close.
- Weapon and reward menus keep the 🟢 / 🔴 indicators and use the shared
  menu styling.

### Windows and performance

- `sys.stdout`/`sys.stderr` are switched to UTF-8 with replacement on
  startup; unencodable separator/emoji characters fall back to ASCII.
- No new third-party dependencies. No full-screen redraw loop.
- Combat, rewards and progression logic were not changed.

## Milestone 5 — 111 martial arts styles

The game is no longer samurai-only. `shadowblade/core/styles.py` adds:

- **111 styles**: real arts (Muay Thai, Wing Chun, Judo, BJJ, Capoeira,
  Kalaripayattu...), murim/wuxia sects (Mount Hua Plum Blossom Sword,
  Shaolin Diamond Body, Wudang Taiji Sword, Eighteen Dragon-Subduing Palms,
  Namgung Heavenly Emperor Sword...), and manga-inspired originals.
- **Rarities**: Common 30, Uncommon 25, Rare 22, Epic 16, Legendary 10,
  DEMON KING 4 / ASURA 4 (same top tier). Rarity gives stat points, HP,
  flat damage and signature strength (power 1-4).
- **Classes**: Tank, Heavy Hitter, Duelist, Speedster, Counter Master,
  Trickster, Qi Master. Each sets combat modifiers (guard, poise, dash,
  heavy, counter, qi, surge, tempo, evasion, read...) and the stance rule-set.
- **Signature arts**: 15 mechanics (bloom, iron body, rage, drain, flow,
  crusher, first strike, clash master, insight, momentum, counter storm,
  fortress, shadow feint, dominion, asura frenzy), each named per style.
- **Weapons**: styles bring their weapon family. New weapons: Bare Hands,
  Broad Dao Saber, War Spear, Iron-Capped Staff.
- **Flow**: start = pick 1 of 3 weighted-random styles; mini-bosses offer 2
  scrolls, bosses 3; switch learned styles between fights; a codex on the
  title screen lists all 111. Secret-stance unlocks are replaced by scrolls.
- Simulated random-play win rates rise with rarity: Common ~56%,
  Legendary ~69%, Demon King/Asura ~75%.
- Tests: **114 pass** (25 new style tests).

## Milestone 4 — Full-screen app, mouse support, Godot-ready layout

- **New UI** (`shadowblade/frontends/textual_app.py`, Textual): full-screen
  window with a scrolling story/combat log, a live status sidebar (HP,
  posture, qi, range, wounds, stats, techniques, pack) and clickable choice
  buttons. Number keys, arrows/Tab + Enter, mouse wheel, Space to skip text,
  Ctrl+Q to quit. Crashes are written to `crash.log` instead of vanishing.
- **Classic mode** kept: `py main.py --classic`.
- **Reorganized** into a package:
  - `shadowblade/core/` pure rules and data. A test fails if anything in it
    imports rich, questionary, textual or UI modules.
  - `shadowblade/ui/port.py` is the single frontend interface (print, select,
    text, status). Game code never touches a terminal directly.
  - `shadowblade/ui/combat_view.py` holds duel panels and `DuelView`.
  - `shadowblade/game.py` is the run flow (formerly `main.py`).
- **Godot prep**: `py tools/export_godot_data.py` writes all 163 core tables
  (numbers, enemies, clues, weapons, stances, tactics) to `data/godot/*.json`.
  `docs/ARCHITECTURE.md` describes the porting plan.
- `progress.py` / `settings.py` still save `progress.json` / `settings.json`
  at the project root (only their path lookup changed, for the move).
- Tests: **89 pass**, including a mouse-click test of the Textual app.

## Milestone 3 — Tactical combat (nine systems)

The duel used to be one loop: read the clue, pick the answer. It is now
a two-sided fight. New modules:

- `tactics.py` — pure rules for all nine systems (no terminal code).
- `duel.py` — the duel loop (`Duel`), split into defence turns, offence
  turns, attack strings and clashes. All input/output goes through a UI
  object: `TerminalUI` for the game, `QuietUI` for scripted tests.
- `combat.play_fight()` keeps its signature and now delegates to `Duel`.
  `resolve_turn()` and every original rule, item and stance are unchanged.

| # | System | How it works |
| --- | --- | --- |
| 1 | Initiative | A clean parry, counter, feint opening, clash win or fully read string gives you the tempo. On your tempo you attack (Strike High / Strike Low / Heavy Blow / Pressing Feint, or Iaido from an opening) and he picks a guard, evade or counter. Max 3 offence turns in a row. |
| 2 | Posture | Second bar for both sides. Fill his to shatter his guard and unlock **Execution**. Fill yours and you stagger: next clue is hidden and techniques are locked. Posture recovers 1 per unpressured turn. |
| 3 | Qi | Pool = 4 + 2×Spirit. **Qi Surge** (2 qi) empowers the next landing hit (+3 dmg, +2 posture). On empty qi you can force it, risking **qi deviation** (backlash + smaller pool). **Regulate Breath** restores qi and posture but leaves you undefended. |
| 4 | Adaptation | Enemies track your recent actions. Lean on one answer and he shifts his attacks (or guards) to punish it. Bosses notice after 2 of 4, regulars after 3 of 4. |
| 5 | Range | Close / Mid / Far. Weapons hit +1 at their band and −2 two bands off (Kusarigama: any band). Dash Slash closes in, **Step Back** opens up; enemies pull toward their own band and hit +1 there. |
| 6 | Strings | From turn 3, foes may chain 2 strikes (bosses up to 3). Later strikes use ambiguous clues. Answer from Parry High/Low, Dash Slash, Step Back. A clean string gives tempo, qi and posture damage. |
| 7 | Reading | Perception vs enemy Deception. −1: reliable clues blur. −2: clues may lie (you are warned). +1/+2: insight on ambiguous/deceptive clues and on his guard during your tempo. |
| 8 | Injuries | Strike High wounds his arm (weaker hits), Strike Low his leg (no evasion, no repositioning). Heavy hits wound your arm, sweeps your leg. Your wounds persist between duels; healing items close one, a boss victory closes all. |
| 9 | Clashes | An unopened Iaido into a committed cut, or an attack into his counter, becomes a clash: Push > Slip > Yield > Push. Same choice → Strength vs his power. |

### Stats

`RunState.stats` = Strength, Perception, Spirit (start at 1, cap 6). After
every boss and mini-boss victory the player trains one stat by 1. Stats
are run-only; `progress.json` is unchanged.

### Open-world hook

`player_state["encounter"]` already supports `"ambush"` (you start with
the initiative and he starts with 3 posture damage) and `"caught"` (you start
with 3 posture damage at the wrong range). `player_state["range"]` sets the
starting band. The future open world only needs to pass these in.

### Tests and balance

- `tests/test_tactics.py`: 52 tests covering each system, stats, wound
  persistence and full scripted duels against every enemy.
- Total: **85 tests pass**.
- 3,000 random simulated duels (all enemies, weapons, stances, encounters)
  finished without errors. With random play, default stats and no items,
  the win rate is 47% (the old combat: 50%).

## Tests

`tests/test_movesets.py` covers:

- coverage: every compatible pair has a moveset; incompatible pairs do not
- required fields and unique presentation keys
- 🟢 / 🔴 indicators updating with weapon and stance
- deflect, heavy-charge evasion, follow-up, guarded draw and technique
  affinity actually changing `resolve_turn` results
- weapon claiming, duplicate prevention, and switching preserving health,
  stage, techniques and Sharpened Edge
- consumables still work after the weapon context change (regression fix
  for a pre-existing `NameError` in `apply_consumable`)

`tests/test_animation.py` covers:

- instant, reduced-motion and animations-off modes never sleep
- normal speed animates and still prints the complete text
- any key skips the rest of an introduction
- separator width, terminal-safe fallbacks and non-mutating combat beats
- settings defaults, round trip, invalid values and env override

Result at commit time: **33 tests passed**.

Additional manual smoke checks (instant mode, StringIO console): title,
instructions, encounter intro, inventory, boss reward, completion,
mini-boss spoils, weapon menu, reward menu and a full fight all completed
without errors. Arrow-key navigation still uses the existing Questionary
prompts; real keypress navigation was not automated in this environment.

## Deliberately deferred

- Stateful combo-step tracking (combo chains are authored and displayed,
  but the turn engine does not yet count action sequences).
- Boss-specific special-attack reactions beyond the data hooks.
- Pixel-art / Godot frontend. `presentation_keys()` returns IDs such as
  `nodachi_jodan/attack_1`; no terminal animation is faked.
- Obsidian Court (Stages 21–30) and the Awakening system.
- True colour fades: terminals limit this, so transitions use reveals,
  separators and beats instead of flicker-prone redraw loops.

## Next milestones

1. Feed open-world approach (facing, position) into `encounter`/`range`.
2. Wire combo chains into turn state (action-sequence tracking and
   finisher effects) with regression tests.
3. Add weapon-specific enemy reactions and weapon acquisition events.
4. Build a presentation adapter that maps `presentation_keys()` to a 2D
   engine without changing combat rules.
