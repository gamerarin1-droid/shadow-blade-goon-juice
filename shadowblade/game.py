"""Shadow Blade: Martial Duelist — Ashen Province and Mistveil Lowlands.

A run through twenty stages across two regions. Start the game with:  py main.py
"""

from rich.panel import Panel

from shadowblade.core.combat import (
    ACTION_HELP,
    MINIBOSS_STANCE_UNLOCKS,
    SECRET_STANCE_ORDER,
    STANCES,
    STANCE_ORDER,
    play_fight,
)
from shadowblade.core.content import (
    BONUSES,
    FIGHTER_TYPES,
    ITEMS,
    ITEM_ORDER,
    MINIBOSSES,
    REGIONS,
    REGION_MINIBOSSES,
    TECHNIQUES,
    TOTAL_STAGES,
    region_for_stage,
)
from shadowblade.core.progress import load_unlocked_stances, save_unlocked_stances, unlock_stance
from shadowblade.ui import port
from shadowblade.ui.animation import animator
from shadowblade.ui.combat_view import DuelView
from shadowblade.ui.style_view import (
    choose_starting_style,
    offer_style_scroll,
    rarity_tag,
    style_card,
    switch_style_menu,
)
from shadowblade.core import styles as style_data
from shadowblade.ui.port import console
from shadowblade.core.movesets import moveset_summary
from shadowblade.core.run_state import RunState
from shadowblade.core.tactics import INJURY_TEXT, STAT_LABELS, TACTICAL_HELP
from shadowblade.core.settings import VALID_SPEEDS, load_settings, save_settings
from shadowblade.core.synergies import (
    WEAPONS,
    format_weapon_compatibility,
    get_synergy,
    is_compatible,
)


# Admin shortcut word.
ADMIN_CODE = "exodia"


def reward_data(key):
    """Return item or bonus data for any reward key."""
    if key in ITEMS:
        return ITEMS[key]
    return BONUSES[key]


def show_title():
    """Draw the starting screen as a short cinematic title."""
    animator.screen_clear(console)
    animator.separator(console, "═", "red")
    animator.type_line(console, "SHADOW BLADE", "bold red", slow=True)
    animator.type_line(console, "MARTIAL DUELIST", "bold white", slow=True)
    animator.type_line(
        console, "111 martial arts. One blade of fate.", "gold1",
    )
    animator.beat(0.3)
    animator.type_line(
        console,
        "Ashen Province & Mistveil Lowlands — Twenty Stages",
        "dim",
    )
    animator.separator(console, "═", "red")


def show_instructions():
    """Explain the combat rules in a short, readable panel."""
    console.print()
    animator.section(
        console,
        "How to duel",
        "Read the tell. Commit to the answer.",
        "cyan",
    )
    animator.type_line(
        console,
        "Each turn his behaviour hints at his next cut. Read the tell, then choose.",
        "white",
        rate=0.7,
    )
    animator.type_line(
        console,
        "Three clean parries will cut most foes down. Three mistakes will kill you.",
        "white",
        rate=0.7,
    )
    animator.type_line(
        console,
        "A blade that flickers forward and withdraws is a feint: do not parry it — "
        "cut into it.",
        "yellow",
        rate=0.7,
    )
    console.print()
    animator.beat(0.2)

    for name, description in ACTION_HELP:
        console.print(f"  [bold white]{name}[/bold white] — [dim]{description}[/dim]")

    region_lines = "   ".join(
        f"[bold red]{region['name']}[/bold red] "
        f"[dim]({region['start']}-{region['end']})[/dim]"
        for region in REGIONS
    )
    console.print(f"\nRegions: {region_lines}")
    console.print("[dim]Unlocked techniques appear in your combat menu while charges remain.[/dim]")

    console.print("\n[bold cyan]The deeper duel[/bold cyan]")
    for name, description in TACTICAL_HELP:
        console.print(f"  [bold white]{name}[/bold white] — [dim]{description}[/dim]")


def choose_stance(unlocked=None):
    """Show the base stances plus any permanent secret unlocks."""
    if unlocked is None:
        unlocked = load_unlocked_stances()

    stance_keys = list(STANCE_ORDER)
    for key in SECRET_STANCE_ORDER:
        if key in unlocked:
            stance_keys.append(key)

    console.print()
    animator.section(
        console,
        "Choose your stance",
        "Your stance lasts the whole run. It cannot be changed between stages.",
        "cyan",
    )

    for stance_key in stance_keys:
        stance = STANCES[stance_key]
        if stance.get("secret"):
            secret_note = "\n[bold yellow](permanent secret stance)[/bold yellow]"
        else:
            secret_note = ""
        console.print(Panel(
            f"[dim]{stance['summary']}[/dim]\n[white]{stance['passive']}[/white]"
            f"{secret_note}",
            title=f"[bold white]{stance['label']}[/bold white]",
            border_style="yellow" if stance.get("secret") else "grey37",
            padding=(0, 2),
        ))

    labels = [STANCES[key]["label"] for key in stance_keys]
    choice = port.select(
        "Take your stance:",
        choices=labels
    )

    if choice is None:
        return None
    for stance_key in stance_keys:
        if STANCES[stance_key]["label"] == choice:
            return stance_key
    return None


def show_stage_banner(state, enemy, gate=None):
    """Scene 1-2: atmosphere, stage, then the enemy reveal."""
    kind = enemy.get("kind", "regular")
    if kind == "boss":
        kind_text, kind_style = "MAJOR BOSS", "bold red"
    elif kind == "miniboss":
        kind_text, kind_style = "MINI-BOSS", "bold yellow"
    else:
        kind_text, kind_style = "ENEMY", "white"

    region = state.current_region()
    console.print()
    animator.separator(console, "═", "red", gate=gate)
    animator.type_line(
        console,
        "Press any key to skip the introduction.",
        "dim",
        gate=gate,
    )
    animator.type_line(
        console, region["name"].upper(), "bold red", gate=gate, slow=True
    )
    animator.type_line(
        console, f"Stage {state.stage} of {TOTAL_STAGES}", "dim", gate=gate
    )
    animator.beat(0.25, gate=gate)
    animator.type_line(
        console, region.get("tagline", ""), "italic white", gate=gate
    )
    animator.beat(0.3, gate=gate)
    animator.type_line(
        console, "A shadow emerges from the smoke...", "dim", gate=gate
    )
    animator.beat(0.4, gate=gate)
    animator.type_line(
        console, enemy["name"].upper(), "bold white", gate=gate, slow=True
    )
    animator.type_line(console, kind_text, kind_style, gate=gate)
    animator.type_line(
        console,
        f"Enemy HP {enemy['hp']}   |   Your HP {state.health}/{state.max_health}",
        "dim",
        gate=gate,
    )
    animator.separator(console, "═", "red", gate=gate)


def show_region_introduction(region, gate=None):
    """Introduce a new region without revealing any future fights."""
    console.print()
    animator.section(
        console,
        "A new region",
        "The land changes. You do not.",
        "cyan",
        gate=gate,
    )
    animator.type_line(
        console, region["name"], "bold white", gate=gate, slow=True
    )
    animator.type_line(
        console, region.get("tagline", ""), "dim", gate=gate
    )
    animator.beat(0.25, gate=gate)
    animator.type_line(
        console,
        f"Stages {region['start']} to {region['end']}",
        "cyan",
        gate=gate,
    )
    animator.type_line(
        console,
        "Your stance, health, items and techniques carry over. "
        "Only the land changes.",
        "white",
        gate=gate,
    )
    animator.type_line(
        console,
        "Read each new fighter's tells as if you had never seen a blade before.",
        "dim",
        gate=gate,
    )
    animator.separator(console, "─", "cyan", gate=gate)


def show_enemy_introduction(enemy, gate=None):
    """Scene 3-4: fighter identity and scouting intelligence."""
    fighter_key = enemy.get("fighter")
    if not fighter_key or fighter_key not in FIGHTER_TYPES:
        return
    fighter = FIGHTER_TYPES[fighter_key]
    kind = enemy.get("kind", "regular")
    if kind == "boss":
        accent = "red"
    elif kind == "miniboss":
        accent = "yellow"
    else:
        accent = "cyan"

    intel = enemy.get("intel", "No reliable intelligence on this fighter.")
    console.print()
    animator.section(
        console, "Fighter identity", None, accent, gate=gate
    )
    animator.type_line(
        console, fighter["name"].upper(), f"bold {accent}", gate=gate, slow=True
    )
    animator.type_line(
        console, fighter["style"], "dim", gate=gate
    )
    animator.beat(0.3, gate=gate)
    animator.section(
        console,
        "Scout intelligence",
        "This describes the kind of fighter, never his next attack.",
        "cyan",
        gate=gate,
    )
    animator.type_line(console, "Tendencies", "bold cyan", gate=gate)
    animator.type_line(
        console, fighter["tendencies"], "white", gate=gate, rate=0.8
    )
    animator.beat(0.15, gate=gate)
    animator.type_line(console, fighter["description"], "white", gate=gate, rate=0.8)
    animator.beat(0.15, gate=gate)
    animator.type_line(console, "Intel", "bold yellow", gate=gate)
    animator.type_line(console, intel, "italic", gate=gate, rate=0.8)
    animator.type_line(
        console,
        "Read each clue in the moment.",
        "dim",
        gate=gate,
    )
    animator.separator(console, "─", "cyan", gate=gate)


def show_inventory(state):
    """Show health, techniques and carried items."""
    lines = [
        f"[bold cyan]Health:[/bold cyan] {state.health}/{state.max_health}",
        f"[bold cyan]Martial art:[/bold cyan] {style_label(state)}",
        "",
    ]

    if state.techniques:
        lines.append("[bold cyan]Techniques[/bold cyan]")
        for key, charges in state.techniques.items():
            data = TECHNIQUES[key]
            lines.append(
                f"  [white]{data['name']}[/white] {charges}/{data['max_charges']} "
                f"[dim]— {data['description']}[/dim]"
            )
    else:
        lines.append("[dim]Techniques: none unlocked.[/dim]")

    lines.append("")
    if state.items:
        lines.append("[bold cyan]Items[/bold cyan]")
        for key in ITEM_ORDER:
            count = state.item_count(key)
            if count > 0:
                data = ITEMS[key]
                lines.append(f"  [white]{data['name']} x{count}[/white] [dim]— {data['description']}[/dim]")
    else:
        lines.append("[dim]Items: none carried.[/dim]")

    lines.append("")
    lines.append("[bold cyan]Martial stats[/bold cyan]")
    for key, value in state.stats.items():
        lines.append(f"  [white]{key.title()} {value}[/white] [dim]— {STAT_LABELS[key].split(' — ')[1]}[/dim]")
    wounds = [(part, count) for part, count in state.injuries.items() if count]
    if wounds:
        lines.append("[bold red]Wounds[/bold red] [dim](healing items close one; a boss victory closes all)[/dim]")
        for part, count in wounds:
            lines.append(f"  [red]{part.title()} x{count}[/red] [dim]— {INJURY_TEXT[part]}[/dim]")

    if state.sharpened_edge > 0:
        lines.append("")
        lines.append("[bold cyan]Combat bonuses[/bold cyan]")
        lines.append(
            f"  [white]Sharpened Edge: {state.sharpened_edge} bank(s)[/white] "
            f"[dim]— {BONUSES['sharpened_edge']['description']}[/dim]"
        )

    animator.separator(console, "─", "cyan")
    console.print(Panel("\n".join(lines), title="Inventory", border_style="cyan", padding=(1, 2)))
    animator.beat(0.15)


def choose_stat_training(state):
    """After a boss or mini-boss, the duel teaches you: +1 to one stat."""
    trainable = state.trainable_stats()
    if not trainable:
        return
    labels = [f"{STAT_LABELS[key]} (now {state.stats[key]})" for key in trainable]
    console.print()
    animator.section(console, "The duel teaches you", "Raise one martial stat.", "magenta")
    pick = port.select(
        "Train which stat?", choices=labels
    )
    if pick is None:
        return
    key = trainable[labels.index(pick)]
    state.train_stat(key)
    console.print(f"[magenta]{key.title()} rises to {state.stats[key]}.[/magenta]")


def show_fight_result(outcome, enemy):
    """Show the ending message for one duel."""
    console.print()
    if outcome == "victory":
        animator.victory_flourish(console, enemy["name"])
    elif outcome == "defeat":
        animator.defeat_flourish(console)
        animator.type_line(
            console,
            "The Ashen Province claims another wanderer.",
            "dim",
        )
    else:
        animator.type_line(console, "You leave the duel.", "dim")


def conduct_fight(state, enemy):
    """Run one real duel and store its result in the run state."""
    animator.loading(console, "Steel is drawn")
    player_state = state.player_combat_state()
    result = play_fight(enemy, state.stance, player_state, ui=DuelView())
    state.apply_combat_result(result)
    return result["outcome"]


def show_miniboss_rewards(rewards, miniboss_key):
    """Show the guaranteed technique and useful reward after a mini-boss."""
    lines = []

    technique = TECHNIQUES[rewards["technique"]]
    lines.append(f"[bold cyan]Secret sword style:[/bold cyan] {technique['name']}")
    if rewards.get("technique_new"):
        lines.append(f"[dim]{technique['description']}[/dim]")
        lines.append("[cyan]Learned for the rest of this run.[/cyan]")
    else:
        lines.append("[dim]Already known — its charges are restored to full.[/dim]")

    lines.append("")
    item = reward_data(rewards["item"])
    lines.append(f"[bold green]Guaranteed reward:[/bold green] {item['name']}")
    lines.append(f"[dim]{item['description']}[/dim]")
    if rewards.get("item_message"):
        lines.append(f"[green]{rewards['item_message']}[/green]")

    console.print()
    animator.beat(0.15)
    animator.separator(console, "─", "green")
    console.print(Panel(
        "\n".join(lines),
        title=f"Mini-boss spoils — {MINIBOSSES[miniboss_key]['name']}",
        border_style="green",
        padding=(1, 2),
    ))
    animator.beat(0.15)


def unlock_miniboss_stance(miniboss_key):
    """Permanently unlock the mini-boss stance, once, and announce it."""
    stance_key = MINIBOSS_STANCE_UNLOCKS.get(miniboss_key)
    if not stance_key:
        return

    newly_unlocked, saved = unlock_stance(stance_key)
    if not newly_unlocked:
        return

    stance = STANCES[stance_key]
    miniboss_name = MINIBOSSES[miniboss_key]["name"]
    if saved:
        availability = "Available when you next choose a stance."
    else:
        availability = (
            "The permanent save could not be written, so this unlock may be lost."
        )

    console.print()
    animator.separator(console, "═", "yellow")
    animator.type_line(
        console, "PERMANENT SECRET STANCE UNLOCKED", "bold yellow", slow=True
    )
    console.print(Panel(
        f"[bold white]{stance['label']}[/bold white]\n"
        f"[dim]{stance['summary']}[/dim]\n\n"
        f"[white]{stance['passive']}[/white]\n\n"
        f"[cyan]{miniboss_name} has taught you a permanent stance.[/cyan]\n"
        f"[dim]{availability}[/dim]",
        title="A new path opens",
        border_style="yellow",
        padding=(1, 2),
    ))
    animator.beat(0.2)


def choose_reward(state):
    """Offer three distinct usable rewards after a regular enemy."""
    keys = state.reward_choices()
    labels = []
    for key in keys:
        data = reward_data(key)
        labels.append(f"{data['name']} — {data['description']}")

    console.print()
    animator.section(
        console,
        "Choose one reward",
        "One spoil from the road.",
        "cyan",
    )
    choice = port.select(
        "Claim:",
        choices=labels
    )
    if choice is None:
        return
    key = keys[labels.index(choice)]
    result = state.grant_reward(key)
    color = "green" if result["applied"] else "yellow"
    animator.type_line(console, result["message"], color)


def admin_panel(state):
    """Offline admin panel opened by speaking the secret word."""
    console.print()
    console.print(Panel(
        "[bold yellow]ADMIN PANEL[/bold yellow]\n"
        "[dim]Teleport, grant items, heal, or spawn mini-bosses.[/dim]",
        border_style="yellow",
        padding=(1, 2),
    ))

    options = [
        "Teleport to any stage",
        "Get any item",
        "Heal any health",
        "Spawn mini-boss (Stage 5 / 15)",
        "Return",
    ]

    while True:
        choice = port.select(
            "Admin actions:",
            choices=options
        )

        if choice is None or choice == "Return":
            return "return"

        if choice == "Teleport to any stage":
            raw = port.text(
                f"Enter stage number (1-{TOTAL_STAGES}):",
                default="",
            )
            if raw and raw.strip().isdigit():
                stage = int(raw.strip())
                if 1 <= stage <= TOTAL_STAGES:
                    state.stage = stage
                    console.print(f"[green]Teleported to Stage {stage}.[/green]")
                    return "teleport"
            console.print(f"[yellow]Enter a valid stage (1-{TOTAL_STAGES}).[/yellow]")

        elif choice == "Get any item":
            item_choices = [ITEMS[k]["name"] for k in ITEM_ORDER] + ["Cancel"]
            picked = port.select(
                "Choose an item to grant:",
                choices=item_choices
            )
            if picked and picked != "Cancel":
                for key in ITEM_ORDER:
                    if ITEMS[key]["name"] == picked:
                        state.add_item(key)
                        console.print(f"[green]Granted {picked}.[/green]")
                        break

        elif choice == "Heal any health":
            raw = port.text(
                f"Current HP: {state.health}/{state.max_health}. "
                "Enter amount to heal (or 'full'):",
                default="full",
            )
            if raw is None:
                continue
            text = raw.strip().lower()
            if text == "full":
                state.health = state.max_health
                console.print(
                    f"[green]Health restored to {state.health}/{state.max_health}.[/green]"
                )
            elif text.isdigit():
                state.health = min(state.max_health, state.health + int(text))
                console.print(
                    f"[green]Health is now {state.health}/{state.max_health}.[/green]"
                )
            else:
                console.print("[yellow]Enter a number or 'full'.[/yellow]")

        elif choice == "Spawn mini-boss (Stage 5 / 15)":
            spawn_choices = [
                ("Stage 5: The Ashen Brute", "ashen", "brute", 5),
                ("Stage 5: The Silent Fang", "ashen", "fang", 5),
                ("Stage 15: The Pale Heron", "mistveil", "heron", 15),
                ("Stage 15: The Bell Widow", "mistveil", "widow", 15),
            ]
            picked = port.select(
                "Choose mini-boss to spawn:",
                choices=[label for label, _, _, _ in spawn_choices] + ["Cancel"]
            )
            for label, region_key, key, stage in spawn_choices:
                if picked == label:
                    state.set_miniboss_encounter(region_key, key)
                    state.stage = stage
                    console.print(
                        f"[green]Spawned {MINIBOSSES[key]['name']} at Stage {stage}.[/green]"
                    )
                    return "teleport"


def miniboss_choice_label(key):
    """Menu label for a regional mini-boss."""
    name = MINIBOSSES[key]["name"]
    if name.startswith("The "):
        name = name[4:]
    return f"{name} mini-boss"


def choose_stage_encounter(state, stage):
    """Choose a stage's fight for the testing teleport.

    Returns True when an encounter was chosen. The manual choice only
    changes this run's regional mini-boss value; ordinary runs keep
    their own roll.
    """
    region = region_for_stage(stage)
    pool = REGION_MINIBOSSES[region["key"]]
    choices = [f"Normal Stage {stage} encounter"]
    choices.extend(miniboss_choice_label(key) for key in pool)

    choice = port.select(
        f"Stage {stage} encounter:",
        choices=choices
    )

    if choice is None:
        return False

    for key in pool:
        if choice == miniboss_choice_label(key):
            state.set_miniboss_encounter(region["key"], key)
            return True

    state.set_miniboss_encounter(region["key"], None)
    return True


def choose_stage_five_encounter(state):
    """Stage 5 helper kept for existing callers and tests."""
    return choose_stage_encounter(state, 5)


def ask_for_test_stage(state):
    """Prompt for the secret word to open the admin panel."""
    spirit = "ashes" if state.stage <= 10 else "tides"
    answer = port.text("Speak the secret word:", default="")
    if answer is None:
        return None

    text = answer.strip().lower()
    if text == ADMIN_CODE:
        result = admin_panel(state)
        if result == "teleport":
            return "teleport"
        if result == "defeat":
            return "defeat"
        return None

    console.print(f"[dim]The {spirit} stay silent.[/dim]")
    return None


def switch_weapon(state):
    """View collected weapons, compatibility indicators, and switch equipped weapon."""
    if not state.weapons:
        console.print("[dim]You have not collected any weapons yet.[/dim]")
        return

    lines = [
        f"[bold cyan]Martial art:[/bold cyan] {style_label(state)}",
        "[dim]Your art decides your weapon type. 🟢 = classic blade form synergy.[/dim]",
    ]
    choices = []
    for key in state.style_weapons():
        weapon = WEAPONS.get(key) or ITEMS[key]
        equipped_tag = " [EQUIPPED]" if state.equipped_weapon == key else ""
        compat_line = format_weapon_compatibility(key, weapon["name"], state.stance)
        synergy = get_synergy(key, state.stance)
        if synergy:
            synergy_note = f"[green]Synergy — {synergy['name']}:[/green] {synergy['description']}"
        else:
            synergy_note = "[red]No stance synergy[/red]"
        style_lines = moveset_summary(key, state.stance)
        style_note = ""
        if style_lines:
            style_note = "\n  [cyan]" + "\n  ".join(style_lines[1:]) + "[/cyan]"
        lines.append(
            f"[bold white]{compat_line}[/bold white]{equipped_tag}\n"
            f"  [dim]{weapon['description']}[/dim]\n"
            f"  {synergy_note}{style_note}"
        )
        choices.append(f"{compat_line}{equipped_tag}")

    console.print()
    animator.separator(console, "─", "cyan")
    console.print(Panel(
        "\n\n".join(lines),
        title="Weapons & Stance Compatibility",
        border_style="cyan",
        padding=(1, 2),
    ))
    animator.beat(0.1)

    choices.append("Back")
    picked = port.select(
        "Equip a weapon:",
        choices=choices
    )

    if picked is None or picked == "Back":
        return

    for key in state.style_weapons():
        weapon = WEAPONS.get(key) or ITEMS[key]
        if weapon["name"] in picked:
            state.equip_weapon(key)
            if is_compatible(key, state.stance):
                animator.type_line(
                    console,
                    f"Equipped 🟢 {weapon['name']} (Compatible).",
                    "green",
                )
            else:
                animator.type_line(
                    console,
                    f"Equipped 🔴 {weapon['name']} (Not Compatible — no synergy bonus).",
                    "yellow",
                )
            return


def preparation_menu(state, enemy):
    """Between-stage menu: inventory and speaking to the Ashes/Tides.

    Consumables are deliberately not usable here: they belong to combat,
    where one may be used per duel.
    """
    console.print()
    animator.section(
        console,
        "Preparation",
        "Consumables are used during a duel, one per fight.",
        "cyan",
    )
    animator.beat(0.15)
    speak_label = (
        "Speak to the Ashes" if state.stage <= 10 else "Speak to the Tides"
    )
    while True:
        choices = [
            "Continue to the duel",
            "View inventory & techniques",
        ]
        if len(state.styles) > 1:
            choices.append("Switch martial art")
        if len(state.style_weapons()) > 1:
            choices.append("Switch weapon")
        choices.extend([
            speak_label,
            "Quit run",
        ])

        console.print()
        choice = port.select(
            "Prepare for the next fight:",
            choices=choices
        )

        if choice is None or choice == "Quit run":
            return "quit"
        if choice == "Continue to the duel":
            return "continue"
        if choice == "View inventory & techniques":
            show_inventory(state)
        elif choice == "Switch weapon":
            switch_weapon(state)
        elif choice == "Switch martial art":
            switch_style_menu(state)
            port.show_status(run_status_panel(state), inline=False)
        elif choice == speak_label:
            result = ask_for_test_stage(state)
            if result == "teleport":
                return "teleport"
            if result == "defeat":
                return "defeat"


def show_boss_reward(region, newly_earned):
    """Announce the major-boss blade for a region."""
    blade = ITEMS[region["boss_reward"]]
    note = "" if newly_earned else "\n[dim]Already earned in this run.[/dim]"
    console.print()
    animator.beat(0.2)
    animator.separator(console, "═", "yellow")
    animator.type_line(
        console, "MAJOR VICTORY REWARD", "bold yellow", slow=True
    )
    console.print(Panel(
        f"[bold white]{blade['name']}[/bold white] — legendary blade\n"
        f"[dim]{blade['description']}[/dim]{note}",
        title=f"{region['name']} — boss reward",
        border_style="yellow",
        padding=(1, 2),
    ))
    animator.beat(0.2)


def show_completion(state):
    """Show the completion screen for the region just cleared."""
    region = state.current_region()
    reward_key = region["boss_reward"]
    title = region.get("complete_title", f"{region['name'].upper()} COMPLETE")

    if state.has_item(reward_key):
        blade = ITEMS[reward_key]

    if region["key"] == "ashen":
        story = "The Ronin of the Ash Gate falls. The province is quiet at last."
    else:
        story = (
            "The Warden of the Drowned Gate falls. The lowlands are still at last. "
            "The Mistveil Lowlands are complete. The Obsidian Court awaits a "
            "future update."
        )

    console.print()
    animator.separator(console, "═", "green")
    animator.type_line(console, title, "bold green", slow=True)
    animator.beat(0.35)
    animator.type_line(console, story, "white", rate=0.8)
    animator.beat(0.2)
    if state.has_item(reward_key):
        animator.type_line(
            console, "MAJOR VICTORY REWARD", "bold yellow"
        )
        animator.type_line(
            console, f"{blade['name']} — legendary blade", "bold white", slow=True
        )
        animator.type_line(console, blade["description"], "dim")
    else:
        animator.type_line(console, "The gate opens before you.", "white")
    animator.beat(0.2)
    animator.type_line(
        console,
        f"Final health: {state.health}/{state.max_health} — "
        "the road beyond is not yet written.",
        "dim",
    )
    animator.separator(console, "═", "green")


def show_run_defeat(state):
    """Explain the run reset after a death."""
    console.print()
    animator.defeat_flourish(console)
    animator.type_line(
        console, "RUN OVER", "bold red", slow=True
    )
    animator.type_line(
        console,
        f"You fell at Stage {state.stage} of {TOTAL_STAGES}.",
        "white",
    )
    animator.type_line(
        console,
        "Stage, health, items, techniques and learned arts reset for a new run. "
        "Three new scrolls await.",
        "dim",
    )
    animator.separator(console, "═", "red")


def style_label(state):
    """Coloured name of the run's current martial art (or legacy stance)."""
    if state.style:
        info = style_data.describe(state.style)
        return f"[bold {info['rarity_color']}]{info['name']}[/bold {info['rarity_color']}] {rarity_tag(state.style)}"
    return f"[white]{STANCES[state.stance]['label']}[/white]"


def run_status_panel(state):
    """The run at a glance: shown in the Textual sidebar between duels."""
    from shadowblade.ui.combat_view import health_bar

    region = state.current_region()
    weapon = WEAPONS.get(state.equipped_weapon, {}).get("name", state.equipped_weapon)
    lines = [
        f"[bold white]{region.get('name', 'The road')}[/bold white]",
        f"[dim]Stage {state.stage} of {TOTAL_STAGES}[/dim]",
        "",
        f"[bold cyan]HP[/bold cyan] {health_bar(state.health, state.max_health, 'cyan', 14)} "
        f"{state.health}/{state.max_health}",
        f"Art: {style_label(state)}",
        f"Weapon: [white]{weapon}[/white]",
    ]
    if state.style:
        info = style_data.describe(state.style)
        lines.append(f"[dim]{info['class_icon']} {info['class_label']} · ✦ {info['art']}[/dim]")
    if len(state.styles) > 1:
        lines.append(f"[dim]{len(state.styles)} arts learned[/dim]")
    lines += ["", "[bold magenta]Stats[/bold magenta]"]
    for key, value in state.effective_stats().items():
        shown = min(value, 10)
        lines.append(f"  {key.title():<11} {'◆' * shown}{'◇' * max(0, 6 - shown)} {value}")
    wounds = [f"{part} x{count}" for part, count in state.injuries.items() if count]
    if wounds:
        lines += ["", "[bold red]Wounds:[/bold red] " + ", ".join(wounds)]
    if state.techniques:
        lines += ["", "[bold yellow]Techniques[/bold yellow]"]
        for key, charges in state.techniques.items():
            lines.append(f"  {TECHNIQUES[key]['name']} {charges}/{TECHNIQUES[key]['max_charges']}")
    items = [f"{ITEMS[key]['name']} x{count}" for key, count in state.items.items() if count]
    if items:
        lines += ["", "[bold green]Pack[/bold green]"] + [f"  {entry}" for entry in items]
    return Panel("\n".join(lines), title="Your run", border_style="cyan", padding=(1, 1))


def play_run(state):
    """Play every region in order with one persistent run state."""
    while True:
        port.show_status(run_status_panel(state), inline=False)
        region = state.current_region()
        if state.stage == region["start"] and state.stage > 1:
            show_region_introduction(region, animator.intro_gate())

        enemy = state.current_enemy()
        intro = animator.intro_gate()
        show_stage_banner(state, enemy, intro)
        show_enemy_introduction(enemy, intro)

        preparation = preparation_menu(state, enemy)
        if preparation == "quit":
            return "quit"
        if preparation == "defeat":
            return "defeat"
        if preparation == "teleport":
            continue

        outcome = conduct_fight(state, enemy)
        port.show_status(run_status_panel(state), inline=False)
        show_fight_result(outcome, enemy)

        if outcome == "abandoned":
            return "quit"
        if outcome == "defeat":
            return "defeat"

        healed = state.heal_after_victory()
        if healed:
            console.print(f"[green]Ashen Heart restores {healed} HP.[/green]")

        kind = enemy.get("kind", "regular")
        if kind in ("boss", "miniboss"):
            choose_stat_training(state)
        if kind == "boss":
            if state.rest_wounds():
                console.print("[green]With the gate fallen, you bind every wound.[/green]")
            region = state.current_region()
            newly_earned = state.grant_boss_reward(region["key"])
            if state.stage >= TOTAL_STAGES:
                state.completed = True
                return "completed"
            show_boss_reward(region, newly_earned)
            offer_style_scroll(state, "boss")
            state.advance_stage()
            continue
        if kind == "miniboss":
            rewards = state.grant_miniboss_rewards(enemy["profile_key"])
            show_miniboss_rewards(rewards, enemy["profile_key"])
            offer_style_scroll(state, "miniboss")
        else:
            choose_reward(state)

        state.advance_stage()


SPEED_LABELS = {
    "cinematic": "Cinematic — slow, atmospheric",
    "normal": "Normal",
    "fast": "Fast",
    "instant": "Instant — no delays",
}
def presentation_settings_menu():
    """Choose animation speed, toggle animations, or enable reduced motion."""
    while True:
        settings = animator.current_settings()
        speed_label = SPEED_LABELS.get(settings["animation_speed"], "Normal")
        animation_state = "On" if settings["animations_enabled"] else "Off"
        motion_state = "On" if settings["reduced_motion"] else "Off"
        choices = [
            f"Animation speed: {speed_label}",
            f"Animations: {animation_state}",
            f"Reduced motion: {motion_state}",
            "Back",
        ]
        console.print()
        animator.section(
            console,
            "Presentation settings",
            "Polish without losing responsiveness.",
            "cyan",
        )
        picked = port.select(
            "Adjust presentation:",
            choices=choices
        )

        if picked is None or picked == "Back":
            save_settings(animator.current_settings())
            return

        if picked.startswith("Animation speed"):
            speed_choices = [SPEED_LABELS[key] for key in VALID_SPEEDS]
            speed_pick = port.select(
                "Animation speed:",
                choices=speed_choices + ["Back"]
            )
            if speed_pick and speed_pick != "Back":
                for key in VALID_SPEEDS:
                    if speed_pick == SPEED_LABELS[key]:
                        updated = animator.current_settings()
                        updated["animation_speed"] = key
                        animator.configure(updated)
                        break
        elif picked.startswith("Animations"):
            updated = animator.current_settings()
            updated["animations_enabled"] = not updated["animations_enabled"]
            animator.configure(updated)
        elif picked.startswith("Reduced motion"):
            updated = animator.current_settings()
            updated["reduced_motion"] = not updated["reduced_motion"]
            animator.configure(updated)

        save_settings(animator.current_settings())


def browse_styles():
    """The codex: every style, filtered by rarity."""
    groups = style_data.styles_by_rarity()
    while True:
        labels = [
            f"{'★' * style_data.RARITIES[r]['tier']} {style_data.RARITIES[r]['label']} "
            f"({len(groups[r])})"
            for r in style_data.RARITY_ORDER
        ]
        picked = port.select("Martial arts codex — which tier?", labels + ["Back"])
        if picked is None or picked == "Back":
            return
        rarity = style_data.RARITY_ORDER[labels.index(picked)]
        for key in groups[rarity]:
            console.print(style_card(key))


def run_game():
    """Show the start screen and keep offering full runs until the player quits."""
    animator.configure(load_settings())
    show_title()
    show_instructions()

    while True:
        choice = port.select(
            "\nEnter the Ashen Province?",
            choices=[
                "Begin the run",
                "Browse the 111 martial arts",
                "Presentation settings",
                "Quit",
            ]
        )

        if choice == "Presentation settings":
            presentation_settings_menu()
            continue

        if choice == "Browse the 111 martial arts":
            browse_styles()
            continue

        if choice != "Begin the run":
            console.print("[dim]You walk away from the Ashen Province.[/dim]")
            return
        break

    while True:
        style_key = choose_starting_style()
        if style_key is None:
            console.print("[dim]You step back from the gate.[/dim]")
            return

        state = RunState(style=style_key)
        info = style_data.describe(style_key)
        console.print()
        animator.separator(console, "─", "cyan")
        animator.type_line(
            console,
            f"You take up {info['name']}.",
            f"bold {info['rarity_color']}",
            slow=True,
        )
        animator.type_line(console, f"✦ {info['art']} — {info['signature_text']}", "dim")
        animator.separator(console, "─", "cyan")

        outcome = play_run(state)

        if outcome == "completed":
            show_completion(state)
        elif outcome == "defeat":
            show_run_defeat(state)
        else:
            console.print("[dim]You leave the provinces.[/dim]")
            return

        again = port.select(
            "\nThe road waits. What now?",
            choices=["Restart Run", "Quit"]
        )

        if again != "Restart Run":
            console.print("[dim]You leave the provinces.[/dim]")
            return

        console.clear()
        show_title()
        show_instructions()

