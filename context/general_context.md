# SHADOW BLADE — General Context / Handoff

Last updated: 28 November 2026 (project state as of the Milestone 1 completion
on 25 November 2026).

This document is a handoff to another agent. It summarises the project, the
architecture, the completed work, the design decisions, the tests, and the
known issues. Read `context/rules.md` first for standing preferences.

`context/AGENTS.md` is intentionally blank.

---

## 1. Current status

**Milestone 1 is complete: Stages 1–20 across two regions.**

- `Ashen Province` — Stages 1–10 (original milestone, preserved).
- `Mistveil Lowlands` — Stages 11–20 (new milestone).
- The game imports and runs.
- Stage 10 victory transitions into Stage 11 instead of ending the run.
- Stage 20 is the current temporary endpoint and shows a completion screen.
- Stages 21–30 and the "Awakening" system are **not** implemented.

No known defects remain from Milestone 1.

## 2. How to run

```powershell
py main.py
```

Dependencies:

```
rich
questionary
```

`requirements.txt` contains exactly those two packages.

## 3. File map

> **Update (Milestone 4):** the code now lives in the `shadowblade/` package.
> `main.py` only picks a frontend; the old `main.py` is `shadowblade/game.py`,
> and the rules files moved to `shadowblade/core/` (combat display code moved
> to `shadowblade/ui/combat_view.py`). See `docs/ARCHITECTURE.md` for the current
> map. The table below describes each module's job and still applies to the new paths.

| File | Responsibility |
|---|---|
| `main.py` | Terminal UI, menus, run flow, region transitions, reward screens, developer/testing shortcuts |
| `combat.py` | All duel rules, enemy intent generation, clues, stances, techniques, items-in-combat, boss phases |
| `content.py` | Static Ashen content plus merged/region tables; imports Mistveil data from `late_content.py` |
| `late_content.py` | Static Mistveil content only (Stages 11–20, mini-bosses, techniques, items, rewards) |
| `run_state.py` | One run's mutable state: stage, health, items, techniques, rewards, regional mini-bosses |
| `progress.py` | Permanent save data (unlocked secret stances) — protected, do not modify |
| `progress.json` | Save file with permanently unlocked stances |
| `AGENTS.md` (root) | Original full project brief |
| `context/rules.md` | Owner preferences and working rules |
| `context/general_context.md` | This handoff document |
| `context/AGENTS.md` | Intentionally blank |

The project is a Git repository at
`https://github.com/gamerarin1-droid/shadow-blade-goon-juice` (forked in
spirit from `dragonpwoh01/Shadowblade`). See `PROJECT_STATUS.md` for
the latest milestones (movesets, animation, tactical combat).

## 4. Architecture overview

### Data flow

```
content.py / late_content.py   (data only)
            ↓
        run_state.py           (progression + rewards)
            ↓
         combat.py             (rules + duel loop)
            ↓
          main.py              (UI + run orchestration)
```

- Content files contain no combat or terminal logic.
- `combat.py` contains no run progression.
- `main.py` contains no combat rules.
- `progress.py` stores only permanent stance unlocks, never run state.

### Region model

`content.py` defines:

- `ASHEN_REGION` — key `ashen`, stages 1–10, mini-boss stage 5, boss stage 10,
  boss reward `ash_gate_katana`, title `ASHEN PROVINCE COMPLETE`.
- `MISTVEIL_REGION` (in `late_content.py`) — key `mistveil`, stages 11–20,
  mini-boss stage 15, boss stage 20, boss reward `tidebound_tachi`,
  title `MISTVEIL LOWLANDS COMPLETE`.
- `REGIONS = [ASHEN_REGION, MISTVEIL_REGION]`
- `TOTAL_STAGES = REGIONS[-1]["end"]` → **20**
- `REGION_NAME` is kept as a compatibility constant (`"Ashen Province"`).
- `region_for_stage(stage)` returns the containing region (falls back to the
  final region for out-of-range values).

Region-aware tables:

- `REWARD_POOLS` → `ashen` (original pool unchanged), `mistveil`.
- `MINIBOSS_RELIC_ORDERS` → `ashen` = `["ashen_heart", "mask_focus"]`,
  `mistveil` = `["reed_sandals", "bell_charm"]`.
- `REGION_BOSS_REWARDS` → region key to blade key.
- `REGION_MINIBOSSES` → `ashen` = `["brute", "fang"]`,
  `mistveil` = `["heron", "widow"]`.

### Stage table

`STAGES` keeps the original 10 Ashen stages first, then
`STAGES.extend(MISTVEIL_STAGES)`.

**Ashen stages (names must never change):**

1. Ashen Ronin
2. Wandering Swordsman
3. Ashen Spearman
4. Bandit Duelist
5. Wandering Swordsman (mini-boss possible)
6. Corrupted Samurai
7. Ashen Spearman Elite
8. Wandering Swordsman Elite
9. Ronin Veteran
10. Ronin of the Ash Gate (major boss)

**Mistveil stages:**

11. Mistbound Wanderer (HP 22)
12. Reed Stalker (HP 23)
13. Lantern Keeper (HP 23)
14. Drowned Spearman (HP 24)
15. Pale Tide Ronin (HP 24; mini-boss possible)
16. Bell-Rope Duelist (HP 25)
17. Bog Ambusher (HP 25)
18. Moonlit Sentinel (HP 26)
19. Tideworn Champion (HP 27)
20. Warden of the Drowned Gate (HP 34, major boss)

### Enemy profiles

Each enemy entry contains:

- `stage`, `name`, `hp`, `kind` (`regular` / `miniboss` / `boss`)
- `fighter` (classification key)
- `weights` — relative preference for `high` / `low` / `heavy` / `feint`
- `tell_schedule` — clue difficulty rotation
- optional `weights_cycle` — rotating weight sets
- optional `phases` — boss phase list
- optional `special` — recurring special attack
- `intel` — one-line hint shown before the fight

`FIGHTER_TYPES` stores reusable style descriptions (name, style, tendencies,
description). Mistveil adds its own types via `FIGHTER_TYPES.update(...)`.
Clues describe style and movement, never the literal next attack, except for
explicit special lines.

### Mini-bosses

Mini-bosses are stored in one `MINIBOSSES` table but each region rolls only
its own pool.

- **Ashen Stage 5** (20% chance, `MINIBOSS_CHANCE = 0.20`): `The Ashen Brute`
  (`brute`) or `The Silent Fang` (`fang`).
- **Mistveil Stage 15** (independent 20% chance): `The Pale Heron` (`heron`)
  or `The Bell Widow` (`widow`).

`RunState` keeps **separate** rolls:

- `stage5_miniboss` — preserved name/behaviour.
- `stage15_miniboss`.

`set_miniboss_encounter(region_key, key)` lets the Ashes testing menu force a
mini-boss. `region_miniboss(region_key)` reads the value.

Mini-boss rewards always give:

- their technique (or refresh its charges if already known),
- a guaranteed useful relic/item, never nothing.

`MINIBOSS_STANCE_UNLOCKS` in `combat.py` maps mini-boss keys to permanent
stances. Only the Ashen mini-bosses unlock stances:

- `brute` → `Gogan`
- `fang` → `Kagero`

Mistveil mini-bosses intentionally do not add new permanent stances.

### Boss phases

The Stage 20 boss uses a data-driven phase system:

- `phases` list, each with `name`, `min_health_pct`, `weights`,
  `tell_schedule`, and optional `special`.
- Health thresholds: `The Still Ford` ≥ 65%, `Mist Divides` ≥ 30%,
  `Black Water` below 30%.
- Specials:
  - `Drowning Sweep` — low attack, every 4th phase turn, +2 bonus damage.
  - `Black Water Rise` — heavy attack, every 3rd phase turn, +2 bonus damage.

`combat.py` helpers:

- `phase_index_for_health(enemy_health, max_health, phases)`
- `build_phase_turns(enemy, rng, length=40)`
- `apply_special_turns(turns, special)` — also used for top-level mini-boss
  specials.
- `show_phase_transition(enemy, phase, opening=False)` — displays
  `THE DUEL OPENS` on the first phase and `PHASE SHIFT` on later phases.

Special bonus damage is applied **only when the attack actually lands**. A
correct read takes no bonus.

### Techniques

Base techniques (Ashen):

- `iron_reversal` — Iron Reversal: 2 charges; counters high/low for 10 with
  no retaliation; a heavy charge breaks it.
- `phantom_step` — Phantom Step: 2 charges; evades any attack and opens a safe
  Iaido (+6 damage).

Mistveil techniques:

- `still_water` — Still Water: 2 charges; counters a low sweep for 12 with no
  retaliation and grants an opening; high or heavy breaks it for 3.
- `mist_step` — Mist Step: 2 charges; evades high and low and grants an
  opening; a heavy charge hits for 4.

Technique action names map back to data keys through `TECHNIQUE_ACTIONS`.
`available_actions()` adds unlocked techniques with charges to the combat menu.

### Items and bonuses

Consumables:

- Healing Elixir — +5 HP, stack 3
- Spirit Elixir — +1 technique charge, stack 3
- Mist Tonic — +7 HP, stack 2

Charms:

- Jade Protection — first hit each duel reduced by 2
- Warrior's Resolve — first successful counter each duel +2

Relics:

- Ashen Heart — +2 HP after every victory
- Mask of Focus — first successful counter each duel +3
- Reed Sandals — each duel, first Feint cannot be read
- Bell Charm — each duel, enemy's first feint follow-up loses its bonus

Blades:

- Ash Gate Katana — Dash Slash +2 (Stage 10 boss reward)
- Tidebound Tachi — Iaido from an opening +2 (Stage 20 boss reward)

Bonuses (not inventory):

- Sharpened Edge — banks +2 on next successful attack (max 3); at max, heals 1
- Iron Will — restores 2 HP; at full health, banks Sharpened Edge
- Focused Mind — restores 1 technique charge; at full, banks Sharpened Edge

### Stances

Public:

- `Chudan` — first clean parry while wounded restores 1 HP
- `Jodan` — Iaido +3; failed parries take +2
- `Gedan` — first failed parry takes 3 less; no attack bonus
- `Hasso` — parry counters +2; opening Iaido +2 extra

Permanent secret stances (unlocked by Ashen mini-bosses, saved by
`progress.py`):

- `Gogan` — heavy charge damage −2; parry counters −2; opening Iaido +2
- `Kagero` — two safe Feint openings; enemy feint follow-ups lose bonus;
  opening Iaido −2

Keys are ASCII for save compatibility; labels carry accents (e.g. `GŌGAN`,
`KAGERŌ`).

### Combat balance constants (current)

| Constant | Value |
|---|---|
| Player max HP | 15 |
| Default enemy max HP | 20 |
| Light attack damage | 5 |
| Heavy attack damage | 8 |
| Parry counter damage | 7 |
| Dash Slash damage | 4 |
| Iaido base / opening bonus | 7 / +6 |
| Iaido unopened self-damage | 3 |
| Iaido into heavy self-damage | 6 |
| Repeated Iaido penalties | −3 damage / +3 self |
| Iron Reversal damage | 10 |
| Still Water success / failure | 12 / 3 |
| Mist Step heavy damage | 4 |
| Feint punish threshold | 3 consecutive |
| Safe Feint openings | 1 (Kagero: 2) |
| Enemy feint follow-up bonus | +2 (Widow: +3) |
| Jade / Resolve / Mask / Edge | 2 / 2 / 3 / 2 |
| Katana Dash bonus | +2 |
| Tachi opening-Iaido bonus | +2 |
| Healing Elixir / Mist Tonic | +5 / +7 |

## 5. Game flow (`main.py`)

1. `show_title()` + `show_instructions()`.
2. Prompt: "Enter the Ashen Province?" → Begin the run / Quit.
3. `choose_stance()` — public stances always; secret stances only if present
   in the permanent save.
4. Create `RunState(stance)`.
5. `play_run(state)` loop:
   - Determine `state.current_region()`.
   - If at a region's first stage and stage > 1, show
     `show_region_introduction(region)` (this is how Stage 11 gets the
     Mistveil introduction).
   - Show stage banner (`region name — Stage X of 20`).
   - Show enemy introduction (`intel` + fighter style).
   - `preparation_menu()`: Continue, View inventory, Speak to the Ashes
     (only at Stages 1/5/15 or after unlock), Quit.
   - `conduct_fight()` → `combat.play_fight()` → store result.
   - Heal from Ashen Heart if owned.
   - On boss victory:
     - Grant the region's boss blade via `grant_boss_reward()`.
     - If `stage >= TOTAL_STAGES` (20): mark `completed`, end run.
     - Otherwise announce the blade, advance to the next stage, continue.
   - On mini-boss victory: grant technique + guaranteed reward; unlock the
     permanent stance if the mini-boss maps to one.
   - On regular victory: `choose_reward()` (three choices).
   - Advance stage.
6. On completion: `show_completion(state)` — region-aware title, story and
   reward. Mistveil marks itself as a temporary milestone ("future update").
7. On defeat: `show_run_defeat(state)` — run resets, permanent stances remain.
8. Offer Restart Run / Quit.

### Testing and developer shortcuts

- **Ashes teleport word**: `aarav` (`STAGE_TELEPORT_WORD`).
  Unlocks teleport and allows entering any stage 1–20.
- Entering Stages 5 or 15 while teleporting opens an encounter menu:
  - Normal encounter
  - The two regional mini-bosses
- **Developer code**: `pookie` (`DEVELOPER_CODE`) at the Ashes prompt opens
  the developer panel. It can restore health, grant items, and end a run in
  defeat. Preserve it.
- The Ashes option is visible at Stages 1, 5, 15, or after `aarav` unlock.

## 6. Completed work history

### Milestone 1 (Stages 11–20) — completed 25 Nov 2026

1. **Content split**
   - Kept the original 10 stages in `content.py`, untouched.
   - Created `late_content.py` with all Mistveil data.
   - Added region model, merged tables, regional reward/relic/boss mappings,
     and `TOTAL_STAGES = 20`.

2. **Run state**
   - Added independent per-region mini-boss rolls (`stage5_miniboss` preserved,
     new `stage15_miniboss`).
   - Added `current_region()`, `region_miniboss()`,
     `set_miniboss_encounter()`, `grant_boss_reward()`, region-aware
     `reward_choices()` and `choose_miniboss_item()`.
   - Added combat-bridge flags: `reed_sandals`, `bell_charm`,
     `tidebound_tachi`.

3. **Combat integration**
   - Added Mistveil techniques and item effects.
   - Wired boss phases and specials into `play_fight()`.
   - Added Reed Sandals, Bell Charm, Tidebound Tachi behaviour.
   - Added Pale Heron and Bell Widow mechanics.
   - Preserved the non-phase enemy path so Stage 1–10 behaves exactly as before.

4. **Main flow**
   - Stage 10 → Stage 11 transition with region introduction.
   - Region-aware banners and completion screens.
   - Stage 15 encounter selection via Ashes.
   - Stage 20 Tidebound Tachi and temporary completion screen.
   - Preserved `aarav`, Stage 5 mini-boss selection, Pookie, and save data.

### Import repair (interruption recovery)

An earlier interruption left `content.py` importing
`MISTVEIL_MINIBOSS_RELIC_ORDER`, but `late_content.py` defines
`MISTVEIL_RELIC_ORDER`. This broke every import. The two references in
`content.py` were corrected to `MISTVEIL_RELIC_ORDER`.

Current names:

- `late_content.py` defines `MISTVEIL_RELIC_ORDER = ["reed_sandals", "bell_charm"]`.
- `content.py` imports it and maps `"mistveil": MISTVEIL_RELIC_ORDER`.

## 7. Tests

Temporary test files (not part of the project):

- `C:\Users\ASUS\AppData\Local\Temp\opencode\test_ashen.py` — original
  351-check Ashen suite. **Currently fails at its first obsolete assertion**
  (`ten stages exist`), because it still expects 10 stages.
- `C:\Users\ASUS\AppData\Local\Temp\opencode\test_ashen_regression_slice.py` —
  Stage 1–10 regression slice (130 checks). Only obsolete expectations were
  updated: stage count 20, Stage 10 no longer completes the run, and the old
  Ashes menu label. All combat assertions unchanged. **Passes 130/130.**
- `C:\Users\ASUS\AppData\Local\Temp\opencode\test_mistveil_combat.py` —
  focused Mistveil combat checks. **Passes 20/20.**
- `C:\Users\ASUS\AppData\Local\Temp\opencode\test_mistveil_main.py` —
  focused main-flow checks. **Passes 24/24.**
- `C:\Users\ASUS\AppData\Local\Temp\opencode\test_ashes_menu.py` — focused
  Ashes menu suite from an earlier task.

A simulated full 20-stage `main()` flow also passed: all stages fought in
order, both blades awarded, Mistveil banner/introduction/completion shown,
`state.completed` only at Stage 20.

Test command pattern:

```powershell
$env:PYTHONIOENCODING="utf-8"
$env:SHADOWBLADE_PROGRESS_FILE="$env:TEMP\opencode\progress_test.json"
Remove-Item -ErrorAction SilentlyContinue $env:SHADOWBLADE_PROGRESS_FILE
py "$env:TEMP\opencode\test_...py"
```

`progress.py` supports the `SHADOWBLADE_PROGRESS_FILE` environment variable
so tests never touch the real `progress.json`.

Syntax check:

```powershell
py -c "import ast, pathlib; ast.parse(pathlib.Path('main.py').read_text(encoding='utf-8')); print('OK')"
```

## 8. Known issues / outstanding work

1. **Original full test suite is obsolete, not broken.** `test_ashen.py`
   still asserts 10 stages and Stage 10 completing the run. Its expectations
   need updating (test file only). The 130-check regression slice already
   covers the same Stage 1–10 behaviour with corrected expectations.
2. **Stages 21–30 are not implemented.** The long-term plan calls for a third
   region, the "Obsidian Court", and an Awakening system. The Stage 20
   completion screen explicitly says the road beyond awaits a future update.
3. **No known functional defects** in Milestone 1.
4. `build_phase_turns()` passes `rng` through to `build_enemy_turns()`; if
   called directly with `rng=None` it would fail. `play_fight()` always
   supplies its RNG, so this is not currently triggered. Guard it only if a
   real caller needs a default.

## 9. Important invariants to preserve

- Stage 1–10 names, order, stats, rewards, mini-boss pool and combat values
  must not change.
- Stage 5 mini-boss chance remains 20% with only `brute` / `fang`.
- Stage 15 mini-boss chance is independent and uses only `heron` / `widow`.
- `progress.py` and permanent stance save data must remain untouched.
- `aarav` teleport, `pookie` developer panel, and the Ashes menu must remain.
- Stage 1–10 must never show Mistveil introductions, phases, or Mistveil
  rewards.
- Special attacks are telegraphed and only add bonus damage on a failed read.
- One consumable per duel, reset every fight.
- Unique relics never duplicate.
- Region rewards come from the region's own pool.

## 10. Useful resume points

- **To continue the game:** start Milestone 2 (Stages 21–30, Obsidian Court).
  Requires explicit owner approval. Follow the same pattern used for
  Mistveil: new data file, region entry, merged tables, run-state support,
  combat features, main-flow updates, focused + regression tests.
- **To clean up tests:** update `test_ashen.py`'s obsolete 10-stage and
  Stage 10 completion expectations so the original suite passes again.
- **To verify the project quickly:** import all modules, run the 130-check
  regression slice, the 20 combat checks, and the 24 main-flow checks.

## 11. Environment notes

- Platform: Windows, PowerShell.
- Python command used: `py`.
- Use `$env:PYTHONIOENCODING="utf-8"` when printing accented stance labels.
- Temporary directory preferred for tests:
  `C:\Users\ASUS\AppData\Local\Temp\opencode`.
- Git repository with a GitHub remote; commit stable states.
