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

1. Wire combo chains into turn state (action-sequence tracking and
   finisher effects) with regression tests.
2. Add weapon-specific enemy reactions and weapon acquisition events.
3. Build a presentation adapter that maps `presentation_keys()` to a 2D
   engine without changing combat rules.
