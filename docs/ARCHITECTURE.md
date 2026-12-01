# Shadow Blade — architecture

The code is split so the **game** (rules, numbers, content) never depends
on the **screen** (terminal, full-screen app, or a future Godot scene).

```
main.py                         start here: py main.py  (or --classic)
requirements.txt
progress.json / settings.json   saved progress + presentation settings

shadowblade/
  core/                         PURE GAME LOGIC — no rich / questionary / textual
    combat.py                   exchange rules (resolve_turn), clues, stances, items
    styles.py                   the 111 martial arts: rarities, classes, signatures
    tactics.py                  initiative, posture, qi, adaptation, range,
                                strings, reading, injuries, clashes, stats
    duel.py                     one fight, turn by turn (Duel); talks to a ui adapter
    content.py, late_content.py enemies, regions, items, rewards
    movesets.py, synergies.py   weapons, weapon x stance movesets
    run_state.py                one run: HP, stage, items, stats, wounds
    progress.py, settings.py    save files
  ui/                           PRESENTATION SHARED BY FRONTENDS
    port.py                     THE frontend interface (print / select / text / status)
    animation.py                typewriter text, separators, combat beats
    combat_view.py              duel panels + DuelView (the duel's ui adapter)
    style_view.py               style cards, opening roll, scrolls, switching
  game.py                       run flow: title, stances, stages, rewards, menus
  frontends/
    textual_app.py              full-screen app: mouse buttons, log, sidebar
    classic.py                  original scrolling terminal + arrow menus

tools/export_godot_data.py      dumps every core table to data/godot/*.json
data/godot/                     generated JSON for Godot (do not hand-edit)
tests/                          unit tests: py -m unittest discover -s tests -t .
```

## The two seams

1. **Frontend port** (`shadowblade/ui/port.py`). Game code only calls
   `console.print`, `select`, `text`, `show_status`. A frontend decides
   what that looks like. Adding a new frontend never touches game code.
2. **Duel ui adapter** (`Duel(..., ui=...)`). The duel loop asks its ui
   object for exactly these things:

   | method | purpose |
   | --- | --- |
   | `choose(prompt, choices)` | pick an action (returns a string) |
   | `choose_clash()` | `"Push"`, `"Slip"` or `"Yield"` |
   | `ask_consumable(items, hp, max_hp, techniques)` | consumable menu |
   | `note(text, color)` | one line of narration |
   | `phase(enemy, phase, opening)` | boss phase banner |
   | `enemy_panel(...)`, `offence_panel(...)`, `string_panel(...)`, `player_panel(...)` | panels |
   | `exchange(turn, action, result, intent)` | show one resolved exchange |

   `DuelView` implements it for the terminal frontends, `QuietUI` for tests.
   Results carry animation ids from `movesets.py` (e.g. `nodachi_jodan/attack_1`)
   for a sprite frontend to play.

## Moving to Godot

Godot runs GDScript, not Python, so the plan is:

1. **Data**: run `py tools/export_godot_data.py` and copy `data/godot/`
   into the Godot project (`res://data/`). Every balance number, enemy,
   clue, weapon, stance and tactical constant is in those files.
2. **Rules**: port `shadowblade/core/` to GDScript, one file each
   (`combat.gd`, `tactics.gd`, `duel.gd`, `run_state.gd`). These modules
   have no screen code, so they translate almost line by line. Use the
   Python unit tests as the checklist: each test is a rule the port must keep.
3. **Screens**: build Godot scenes that play the role of the frontend
   port and `DuelView`: buttons for `choose`, a log/label for `note`,
   sprites driven by the animation ids.

Rule of thumb for new code: if it decides **what happens**, it goes in
`core/` and must not import rich, questionary or textual. If it decides
**how it looks**, it goes in `ui/` or `frontends/`.
