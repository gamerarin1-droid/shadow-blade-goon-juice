"""Martial arts style screens: cards, the opening roll, scrolls, switching."""

from rich.panel import Panel

from shadowblade.core import styles as style_data
from shadowblade.ui import port
from shadowblade.ui.animation import animator
from shadowblade.ui.port import console

TIER_BORDERS = {
    1: "grey50", 2: "green", 3: "dodger_blue1", 4: "medium_purple1",
    5: "gold1", 6: "red",
}


def rarity_tag(key):
    info = style_data.describe(key)
    color = info["rarity_color"]
    stars = "★" * info["tier"]
    return f"[{color}]{stars} {info['rarity_label']}[/{color}]"


def style_line(key):
    """Short one-line label used on buttons and in menus."""
    info = style_data.describe(key)
    return (
        f"{info['name']}  ·  {'★' * info['tier']} {info['rarity_label']}  ·  "
        f"{info['class_label']}  ·  {info['weapon_label']}"
    )


def style_card(key, heading=None):
    info = style_data.describe(key)
    color = info["rarity_color"]
    stats = info["stat_bonuses"]
    stat_text = "  ".join(
        f"{name[:3].upper()} +{value}" for name, value in stats.items() if value
    ) or "no stat bonus"
    hp = info["hp_bonus"]
    hp_text = f"{hp:+d} HP" if hp else "±0 HP"
    border = "magenta" if info["rarity"] == "asura" else TIER_BORDERS[info["tier"]]
    body = (
        f"{rarity_tag(key)}   [bold white]{info['class_icon']} {info['class_label']}[/bold white]"
        f"   [dim]{info['weapon_label']}[/dim]\n"
        f"[dim italic]{info['origin']}[/dim italic]\n\n"
        f"[white]{info['tagline']}[/white]\n\n"
        f"[bold {color}]✦ {info['art']}[/bold {color}]\n"
        f"[white]{info['signature_text']}[/white]\n\n"
        f"[dim]{info['class_summary']}  ·  {hp_text}  ·  {stat_text}[/dim]"
    )
    title = f"[bold {color}]{heading or info['name']}[/bold {color}]"
    return Panel(body, title=title, border_style=border, padding=(1, 2))


def announce_rarity(key):
    """Extra drama for the rarest rolls."""
    rarity = style_data.get_style(key)["rarity"]
    if rarity == "demon_king":
        animator.separator(console, "═", "bold red")
        animator.type_line(console, "THE HEAVENS DARKEN. A DEMON KING'S ART ANSWERS YOU.",
                           "bold red", slow=True)
        animator.separator(console, "═", "bold red")
    elif rarity == "asura":
        animator.separator(console, "═", "bold magenta")
        animator.type_line(console, "THE WAR DRUMS OF THE ASURA REALM BEGIN TO BEAT.",
                           "bold magenta", slow=True)
        animator.separator(console, "═", "bold magenta")
    elif rarity == "legendary":
        animator.type_line(console, "A legendary art reveals itself.", "bold gold1", slow=True)


def choose_style_from(keys, prompt, allow_skip=False):
    """Show cards for keys and let the player pick one. Returns a key or None."""
    for key in keys:
        if style_data.RARITIES[style_data.get_style(key)["rarity"]]["tier"] >= 5:
            announce_rarity(key)
        console.print(style_card(key))
        animator.beat(0.15)
    labels = [style_line(key) for key in keys]
    choices = labels + (["Leave the scrolls"] if allow_skip else [])
    picked = port.select(prompt, choices)
    if picked is None or picked not in labels:
        return None
    return keys[labels.index(picked)]


def choose_starting_style(rng=None):
    """Roll three styles with the start weights and pick one."""
    import random

    rng = rng or random
    keys = style_data.roll_styles(3, style_data.START_WEIGHTS, rng)
    console.print()
    animator.section(
        console,
        "Choose your martial art",
        "Three scrolls fall open before you. Fate chose them; you choose one.",
        "gold1",
    )
    return choose_style_from(keys, "Take up which art?")


def offer_style_scroll(state, source, rng=None):
    """After a mini-boss or boss: roll style scrolls and learn one."""
    import random

    rng = rng or random
    weights = style_data.BOSS_WEIGHTS if source == "boss" else style_data.MINIBOSS_WEIGHTS
    count = 3 if source == "boss" else 2
    keys = style_data.roll_styles(count, weights, rng, exclude=state.styles)
    if not keys:
        return None
    console.print()
    animator.section(
        console,
        "Martial scrolls",
        "The fallen master's techniques lie scattered. Learn one.",
        "gold1",
    )
    key = choose_style_from(keys, "Learn which art?", allow_skip=True)
    if key is None:
        console.print("[dim]You leave the scrolls in the dust.[/dim]")
        return None
    state.learn_style(key)
    name = style_data.get_style(key)["name"]
    console.print(f"[bold gold1]You learn {name}.[/bold gold1] "
                  "[dim]Switch to it from the preparation menu.[/dim]")
    if port.select(f"Switch to {name} now?", ["Switch now", "Keep my current art"]) == "Switch now":
        state.switch_style(key)
        console.print(f"[bold white]You now fight with {name}.[/bold white]")
    return key


def switch_style_menu(state):
    """Pick any learned style to fight with."""
    console.print()
    animator.section(console, "Your martial arts", "Every art you have learned this run.", "gold1")
    for key in state.styles:
        heading = style_data.get_style(key)["name"] + ("  [ACTIVE]" if key == state.style else "")
        console.print(style_card(key, heading))
    labels = [style_line(key) + ("  [ACTIVE]" if key == state.style else "") for key in state.styles]
    picked = port.select("Fight with which art?", labels + ["Back"])
    if picked is None or picked == "Back":
        return
    key = state.styles[labels.index(picked)]
    if key == state.style:
        return
    state.switch_style(key)
    console.print(
        f"[bold white]You now fight with {style_data.get_style(key)['name']}.[/bold white]"
    )
